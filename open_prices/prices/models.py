import decimal

from django.contrib.postgres.fields import ArrayField
from django.core.validators import MinValueValidator, ValidationError
from django.db import connection, models, router, transaction
from django.db.models import Avg, Case, Count, F, Max, Min, Q, Value, When, signals
from django.db.models.functions import Cast, ExtractYear
from django.dispatch import receiver
from django.utils import timezone
from django_q.tasks import async_task
from openfoodfacts.barcode import normalize_barcode
from simple_history.models import HistoricalRecords

from open_prices.challenges.models import Challenge
from open_prices.common import (
    constants,
    history,
    openfoodfacts,
    utils,
)
from open_prices.locations import constants as location_constants
from open_prices.locations.models import Location
from open_prices.moderation.models import Flag
from open_prices.prices import constants as price_constants
from open_prices.prices import validators as price_validators
from open_prices.products.models import Product
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.models import Proof
from open_prices.users.models import User


class _DuplicateEditCache:
    """Read reuse within one reclassification, never across saves or requests."""

    def __init__(self) -> None:
        self.products: dict[str, Product] = {}
        self.locations: dict[tuple[int, str], Location] = {}
        self.matches: dict[tuple[object, ...], list[Price]] = {}


class PriceQuerySet(models.QuerySet):
    def has_discount(self):
        return self.filter(price_is_discounted=True)

    def exclude_discounted(self):
        return self.filter(price_is_discounted=False)

    def has_type_product(self):
        return self.filter(type=price_constants.TYPE_PRODUCT)

    def has_type_category(self):
        return self.filter(type=price_constants.TYPE_CATEGORY)

    def has_kind_community(self):
        return self.exclude(proof__owner_consumption=True)

    def has_kind_consumption(self):
        return self.filter(
            proof__type__in=proof_constants.TYPE_GROUP_CONSUMPTION_LIST,
            proof__owner_consumption=True,
        )

    def has_product_name(self):
        return self.filter(product_name__isnull=False).exclude(product_name="")

    def with_extra_fields(self):
        return self.annotate(
            date_year_annotated=ExtractYear("date"),
            source_annotated=Case(
                When(
                    source__contains="Open Prices Web App",
                    then=Value(constants.SOURCE_WEB),
                ),
                When(
                    source__contains="Smoothie",
                    then=Value(constants.SOURCE_MOBILE),
                ),
                When(source__contains="API", then=Value(constants.SOURCE_API)),
                default=Value(constants.SOURCE_OTHER),
                output_field=models.CharField(),
            ),
        )

    def calculate_min(self):
        return self.aggregate(Min("price"))["price__min"]

    def calculate_max(self):
        return self.aggregate(Max("price"))["price__max"]

    def calculate_avg(self):
        return self.aggregate(
            price__avg=Cast(
                Avg("price"),
                output_field=models.DecimalField(max_digits=10, decimal_places=2),
            )
        )["price__avg"]

    def calculate_stats(self):
        return self.aggregate(
            price__count=Count("pk"),
            price__min=Min("price"),
            price__max=Max("price"),
            price__avg=Cast(
                Avg("price"),
                output_field=models.DecimalField(max_digits=10, decimal_places=2),
            ),
        )

    def calculate_field_distinct_count(self, field_name: str):
        return (
            self.exclude(**{f"{field_name}__isnull": True})
            .values(field_name)
            .distinct()
            .count()
        )

    def has_tag(self, tag: str):
        return self.filter(tags__contains=[tag])

    def in_challenge(self, challenge: Challenge):
        """
        Return prices that are in the given challenge, based on:
        - the price creation date
        - the price category tag or product categories tags (if the challenge has categories)
        - the price labels tags or product labels tags (if the challenge has labels)
        - the product brands tags (if the challenge has brands)
        - the price location (if the challenge has locations)
        """
        queryset = self.filter(
            created__gte=challenge.start_date_with_time,
            created__lte=challenge.end_date_with_time,
        )
        if challenge.categories:
            queryset = queryset.filter(
                Q(
                    type=price_constants.TYPE_CATEGORY,
                    category_tag__in=challenge.categories_full,
                )
                | Q(
                    type=price_constants.TYPE_PRODUCT,
                    product__categories_tags__overlap=challenge.categories,
                )
            )
        if challenge.labels:
            queryset = queryset.filter(
                Q(
                    type=price_constants.TYPE_CATEGORY,
                    labels_tags__overlap=challenge.labels_full,
                )
                | Q(
                    type=price_constants.TYPE_PRODUCT,
                    product__labels_tags__overlap=challenge.labels,
                )
            )
        if challenge.brands:
            queryset = queryset.filter(
                type=price_constants.TYPE_PRODUCT,
                product__brands_tags__overlap=challenge.brands,
            )
        if challenge.locations.exists():
            queryset = queryset.filter(location_id__in=challenge.location_id_list())
        return queryset


