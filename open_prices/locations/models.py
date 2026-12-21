import math

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.core.validators import ValidationError
from django.db import models
from django.db.models import (
    Count,
    ExpressionWrapper,
    F,
    FloatField,
    Q,
    UniqueConstraint,
    Value,
    signals,
)
from django.db.models.functions import ACos, Cos, Greatest, Least, Radians, Sin
from django.dispatch import receiver
from django.utils import timezone
from django_q.tasks import async_task
from simple_history.models import HistoricalRecords

from open_prices.common import constants, history, utils
from open_prices.common.counts import (
    CountsQuerySetMixin,
    bulk_update_counts,
    update_counts,
)
from open_prices.common.utils import truncate_decimal
from open_prices.locations import constants as location_constants
from open_prices.locations import utils as location_utils
from open_prices.locations import validators as location_validators


class LocationQuerySet(CountsQuerySetMixin, models.QuerySet):
    def has_type_osm(self):
        return self.filter(type=location_constants.TYPE_OSM)

    def with_counts(self):
        """
        All the COUNT_FIELDS, annotated as "<count field>_annotated"
        """
        from open_prices.prices.models import Price
        from open_prices.proofs.models import Proof

        return self.annotate_counts(
            related_model=Price,
            related_field="location",
            counts={
                "price_count": Count("id"),
                "product_count": Count("product_id", distinct=True),
            },
        ).annotate_counts(
            related_model=Proof,  # drafts excluded
            related_field="location",
            counts={
                "user_count": Count("owner", distinct=True),
                "proof_count": Count("id"),
            },
        )

    def has_type_online(self):
        return self.filter(type=location_constants.TYPE_ONLINE)

    def has_osm_tag(self, tag: str):
        return self.filter(osm_tags__contains=[tag])

    def has_tag(self, tag: str):
        return self.filter(tags__contains=[tag])

    def has_prices(self):
        return self.filter(price_count__gt=0)

    def get_existing(self, data: dict):
        """
        Return the Location matching the unique constraint fields of `data`
        (OSM: osm_id & osm_type, ONLINE: website_url), or None
        """
        if data.get("type") == location_constants.TYPE_OSM:
            lookup = {"osm_id": data.get("osm_id"), "osm_type": data.get("osm_type")}
        elif data.get("type") == location_constants.TYPE_ONLINE:
            lookup = {"website_url": data.get("website_url")}
        else:
            return None
        if not all(lookup.values()):
            return None
        return self.filter(type=data["type"], **lookup).first()

    def with_stats(self):
        return self.prefetch_related("prices").annotate(
            price_count_annotated=Count("prices", distinct=True)
        )

    def calculate_field_distinct_count(self, field_name: str):
        return (
            self.exclude(**{f"{field_name}__isnull": True})
            .values(field_name)
            .distinct()
            .count()
        )

    def nearby(self, center_lat: float, center_lon: float, radius_km: float):
        # Earth's mean radius in kilometers, used for haversine distance calculations
        earth_radius_km = 6371.0
        # Approximate kilometers per degree of latitude (and longitude at the equator)
        km_per_degree = 111.32
        # Tolerance used to detect pole latitudes where cos(lat) is effectively zero
        pole_cos_tolerance = 1e-12
        # Full longitude span from center to edge when bounding at poles
        max_longitude_delta_degrees = 180.0

        # Bounding box pre-filter to reduce the number of rows for the
        # more expensive haversine calculation.
        delta_lat = radius_km / km_per_degree
        if radius_km == 0:
            delta_lon = 0.0
        else:
            cos_center_lat = math.cos(math.radians(center_lat))
            # At the poles, longitude is undefined and cos(lat) is 0.
            # Use full longitude span to avoid division by zero.
            if math.isclose(cos_center_lat, 0.0, abs_tol=pole_cos_tolerance):
                delta_lon = max_longitude_delta_degrees
            else:
                delta_lon = radius_km / (km_per_degree * cos_center_lat)

        # Longitude bounds of the bounding box, wrapped around the antimeridian (±180°):
        # - delta_lon >= 180 (at the poles, or very large radius): no longitude filter
        # - box crossing -180 or +180: 2 ranges (one on each side), joined with OR
        # - otherwise: a single range
        lon_min = center_lon - delta_lon
        lon_max = center_lon + delta_lon
        if delta_lon >= max_longitude_delta_degrees:
            lon_filter = Q()
        elif lon_min < -max_longitude_delta_degrees:
            lon_filter = Q(osm_lon__gte=lon_min + 360) | Q(osm_lon__lte=lon_max)
        elif lon_max > max_longitude_delta_degrees:
            lon_filter = Q(osm_lon__gte=lon_min) | Q(osm_lon__lte=lon_max - 360)
        else:
            lon_filter = Q(osm_lon__gte=lon_min, osm_lon__lte=lon_max)

        center_lat_rad = math.radians(center_lat)
        center_lon_rad = math.radians(center_lon)

        # Haversine distance annotation (spherical law of cosines form).
        # d = R * acos(sin(φ1)*sin(φ2) + cos(φ1)*cos(φ2)*cos(Δλ))
        distance_expr = ExpressionWrapper(
            Value(earth_radius_km)
            * ACos(
                Least(
                    Value(1.0),
                    Greatest(
                        Value(-1.0),
                        Sin(Value(center_lat_rad)) * Sin(Radians(F("osm_lat")))
                        + Cos(Value(center_lat_rad))
                        * Cos(Radians(F("osm_lat")))
                        * Cos(Radians(F("osm_lon")) - Value(center_lon_rad)),
                    ),
                )
            ),
            output_field=FloatField(),
        )

        return (
            self.filter(
                lon_filter,
                type=location_constants.TYPE_OSM,
                osm_lat__isnull=False,
                osm_lon__isnull=False,
                osm_lat__gte=center_lat - delta_lat,
                osm_lat__lte=center_lat + delta_lat,
            )
            .annotate(distance_km=distance_expr)
            .filter(distance_km__lte=radius_km)
            .order_by("distance_km", "id")
        )


