from datetime import datetime, timedelta

from django.contrib.postgres.fields import ArrayField
from django.core.validators import ValidationError
from django.db import models, transaction
from django.db.models import Case, Count, F, Func, Q, Value, When, signals
from django.dispatch import receiver
from django.utils import timezone
from simple_history.utils import bulk_update_with_history

from open_prices.challenges import constants as challenge_constants
from open_prices.challenges import validators as challenge_validators
from open_prices.common import openfoodfacts as common_openfoodfacts
from open_prices.common import utils
from open_prices.locations.models import Location


def get_id_list_without_tag(queryset: models.QuerySet, tag: str) -> list[int]:
    return list(queryset.exclude(tags__contains=[tag]).values_list("id", flat=True))


def add_tag_with_history(
    queryset: models.QuerySet, tag: str, change_reason: str, batch_size: int = 500
):
    """
    Add the tag to the queryset objects that don't have it yet, with a history
    entry (bulk update: no save() & no post_save signal)
    - in batches: each batch is re-read through the queryset (the objects
    might not match anymore, or might have the tag already) & locked
    - the full objects are loaded (the history entry copies all their fields)
    """
    model = queryset.model
    id_list = get_id_list_without_tag(queryset, tag)
    for i in range(0, len(id_list), batch_size):
        with transaction.atomic():
            # the queryset might have a DISTINCT (not allowed with FOR UPDATE)
            obj_list = list(
                model.objects.select_for_update().filter(
                    id__in=queryset.exclude(tags__contains=[tag])
                    .filter(id__in=id_list[i : i + batch_size])
                    .values("id")
                )
            )
            # check again on the locked objects: the subquery might have run
            # before another transaction (holding the lock) added the tag
            obj_list_changed = [obj for obj in obj_list if obj.set_tag(tag, save=False)]
            bulk_update_with_history(
                obj_list_changed,
                model,
                ["tags"],
                default_change_reason=change_reason,
            )


class ChallengeQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True)

    def with_status(self):
        return self.annotate(
            status_annotated=Case(
                When(
                    is_published=False,
                    then=Value(challenge_constants.CHALLENGE_STATUS_DRAFT),
                ),
                When(
                    start_date__gt=timezone.now().date(),
                    then=Value(challenge_constants.CHALLENGE_STATUS_UPCOMING),
                ),
                When(
                    end_date__lt=timezone.now().date(),
                    then=Value(challenge_constants.CHALLENGE_STATUS_COMPLETED),
                ),
                default=Value(challenge_constants.CHALLENGE_STATUS_ONGOING),
                output_field=models.CharField(),
            )
        )

    def with_extra_fields(self):
        return self.with_status().annotate(
            categories_full_count_annotated=Func(
                F("categories_full"),
                1,
                function="array_length",
                output_field=models.IntegerField(),
            ),
            labels_full_count_annotated=Func(
                F("labels_full"),
                1,
                function="array_length",
                output_field=models.IntegerField(),
            ),
            location_count_annotated=Count("locations"),
        )

    def is_ongoing(self):
        return self.with_status().filter(
            status_annotated=challenge_constants.CHALLENGE_STATUS_ONGOING
        )

    def for_update_task(self):
        """
        Goal: Choose which challenges stats we want to update.
        - Data updated? categories_full, labels_full, price/proof tags, stats
        - We stop updating ("freeze") completed challenges after a delay

        Usage: see the update_challenges command
        """
        CHALLENGE_COMPLETED_FREEZE_DELAY_IN_DAYS = 7
        return self.with_status().filter(
            Q(end_date=None)
            | Q(
                end_date__gte=timezone.now().date()
                - timedelta(days=CHALLENGE_COMPLETED_FREEZE_DELAY_IN_DAYS)
            )
        )