class Price(models.Model):
    DUPLICATE_FIELDS = (
        "type",
        "location_id",
        "date",
        "currency",
        "price",
        "price_per",
        "price_is_discounted",
        "price_without_discount",
        "discount_type",
        "product_code",
        "category_tag",
        "labels_tags",
        "origins_tags",
    )

    TYPE_PRODUCT_FIELDS = ["product_code"]
    TYPE_CATEGORY_FIELDS = ["category_tag", "labels_tags", "origins_tags"]
    UPDATE_FIELDS = [
        "product_code",
        # "product_name",
        "category_tag",
        "labels_tags",
        "origins_tags",
        "price",
        "price_is_discounted",
        "price_without_discount",
        "discount_type",
        "price_per",
        "currency",
        "date",
        "receipt_quantity",
        "owner_comment",
    ]
    CREATE_FIELDS = UPDATE_FIELDS + [
        "type",  # optional in the serializer
        "product_code",
        "product_name",
        "category_tag",
        "labels_tags",
        "origins_tags",
        "location_osm_id",
        "location_osm_type",
        "location_id",  # extra field (optional)
        "proof_id",  # extra field
    ]
    DUPLICATE_LOCATION_FIELDS = [
        "location_osm_id",
        "location_osm_type",
    ]
    DUPLICATE_PROOF_FIELDS = [
        # "location_id",
        "location_osm_id",
        "location_osm_type",
        "date",
        "currency",
    ]  # "owner"

    type = models.CharField(max_length=20, choices=price_constants.TYPE_CHOICES)

    product_code = models.CharField(blank=True, null=True)
    product_name = models.CharField(blank=True, null=True)
    category_tag = models.CharField(blank=True, null=True)
    labels_tags = ArrayField(base_field=models.CharField(), blank=True, null=True)
    origins_tags = ArrayField(base_field=models.CharField(), blank=True, null=True)
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="prices",
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(decimal.Decimal(0))],
        blank=True,
        null=True,
    )
    price_is_discounted = models.BooleanField(default=False)
    price_without_discount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(decimal.Decimal(0))],
        blank=True,
        null=True,
    )
    discount_type = models.CharField(
        max_length=20,
        choices=price_constants.DISCOUNT_TYPE_CHOICES,
        blank=True,
        null=True,
    )

    price_per = models.CharField(
        max_length=10,
        choices=price_constants.PRICE_PER_CHOICES,
        blank=True,
        null=True,
    )
    currency = models.CharField(
        max_length=3, choices=constants.CURRENCY_CHOICES, blank=True, null=True
    )

    location_osm_id = models.PositiveBigIntegerField(blank=True, null=True)
    location_osm_type = models.CharField(
        max_length=10,
        choices=location_constants.OSM_TYPE_CHOICES,
        blank=True,
        null=True,
    )
    location = models.ForeignKey(
        "locations.Location",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="prices",
    )

    date = models.DateField(blank=True, null=True)

    proof = models.ForeignKey(
        "proofs.Proof",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="prices",
    )

    receipt_quantity = models.DecimalField(
        verbose_name="Receipt's price quantity (user input)",
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(decimal.Decimal(0))],
        blank=True,
        null=True,
    )

    owner_comment = models.TextField(blank=True, null=True)

    owner = models.CharField(blank=True, null=True, db_index=True)
    source = models.CharField(blank=True, null=True)

    tags = ArrayField(base_field=models.CharField(), blank=True, default=list)

    # If this price is a duplicate of another price, we store the reference
    duplicate_of = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="duplicates",
    )

    created = models.DateTimeField(default=timezone.now)
    updated = models.DateTimeField(auto_now=True)

    history = HistoricalRecords(
        get_user=history.get_history_user_from_request,
        history_user_id_field=models.CharField(null=True),
        history_user_getter=history.history_user_getter,
        history_user_setter=history.history_user_setter,
        # cascade_delete_history=False,  # default
    )

    objects = models.Manager.from_queryset(PriceQuerySet)()

    class Meta:
        db_table = "prices"
        verbose_name = "Price"
        verbose_name_plural = "Prices"

    def normalize_product_code(self):
        """
        Normalize the product_code (remove leading zeros, pad to 8 or 13 digits).  # noqa
        """
        if (
            self.product_code
            and isinstance(self.product_code, str)
            and self.product_code.isdigit()
        ):
            self.product_code = normalize_barcode(self.product_code)

    def clean(self, *args, **kwargs):
        # dict to store all ValidationErrors
        validation_errors = utils.merge_validation_errors(
            price_validators.validate_price_product_code_or_category_tag_rules(self),
            price_validators.validate_price_price_rules(self),
            price_validators.validate_price_date_rules(self),
            price_validators.validate_price_location_rules(self),
            price_validators.validate_price_proof_rules(self),
        )
        # return
        if bool(validation_errors):
            raise ValidationError(validation_errors)
        super().clean(*args, **kwargs)

    def set_product(self, cache: _DuplicateEditCache | None = None):
        if self.product_code:
            from open_prices.products.models import Product

            if cache is not None and self.product_code in cache.products:
                self.product = cache.products[self.product_code]
            else:
                product, created = Product.objects.get_or_create(code=self.product_code)
                self.product = product
                if cache is not None:
                    cache.products[self.product_code] = product

    def set_location(self, cache: _DuplicateEditCache | None = None):
        if self.location_osm_id and self.location_osm_type:
            from open_prices.locations import constants as location_constants
            from open_prices.locations.models import Location

            key = (self.location_osm_id, self.location_osm_type)
            if cache is not None and key in cache.locations:
                self.location = cache.locations[key]
            else:
                location, created = Location.objects.get_or_create(
                    type=location_constants.TYPE_OSM,
                    osm_id=self.location_osm_id,
                    osm_type=self.location_osm_type,
                )
                self.location = location
                if cache is not None:
                    cache.locations[key] = location

    def save(self, *args, **kwargs):
        """
        - normalize product_code
        - run validations
        - set product (create if needed)
        - set location (create if needed)
        """
        cache = kwargs.pop("_duplicate_edit_cache", None)
        self.normalize_product_code()
        self.full_clean()
        # self.set_proof()  # should already exist
        self.set_product(cache=cache)
        self.set_location(cache=cache)
        self.set_is_duplicate_of(cache=cache)
        update_fields = kwargs.get("update_fields", args[3] if len(args) > 3 else None)
        if update_fields is not None:
            # Django accepts one-shot iterables; checking fields must not consume them.
            update_fields = frozenset(update_fields)
            if len(args) > 3:
                args = (*args[:3], update_fields, *args[4:])
            else:
                kwargs["update_fields"] = update_fields
        match_fields = {*self.DUPLICATE_FIELDS, "location", "created"}
        if self._state.adding or (
            update_fields is not None and not match_fields.intersection(update_fields)
        ):
            return super().save(*args, **kwargs)
        using = (
            kwargs.get("using")
            or (args[2] if len(args) > 2 else None)
            or router.db_for_write(type(self), instance=self)
        )
        # Keep the reference edit and derived links/history in one transaction.
        with transaction.atomic(using=using):
            super().save(*args, **kwargs)
            self.reassign_invalid_duplicates(using=using)

    def reassign_invalid_duplicates(self, using: str) -> None:
        # Read persisted values: partial saves can leave unsaved values on self.
        # Literal filters also preserve Django's NULL matching semantics.
        matching = (
            Price.objects.using(using)
            .filter(pk=self.pk, duplicates__isnull=False)
            .values(*self.DUPLICATE_FIELDS, "created")
            .first()
        )
        if matching is None:
            return
        matching["created__gt"] = matching.pop("created")
        matching.update(location_id__isnull=False, date__isnull=False)
        cache = _DuplicateEditCache()
        # These resolver results were obtained by this reference's normal save.
        product = self._state.fields_cache.get("product")
        if product is not None:
            cache.products[product.code] = product
        location = self._state.fields_cache.get("location")
        if location is not None and location.type == location_constants.TYPE_OSM:
            cache.locations[(location.osm_id, location.osm_type)] = location
        for price in (
            Price.objects.using(using)
            .filter(duplicate_of_id=self.pk)
            .exclude(**matching)
            .order_by("-created")
        ):
            # The old target is the reference just saved in this transaction.
            # Clear it before validation and let the matcher derive the new link.
            price.duplicate_of = None
            # This derived-only save cannot trigger another reassignment pass.
            price.save(
                using=using,
                update_fields=["duplicate_of"],
                _duplicate_edit_cache=cache,
            )

    @classmethod
    def update_task(cls):
        """
        - Update category_tag to the current canonical taxonomy id, in case
          it was renamed upstream since the price was created (see #1338)
        """
        for price in cls.objects.has_type_category():
            price.update_category_tag()

    def update_category_tag(self):
        normalized_category_tag = openfoodfacts.normalize_taxonomized_tags(
            "category", [self.category_tag]
        )[0]
        if normalized_category_tag != self.category_tag:
            self.category_tag = normalized_category_tag
            self._change_reason = "Price.update_category_tag() method"
            self.save(update_fields=["category_tag"])

    def set_tag(self, tag: str, save: bool = True):
        if tag not in self.tags:
            self.tags.append(tag)
            if save:
                self._change_reason = "Price.set_tag() method"
                self.save(update_fields=["tags"])
            return True
        return False

    def update_tags(self):
        changes = False
        # challenge tags (only if ongoing)
        challenge_qs = Challenge.objects.is_ongoing()
        if challenge_qs.exists():
            for challenge in challenge_qs:
                if self.in_challenge(challenge):
                    # update the price
                    success = self.set_tag(challenge.tag, save=False)
                    if success:
                        changes = True
                    # update the price's proof
                    if self.proof:
                        self.proof.set_tag(challenge.tag, save=True)  # important
        # save
        if changes:
            self._change_reason = "Price.update_tags() method"
            self.save(update_fields=["tags"])

    def has_location(self, location_id_list: list) -> bool:
        if self.location_id and self.location_id in location_id_list:
            return True
        return False

    def in_challenge(self, challenge: Challenge) -> bool:
        """
        Mirror of the in_challenge queryset
        """
        dates_match = (
            self.created >= challenge.start_date_with_time
            and self.created <= challenge.end_date_with_time
        )
        categories_match = (
            not challenge.categories
            or (
                self.type == price_constants.TYPE_CATEGORY
                and self.category_tag in challenge.categories_full
            )
            or (
                self.type == price_constants.TYPE_PRODUCT
                and self.product
                and bool(self.product.categories_tags)
                and bool(set(self.product.categories_tags) & set(challenge.categories))
            )
        )
        labels_match = (
            not challenge.labels
            or (
                self.type == price_constants.TYPE_CATEGORY
                and bool(set(self.labels_tags or []) & set(challenge.labels_full))
            )
            or (
                self.type == price_constants.TYPE_PRODUCT
                and self.product
                and bool(set(self.product.labels_tags or []) & set(challenge.labels))
            )
        )
        brands_match = not challenge.brands or (
            self.type == price_constants.TYPE_PRODUCT
            and self.product
            and bool(set(self.product.brands_tags or []) & set(challenge.brands))
        )
        locations_match = not challenge.locations.exists() or (
            self.location_id and self.location_id in challenge.location_id_list()
        )
        return (
            dates_match
            and categories_match
            and labels_match
            and brands_match
            and locations_match
        )

    def set_is_duplicate_of(self, cache: _DuplicateEditCache | None = None) -> None:
        """Look for duplicate prices and set the duplicate_of field
        accordingly.

        We consider `self` to be a duplicate of another price if:
        - it has the same location (osm_id and osm_type), date, currency and
          price information (price, discount type, is discounted, price
          without discount), product code/category tag, labels tags, and
          origins tags
        - it was created later than the other price (we keep the first one)

        Otherwise duplicate_of is reset, so that a price that was edited
        and no longer matches is not flagged as a duplicate anymore.
        """
        # Look for possible duplicates
        values = {field: getattr(self, field) for field in self.DUPLICATE_FIELDS}
        possible_duplicates = (
            Price.objects.filter(
                **values,
                # Check that at least location and date are set,
                # otherwise it doesn't make much sense to consider these
                # prices as duplicates
                location_id__isnull=False,
                date__isnull=False,
            )
            # oldest first
            .order_by("id")
        )
        if cache is None:
            duplicate = possible_duplicates.exclude(id=self.id).first()
        else:
            key = tuple(
                tuple(value) if isinstance(value, list) else value
                for value in values.values()
            )
            if key not in cache.matches:
                # Two candidates preserve exclude(self), even with unusual timestamps.
                cache.matches[key] = list(possible_duplicates[:2])
            duplicate = next(
                (price for price in cache.matches[key] if price.pk != self.pk), None
            )
        if duplicate is not None and duplicate.created < self.created:
            # Set the duplicate_of field to the first found duplicate
            self.duplicate_of = duplicate
        else:
            self.duplicate_of = None

    def get_history_list(self):
        return history.build_instance_history_list(self)

    @property
    def flags(self):
        # not a GenericRelation: flags must be kept when the price is deleted
        return Flag.objects.filter_by_content_object(self)


