from decimal import Decimal
from unittest.mock import patch

from django.core import management
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from open_prices.locations import constants as location_constants
from open_prices.locations.factories import LocationFactory
from open_prices.locations.models import Location
from open_prices.locations.tasks import fetch_and_save_data_from_openstreetmap
from open_prices.prices import constants as price_constants
from open_prices.prices.factories import PriceFactory
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.factories import ProofFactory
from open_prices.users.factories import UserFactory

LOCATION_OSM_NODE_652825274 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 652825274,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_name": "Monoprix",
    "osm_address_country": "France",
    "osm_brand": "Monoprix",
}
LOCATION_ONLINE_DECATHLON = {
    "type": location_constants.TYPE_ONLINE,
    "website_url": "https://www.decathlon.fr",
}


class LocationIndexTest(TestCase):
    def test_indexes(self):
        # see migration 0014: the old ix_* indexes are replaced by Meta.indexes
        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(cursor, "locations")
        self.assertEqual([name for name in constraints if name.startswith("ix_")], [])
        price_count_indexes = [
            name
            for name, c in constraints.items()
            if c["index"] and c["columns"] == ["price_count"]
        ]
        self.assertEqual(price_count_indexes, ["locations_price_count_idx"])


class LocationModelSaveTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        pass

    def test_location_osm_id_type_validation(self):
        # both osm_id & osm_type should be set
        self.assertRaises(
            ValidationError,
            LocationFactory,
            type=location_constants.TYPE_OSM,
            osm_id=None,
            osm_type=None,
        )
        # osm_id
        for LOCATION_OSM_ID_OK in location_constants.OSM_ID_OK_LIST:
            with self.subTest(osm_id=LOCATION_OSM_ID_OK):
                LocationFactory(
                    type=location_constants.TYPE_OSM,
                    osm_id=LOCATION_OSM_ID_OK,
                    osm_type=location_constants.OSM_TYPE_NODE,
                )
        for LOCATION_OSM_ID_NOT_OK in location_constants.OSM_ID_NOT_OK_LIST:
            with self.subTest(osm_id=LOCATION_OSM_ID_NOT_OK):
                self.assertRaises(
                    ValidationError,
                    LocationFactory,
                    type=location_constants.TYPE_OSM,
                    osm_id=LOCATION_OSM_ID_NOT_OK,
                    osm_type=location_constants.OSM_TYPE_NODE,
                )
        # osm_type
        for LOCATION_OSM_TYPE_OK in location_constants.OSM_TYPE_OK_LIST:
            with self.subTest(osm_type=LOCATION_OSM_TYPE_OK):
                LocationFactory(
                    type=location_constants.TYPE_OSM,
                    osm_id=6509705997,
                    osm_type=LOCATION_OSM_TYPE_OK,
                )
        for LOCATION_OSM_TYPE_NOT_OK in location_constants.OSM_TYPE_NOT_OK_LIST:
            with self.subTest(osm_type=LOCATION_OSM_TYPE_NOT_OK):
                self.assertRaises(
                    ValidationError,
                    LocationFactory,
                    type=location_constants.TYPE_OSM,
                    osm_id=6509705997,
                    osm_type=LOCATION_OSM_TYPE_NOT_OK,
                )
        # unique constraint
        self.assertRaises(
            ValidationError,
            LocationFactory,
            type=location_constants.TYPE_OSM,
            osm_id=6509705997,
            osm_type=location_constants.OSM_TYPE_OK_LIST[0],
        )

    def test_location_decimal_truncate_on_create(self):
        # input: string
        location = LocationFactory(
            **LOCATION_OSM_NODE_652825274,
            osm_lat="45.1805534",
            osm_lon="5.7153387000",  # will be truncated
            price_count=15,
        )
        self.assertEqual(location.osm_lat, Decimal("45.1805534"))
        self.assertEqual(location.osm_lon, Decimal("5.7153387"))
        # see common.utils.tests for more truncate_decimal tests (with float and Decimal inputs)

    def test_location_online_validation(self):
        # website_url should be set
        self.assertRaises(
            ValidationError,
            LocationFactory,
            type=location_constants.TYPE_ONLINE,
            website_url=None,
        )
        # no osm data should be passed
        self.assertRaises(
            ValidationError,
            LocationFactory,
            type=location_constants.TYPE_ONLINE,
            website_url=location_constants.WEBSITE_URL_OK_TUPLE_LIST[0][0],
            osm_id=6509705997,
            osm_type=location_constants.OSM_TYPE_OK_LIST[0],
        )
        # ok
        for WEBSITE_URL_TUPLE in location_constants.WEBSITE_URL_OK_TUPLE_LIST:
            with self.subTest(website_url=WEBSITE_URL_TUPLE):
                location = LocationFactory(
                    type=location_constants.TYPE_ONLINE,
                    website_url=WEBSITE_URL_TUPLE[0],
                )
                self.assertEqual(location.website_url, WEBSITE_URL_TUPLE[1])
        # unique constraint
        self.assertRaises(
            ValidationError,
            LocationFactory,
            type=location_constants.TYPE_ONLINE,
            website_url=location_constants.WEBSITE_URL_OK_TUPLE_LIST[0][0],
        )