class Challenge(models.Model):
    title = models.CharField(max_length=200, blank=True, null=True)
    icon = models.CharField(max_length=20, blank=True, null=True)
    subtitle = models.CharField(max_length=200, blank=True, null=True)

    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)

    categories = ArrayField(
        base_field=models.CharField(),
        blank=True,
        default=list,
        help_text="Restrict to one or multiple categories (e.g. en:breakfast-cereals) (optional)",
    )
    labels = ArrayField(
        base_field=models.CharField(),
        blank=True,
        default=list,
        help_text="Restrict to one or multiple labels (e.g. en:organic) (optional)",
    )
    brands = ArrayField(
        base_field=models.CharField(),
        blank=True,
        default=list,
        help_text="Restrict to one or multiple brands (e.g. xx:nutella) (product prices only) (optional)",
    )
    locations = models.ManyToManyField(
        Location,
        blank=True,
        related_name="challenges",
        help_text="Restrict to one or multiple locations (optional)",
    )

    categories_full = ArrayField(
        base_field=models.CharField(),
        blank=True,
        default=list,
        help_text="Full category tags with parents, used for matching & stats (readonly)",
    )
    labels_full = ArrayField(
        base_field=models.CharField(),
        blank=True,
        default=list,
        help_text="Full label tags with children, used for matching (readonly)",
    )

    example_proof_url = models.CharField(max_length=200, blank=True, null=True)

    promo_banner_image_url = models.CharField(max_length=200, blank=True, null=True)
    promo_banner_url = models.CharField(max_length=200, blank=True, null=True)
    promo_banner_alt_text = models.CharField(max_length=200, blank=True, null=True)

    is_published = models.BooleanField(default=False)

    stats = models.JSONField(
        null=True,
        blank=True,
    )

    created = models.DateTimeField(default=timezone.now)
    updated = models.DateTimeField(auto_now=True)

    objects = ChallengeQuerySet.as_manager()

    class Meta:
        db_table = "challenges"
        verbose_name = "Challenge"
        verbose_name_plural = "Challenges"

    def clean(self, *args, **kwargs):
        # store all ValidationError in a dict
        validation_errors = utils.merge_validation_errors(
            challenge_validators.validate_challenge_date_rules(self),
            challenge_validators.validate_challenge_published_rules(self),
        )
        # return
        if bool(validation_errors):
            raise ValidationError(validation_errors)
        super().clean(*args, **kwargs)

    def save(self, *args, **kwargs):
        """
        - run validations
        """
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def update_task(cls):
        """
        - Update challenge categories_full, labels_full, price/proof tags, stats
        - Some challenges are skipped (see queryset)
        Returns the number of challenges updated
        """
        updated_count = 0
        for challenge in cls.objects.for_update_task():
            challenge.calculate_categories_full()
            challenge.calculate_labels_full()
            challenge.set_price_tags()  # will only apply on 'ONGOING' challenges
            challenge.set_proof_tags()  # will only apply based on price 'challenge' tags
            challenge.calculate_stats()
            updated_count += 1
        return updated_count

    @property
    def start_date_with_time(self):
        if self.start_date is None:
            return None
        return timezone.make_aware(
            datetime.combine(self.start_date, datetime.min.time())
        )

    @property
    def end_date_with_time(self):
        if self.end_date is None:
            return None
        return timezone.make_aware(datetime.combine(self.end_date, datetime.max.time()))

    @property
    def status(self) -> str:
        if not self.is_published:
            return challenge_constants.CHALLENGE_STATUS_DRAFT
        elif self.start_date is None or self.end_date is None:
            pass  # cannot happen (see full_clean validation)
        elif str(self.start_date) > str(timezone.now().date()):
            return challenge_constants.CHALLENGE_STATUS_UPCOMING
        elif str(self.end_date) < str(timezone.now().date()):
            return challenge_constants.CHALLENGE_STATUS_COMPLETED
        else:
            return challenge_constants.CHALLENGE_STATUS_ONGOING

    @property
    def tag(self):
        return f"{challenge_constants.CHALLENGE_TAG_PREFIX}{self.id}"

    def calculate_categories_full(self):
        categories_full = (
            common_openfoodfacts.get_taxonomy_children_tags_from_parent_list(
                taxonomy_type="category",
                parent_list=self.categories,
                include_parent_list=True,
            )
        )
        self.categories_full = categories_full
        self.save(update_fields=["categories_full"])

    def calculate_labels_full(self):
        labels_full = common_openfoodfacts.get_taxonomy_children_tags_from_parent_list(
            taxonomy_type="label",
            parent_list=self.labels,
            include_parent_list=True,
        )
        self.labels_full = labels_full
        self.save(update_fields=["labels_full"])

    def location_id_list(self):
        # .all() to use the prefetched locations if available (avoids a query)
        return [location.id for location in self.locations.all()]

    def reset_price_tags(self):
        from open_prices.prices.models import Price

        Price.objects.filter(tags__contains=[self.tag]).update(
            tags=Func(F("tags"), Value(self.tag), function="array_remove")
        )

    def reset_proof_tags(self):
        from open_prices.proofs.models import Proof

        Proof.objects.filter(tags__contains=[self.tag]).update(
            tags=Func(F("tags"), Value(self.tag), function="array_remove")
        )

    def set_price_tags(self):
        from open_prices.prices.models import Price

        # TODO: manage cases where prices/proofs are removed from the challenge
        Price.objects.in_challenge(self).exclude(tags__contains=[self.tag]).update(
            tags=Func(F("tags"), Value(self.tag), function="array_append")
        )

    def set_proof_tags(self):
        from open_prices.proofs.models import Proof

        # TODO: manage cases where prices/proofs are removed from the challenge
        add_tag_with_history(
            Proof.objects.in_challenge(self),
            self.tag,
            change_reason="Challenge.set_proof_tags() method",
        )

    def calculate_stats(self):
        from open_prices.prices.models import Price
        from open_prices.proofs.models import Proof

        price_count = Price.objects.has_tag(self.tag).count()
        proof_count = Proof.objects.has_tag(self.tag).count()
        price_user_list = list(
            Price.objects.has_tag(self.tag).values_list("owner", flat=True).distinct()
        )
        proof_user_list = list(
            Proof.objects.has_tag(self.tag).values_list("owner", flat=True).distinct()
        )
        user_count = len(set(price_user_list + proof_user_list))
        price_user_count = len(price_user_list)
        proof_user_count = len(proof_user_list)
        price_product_code_count = (
            Price.objects.has_tag(self.tag)
            .has_type_product()
            .calculate_field_distinct_count("product_code")
        )
        price_category_tag_count = (
            Price.objects.has_tag(self.tag)
            .has_type_category()
            .calculate_field_distinct_count("category_tag")
        )
        price_product_count = price_product_code_count + price_category_tag_count
        proof_location_count = Proof.objects.has_tag(
            self.tag
        ).calculate_field_distinct_count("location_id")
        user_price_count_ranking = list(
            Price.objects.has_tag(self.tag)
            .filter(owner__isnull=False)
            .values("owner")
            .annotate(count=Count("id"))
            .order_by("-count")[:10]
        )
        user_proof_count_ranking = list(
            Proof.objects.has_tag(self.tag)
            .filter(owner__isnull=False)
            .values("owner")
            .annotate(count=Count("id"))
            .order_by("-count")[:10]
        )
        user_price_from_proof_count_ranking = list(
            Price.objects.has_tag(self.tag)
            .filter(proof__owner__isnull=False)
            .values("proof__owner")
            .annotate(owner=F("proof__owner"), count=Count("id"))
            .values("owner", "count")
            .order_by("-count")[:10]
        )
        location_price_count_ranking = list(
            Price.objects.has_tag(self.tag)
            .filter(location_id__isnull=False)
            .values("location_id")
            .annotate(
                id=F("location_id"),
                type=F("location__type"),
                osm_name=F("location__osm_name"),
                osm_address_city=F("location__osm_address_city"),
                osm_address_country=F("location__osm_address_country"),
                osm_address_country_code=F("location__osm_address_country_code"),
                website_url=F("location__website_url"),
                count=Count("id"),
            )
            .values(
                "id",
                "type",
                "osm_name",
                "osm_address_city",
                "osm_address_country",
                "osm_address_country_code",
                "website_url",
                "count",
            )
            .order_by("-count")[:10]
        )
        location_city_price_count_ranking = list(
            Price.objects.has_tag(self.tag)
            .filter(
                location_id__isnull=False,
                location__osm_address_city__isnull=False,
                location__osm_address_country__isnull=False,
            )
            .exclude(location__osm_address_city="")
            .exclude(location__osm_address_country="")
            .values("location__osm_address_city", "location__osm_address_country")
            .annotate(
                osm_address_city=F("location__osm_address_city"),
                osm_address_country=F("location__osm_address_country"),
                osm_address_country_code=F("location__osm_address_country_code"),
                count=Count("id"),
            )
            .values(
                "osm_address_city",
                "osm_address_country",
                "osm_address_country_code",
                "count",
            )
            .order_by("-count")[:10]
        )
        location_country_price_count_ranking = list(
            Price.objects.has_tag(self.tag)
            .filter(
                location_id__isnull=False, location__osm_address_country__isnull=False
            )
            .exclude(location__osm_address_country="")
            .values("location__osm_address_country")
            .annotate(
                osm_address_country=F("location__osm_address_country"),
                osm_address_country_code=F("location__osm_address_country_code"),
                count=Count("id"),
            )
            .values("osm_address_country", "osm_address_country_code", "count")
            .order_by("-count")[:10]
        )
        product_price_count_ranking = list(
            Price.objects.has_tag(self.tag)
            .has_type_product()
            .values("product_id")
            .annotate(
                id=F("product_id"),
                code=F("product__code"),
                source=F("product__source"),
                product_name=F("product__product_name"),
                image_url=F("product__image_url"),
                product_quantity=F("product__product_quantity"),
                product_quantity_unit=F("product__product_quantity_unit"),
                brands=F("product__brands"),
                count=Count("id"),
            )
            .values(
                "id",
                "code",
                "source",
                "product_name",
                "image_url",
                "product_quantity",
                "product_quantity_unit",
                "brands",
                "count",
            )
            .order_by("-count")[:10]
        )

        self.stats = {
            # counts
            "price_count": price_count,
            "proof_count": proof_count,
            "user_count": user_count,
            "price_user_count": price_user_count,
            "proof_user_count": proof_user_count,
            "price_product_count": price_product_count,
            "proof_location_count": proof_location_count,
            # rankings
            "user_price_count_ranking": user_price_count_ranking,
            "user_proof_count_ranking": user_proof_count_ranking,
            "user_price_from_proof_count_ranking": user_price_from_proof_count_ranking,
            "location_price_count_ranking": location_price_count_ranking,
            "location_city_price_count_ranking": location_city_price_count_ranking,
            "location_country_price_count_ranking": location_country_price_count_ranking,
            "product_price_count_ranking": product_price_count_ranking,
            # timestamp
            "updated": timezone.now().isoformat().replace("+00:00", "Z"),
        }
        self.save(update_fields=["stats"])


@receiver(signals.post_save, sender=Challenge)
def challenge_post_create_init_full_tags_and_stats(sender, instance, created, **kwargs):
    if created:
        instance.calculate_categories_full()
        instance.calculate_labels_full()
        instance.calculate_stats()  # init
