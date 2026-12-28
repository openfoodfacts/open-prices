from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Count, Exists, F, OuterRef, Q, Subquery, signals
from django.dispatch import receiver
from django.utils import timezone
from django_q.tasks import async_task
from openfoodfacts.barcode import normalize_barcode

from open_prices.common import constants as common_constants
from open_prices.common.counts import (
    CountsQuerySetMixin,
    bulk_update_counts,
    update_counts,
)
from open_prices.common.db_func import LevenshteinLessEqual
from open_prices.common.managers import ApproximateCountQuerySet
from open_prices.products import constants as product_constants


class ProductQuerySet(CountsQuerySetMixin, ApproximateCountQuerySet):
    def has_prices(self):
        return self.filter(price_count__gt=0)

    def created_by_open_prices(self):
        return self.filter(creator=settings.OFF_DEFAULT_USER)

    def with_stats(self):
        return self.annotate(price_count_annotated=Count("prices", distinct=True))

    def with_last_price(self):
        """Annotate each product with the ID of its latest non-duplicate price."""
        from open_prices.prices.models import Price

        latest_price_id = (
            Price.objects.filter(
                product_id=OuterRef("pk"),
                duplicate_of__isnull=True,
            )
            .order_by(F("date").desc(nulls_last=True), "-created", "-id")
            .values("id")[:1]
        )
        return self.annotate(last_price_id=Subquery(latest_price_id))

    def with_counts(self):
        """
        All the COUNT_FIELDS, annotated as "<count field>_annotated"
        """
        from open_prices.locations import constants as location_constants
        from open_prices.prices.models import Price

        return self.annotate_counts(
            related_model=Price,
            related_field="product",
            counts={
                "price_count": Count("id"),
                "price_currency_count": Count("currency", distinct=True),
                "location_count": Count("location_id", distinct=True),
                # distinct countries of the OSM locations
                "location_type_osm_country_count": Count(
                    "location__osm_address_country",
                    distinct=True,
                    filter=Q(location__type=location_constants.TYPE_OSM),
                ),
                "user_count": Count("owner", distinct=True),
                "proof_count": Count("proof_id", distinct=True),
            },
        )

    def to_update_in_sync_task(self, codes: list[str], flavor: str):
        """
        Goal: OFF sync task, a product can be updated if it is part of the
        current flavor sync (or if it has no source (created in Open Prices before OFF))
        (the "modified since the last sync" rule is checked per product in the task)

        Usage: open_prices/common/openfoodfacts.py:import_product_batch
        """
        return self.filter(code__in=codes).filter(Q(source=flavor) | Q(source=None))

    def for_update_task(self):
        """
        Goal: only update counts of products that have prices, to save (some) time.
        Also include products with a non-zero count, to reset the counts
        of products whose prices were all deleted.

        Usage: update_product_counts command
        """
        from open_prices.prices.models import Price

        has_counts = Q()
        for field in self.model.COUNT_FIELDS:
            has_counts |= Q(**{f"{field}__gt": 0})
        return self.filter(
            has_counts | Q(Exists(Price.objects.filter(product_id=OuterRef("pk"))))
        )

    def fuzzy_barcode_search(
        self,
        code: str,
        max_distance: int = 3,
        limit: int | None = None,
        exclude_distance_0: bool = True,
    ):
        """Use the `levenshtein_less_equal` from the fuzzystrmatch extension
        to find Products with barcode that are similar to the given barcode.

        Results are ordered by increasing Levenshtein distance.

        :param code: The barcode to search for
        :param max_distance: The maximum Levenshtein distance to consider
        :param limit: The maximum number of results to return, or None for no
            limit
        :param exclude_distance_0: Whether to exclude results with distance 0
            (i.e. exact matches)
        :return: A queryset of Product with similar barcodes
        """

        # Easy way to prevent SQL injection and useless queries
        if not code.isdigit():
            return self.none()

        qs = (
            self.annotate(
                distance=LevenshteinLessEqual(
                    "code", code, max_distance, output_field=models.IntegerField()
                ),
            )
            .filter(distance__lte=max_distance)
            .order_by("distance")
        )

        if exclude_distance_0:
            qs = qs.exclude(distance=0)

        if limit:
            qs = qs[:limit]

        return qs


