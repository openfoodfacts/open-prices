import datetime
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from open_prices.locations import constants as location_constants
from open_prices.locations.factories import LocationFactory
from open_prices.locations.models import Location
from open_prices.prices import constants as price_constants
from open_prices.prices.factories import PriceFactory
from open_prices.products.factories import ProductFactory
from open_prices.users.factories import SessionFactory

LOCATION_OSM_NODE_652825274 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 652825274,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_tag_key": "shop",
    "osm_tag_value": "supermarket",
    "osm_name": "Monoprix",
    "osm_address_country": "France",
    "osm_lat": "45.1805534",
    "osm_lon": "5.7153387",
    "osm_brand": "Monoprix",
    "price_count": 15,
}
LOCATION_OSM_NODE_6509705997 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 6509705997,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_tag_key": "amenity",
    "osm_tag_value": "vending_machine",
    "osm_name": "Carrefour",
    "price_count": 0,
}
LOCATION_OSM_WAY_872934393 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 872934393,
    "osm_type": "WAY",
    "osm_name": "Auchan",
    "price_count": 50,
}
LOCATION_ONLINE_DECATHLON = {
    "type": location_constants.TYPE_ONLINE,
    "website_url": "https://www.decathlon.fr",
    "price_count": 15,
}
PRODUCT_8001505005707 = {
    "code": "8001505005707",
    "product_name": "Nocciolata",
    "categories_tags": ["en:breakfasts", "en:spreads"],
    "labels_tags": ["en:no-gluten", "en:organic"],
    "brands_tags": ["rigoni-di-asiago"],
    "price_count": 15,
    "source": "off",
}

PRODUCT_8850187002197 = {
    "code": "8850187002197",
    "product_name": "Riz 20 kg",
    "categories_tags": ["en:rices"],
    "labels_tags": [],
    "brands_tags": ["royal-umbrella"],
    "price_count": 10,
}


class LocationListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-list")
        LocationFactory(price_count=15)
        LocationFactory(price_count=0)
        LocationFactory(price_count=50)

    def test_location_list(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertIn("id", response.data["items"][0])


class LocationListPaginationApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-list")
        LocationFactory(price_count=15)
        LocationFactory(price_count=0)
        LocationFactory(price_count=50)

    def test_location_list_size(self):
        # default
        response = self.client.get(self.url)
        for PAGINATION_KEY in ["items", "page", "pages", "size", "total"]:
            with self.subTest(PAGINATION_KEY=PAGINATION_KEY):
                self.assertIn(PAGINATION_KEY, response.data)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 1)
        self.assertEqual(response.data["size"], 10)  # default


class LocationListOrderApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-list")
        cls.location_1 = LocationFactory(price_count=15)
        cls.location_2 = LocationFactory(price_count=0)
        cls.location_3 = LocationFactory(price_count=50)

    def test_location_list_default_order_by_id(self):
        response = self.client.get(self.url)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["items"][0]["id"], self.location_1.id)

    def test_location_list_order_by(self):
        url = self.url + "?order_by=-price_count"
        response = self.client.get(url)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["items"][0]["price_count"], 50)
        self.assertEqual(response.data["items"][0]["id"], self.location_3.id)


class LocationListFilterApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-list")
        cls.location_osm_1 = LocationFactory(
            **LOCATION_OSM_NODE_652825274, osm_address_country_code="FR"
        )
        cls.location_osm_2 = LocationFactory(
            **LOCATION_OSM_NODE_6509705997, osm_address_country_code="FR"
        )
        cls.location_osm_3 = LocationFactory(
            **LOCATION_OSM_WAY_872934393,
            osm_address_country_code="CH",
            tags=[location_constants.TAG_PRICE_TAG_BARCODE_INTERNAL],
        )
        cls.location_online = LocationFactory(**LOCATION_ONLINE_DECATHLON)

    def test_location_list_filter_by_id(self):
        url = self.url + f"?id={self.location_osm_2.id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["id"], self.location_osm_2.id)
        # id__in
        url = self.url + f"?id__in={self.location_osm_1.id},{self.location_online.id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(
            {item["id"] for item in response.data["items"]},
            {self.location_osm_1.id, self.location_online.id},
        )
        url = self.url + "?id__in=999"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)

    def test_location_list_filter_by_type(self):
        url = self.url + "?type=ONLINE"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["type"], location_constants.TYPE_ONLINE
        )

    def test_location_list_filter_by_osm_name(self):
        url = self.url + "?osm_name__like=monop"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["osm_name"], "Monoprix")

    def test_location_list_filter_by_osm_brand(self):
        url = self.url + "?osm_brand=Monoprix"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["osm_brand"], "Monoprix")
        url = self.url + "?osm_brand=Mono"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)

    def test_location_list_filter_by_osm_type(self):
        url = self.url + "?osm_type=NODE"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(response.data["items"][0]["osm_type"], "NODE")

    def test_location_list_filter_by_osm_tag_key_and_value(self):
        # requires all parameters
        parameter_set = [{"osm_tag_key": "shop"}, {"osm_tag_value": "supermarket"}]
        for parameters in parameter_set:
            with self.subTest(parameters=parameters):
                response = self.client.get(self.url, parameters)
                self.assertEqual(response.status_code, 400)

        # all parameters provided
        url = self.url + "?osm_tag_key=shop&osm_tag_value=supermarket"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["osm_tag_key"], "shop")
        self.assertEqual(response.data["items"][0]["osm_tag_value"], "supermarket")

    def test_location_list_filter_by_osm_address_country_code(self):
        url = self.url + "?osm_address_country_code=FR"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(response.data["items"][0]["osm_address_country_code"], "FR")
        # case-insensitive
        url = self.url + "?osm_address_country_code=ch"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        url = self.url + "?osm_address_country_code=BE"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)

    def test_location_list_filter_by_price_count(self):
        # exact price_count
        url = self.url + "?price_count=15"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)
        self.assertEqual(response.data["items"][0]["price_count"], 15)
        # lte / gte
        url = self.url + "?price_count__gte=20"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["price_count"], 50)
        url = self.url + "?price_count__lte=20"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(response.data["items"][0]["price_count"], 15)

    def test_location_list_filter_by_created(self):
        Location.objects.filter(id=self.location_osm_1.id).update(
            created=datetime.datetime(2024, 1, 1, tzinfo=datetime.UTC)
        )
        for created in ["2025-01-01", "2025-01-01T00:00:00Z"]:
            with self.subTest(created=created):
                # created__gte
                url = self.url + f"?created__gte={created}"
                response = self.client.get(url)
                self.assertEqual(response.data["total"], 3)
                # created__lte
                url = self.url + f"?created__lte={created}"
                response = self.client.get(url)
                self.assertEqual(response.data["total"], 1)
                self.assertEqual(
                    response.data["items"][0]["id"], self.location_osm_1.id
                )

    def test_location_list_filter_by_tags(self):
        url = self.url + "?tags__contains=price-tag-barcode-internal"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["tags"],
            [location_constants.TAG_PRICE_TAG_BARCODE_INTERNAL],
        )
        url = self.url + "?tags__not_contains=price-tag-barcode-internal"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        url = self.url + "?tags__contains=receipt-barcode-printed"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)


class LocationDetailApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.url = reverse("api:locations-detail", args=[cls.location.id])

    def test_location_detail_unknown(self):
        url = reverse("api:locations-detail", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.data["detail"], "No Location matches the given query."
        )

    def test_location_detail(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.location.id)
        # self.assertEqual(response.data["osm_lat"], 45.1805534)
        self.assertIn("osm_brand_logo_url", response.data)
        self.assertEqual(response.data["tags"], [])

    def test_location_detail_by_osm_unknown(self):
        url = reverse("api:locations-get-by-osm", args=["NODE", 999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.data["detail"], "No Location matches the given query."
        )

    def test_location_detail_by_osm(self):
        url = reverse(
            "api:locations-get-by-osm",
            args=[self.location.osm_type, self.location.osm_id],
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.location.id)


class LocationCreateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-list")

    def test_location_create_osm(self):
        response = self.client.post(
            self.url,
            {
                **LOCATION_OSM_NODE_652825274,
                "tags": [location_constants.TAG_PRICE_TAG_BARCODE_INTERNAL],
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["osm_id"], 652825274)
        self.assertEqual(response.data["osm_type"], "NODE")
        self.assertEqual(
            response.data["osm_name"], None
        )  # ignored (and post_save signal disabled)
        self.assertEqual(response.data["price_count"], 0)  # ignored
        self.assertEqual(response.data["tags"], [])  # ignored

    def test_location_create_online(self):
        response = self.client.post(
            self.url, LOCATION_ONLINE_DECATHLON, content_type="application/json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["website_url"], "https://www.decathlon.fr")
        self.assertEqual(response.data["price_count"], 0)  # ignored

    def test_location_create_duplicate(self):
        LocationFactory(**LOCATION_OSM_NODE_652825274)
        LocationFactory(**LOCATION_ONLINE_DECATHLON)
        for location in [LOCATION_OSM_NODE_652825274, LOCATION_ONLINE_DECATHLON]:
            with self.subTest(location=location):
                data = {
                    **location,
                    "price_count": 0,
                }
                response = self.client.post(
                    self.url, data, content_type="application/json"
                )
                self.assertEqual(response.status_code, 200)  # instead of 201
                self.assertEqual(
                    response.data["osm_id"],
                    location["osm_id"] if "osm_id" in location else None,
                )
                self.assertEqual(
                    response.data["website_url"],
                    location["website_url"] if "website_url" in location else None,
                )
                self.assertEqual(
                    response.data["price_count"], location["price_count"]
                )  # unchanged
                self.assertEqual(response.data["detail"], "duplicate")

    def test_location_create_duplicate_online_with_non_normalized_url(self):
        location = LocationFactory(**LOCATION_ONLINE_DECATHLON)
        for website_url in [
            "https://www.decathlon.fr/",
            "https://www.decathlon.fr/fr/",
        ]:
            with self.subTest(website_url=website_url):
                response = self.client.post(
                    self.url,
                    {
                        "type": location_constants.TYPE_ONLINE,
                        "website_url": website_url,
                    },
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data["id"], location.id)
                self.assertEqual(response.data["detail"], "duplicate")
        self.assertEqual(Location.objects.count(), 1)

    def test_location_create_invalid(self):
        response = self.client.post(
            self.url,
            {"type": location_constants.TYPE_OSM},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("osm_id", response.data)
        self.assertIn("osm_type", response.data)

    def test_location_create_duplicate_invalid(self):
        LocationFactory(**LOCATION_ONLINE_DECATHLON)
        response = self.client.post(
            self.url,
            {
                **LOCATION_ONLINE_DECATHLON,
                "osm_type": location_constants.OSM_TYPE_NODE,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("osm_type", response.data)
        self.assertEqual(Location.objects.count(), 1)

    def test_location_create_with_app_name(self):
        for index, (params, result) in enumerate(
            [
                ("?", "API"),
                ("?app_name=", ""),
                ("?app_name=test app&app_version=", "test app"),
                ("?app_name=mobile&app_version=1.0", "mobile (1.0)"),
                (
                    "?app_name=web&app_version=&app_page=/prices/add/multiple",
                    "web - /prices/add/multiple",
                ),
            ]
        ):
            with self.subTest(INPUT_OUPUT=(params, result)):
                data = {
                    **LOCATION_OSM_NODE_652825274,
                    "osm_id": LOCATION_OSM_NODE_652825274["osm_id"] + index,
                }
                # with empty app_name
                response = self.client.post(
                    self.url + params, data, content_type="application/json"
                )
                self.assertEqual(response.status_code, 201)
                self.assertEqual(response.data["source"], result)
                self.assertEqual(Location.objects.last().source, result)


class LocationUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.location = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.url = reverse("api:locations-detail", args=[cls.location.id])
        cls.data = {"osm_name": "Carrefour"}

    def test_location_update_not_allowed(self):
        # anonymous
        response = self.client.patch(
            self.url, self.data, content_type="application/json"
        )
        self.assertEqual(response.status_code, 405)
        # authenticated
        response = self.client.patch(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 405)


class LocationDeleteApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.location = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.url = reverse("api:locations-detail", args=[cls.location.id])

    def test_location_delete_not_allowed(self):
        # anonymous
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 405)
        # authenticated
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session.token}"}
        )
        self.assertEqual(response.status_code, 405)


class LocationOsmCountriesListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-list-osm-countries")
        cls.location_fr = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_address_country_code="FR",
            price_count=5,
        )
        cls.location_ch = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_address_country_code="CH",
            price_count=0,
        )

    def test_location_osm_countries(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(isinstance(response.data, list))
        self.assertEqual(len(response.data), 238)
        country_fr = next(c for c in response.data if c["country_code_2"] == "FR")
        self.assertEqual(country_fr["location_count"], 1)
        self.assertEqual(country_fr["price_count"], 5)
        country_ch = next(c for c in response.data if c["country_code_2"] == "CH")
        self.assertEqual(country_ch["location_count"], 1)
        self.assertEqual(country_ch["price_count"], 0)
        country_us = next(c for c in response.data if c["country_code_2"] == "US")
        self.assertEqual(country_us["location_count"], 0)
        self.assertEqual(country_us["price_count"], 0)


class LocationOsmCountryCitiesListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-list-osm-country-cities", args=["FR"])
        cls.location_fr_paris = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_address_country_code="FR",
            osm_address_city="Paris",
            price_count=5,
        )
        cls.location_fr_grenoble = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_address_country_code="FR",
            osm_address_city="Grenoble",
            price_count=10,
        )
        cls.location_fr_grenoble = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_address_country_code="FR",
            osm_address_city="Grenoble",
            price_count=0,
        )
        cls.location_ch_geneva = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_address_country_code="CH",
            osm_address_city="Geneva",
            price_count=0,
        )

    def test_location_osm_country_cities(self):
        for country_arg in ["FR", "fr"]:
            url = reverse("api:locations-list-osm-country-cities", args=[country_arg])
            response = self.client.get(url)

            self.assertEqual(response.status_code, 200)
            self.assertTrue(isinstance(response.data, list))
            self.assertEqual(len(response.data), 2)
            self.assertEqual(
                response.data[0]["osm_name"], "Grenoble"
            )  # ordered by name
            self.assertEqual(response.data[0]["country_code_2"], "FR")
            self.assertEqual(response.data[0]["location_count"], 2)
            self.assertEqual(response.data[0]["price_count"], 10)


