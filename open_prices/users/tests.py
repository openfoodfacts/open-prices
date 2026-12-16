from unittest.mock import patch

from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from open_prices.badges import constants as badge_constants
from open_prices.badges.factories import BadgeFactory
from open_prices.badges.models import Badge
from open_prices.locations import constants as location_constants
from open_prices.locations.factories import LocationFactory
from open_prices.prices import constants as price_constants
from open_prices.prices.factories import PriceFactory
from open_prices.prices.models import Price
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.factories import ProofFactory
from open_prices.users.factories import UserFactory
from open_prices.users.models import User

LOCATION_OSM_NODE_652825274 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 652825274,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_name": "Monoprix",
    "osm_lat": "45.1805534",
    "osm_lon": "5.7153387",
    "osm_address_city": "Grenoble",
    "osm_address_country": "France",
    "price_count": 15,
}
LOCATION_ONLINE_DECATHLON = {
    "type": location_constants.TYPE_ONLINE,
    "website_url": "https://www.decathlon.fr",
    "price_count": 15,
}


class UserSessionIndexTest(TestCase):
    def get_constraints(self, table):
        with connection.cursor() as cursor:
            return connection.introspection.get_constraints(cursor, table)

    def get_names(self, constraints, column, key):
        return [
            name
            for name, c in constraints.items()
            if c[key] and c["columns"] == [column]
        ]

    def test_user_indexes(self):
        # see migration 0018: the old ix_* indexes are replaced by Meta.indexes
        constraints = self.get_constraints("users")
        self.assertEqual([name for name in constraints if name.startswith("ix_")], [])
        self.assertEqual(
            self.get_names(constraints, "price_count", "index"),
            ["users_price_count_idx"],
        )

    def test_session_indexes(self):
        # see migration 0018: the names must be the ones Django generates
        constraints = self.get_constraints("sessions")
        self.assertEqual([name for name in constraints if name.startswith("ix_")], [])
        self.assertEqual(
            self.get_names(constraints, "token", "unique"), ["sessions_token_key"]
        )
        self.assertIn(
            "sessions_user_id_05e26f4a", self.get_names(constraints, "user_id", "index")
        )


class UserQuerySetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_without_price = UserFactory()
        cls.user_with_price = UserFactory()
        PriceFactory(owner=cls.user_with_price.user_id, price=1.0)

    def test_has_prices(self):
        self.assertEqual(User.objects.has_prices().count(), 1)

    def test_with_badge_count(self):
        BadgeFactory(metric=badge_constants.METRIC_PRICE_COUNT, threshold=1)
        Badge.update_task()  # create UserBadge entries
        qs = User.objects.with_badge_count()
        self.assertEqual(qs.count(), 2)
        user_with_badge = qs.get(user_id=self.user_with_price.user_id)
        self.assertEqual(user_with_badge.badge_count_annotated, 1)
        user_without_badge = qs.get(user_id=self.user_without_price.user_id)
        self.assertEqual(user_without_badge.badge_count_annotated, 0)

    def test_with_counts_fields(self):
        self.assertEqual(
            set(User.objects.with_counts().query.annotations),
            {f"{field}_annotated" for field in User.ANNOTATED_COUNT_FIELDS},
        )
        # the other counts are updated separately
        self.assertCountEqual(
            User.ANNOTATED_COUNT_FIELDS + User.BADGE_COUNT_FIELDS + ["challenge_count"],
            User.COUNT_FIELDS,
        )


class UserPropertyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_1 = UserFactory()
        cls.user_2 = UserFactory()
        cls.location_1 = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_2 = LocationFactory(**LOCATION_ONLINE_DECATHLON)
        cls.proof_1 = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=cls.location_1.osm_id,
            location_osm_type=cls.location_1.osm_type,
            currency="EUR",
            date="2024-01-01",
            owner=cls.user_1.user_id,
            tags=["challenge-1"],
        )
        cls.proof_2 = ProofFactory(
            type=proof_constants.TYPE_GDPR_REQUEST,
            currency="USD",
            owner_consumption=True,
            owner=cls.user_1.user_id,
        )
        PriceFactory(
            product_code="0123456789100",
            location_osm_id=cls.location_1.osm_id,
            location_osm_type=cls.location_1.osm_type,
            proof_id=cls.proof_1.id,
            price=1.0,
            currency=cls.proof_1.currency,
            date=cls.proof_1.date,
            owner=cls.user_1.user_id,
            tags=["challenge-1", "challenge-2"],
        )
        PriceFactory(
            type=price_constants.TYPE_CATEGORY,
            category_tag="en:apples",
            price_per=price_constants.PRICE_PER_UNIT,
            location_osm_id=cls.location_2.osm_id,
            location_osm_type=cls.location_2.osm_type,
            proof_id=cls.proof_2.id,
            price=2.0,
            currency=cls.proof_2.currency,
            owner=cls.user_1.user_id,
            tags=["test"],
        )
        PriceFactory(
            product_code="0123456789101",
            location_osm_id=cls.location_1.osm_id,
            location_osm_type=cls.location_1.osm_type,
            proof_id=cls.proof_1.id,
            price=1.0,
            currency=cls.proof_1.currency,
            date=cls.proof_1.date,
            owner=cls.user_2.user_id,
        )
        cls.badge = BadgeFactory(metric=badge_constants.METRIC_PRICE_COUNT, threshold=1)

    def test_update_counts(self):
        self.user_1.refresh_from_db()
        self.assertEqual(self.user_1.price_count, 2)  # price signals
        self.assertEqual(self.user_1.price_type_product_count, 0)
        # update_counts() should fix all counts (except badge_count)
        self.user_1.update_counts()
        self.user_1.refresh_from_db()
        self.assertEqual(
            {field: getattr(self.user_1, field) for field in User.COUNT_FIELDS},
            {
                "price_count": 2,
                "price_type_product_count": 1,
                "price_type_category_count": 1,
                "price_kind_community_count": 1,
                "price_kind_consumption_count": 1,
                "price_in_proof_owned_count": 2,
                "price_in_proof_not_owned_count": 0,
                "price_not_owned_in_proof_owned_count": 1,
                "proof_count": 2,
                "proof_type_price_tag_count": 1,
                "proof_type_receipt_count": 0,
                "proof_type_gdpr_request_count": 1,
                "proof_type_shop_import_count": 0,
                "proof_kind_community_count": 1,
                "proof_kind_consumption_count": 1,
                "location_count": 1,  # proof locations
                "location_type_osm_city_count": 1,
                "location_type_osm_country_count": 1,
                "product_count": 1,
                "currency_count": 2,
                "year_count": 1,
                "challenge_count": 2,
                "badge_count": 0,  # not included
            },
        )
        # bulk delete user's prices to skip signals
        Price.objects.filter(owner=self.user_1.user_id).delete()
        self.user_1.update_counts()
        self.user_1.refresh_from_db()
        self.assertEqual(
            {field: getattr(self.user_1, field) for field in User.PRICE_COUNT_FIELDS},
            {field: 0 for field in User.PRICE_COUNT_FIELDS}
            | {"price_not_owned_in_proof_owned_count": 1},  # price of user_2
        )
        # user_2: price in a proof of user_1
        self.user_2.update_counts()
        self.user_2.refresh_from_db()
        self.assertEqual(self.user_2.price_kind_community_count, 1)
        self.assertEqual(self.user_2.price_in_proof_owned_count, 0)
        self.assertEqual(self.user_2.price_in_proof_not_owned_count, 1)

    def test_update_badge_count(self):
        self.user_1.refresh_from_db()
        self.assertEqual(self.user_1.badge_count, 0)
        Badge.update_task()  # create UserBadge entries
        # update_badge_count() should fix badge counts
        self.user_1.update_badge_count()
        self.assertEqual(self.user_1.badge_count, 1)

    def test_update_task(self):
        user_3 = UserFactory()  # no prices & proofs
        ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            owner_consumption=True,
            owner=self.user_2.user_id,
        )
        proof_3 = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=self.location_1.osm_id,
            location_osm_type=self.location_1.osm_type,
            currency="EUR",
            date="2025-01-01",
            owner=self.user_2.user_id,
            tags=["challenge-3"],
        )
        ProofFactory(owner=self.user_2.user_id, draft=True)  # not counted
        PriceFactory(  # user_1 price in a proof owned by user_2
            product_code="0123456789100",
            location_osm_id=self.location_1.osm_id,
            location_osm_type=self.location_1.osm_type,
            proof_id=proof_3.id,
            price=1.5,
            currency=proof_3.currency,
            date=proof_3.date,
            owner=self.user_1.user_id,
        )
        PriceFactory(  # price without proof
            product_code="0123456789102",
            location_osm_id=self.location_1.osm_id,
            location_osm_type=self.location_1.osm_type,
            price=3.0,
            owner=self.user_2.user_id,
        )
        # wrong counts
        User.objects.update(**{field: 99 for field in User.COUNT_FIELDS})
        # update_task() should fix all counts (except badge_count)
        updated_count, _ = User.update_task()
        self.assertEqual(updated_count, User.objects.count())
        expected_counts = {
            self.user_1.user_id: {
                "price_count": 3,
                "price_type_product_count": 2,
                "price_type_category_count": 1,
                "price_kind_community_count": 2,
                "price_kind_consumption_count": 1,
                "price_in_proof_owned_count": 2,
                "price_in_proof_not_owned_count": 1,
                "price_not_owned_in_proof_owned_count": 1,
                "proof_count": 2,
                "proof_type_price_tag_count": 1,
                "proof_type_receipt_count": 0,
                "proof_type_gdpr_request_count": 1,
                "proof_type_shop_import_count": 0,
                "proof_kind_community_count": 1,
                "proof_kind_consumption_count": 1,
                "location_count": 1,
                "location_type_osm_city_count": 1,
                "location_type_osm_country_count": 1,
                "product_count": 1,
                "currency_count": 2,
                "year_count": 1,
                "challenge_count": 2,
            },
            self.user_2.user_id: {
                "price_count": 2,
                "price_type_product_count": 2,
                "price_type_category_count": 0,
                "price_kind_community_count": 2,
                "price_kind_consumption_count": 0,
                "price_in_proof_owned_count": 0,
                "price_in_proof_not_owned_count": 2,
                "price_not_owned_in_proof_owned_count": 1,
                "proof_count": 2,
                "proof_type_price_tag_count": 1,
                "proof_type_receipt_count": 1,
                "proof_type_gdpr_request_count": 0,
                "proof_type_shop_import_count": 0,
                "proof_kind_community_count": 1,
                "proof_kind_consumption_count": 1,
                "location_count": 1,
                "location_type_osm_city_count": 1,
                "location_type_osm_country_count": 1,
                "product_count": 2,
                "currency_count": 1,
                "year_count": 1,
                "challenge_count": 1,
            },
            user_3.user_id: {
                field: 0
                for field in User.COUNT_FIELDS
                if field not in User.BADGE_COUNT_FIELDS
            },
        }
        for user in User.objects.all():
            self.assertEqual(
                {
                    field: getattr(user, field)
                    for field in expected_counts[user.user_id]
                },
                expected_counts[user.user_id],
            )
            self.assertEqual(user.badge_count, 99)  # not included

    def test_update_task_classmethod(self):
        self.user_1.refresh_from_db()
        self.assertEqual(self.user_1.price_count, 2)  # price signals
        self.assertEqual(self.user_1.location_count, 0)
        self.assertEqual(self.user_1.product_count, 0)
        self.assertEqual(self.user_1.proof_count, 2)  # proof signals
        self.assertEqual(self.user_1.badge_count, 0)
        Badge.update_task()  # create UserBadge entries
        # update_task() should fix all counts (except badge_count)
        User.update_task()
        self.user_1.refresh_from_db()
        self.assertEqual(self.user_1.price_count, 2)
        self.assertEqual(self.user_1.location_count, 1)
        self.assertEqual(self.user_1.product_count, 1)
        self.assertEqual(self.user_1.proof_count, 2)
        self.assertEqual(self.user_1.badge_count, 0)  # not included

    def test_update_badge_count_task_classmethod(self):
        self.user_1.refresh_from_db()
        self.assertEqual(self.user_1.badge_count, 0)
        Badge.update_task()  # create UserBadge entries
        # update_badge_count_task() should fix badge counts for all users
        User.update_badge_count_task()
        self.user_1.refresh_from_db()
        self.assertEqual(self.user_1.badge_count, 1)


class UpdateUserCountsCommandTest(TestCase):
    def test_update_user_counts(self):
        with patch.object(User, "update_task", return_value=(3, 1)) as mock_update_task:
            result = call_command("update_user_counts")
        mock_update_task.assert_called_once_with()
        self.assertEqual(
            result, "3 users with updated counts, 1 with an updated challenge_count"
        )