class Product(models.Model):
    ARRAY_FIELDS = ["categories_tags", "brands_tags", "labels_tags"]
    OFF_SCORE_FIELDS = [
        "nutriscore_grade",
        "ecoscore_grade",
        "nova_group",
        "unique_scans_n",
    ]
    COUNT_FIELDS = [
        "price_count",
        "price_currency_count",
        "location_count",
        "location_type_osm_country_count",
        "user_count",
        "proof_count",
    ]

    code = models.CharField(unique=True)

    source = models.CharField(
        max_length=10, choices=product_constants.SOURCE_CHOICES, blank=True, null=True
    )
    source_last_synced = models.DateTimeField(blank=True, null=True)

    product_name = models.CharField(blank=True, null=True)
    image_url = models.CharField(blank=True, null=True)
    product_quantity = models.IntegerField(blank=True, null=True)
    product_quantity_unit = models.CharField(blank=True, null=True)
    quantity = models.CharField(blank=True, null=True)
    categories_tags = ArrayField(
        base_field=models.CharField(), blank=True, default=list
    )
    brands = models.CharField(blank=True, null=True)
    brands_tags = ArrayField(base_field=models.CharField(), blank=True, default=list)
    labels_tags = ArrayField(base_field=models.CharField(), blank=True, default=list)

    nutriscore_grade = models.CharField(blank=True, null=True)
    ecoscore_grade = models.CharField(blank=True, null=True)
    nova_group = models.PositiveIntegerField(blank=True, null=True)
    creator = models.CharField(blank=True, null=True)
    unique_scans_n = models.PositiveIntegerField(default=0, blank=True, null=True)

    # denormalized counts (updated with signals and/or cronjobs)
    price_count = models.PositiveIntegerField(default=0)
    price_currency_count = models.PositiveIntegerField(default=0)
    location_count = models.PositiveIntegerField(default=0)
    location_type_osm_country_count = models.PositiveIntegerField(default=0)
    user_count = models.PositiveIntegerField(default=0)
    proof_count = models.PositiveIntegerField(default=0)

    created = models.DateTimeField(default=timezone.now)
    updated = models.DateTimeField(auto_now=True)

    objects = models.Manager.from_queryset(ProductQuerySet)()

    class Meta:
        db_table = "products"
        verbose_name = "Product"
        verbose_name_plural = "Products"
        indexes = [
            # not listed here: the indexes Django creates from the fields
            # - id (primary key), code (unique=True)
            # price_count filter & ordering (most products have no prices)
            models.Index(fields=["price_count"], name="products_price_count_idx"),
        ]

    def set_default_values(self):
        for field_name in self.ARRAY_FIELDS:
            if getattr(self, field_name) is None:
                setattr(self, field_name, [])

    def normalize_code(self):
        """
        Normalize the barcode (remove leading zeros, pad to 8 or 13 digits)
        """
        if self.code and isinstance(self.code, str) and self.code.isdigit():
            self.code = normalize_barcode(self.code)

    def save(self, *args, **kwargs):
        """
        - set default values
        - normalize code
        - run validations
        """
        self.set_default_values()
        self.normalize_code()
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def update_task(cls):
        """
        - Update product field counts
        - Some products are skipped (see queryset)
        - Only the products with changed counts are updated
        """
        return bulk_update_counts(
            cls.objects.for_update_task().with_counts(), cls.COUNT_FIELDS
        )

    def price__min(self, exclude_discounted=False):
        if exclude_discounted:
            return self.prices.exclude_discounted().calculate_min()
        return self.prices.calculate_min()

    def price__max(self, exclude_discounted=False):
        if exclude_discounted:
            return self.prices.exclude_discounted().calculate_max()
        return self.prices.calculate_max()

    def price__avg(self, exclude_discounted=False):
        if exclude_discounted:
            return self.prices.exclude_discounted().calculate_avg()
        return self.prices.calculate_avg()

    def price__stats(self, exclude_discounted=False):
        if exclude_discounted:
            return self.prices.exclude_discounted().calculate_stats()
        return self.prices.calculate_stats()

    def update_counts(self):
        update_counts(self, self.COUNT_FIELDS)


@receiver(signals.post_save, sender=Product)
def product_post_create_fetch_and_save_data_from_openfoodfacts(
    sender, instance, created, **kwargs
):
    if not settings.TESTING:
        if created:
            async_task(
                "open_prices.products.tasks.fetch_and_save_data_from_openfoodfacts",
                instance,
                group=common_constants.TASK_GROUP_FETCH_OPENFOODFACTS,
            )