# Note: edge cases of the nearby() logic (exact coordinates, antimeridian...)
# are tested at the queryset level, in LocationQuerySetNearbyTest (open_prices/locations/tests.py)
class LocationNearbyApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-nearby")
        cls.CENTER_LAT = 48.0
        cls.CENTER_LON = 2.0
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

    def test_nearby_missing_params(self):
        # lat, lon & radius_km missing
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 400)
        # lat missing
        url = f"{self.url}?lon={self.CENTER_LON}&radius_km=5"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)
        # lon missing
        url = f"{self.url}?lat={self.CENTER_LAT}&radius_km=5"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)
        # radius_km missing
        url = f"{self.url}?lat={self.CENTER_LAT}&lon={self.CENTER_LON}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)

    def test_nearby_invalid_params(self):
        # non-numeric lat
        url = f"{self.url}?lat=abc&lon={self.CENTER_LON}&radius_km=5"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)
        # out-of-range lat
        url = f"{self.url}?lat=91&lon={self.CENTER_LON}&radius_km=5"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)
        # out-of-range lon
        url = f"{self.url}?lat={self.CENTER_LAT}&lon=181&radius_km=5"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)
        # negative radius_km
        url = f"{self.url}?lat={self.CENTER_LAT}&lon={self.CENTER_LON}&radius_km=-1"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)

    def test_nearby_no_results(self):
        url = f"{self.url}?lat=0&lon=0&radius_km=5"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("items", response.data)
        self.assertEqual(response.data["total"], 0)
        self.assertEqual(len(response.data["items"]), 0)

    def test_nearby_radius_km_zero(self):
        url = f"{self.url}?lat={self.CENTER_LAT}&lon={self.CENTER_LON}&radius_km=0"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("items", response.data)
        self.assertEqual(response.data["total"], 1)  # only center location

    def test_nearby_returns_nearby_locations(self):
        url = f"{self.url}?lat={self.CENTER_LAT}&lon={self.CENTER_LON}&radius_km=5"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 2)  # center + near
        # ordered by distance
        self.assertEqual(response.data["items"][0]["id"], self.location_osm_center.id)
        self.assertEqual(response.data["items"][1]["id"], self.location_osm_near.id)
        # distance_km in response
        self.assertAlmostEqual(response.data["items"][0]["distance_km"], 0.0, places=2)
        self.assertAlmostEqual(response.data["items"][1]["distance_km"], 1.3, delta=0.1)

    def test_nearby_list_pagination(self):
        url = (
            f"{self.url}?lat={self.CENTER_LAT}&lon={self.CENTER_LON}&radius_km=5&size=1"
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 2)  # center + near
        self.assertEqual(response.data["size"], 1)
        self.assertEqual(response.data["pages"], 2)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(len(response.data["items"]), 1)

        url = f"{self.url}?lat={self.CENTER_LAT}&lon={self.CENTER_LON}&radius_km=5&size=1&page=2"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 2)  # center + near
        self.assertEqual(response.data["size"], 1)
        self.assertEqual(response.data["pages"], 2)
        self.assertEqual(response.data["page"], 2)
        self.assertEqual(len(response.data["items"]), 1)


class LocationCompareApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:locations-compare")
        cls.location_a = LocationFactory(
            type=location_constants.TYPE_OSM,
            price_count=5,
        )
        cls.location_b = LocationFactory(
            type=location_constants.TYPE_OSM,
            price_count=2,
        )
        cls.location_c = LocationFactory(
            type=location_constants.TYPE_OSM,
            price_count=0,
        )
        cls.product_8001505005707 = ProductFactory(**PRODUCT_8001505005707)
        cls.product_8850187002197 = ProductFactory(**PRODUCT_8850187002197)
        PriceFactory(
            location=cls.location_a,
            location_osm_id=cls.location_a.osm_id,
            location_osm_type=cls.location_a.osm_type,
            product_code=cls.product_8001505005707.code,
            price=1.5,
            date="2024-01-01",
        )
        PriceFactory(
            location=cls.location_a,
            location_osm_id=cls.location_a.osm_id,
            location_osm_type=cls.location_a.osm_type,
            product_code=cls.product_8850187002197.code,
            price=2.5,
            date="2024-01-01",
        )
        # location b has 2 prices (1 shared)
        PriceFactory(
            location=cls.location_b,
            location_osm_id=cls.location_b.osm_id,
            location_osm_type=cls.location_b.osm_type,
            product_code=cls.product_8001505005707.code,
            price=1.0,
            price_is_discounted=True,
            price_without_discount=2,
            date="2025-01-01",
        )
        PriceFactory(
            location=cls.location_b,
            location_osm_id=cls.location_b.osm_id,
            location_osm_type=cls.location_b.osm_type,
            type=price_constants.TYPE_CATEGORY,
            category_tag="en:apples",
            price=2,
            price_per=price_constants.PRICE_PER_KILOGRAM,
            date="2025-01-01",
        )

    def test_compare_location_unknown(self):
        url = f"{self.url}?location_id_a={self.location_a.id}&location_id_b=999"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.data["detail"], "No Location matches the given query."
        )

    def test_compare_bad_request(self):
        # missing parameter
        url = f"{self.url}?location_id_a={self.location_a.id}"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 400)

        # location parameter must be an integer
        url = f"{self.url}?location_id_a={self.location_a.id}&location_id_b=invalid"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 400)

        # date & boolean parameters must be valid
        for param, value in [
            ("date__gte", "invalid"),
            ("date__gte", "2024-13-01"),
            ("date__lte", "2024-02-30"),
            ("price_is_discounted", "invalid"),
        ]:
            with self.subTest(param=param, value=value):
                url = f"{self.url}?location_id_a={self.location_a.id}&location_id_b={self.location_b.id}&{param}={value}"
                response = self.client.get(url)

                self.assertEqual(response.status_code, 400)
                self.assertIn(param, response.data)

    def test_compare_same_location(self):
        url = f"{self.url}?location_id_a={self.location_a.id}&location_id_b={self.location_a.id}"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 400)

    def test_compare_no_shared_products(self):
        url = f"{self.url}?location_id_a={self.location_a.id}&location_id_b={self.location_c.id}"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["shared_products"], [])
        self.assertEqual(response.data["total_sum_location_a"], Decimal("0"))
        self.assertEqual(response.data["total_sum_location_b"], Decimal("0"))

    def test_compare_shared_products(self):
        url = f"{self.url}?location_id_a={self.location_a.id}&location_id_b={self.location_b.id}"

        # 3 queries: 2 for fetching both locations, 1 for fetching all prices
        with self.assertNumQueries(2 + 1):
            response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["location_a"]["id"], self.location_a.id)
        self.assertEqual(response.data["location_b"]["id"], self.location_b.id)
        self.assertEqual(len(response.data["shared_products"]), 1)
        shared_product = response.data["shared_products"][0]
        self.assertEqual(
            shared_product["product_code"], self.product_8001505005707.code
        )
        self.assertEqual(
            shared_product["product_name"], self.product_8001505005707.product_name
        )
        self.assertEqual(shared_product["location_a"]["price"], Decimal("1.5"))
        self.assertEqual(shared_product["location_b"]["price"], Decimal("1.0"))
        self.assertEqual(response.data["total_sum_location_a"], Decimal("1.5"))
        self.assertEqual(response.data["total_sum_location_b"], Decimal("1.0"))

    def test_compare_shared_products_with_date_filter(self):
        url = f"{self.url}?location_id_a={self.location_a.id}&location_id_b={self.location_b.id}&date__gte=2024-12-31"

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["shared_products"]), 0)
        self.assertEqual(response.data["total_sum_location_a"], Decimal("0"))
        self.assertEqual(response.data["total_sum_location_b"], Decimal("0"))

    def test_compare_shared_products_with_discount_filter(self):
        url = f"{self.url}?location_id_a={self.location_a.id}&location_id_b={self.location_b.id}&price_is_discounted=false"

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["shared_products"]), 0)
        self.assertEqual(response.data["total_sum_location_a"], Decimal("0"))
        self.assertEqual(response.data["total_sum_location_b"], Decimal("0"))