@receiver(signals.post_save, sender=Price)
def price_post_create_increment_counts(sender, instance, created, **kwargs):
    if created:
        if instance.owner:
            User.objects.filter(user_id=instance.owner).update(
                price_count=F("price_count") + 1
            )
        if instance.proof_id:
            Proof.objects.filter(id=instance.proof_id).update(
                price_count=F("price_count") + 1
            )
        if instance.product_id:
            Product.objects.filter(id=instance.product_id).update(
                price_count=F("price_count") + 1
            )
        if instance.location_id:
            Location.objects.filter(id=instance.location_id).update(
                price_count=F("price_count") + 1
            )
    else:
        # what about if we update the proof, product or location? (owner cannot be updated)
        # the update_fields is often not set, so we cannot rely on it
        pass


@receiver(signals.post_save, sender=Price)
def price_post_create_update_tags(sender, instance, created, **kwargs):
    if created:
        async_task(
            "open_prices.prices.tasks.update_tags",
            instance,
            group=constants.TASK_GROUP_PRICE_UPDATE_TAGS,
        )


@receiver(signals.pre_delete, sender=Price)
def price_pre_delete_update_price_tag(sender, instance, **kwargs):
    instance.price_tags.update(
        status=None,
        # price_id=None,  # will be done in the CASCADE
    )