class FetchAndSaveDataFromOpenStreetMapTest(TestCase):
    @patch("open_prices.common.openstreetmap.get_location_dict_from_all_apis")
    def test_fetch_does_not_overwrite_counts(self, mock_get_location_dict):
        mock_get_location_dict.return_value = {"osm_name": "Carrefour"}
        for save_without_historical_record in (True, False):
            with self.subTest(
                save_without_historical_record=save_without_historical_record
            ):
                location = LocationFactory()
                # the task receives the location instance as it was at creation
                stale_location = Location.objects.get(id=location.id)
                # meanwhile, a proof is added (see proof_post_create_increment_counts)
                Location.objects.filter(id=location.id).update(proof_count=1)

                fetch_and_save_data_from_openstreetmap(
                    stale_location,
                    save_without_historical_record=save_without_historical_record,
                )

                location.refresh_from_db()
                self.assertEqual(location.osm_name, "Carrefour")
                self.assertEqual(location.proof_count, 1)


class LocationModelHistoryTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location = LocationFactory(**LOCATION_OSM_NODE_652825274)

    def test_location_history(self):
        self.assertEqual(self.location.history.count(), 1)
        self.assertEqual(self.location.history.first().history_type, "+")
        self.assertEqual(self.location.history.first().history_user_id, None)
        # update the location (osm_name)
        self.location.osm_name = "Franprix"
        self.location.save()
        self.assertEqual(self.location.history.count(), 2)
        self.assertEqual(self.location.history.first().history_type, "~")
        fields_changed_list = [
            change.field
            for change in self.location.history.first()
            .diff_against(self.location.history.first().prev_record)
            .changes
        ]
        self.assertEqual(fields_changed_list, ["osm_name"])
        # update the location on a field that does not trigger history (excluded)
        self.location.price_count += 1
        self.location.save(update_fields=["price_count"])
        self.assertEqual(self.location.history.count(), 3)  # empty change
        fields_changed_list = [
            change.field
            for change in self.location.history.first()
            .diff_against(self.location.history.first().prev_record)
            .changes
        ]
        self.assertEqual(fields_changed_list, [])
        # command to cleanup historical instances with 0 changes
        management.call_command("clean_duplicate_history", "--auto")
        self.assertEqual(
            Location.history.filter(id=self.location.id).count(), 2
        )  # removed
        # delete the location
        location_id = self.location.id
        self.location.delete()
        self.assertEqual(Location.history.filter(id=location_id).count(), 3)
        self.assertEqual(
            Location.history.filter(id=location_id).first().history_type, "-"
        )


class LocationQuerySetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location_osm_with_price = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_online_without_price = LocationFactory(**LOCATION_ONLINE_DECATHLON)
        PriceFactory(
            location_osm_id=cls.location_osm_with_price.osm_id,
            location_osm_type=cls.location_osm_with_price.osm_type,
            price=1.0,
        )

    def test_has_type_osm(self):
        self.assertEqual(Location.objects.count(), 2)
        self.assertEqual(Location.objects.has_type_osm().count(), 1)

    def test_has_prices(self):
        self.assertEqual(Location.objects.count(), 2)
        self.assertEqual(Location.objects.has_prices().count(), 1)

    def test_get_existing(self):
        for data, result in [
            (
                {
                    "type": location_constants.TYPE_OSM,
                    "osm_id": 652825274,
                    "osm_type": location_constants.OSM_TYPE_NODE,
                    "website_url": "",
                },
                self.location_osm_with_price,
            ),
            (
                {
                    "type": location_constants.TYPE_ONLINE,
                    "website_url": "https://www.decathlon.fr",
                    "osm_type": "",
                },
                self.location_online_without_price,
            ),
            (
                {
                    "type": location_constants.TYPE_OSM,
                    "osm_id": 652825274,
                    "osm_type": location_constants.OSM_TYPE_WAY,
                },
                None,
            ),
            ({"type": location_constants.TYPE_OSM}, None),
            ({"type": location_constants.TYPE_ONLINE}, None),
        ]:
            with self.subTest(data=data):
                self.assertEqual(Location.objects.get_existing(data), result)

    def test_with_stats(self):
        location = Location.objects.with_stats().get(
            id=self.location_online_without_price.id
        )
        self.assertEqual(location.price_count_annotated, 0)
        self.assertEqual(location.price_count, 0)
        location = Location.objects.with_stats().get(id=self.location_osm_with_price.id)
        self.assertEqual(location.price_count_annotated, 1)
        self.assertEqual(location.price_count, 1)

    def test_with_counts_fields(self):
        self.assertEqual(
            set(Location.objects.with_counts().query.annotations),
            {f"{field}_annotated" for field in Location.COUNT_FIELDS},
        )


class LocationQuerySetNearbyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.CENTER_LAT = 48
        cls.CENTER_LON = 2
        cls.location_osm_far = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=cls.CENTER_LAT + 0.1,  # ~13km north
            osm_lon=cls.CENTER_LON + 0.1,  # ~13km east
        )
        cls.location_osm_near = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=cls.CENTER_LAT + 0.01,  # ~1.3km north
            osm_lon=cls.CENTER_LON + 0.01,  # ~1.3km east
        )
        cls.location_osm_center = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=cls.CENTER_LAT,
            osm_lon=cls.CENTER_LON,
        )
        cls.location_osm_no_coords = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=None,
            osm_lon=None,
        )
        cls.location_online = LocationFactory(type=location_constants.TYPE_ONLINE)

    def test_nearby_radius_km_zero(self):
        self.assertEqual(Location.objects.count(), 5)
        location_nearby_qs = Location.objects.nearby(
            self.CENTER_LAT, self.CENTER_LON, radius_km=0
        )
        self.assertEqual(location_nearby_qs.count(), 1)
        self.assertEqual(location_nearby_qs.first().id, self.location_osm_center.id)
        self.assertEqual(location_nearby_qs.first().distance_km, 0)

    def test_nearby_radius_km_5(self):
        self.assertEqual(Location.objects.count(), 5)
        location_nearby_qs = Location.objects.nearby(
            self.CENTER_LAT, self.CENTER_LON, radius_km=5
        )
        self.assertEqual(location_nearby_qs.count(), 2)
        # distance_km annotated
        self.assertIsNotNone(location_nearby_qs.first().distance_km)
        # ordered by distance
        self.assertEqual(location_nearby_qs.first().id, self.location_osm_center.id)

    def test_nearby_exact_location_coordinates(self):
        location = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=Decimal("11.3250441"),
            osm_lon=Decimal("-98.910362"),
        )
        location_nearby_qs = Location.objects.nearby(
            11.3250441, -98.910362, radius_km=1
        )
        self.assertEqual(location_nearby_qs.count(), 1)
        self.assertEqual(location_nearby_qs.first().id, location.id)
        self.assertEqual(location_nearby_qs.first().distance_km, 0)

    def test_nearby_across_antimeridian(self):
        location_east = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=Decimal("-16.8"),
            osm_lon=Decimal("179.95"),
        )
        location_west = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=Decimal("-16.8"),
            osm_lon=Decimal("-179.95"),
        )
        for center_lon, closest in [(179.95, location_east), (-179.95, location_west)]:
            with self.subTest(center_lon=center_lon):
                location_nearby_qs = Location.objects.nearby(
                    -16.8, center_lon, radius_km=20
                )
                self.assertEqual(location_nearby_qs.count(), 2)
                self.assertEqual(location_nearby_qs.first().id, closest.id)
                self.assertAlmostEqual(
                    location_nearby_qs.last().distance_km, 10.65, delta=0.1
                )