class Location(models.Model):
    CREATE_FIELDS = ["type", "osm_id", "osm_type", "website_url"]
    LAT_LON_DECIMAL_FIELDS = ["osm_lat", "osm_lon"]
    URL_FIELDS = ["website_url"]
    COUNT_FIELDS = ["price_count", "user_count", "product_count", "proof_count"]
    TYPE_OSM_MANDATORY_FIELDS = ["osm_id", "osm_type"]
    TYPE_OSM_OPTIONAL_FIELDS = [
        "osm_name",
        "osm_display_name",
        "osm_tag_key",
        "osm_tag_value",
        "osm_tags",
        "osm_brand",
        "osm_address_postcode",
        "osm_address_city",
        "osm_address_country",
        "osm_address_country_code",
        "osm_lat",
        "osm_lon",
        "osm_version",
        "osm_version_date",
    ]
    TYPE_ONLINE_MANDATORY_FIELDS = ["website_url"]

    type = models.CharField(max_length=20, choices=location_constants.TYPE_CHOICES)

    # type OSM
    osm_id = models.PositiveBigIntegerField(blank=True, null=True)
    osm_type = models.CharField(
        max_length=10,
        choices=location_constants.OSM_TYPE_CHOICES,
        blank=True,
        null=True,
    )
    osm_name = models.CharField(blank=True, null=True)
    osm_display_name = models.CharField(blank=True, null=True)
    osm_tag_key = models.CharField(blank=True, null=True)
    osm_tag_value = models.CharField(blank=True, null=True)
    osm_tags = ArrayField(base_field=models.CharField(), blank=True, default=list)
    osm_brand = models.CharField(blank=True, null=True)
    osm_address_postcode = models.CharField(blank=True, null=True)
    osm_address_city = models.CharField(blank=True, null=True)
    osm_address_country = models.CharField(blank=True, null=True)
    osm_address_country_code = models.CharField(blank=True, null=True)
    osm_lat = models.DecimalField(
        max_digits=11, decimal_places=7, blank=True, null=True
    )
    osm_lon = models.DecimalField(
        max_digits=11, decimal_places=7, blank=True, null=True
    )
    osm_version = models.PositiveIntegerField(blank=True, null=True)
    osm_version_date = models.DateTimeField(blank=True, null=True)

    # type ONLINE
    website_url = models.URLField(blank=True, null=True)

    tags = ArrayField(
        base_field=models.CharField(choices=location_constants.TAG_CHOICES),
        blank=True,
        default=list,
    )

    # denormalized counts (updated with signals and/or cronjobs)
    price_count = models.PositiveIntegerField(default=0)
    user_count = models.PositiveIntegerField(default=0)
    product_count = models.PositiveIntegerField(default=0)
    proof_count = models.PositiveIntegerField(default=0)

    source = models.CharField(blank=True, null=True)

    created = models.DateTimeField(default=timezone.now)
    updated = models.DateTimeField(auto_now=True)

    history = HistoricalRecords(
        excluded_fields=COUNT_FIELDS,
        get_user=history.get_history_user_from_request,
        history_user_id_field=models.CharField(null=True),
        history_user_getter=history.history_user_getter,
        history_user_setter=history.history_user_setter,
        # cascade_delete_history=False,  # default
    )

    objects = models.Manager.from_queryset(LocationQuerySet)()

    class Meta:
        db_table = "locations"
        constraints = [
            UniqueConstraint(
                name=location_constants.TYPE_OSM_UNIQUE_CONSTRAINT_NAME,
                fields=["osm_id", "osm_type"],
                condition=Q(type=location_constants.TYPE_OSM),
            ),
            UniqueConstraint(
                name=location_constants.TYPE_ONLINE_UNIQUE_CONSTRAINT_NAME,
                fields=["website_url"],
                condition=Q(type=location_constants.TYPE_ONLINE),
            ),
        ]
        indexes = [
            # not listed here: the indexes Django creates from the fields
            # - id (primary key)
            # (the unique constraints above are also indexes)
            models.Index(fields=["price_count"], name="locations_price_count_idx"),
            models.Index(fields=["created"], name="locations_created_idx"),
        ]
        verbose_name = "Location"
        verbose_name_plural = "Locations"

    def truncate_lat_lon(self):
        for field_name in self.LAT_LON_DECIMAL_FIELDS:
            if getattr(self, field_name) is not None:
                setattr(
                    self,
                    field_name,
                    truncate_decimal(getattr(self, field_name), max_decimal_places=7),
                )

    def cleanup_url(self):
        for field_name in self.URL_FIELDS:
            if getattr(self, field_name) is not None:
                url = getattr(self, field_name)
                # add https:// if missing
                url = utils.url_add_missing_https(url)
                # keep only the domain
                url = utils.url_keep_only_domain(url)
                setattr(self, field_name, url)

    def clean(self, *args, **kwargs):
        # store all ValidationError in a dict
        validation_errors = utils.merge_validation_errors(
            location_validators.validate_location_type_osm_rules(self),
            location_validators.validate_location_type_online_rules(self),
        )
        # return
        if bool(validation_errors):
            raise ValidationError(validation_errors)
        super().clean(*args, **kwargs)

    def normalize_fields(self):
        """
        - OSM: cleanup lat/lon fields
        - ONLINE: cleanup URL fields
        """
        if self.type == location_constants.TYPE_OSM:
            self.truncate_lat_lon()
        elif self.type == location_constants.TYPE_ONLINE:
            self.cleanup_url()

    def clean_fields(self, *args, **kwargs):
        # normalize first, so that the field validations & the unique constraint
        # checks (also run by the admin form) apply to the values that will be saved
        self.normalize_fields()
        super().clean_fields(*args, **kwargs)

    def save(self, *args, **kwargs):
        """
        - run validations (normalize fields first, see clean_fields)
        """
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def update_task(cls):
        """
        - Update location field counts
        - Only the locations with changed counts are updated
        """
        return bulk_update_counts(cls.objects.with_counts(), cls.COUNT_FIELDS)

    @property
    def is_type_osm(self) -> bool:
        return self.type == location_constants.TYPE_OSM

    @property
    def is_type_online(self) -> bool:
        return self.type == location_constants.TYPE_ONLINE

    @property
    def is_osm_type_node(self) -> bool:
        return self.is_type_osm and self.osm_type == location_constants.OSM_TYPE_NODE

    @property
    def osm_brand_logo_url(self) -> str | None:
        if self.is_type_osm and self.osm_brand:
            return location_utils.get_brand_logo_url(self.osm_brand)
        return None

    def has_osm_tag(self, tag: str) -> bool:
        return tag in self.osm_tags

    @property
    def is_organic_only(self) -> bool:
        """
        True if the shop is tagged as exclusively organic on OSM.
        Used by the AI predictions (receipts & price tags) to mark the raw
        products (type=CATEGORY) as organic.
        """
        return self.has_osm_tag(location_constants.OSM_TAG_ORGANIC_ONLY)

    def has_tag(self, tag: str) -> bool:
        return tag in self.tags

    def update_price_count(self):
        self.price_count = self.prices.count()
        self.save(update_fields=["price_count"])

    def update_counts(self):
        update_counts(self, self.COUNT_FIELDS)


@receiver(signals.post_save, sender=Location)
def location_post_create_fetch_and_save_data_from_openstreetmap(
    sender, instance, created, **kwargs
):
    if not settings.TESTING:
        if instance.type == location_constants.TYPE_OSM:
            if created:
                async_task(
                    "open_prices.locations.tasks.fetch_and_save_data_from_openstreetmap",
                    instance,
                    save_without_historical_record=True,
                    group=constants.TASK_GROUP_FETCH_OPENSTREETMAP,
                )