@receiver(signals.pre_delete, sender=Price)
def price_pre_delete_close_flags(sender, instance, **kwargs):
    """
    Keep the flags (moderation history), but close the open ones
    """
    instance.flags.close()


@receiver(signals.post_delete, sender=Price)
def price_post_delete_decrement_counts(sender, instance, **kwargs):
    if instance.owner:
        User.objects.filter(user_id=instance.owner, price_count__gt=0).update(
            price_count=F("price_count") - 1
        )
    if instance.proof_id:
        Proof.objects.filter(id=instance.proof_id, price_count__gt=0).update(
            price_count=F("price_count") - 1
        )
    if instance.product_id:
        Product.objects.filter(id=instance.product_id, price_count__gt=0).update(
            price_count=F("price_count") - 1
        )
    if instance.location_id:
        Location.objects.filter(id=instance.location_id, price_count__gt=0).update(
            price_count=F("price_count") - 1
        )


@receiver(signals.post_delete, sender=Price)
def price_post_delete_update_duplicate_of(sender, instance, **kwargs):
    """When a price is deleted, we need to update the duplicate_of field
    of any prices that were marked as duplicates of this price.
    We set their duplicate_of field to None and save the price, so that
    the search for possible duplicates is run again."""
    # Sort by created descending, so that the most recent price is
    # re-evaluated first
    for price in Price.objects.filter(duplicate_of_id=instance.id).order_by("-created"):
        price.duplicate_of = None
        price.save(update_fields=["duplicate_of"])


class PriceStatistics5y(models.Model):
    id = models.TextField(primary_key=True)
    osm_address_country_code = models.CharField(max_length=2)
    code = models.TextField()
    price_per = models.CharField(max_length=255)
    currency = models.CharField(max_length=3)
    type = models.CharField(max_length=10)
    mean = models.FloatField()
    count = models.IntegerField()
    stddev = models.FloatField()
    min = models.FloatField()
    max = models.FloatField()
    median = models.FloatField()

    class Meta:
        managed = False  # So Django doesn't try to create the table
        db_table = "price_statistics_5y"

    @classmethod
    def refresh_materialized_view(cls):
        with connection.cursor() as cursor:
            cursor.execute("REFRESH MATERIALIZED VIEW price_statistics_5y;")