class LocationHasOsmTagQuerysetAndPropertyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location_with_osm_tag = LocationFactory(
            osm_tags=[location_constants.OSM_TAG_ORGANIC_ONLY, "diet:halal:yes"]
        )
        cls.location_without_tag = LocationFactory(osm_tags=[])

    def test_has_osm_tag_queryset(self):
        qs = Location.objects.has_osm_tag(location_constants.OSM_TAG_ORGANIC_ONLY)
        self.assertIn(self.location_with_osm_tag, qs)
        self.assertNotIn(self.location_without_tag, qs)

    def test_has_osm_tag_property(self):
        self.assertTrue(
            self.location_with_osm_tag.has_osm_tag(
                location_constants.OSM_TAG_ORGANIC_ONLY
            )
        )
        self.assertFalse(
            self.location_without_tag.has_osm_tag(
                location_constants.OSM_TAG_ORGANIC_ONLY
            )
        )

    def test_is_organic_only_property(self):
        self.assertTrue(self.location_with_osm_tag.is_organic_only)
        self.assertFalse(self.location_without_tag.is_organic_only)


class LocationTagsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location_with_tag = LocationFactory(
            tags=[location_constants.TAG_PRICE_TAG_BARCODE_INTERNAL]
        )
        cls.location_without_tag = LocationFactory(tags=[])

    def test_tags_validation(self):
        for TAG in location_constants.TAG_LIST:
            with self.subTest(tag=TAG):
                LocationFactory(tags=[TAG])
        for TAG_NOT_OK in ["unknown-tag", "organic:only"]:
            with self.subTest(tag=TAG_NOT_OK):
                self.assertRaises(ValidationError, LocationFactory, tags=[TAG_NOT_OK])

    def test_has_tag_queryset(self):
        qs = Location.objects.has_tag(location_constants.TAG_PRICE_TAG_BARCODE_INTERNAL)
        self.assertIn(self.location_with_tag, qs)
        self.assertNotIn(self.location_without_tag, qs)

    def test_has_tag_property(self):
        self.assertTrue(
            self.location_with_tag.has_tag(
                location_constants.TAG_PRICE_TAG_BARCODE_INTERNAL
            )
        )
        self.assertFalse(
            self.location_without_tag.has_tag(
                location_constants.TAG_PRICE_TAG_BARCODE_INTERNAL
            )
        )


class LocationPropertyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = UserFactory()
        cls.user_2 = UserFactory()
        cls.location_osm = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_online = LocationFactory(**LOCATION_ONLINE_DECATHLON)
        cls.proof_1 = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            location_osm_id=cls.location_osm.osm_id,
            location_osm_type=cls.location_osm.osm_type,
            owner=cls.user.user_id,
        )
        cls.proof_2 = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=cls.location_osm.osm_id,
            location_osm_type=cls.location_osm.osm_type,
            owner=cls.user.user_id,
        )
        PriceFactory(
            product_code="0123456789100",
            location_osm_id=cls.location_osm.osm_id,
            location_osm_type=cls.location_osm.osm_type,
            proof_id=cls.proof_1.id,
            price=1.0,
            owner=cls.user.user_id,
        )
        PriceFactory(
            product_code="0123456789101",
            location_osm_id=cls.location_osm.osm_id,
            location_osm_type=cls.location_osm.osm_type,
            proof_id=cls.proof_2.id,
            price=2.0,
            owner=cls.user_2.user_id,
        )
        PriceFactory(
            type=price_constants.TYPE_CATEGORY,
            category_tag="en:tomatoes",
            location_osm_id=cls.location_osm.osm_id,
            location_osm_type=cls.location_osm.osm_type,
            proof_id=cls.proof_2.id,
            price=3,
            price_per=price_constants.PRICE_PER_KILOGRAM,
            owner=cls.user_2.user_id,
        )

    def test_is_type_osm(self):
        self.assertTrue(self.location_osm.is_type_osm)
        self.assertFalse(self.location_online.is_type_osm)

    def test_is_type_online(self):
        self.assertFalse(self.location_osm.is_type_online)
        self.assertTrue(self.location_online.is_type_online)

    def test_osm_brand_logo_url(self):
        self.assertIsNotNone(self.location_osm.osm_brand_logo_url)
        self.assertIsNone(self.location_online.osm_brand_logo_url)

    def test_update_price_count(self):
        self.location_osm.refresh_from_db()
        self.assertEqual(self.location_osm.price_count, 3)  # price post_save
        # bulk delete prices to skip signals
        self.location_osm.prices.all().delete()
        self.assertEqual(self.location_osm.price_count, 3)  # should be 0
        # update_price_count() should fix price_count
        self.location_osm.update_price_count()
        self.assertEqual(self.location_osm.price_count, 0)  # all deleted

    def test_update_counts(self):
        self.location_osm.refresh_from_db()
        self.assertEqual(self.location_osm.user_count, 0)
        self.assertEqual(self.location_osm.product_count, 0)
        # update_counts() should fix all counts
        self.location_osm.update_counts()
        self.location_osm.refresh_from_db()
        self.assertEqual(
            {
                field: getattr(self.location_osm, field)
                for field in Location.COUNT_FIELDS
            },
            {"price_count": 3, "user_count": 1, "product_count": 2, "proof_count": 2},
        )
        # bulk delete proofs to skip signals
        self.location_osm.proofs.all().delete()
        self.location_osm.update_counts()
        self.location_osm.refresh_from_db()
        self.assertEqual(self.location_osm.proof_count, 0)  # all deleted

    def test_update_task(self):
        ProofFactory(  # drafts are not counted
            location_osm_id=self.location_osm.osm_id,
            location_osm_type=self.location_osm.osm_type,
            owner=self.user_2.user_id,
            draft=True,
        )
        # wrong counts
        Location.objects.update(**{field: 99 for field in Location.COUNT_FIELDS})
        # update_task() should fix all counts
        self.assertEqual(Location.update_task(), 2)
        self.location_osm.refresh_from_db()
        self.assertEqual(
            {
                field: getattr(self.location_osm, field)
                for field in Location.COUNT_FIELDS
            },
            {"price_count": 3, "user_count": 1, "product_count": 2, "proof_count": 2},
        )
        self.location_online.refresh_from_db()
        self.assertEqual(
            {getattr(self.location_online, field) for field in Location.COUNT_FIELDS},
            {0},
        )
        # nothing to update anymore
        self.assertEqual(Location.update_task(), 0)


class UpdateLocationCountsCommandTest(TestCase):
    def test_update_location_counts(self):
        with patch.object(Location, "update_task", return_value=2) as mock_update_task:
            result = call_command("update_location_counts")
        mock_update_task.assert_called_once_with()
        self.assertEqual(result, "2 locations updated")
