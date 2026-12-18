from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from freezegun import freeze_time

from open_prices.locations import constants as location_constants
from open_prices.locations.factories import LocationFactory
from open_prices.locations.models import Location
from open_prices.moderation.models import FlagReason, FlagStatus
from open_prices.prices import constants as price_constants
from open_prices.prices.factories import PriceFactory
from open_prices.prices.models import Price
from open_prices.products.factories import ProductFactory
from open_prices.products.models import Product
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.factories import ProofFactory
from open_prices.proofs.models import Proof
from open_prices.users.factories import SessionFactory

PRICE_8001505005707 = {
    "type": price_constants.TYPE_PRODUCT,
    "product_code": "8001505005707",
    "price": 15,
    "currency": "EUR",
    "date": "2024-01-01",
}

PRICE_APPLES = {
    "type": price_constants.TYPE_CATEGORY,
    "category_tag": "en:apples",
    "price_per": price_constants.PRICE_PER_UNIT,
    "price": 1,
    "currency": "EUR",
    "date": "2023-08-30",
}

LOCATION_OSM_NODE_652825274 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 652825274,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_name": "Monoprix",
    "osm_address_country": "France",
    "osm_address_country_code": "FR",
    "osm_lat": "45.1805534",
    "osm_lon": "5.7153387",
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


class PriceListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        location_osm = LocationFactory(**LOCATION_OSM_NODE_652825274)
        proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        PriceFactory(
            price=15,
            proof_id=proof.id,
            location_id=location_osm.id,
            location_osm_id=location_osm.osm_id,
            location_osm_type=location_osm.osm_type,
        )
        PriceFactory(price=0)
        PriceFactory(price=50)

    def test_price_list(self):
        # anonymous
        # thanks to select_related, we only have 2 queries:
        # - 1 to count the number of prices
        # - 1 to get the prices and their associated proof/location/product
        with self.assertNumQueries(1 + 1):
            response = self.client.get(self.url)
            self.assertEqual(response.data["total"], 3)
            self.assertEqual(len(response.data["items"]), 3)
            self.assertIn("id", response.data["items"][0])
            self.assertIn("proof", response.data["items"][0])
            self.assertIn("location", response.data["items"][0])


class PriceListPaginationApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        PriceFactory(price=15)
        PriceFactory(price=0)
        PriceFactory(price=50)

    def test_price_list_size(self):
        # default
        response = self.client.get(self.url)
        for pagination_key in ["items", "page", "pages", "size", "total"]:
            with self.subTest(pagination_key=pagination_key):
                self.assertIn(pagination_key, response.data)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 1)
        self.assertEqual(response.data["size"], 10)  # default


class PriceListOrderApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        cls.price_1 = PriceFactory(price=15)
        cls.price_2 = PriceFactory(price=0)
        cls.price_3 = PriceFactory(price=50)

    def test_price_list_default_order_by_id(self):
        response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["items"][0]["id"], self.price_1.id)

    def test_price_list_order_by(self):
        url = self.url + "?order_by=-price"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(response.data["items"][0]["price"], 50)
        self.assertEqual(response.data["items"][0]["id"], self.price_3.id)


class PriceListOrderByProductApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        cls.price_1 = PriceFactory(product_code="8001505005707")
        cls.price_2 = PriceFactory(product_code="8850187002197")
        cls.price_3 = PriceFactory(product_code="3017620422003")
        cls.price_4 = PriceFactory(product_code="8001505005707")
        # set after the prices: their creation updates the product counts
        Product.objects.filter(code="8001505005707").update(proof_count=1)
        Product.objects.filter(code="8850187002197").update(proof_count=5)
        Product.objects.filter(code="3017620422003").update(proof_count=1)

    def test_price_list_order_by_product_proof_count(self):
        url = self.url + "?order_by=-product__proof_count"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 4)
        self.assertEqual(response.data["items"][0]["id"], self.price_2.id)
        self.assertEqual(response.data["items"][0]["product"]["proof_count"], 5)

    def test_price_list_order_by_product_proof_count_and_product_id(self):
        # prices of products with the same proof_count are grouped by product
        url = self.url + "?order_by=-product__proof_count,product_id"
        response = self.client.get(url)
        self.assertEqual(
            [price["product_code"] for price in response.data["items"]],
            ["8850187002197", "8001505005707", "8001505005707", "3017620422003"],
        )


class PriceListFilterApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        cls.user_session = SessionFactory()
        cls.location_osm = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        cls.user_proof_price_tag = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=cls.location_osm.osm_id,
            location_osm_type=cls.location_osm.osm_type,
            owner=cls.user_session.user.user_id,
        )
        cls.user_proof_receipt = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            owner_consumption=True,
            location_id=cls.location_online.id,
            owner=cls.user_session.user.user_id,
        )
        cls.product_8001505005707 = ProductFactory(**PRODUCT_8001505005707)
        cls.product_8850187002197 = ProductFactory(**PRODUCT_8850187002197)
        cls.user_price = PriceFactory(
            **PRICE_8001505005707,
            receipt_quantity=2,
            proof_id=cls.user_proof_receipt.id,
            location_id=cls.user_proof_receipt.location_id,
            owner=cls.user_session.user.user_id,
            product=cls.product_8001505005707,
        )
        PriceFactory(
            **PRICE_APPLES,
            labels_tags=[],
            origins_tags=["en:spain"],
            proof_id=cls.user_proof_price_tag.id,
            location_osm_id=cls.user_proof_price_tag.location_osm_id,
            location_osm_type=cls.user_proof_price_tag.location_osm_type,
            owner=cls.user_session.user.user_id,
        )
        PriceFactory(
            **PRICE_APPLES,
            labels_tags=["en:organic"],
            origins_tags=["en:unknown"],
            proof_id=None,
            location_osm_id=None,
            location_osm_type=None,
            owner=cls.user_session.user.user_id,
        )
        PriceFactory(
            **PRICE_APPLES,
            labels_tags=["en:organic"],
            origins_tags=["en:france"],
            proof_id=None,
            location_osm_id=None,
            location_osm_type=None,
            owner=cls.user_session.user.user_id,
        )
        PriceFactory(
            product_code="8850187002197",
            price=50,
            price_without_discount=70,
            price_is_discounted=True,
            discount_type=price_constants.DISCOUNT_TYPE_EXPIRES_SOON,
            currency="USD",
            proof_id=None,
            location_osm_id=None,
            location_osm_type=None,
            date="2024-06-30",
            owner="user_2",
            product=cls.product_8850187002197,
            tags=["challenge-1"],
        )

    def test_price_list_without_filter(self):
        self.assertEqual(Price.objects.count(), 5)
        response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 5)

    def test_price_list_filter_by_type(self):
        self.assertEqual(Price.objects.count(), 5)
        # type=PRODUCT
        url = self.url + f"?type={price_constants.TYPE_PRODUCT}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        # type=CATEGORY
        url = self.url + f"?type={price_constants.TYPE_CATEGORY}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)

    def test_price_list_filter_by_kind(self):
        self.assertEqual(Price.objects.count(), 5)
        # kind
        url = self.url + "?kind=CONSUMPTION"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        url = self.url + "?kind=COMMUNITY"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 4)

    def test_price_list_filter_by_product(self):
        self.assertEqual(Price.objects.count(), 5)
        # product_code
        url = self.url + "?product_code=8001505005707"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["product_code"], "8001505005707")
        # product_code__in
        # url = self.url + "?product_code__in=8001505005707&product_code__in=8850187002197"
        # response = self.client.get(url)
        # self.assertEqual(response.data["total"], 2)
        url = self.url + "?product_code__in=8001505005707,8850187002197"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        url = self.url + "?product_code__in=8001505005707,0000000000000"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # product_code__isnull
        url = self.url + "?product_code__isnull=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        url = self.url + "?product_code__isnull=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        # product_id
        url = self.url + f"?product_id={self.product_8001505005707.id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["product_id"], self.product_8001505005707.id
        )
        # product_id__in
        url = (
            self.url
            + f"?product_id__in={self.product_8001505005707.id},{self.product_8850187002197.id}"
        )
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        # product_id__isnull
        url = self.url + "?product_id__isnull=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(response.data["items"][0]["category_tag"], "en:apples")
        url = self.url + "?product_id__isnull=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        # product__source
        url = self.url + "?product__source=off"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # product__source__isnull
        url = self.url + "?product__source__isnull=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 4)
        self.assertEqual(response.data["items"][0]["category_tag"], "en:apples")
        # Products without source, but with a product id -> barcode products not yet created
        url = self.url + "?product__source__isnull=true&product_id__isnull=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["product_code"], "8850187002197")
        # category_tag
        url = self.url + "?category_tag=apples"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)
        url = self.url + "?category_tag=en:apples"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        # product__categories_tags__contains
        url = self.url + "?product__categories_tags__contains=en:breakfasts"
        # thanks to select_related, we only have 2 queries:
        # - 1 to count the number of prices
        # - 1 to get the prices (even when filtering on product fields)
        with self.assertNumQueries(1 + 1):
            response = self.client.get(url)
            self.assertEqual(response.data["total"], 1)
            self.assertIn("product", response.data["items"][0])
        # product__categories_tags__overlap
        url = self.url + "?product__categories_tags__overlap=en:breakfasts,en:rices"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)
        # product__brands_tags__contains
        url = self.url + "?product__brands_tags__contains=rigoni-di-asiago"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["product_code"], "8001505005707")
        url = self.url + "?product__brands_tags__contains=unknown-brand"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)
        # product__labels_tags__contains (vs labels_tags__contains: category prices)
        url = self.url + "?product__labels_tags__contains=en:organic"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["product_code"], "8001505005707")
        url = self.url + "?product__labels_tags__contains=unknown-label"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)

    def test_price_list_filter_by_tags(self):
        self.assertEqual(Price.objects.count(), 5)
        # labels_tags
        url = self.url + "?labels_tags__contains=en:organic"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(response.data["items"][0]["labels_tags"], ["en:organic"])
        # origins_tags
        url = self.url + "?origins_tags__contains=en:france"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        url = self.url + "?origins_tags__contains=en:unknown"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # combine
        url = (
            self.url
            + "?category_tag=en:apples&labels_tags__contains=en:organic&origins_tags__contains=en:france"
        )
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # tags
        url = self.url + "?tags__contains=challenge-1"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["tags"], ["challenge-1"])

    def test_price_list_filter_by_price(self):
        self.assertEqual(Price.objects.count(), 5)
        # exact price
        url = self.url + "?price=15"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["price"], 15)
        # lte / gte
        url = self.url + "?price__gte=20"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["price"], 50)
        url = self.url + "?price__lte=20"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 4)
        self.assertEqual(response.data["items"][0]["price"], 15)
        # price_is_discounted
        url = self.url + "?price_is_discounted=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["price"], 50)
        url = self.url + "?price_is_discounted=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 4)
        # discount_type
        url = self.url + f"?discount_type={price_constants.DISCOUNT_TYPE_EXPIRES_SOON}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)

    def test_price_list_filter_by_currency(self):
        self.assertEqual(Price.objects.count(), 5)
        url = self.url + "?currency=EUR"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 4)

    def test_price_list_filter_by_location(self):
        self.assertEqual(Price.objects.count(), 5)
        # location_osm_id
        url = self.url + f"?location_osm_id={self.location_osm.osm_id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location_osm_type
        url = self.url + f"?location_osm_type={self.location_osm.osm_type}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location_id
        url = self.url + f"?location_id={self.location_osm.id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location_id__in
        url = (
            self.url
            + f"?location_id__in={self.location_osm.id},{self.location_online.id}"
        )
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)
        # location_id__isnull
        url = self.url + "?location_id__isnull=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        url = self.url + "?location_id__isnull=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)
        # location__type
        url = self.url + f"?location__type={location_constants.TYPE_ONLINE}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location__osm_name__like
        url = self.url + "?location__osm_name__like=monop"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location__osm_name__contains: removed (__contains is for arrays), ignored
        url = self.url + "?location__osm_name__contains=monop"
        response = self.client.get(url)
        self.assertEqual(
            response.data["total"], self.client.get(self.url).data["total"]
        )
        # location__osm_address_country_code
        for country_code in ["FR", "fr"]:
            url = self.url + f"?location__osm_address_country_code={country_code}"
            response = self.client.get(url)
            self.assertEqual(response.data["total"], 1)
        url = self.url + "?location__osm_address_country_code=CH"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)

    def test_price_list_filter_by_proof(self):
        self.assertEqual(Price.objects.count(), 5)
        # proof_id
        url = self.url + f"?proof_id={self.user_price.proof_id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # proof_id__in
        url = (
            self.url
            + f"?proof_id__in={self.user_proof_price_tag.id},{self.user_proof_receipt.id}"
        )
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)
        # proof_id__isnull
        url = self.url + "?proof_id__isnull=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        url = self.url + "?proof_id__isnull=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)
        # proof__type
        url = self.url + f"?proof__type={proof_constants.TYPE_RECEIPT}"
        # thanks to select_related, we only have 2 queries:
        # - 1 to count the number of prices
        # - 1 to get the prices (even when filtering on proof fields)
        with self.assertNumQueries(1 + 1):
            response = self.client.get(url)
            self.assertEqual(response.data["total"], 1)
            self.assertIn("proof", response.data["items"][0])
        url = self.url + f"?proof__type={proof_constants.TYPE_PRICE_TAG}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        url = (
            self.url
            + f"?proof__type={proof_constants.TYPE_RECEIPT}&proof__type={proof_constants.TYPE_PRICE_TAG}"
        )
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)

    def test_price_list_filter_by_date(self):
        self.assertEqual(Price.objects.count(), 5)
        # exact date
        url = self.url + "?date=2024-01-01"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # lte / gte
        url = self.url + "?date__gte=2024-01-01"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        # month
        url = self.url + "?date__month=1"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # year
        url = self.url + "?date__year=2024"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)

    def test_price_list_filter_by_owner(self):
        self.assertEqual(Price.objects.count(), 5)
        url = self.url + f"?owner={self.user_session.user.user_id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 4)

    def test_price_list_filter_by_duplicate_of(self):
        self.assertEqual(Price.objects.count(), 5)
        # create a duplicate price
        price_duplicate = PriceFactory(
            **PRICE_8001505005707,
            receipt_quantity=2,
            proof_id=self.user_proof_receipt.id,
            location_id=self.user_proof_receipt.location_id,
            owner=self.user_session.user.user_id,
            product=self.product_8001505005707,
        )
        self.assertIsNotNone(price_duplicate.duplicate_of)
        self.assertEqual(Price.objects.count(), 6)
        # duplicate_of__isnull=true
        url = self.url + "?duplicate_of__isnull=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 5)
        # duplicate_of__isnull=false
        url = self.url + "?duplicate_of__isnull=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)

    def test_price_list_filter_by_created(self):
        # created__gte
        self.assertEqual(Price.objects.count(), 5)
        url = self.url + "?created__gte=2024-01-01T00:00:00Z"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 5)
        # created__lte
        url = self.url + "?created__lte=2024-01-01T00:00:00Z"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)


class PriceListNearbyFilterApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        cls.CENTER_LAT = 48.0
        cls.CENTER_LON = 2.0
        cls.location_center = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=cls.CENTER_LAT,
            osm_lon=cls.CENTER_LON,
        )
        cls.location_near = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=cls.CENTER_LAT + 0.01,  # ~1.3km away
            osm_lon=cls.CENTER_LON + 0.01,
        )
        cls.location_far = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=cls.CENTER_LAT + 0.1,  # ~13km away
            osm_lon=cls.CENTER_LON + 0.1,
        )
        cls.location_without_coordinates = LocationFactory(
            type=location_constants.TYPE_OSM,
            osm_lat=None,
            osm_lon=None,
        )
        cls.location_online = LocationFactory(type=location_constants.TYPE_ONLINE)

        cls.price_center = cls.create_price_for_osm_location(
            cls.location_center, price=10
        )
        cls.price_near = cls.create_price_for_osm_location(cls.location_near, price=20)
        cls.create_price_for_osm_location(cls.location_far, price=30)
        cls.create_price_for_osm_location(cls.location_without_coordinates, price=40)
        PriceFactory(location_id=cls.location_online.id, price=50)

    @classmethod
    def create_price_for_osm_location(cls, location, price):
        return PriceFactory(
            location_id=location.id,
            location_osm_id=location.osm_id,
            location_osm_type=location.osm_type,
            price=price,
        )

    def test_price_list_filter_by_nearby_location(self):
        response = self.client.get(
            self.url,
            {"lat": self.CENTER_LAT, "lon": self.CENTER_LON, "radius_km": 5},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(
            {item["id"] for item in response.data["items"]},
            {self.price_center.id, self.price_near.id},
        )

    def test_price_list_nearby_filter_combines_with_other_filters(self):
        response = self.client.get(
            self.url,
            {
                "lat": self.CENTER_LAT,
                "lon": self.CENTER_LON,
                "radius_km": 5,
                "price__gte": 15,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["id"], self.price_near.id)

    def test_price_list_nearby_filter_requires_all_parameters(self):
        parameter_sets = [
            {"lat": self.CENTER_LAT},
            {"lon": self.CENTER_LON},
            {"radius_km": 5},
            {"lat": self.CENTER_LAT, "lon": self.CENTER_LON},
            {"lat": self.CENTER_LAT, "radius_km": 5},
            {"lon": self.CENTER_LON, "radius_km": 5},
        ]
        for parameters in parameter_sets:
            with self.subTest(parameters=parameters):
                response = self.client.get(self.url, parameters)
                self.assertEqual(response.status_code, 400)

    def test_price_list_nearby_filter_validates_parameters(self):
        parameter_sets = [
            {"lat": "invalid", "lon": self.CENTER_LON, "radius_km": 5},
            {"lat": 91, "lon": self.CENTER_LON, "radius_km": 5},
            {"lat": self.CENTER_LAT, "lon": 181, "radius_km": 5},
            {"lat": self.CENTER_LAT, "lon": self.CENTER_LON, "radius_km": -1},
            {"lat": "", "lon": "", "radius_km": ""},
        ]
        for parameters in parameter_sets:
            with self.subTest(parameters=parameters):
                response = self.client.get(self.url, parameters)
                self.assertEqual(response.status_code, 400)

    def test_price_list_nearby_filter_with_zero_radius(self):
        response = self.client.get(
            self.url,
            {"lat": self.CENTER_LAT, "lon": self.CENTER_LON, "radius_km": 0},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["id"], self.price_center.id)

    def test_price_list_nearby_filter_with_a_large_radius(self):
        response = self.client.get(
            self.url,
            {"lat": self.CENTER_LAT, "lon": self.CENTER_LON, "radius_km": 1000},
        )

        self.assertEqual(response.status_code, 200)
        # the online location & the one without coordinates stay excluded
        self.assertEqual(response.data["total"], 3)

    def test_price_stats_uses_the_nearby_filter(self):
        # /stats runs the same filter_queryset, so it narrows down as well
        url = reverse("api:prices-stats")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price__count"], 5)

        response = self.client.get(
            url,
            {"lat": self.CENTER_LAT, "lon": self.CENTER_LON, "radius_km": 5},
        )

        self.assertEqual(response.status_code, 200)
        # the whole aggregate is computed on the filtered queryset, not the count alone
        self.assertEqual(response.data["price__count"], 2)
        self.assertEqual(response.data["price__min"], self.price_center.price)
        self.assertEqual(response.data["price__max"], self.price_near.price)

    def test_price_stats_nearby_filter_requires_all_parameters(self):
        response = self.client.get(
            reverse("api:prices-stats"), {"lat": self.CENTER_LAT}
        )

        self.assertEqual(response.status_code, 400)


class PriceDetailApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.price = PriceFactory(
            **PRICE_8001505005707,
            owner=cls.user_session_1.user.user_id,
        )
        cls.url = reverse("api:prices-detail", args=[cls.price.id])

    def test_price_detail_unknown(self):
        url = reverse("api:prices-detail", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["detail"], "No Price matches the given query.")

    def test_price_detail(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.price.id)


class PriceCreateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        cls.user_session = SessionFactory()
        cls.location_osm = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        cls.user_proof_gdpr = ProofFactory(
            type=proof_constants.TYPE_RECEIPT, owner=cls.user_session.user.user_id
        )
        cls.proof_price_tag = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.proof_receipt = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            currency="EUR",
            location_osm_id=cls.location_osm.osm_id,
            location_osm_type=cls.location_osm.osm_type,
            date="2024-01-01",
        )
        cls.data = {
            **PRICE_8001505005707,
            "location_osm_id": cls.location_osm.osm_id,
            "location_osm_type": cls.location_osm.osm_type,
            "proof_id": cls.user_proof_gdpr.id,
            "source": "test",
        }

    def test_price_create_anonymous(self):
        response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 403)

    def test_price_create_wrong_token(self):
        response = self.client.post(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}X"},
        )
        self.assertEqual(response.status_code, 403)

    def test_price_create_without_fields(self):
        # without proof_id: NOK
        data = self.data.copy()
        del data["proof_id"]
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # without type: OK
        data = self.data.copy()
        del data["type"]
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["type"], price_constants.TYPE_PRODUCT)  # default
        # without price: NOK
        data = self.data.copy()
        del data["price"]
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # without currency: OK (because proof without currency)
        data = self.data.copy()
        del data["currency"]
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["currency"], None)
        # without currency: NOK (because proof has a currency)
        data = self.data.copy()
        del data["currency"]
        response = self.client.post(
            self.url,
            {**data, "proof_id": self.proof_receipt.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # without location data: OK (because proof without location data)
        data = self.data.copy()
        del data["location_osm_id"]
        del data["location_osm_type"]
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["location"], None)
        # without location data: NOK (because proof has location data)
        data = self.data.copy()
        del data["location_osm_id"]
        del data["location_osm_type"]
        response = self.client.post(
            self.url,
            {**data, "proof_id": self.proof_receipt.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # without date: OK (because proof without date)
        data = self.data.copy()
        del data["date"]
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["date"], None)
        # without date: NOK (because proof has a date)
        data = self.data.copy()
        del data["date"]
        response = self.client.post(
            self.url,
            {**data, "proof_id": self.proof_receipt.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)

    def test_price_create_with_proof(self):
        # without proof: see test above
        # empty proof
        response = self.client.post(
            self.url,
            {**self.data, "proof_id": None},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        # unknown proof
        response = self.client.post(
            self.url,
            {**self.data, "proof_id": 999},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # authenticated
        response = self.client.post(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["product_code"], "8001505005707")
        self.assertEqual(response.data["price"], 15)
        self.assertEqual(response.data["currency"], "EUR")
        self.assertEqual(response.data["date"], "2024-01-01")
        self.assertEqual(response.data["receipt_quantity"], 1)  # default
        self.assertEqual(response.data["owner"], self.user_session.user.user_id)
        # with proof, product & location
        self.assertIn("proof_id", response.data)
        self.assertEqual(response.data["proof"]["id"], self.user_proof_gdpr.id)
        self.assertEqual(
            response.data["proof"]["price_count"], 0
        )  # not yet incremented
        self.assertEqual(Proof.objects.get(id=self.user_proof_gdpr.id).price_count, 1)
        self.assertIn("product_id", response.data)
        self.assertEqual(response.data["product"]["code"], "8001505005707")
        self.assertEqual(
            response.data["product"]["price_count"], 0
        )  # not yet incremented
        self.assertEqual(Product.objects.get(code="8001505005707").price_count, 1)
        self.assertIn("location_id", response.data)
        self.assertEqual(response.data["location"]["osm_id"], 652825274)
        self.assertEqual(
            response.data["location"]["price_count"], 0
        )  # not yet incremented
        self.assertEqual(
            Location.objects.get(osm_id=652825274, osm_type="NODE").price_count, 1
        )
        p = Price.objects.last()
        self.assertEqual(p.source, "API")  # default value

    def test_price_create_with_proof_not_owned(self):
        # not proof owner and proof is not a PRICE_TAG: NOK
        response = self.client.post(
            self.url,
            {**self.data, "proof_id": self.proof_receipt.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # not proof owner and proof is a PRICE_TAG: OK
        response = self.client.post(
            self.url,
            {**self.data, "proof_id": self.proof_price_tag.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["owner"], self.user_session.user.user_id)

    def test_price_create_with_proof_dated_tomorrow(self):
        with freeze_time("2025-01-01"):
            proof = ProofFactory(
                type=proof_constants.TYPE_PRICE_TAG,
                owner=self.user_session.user.user_id,
                location_osm_id=self.location_osm.osm_id,
                location_osm_type=self.location_osm.osm_type,
                currency="EUR",
                date="2025-01-02",
            )
            response = self.client.post(
                self.url,
                {**self.data, "proof_id": proof.id, "date": "2025-01-02"},
                headers={"Authorization": f"Bearer {self.user_session.token}"},
            )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["date"], "2025-01-02")

    def test_price_create_with_location_id(self):
        # with location_id, location_osm_id & location_osm_type: OK
        response = self.client.post(
            self.url,
            {**self.data, "location_id": self.location_osm.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["location"]["id"], self.location_osm.id)
        # with just location_id (OSM): NOK
        data = self.data.copy()
        del data["location_osm_id"]
        del data["location_osm_type"]
        response = self.client.post(
            self.url,
            {**data, "location_id": self.location_osm.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # with just location_id (ONLINE): OK
        data = self.data.copy()
        del data["location_osm_id"]
        del data["location_osm_type"]
        response = self.client.post(
            self.url,
            {**data, "location_id": self.location_online.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)

    def test_price_create_with_type(self):
        data = self.data.copy()
        # without type? see test above
        # correct type
        response = self.client.post(
            self.url,
            {**data, "type": price_constants.TYPE_PRODUCT},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["type"], price_constants.TYPE_PRODUCT)
        # wrong type
        response = self.client.post(
            self.url,
            {**data, "type": price_constants.TYPE_CATEGORY},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)

    def test_price_create_with_app_name(self):
        for params, result in [
            ("?", "API"),
            ("?app_name=", ""),
            ("?app_name=test app&app_version=", "test app"),
            ("?app_name=mobile&app_version=1.0", "mobile (1.0)"),
            (
                "?app_name=web&app_version=&app_page=/prices/add/multiple",
                "web - /prices/add/multiple",
            ),
        ]:
            with self.subTest(INPUT_OUTPUT=(params, result)):
                response = self.client.post(
                    self.url + params,
                    self.data,
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )
                self.assertEqual(response.status_code, 201)
                self.assertEqual(response.data["source"], result)
                self.assertEqual(Price.objects.last().source, result)

    def test_price_create_history(self):
        response = self.client.post(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        price_id = response.data["id"]
        self.assertEqual(Price.history.filter(id=price_id).count(), 1)
        self.assertEqual(Price.history.filter(id=price_id).first().history_type, "+")
        self.assertEqual(
            Price.history.filter(id=price_id).first().history_user_id,
            self.user_session.user.user_id,
        )


class PriceUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.price_product = PriceFactory(
            **PRICE_8001505005707, owner=cls.user_session_1.user.user_id
        )
        cls.price_category = PriceFactory(
            **PRICE_APPLES, owner=cls.user_session_1.user.user_id
        )
        cls.url_price_product = reverse(
            "api:prices-detail", args=[cls.price_product.id]
        )
        cls.url_price_category = reverse(
            "api:prices-detail", args=[cls.price_category.id]
        )

    def test_price_update_authentication_errors(self):
        # anonymous
        response = self.client.patch(
            self.url_price_product, {"currency": "USD"}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)
        # wrong token
        response = self.client.patch(
            self.url_price_product,
            {"currency": "USD"},
            headers={"Authorization": f"Bearer {self.user_session_1.token}X"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        # not price owner and not moderator
        response = self.client.patch(
            self.url_price_product,
            {"currency": "USD"},
            headers={"Authorization": f"Bearer {self.user_session_2.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_price_update_ok_if_owner(self):
        self.assertEqual(self.price_product.currency, "EUR")
        # authenticated and price owner
        response = self.client.patch(
            self.url_price_product,
            {"currency": "USD"},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["currency"], "USD")

    def test_price_update_ok_if_moderator(self):
        self.assertEqual(self.price_product.currency, "EUR")
        # set user as moderator
        self.user_session_2.user.is_moderator = True
        self.user_session_2.user.save()
        # authenticated as moderator
        response = self.client.patch(
            self.url_price_product,
            {"currency": "USD"},
            headers={"Authorization": f"Bearer {self.user_session_2.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["currency"], "USD")

    def test_price_update_price_fields(self):
        # before
        self.assertEqual(self.price_product.price, 15)
        self.assertEqual(self.price_product.currency, "EUR")
        self.assertEqual(self.price_product.price_is_discounted, False)
        self.assertEqual(self.price_product.price_without_discount, None)
        self.assertEqual(self.price_product.discount_type, None)
        # update price & currency & discounted info
        response = self.client.patch(
            self.url_price_product,
            {
                "price": 10,
                "currency": "USD",
                "price_is_discounted": True,
                "price_without_discount": 15,
                "discount_type": price_constants.DISCOUNT_TYPE_EXPIRES_SOON,
            },
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price"], 10)
        self.assertEqual(response.data["currency"], "USD")
        self.assertEqual(response.data["price_is_discounted"], True)
        self.assertEqual(response.data["price_without_discount"], 15)
        self.assertEqual(
            response.data["discount_type"], price_constants.DISCOUNT_TYPE_EXPIRES_SOON
        )

    def test_price_type_product_update_fields(self):
        # update 'product' price: before
        self.assertEqual(self.price_product.type, price_constants.TYPE_PRODUCT)
        self.assertEqual(self.price_product.price, 15)
        self.assertEqual(self.price_product.currency, "EUR")
        self.assertEqual(self.price_product.product_code, "8001505005707")
        # update currency & product_code
        response = self.client.patch(
            self.url_price_product,
            {"currency": "USD", "product_code": "8850187002197"},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price"], 15)  # unchanged
        self.assertEqual(response.data["currency"], "USD")
        self.assertEqual(
            Price.objects.get(id=self.price_product.id).product_code, "8850187002197"
        )
        # cannot add 'category' fields to a 'product' price
        response = self.client.patch(
            self.url_price_product,
            {"category_tag": "en:tomatoes"},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        # cannot change the price type into 'category'
        response = self.client.patch(
            self.url_price_product,
            {"type": price_constants.TYPE_CATEGORY, "category_tag": "en:apples"},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_price_type_category_update_fields(self):
        # update 'category' price: before
        self.assertEqual(self.price_category.type, price_constants.TYPE_CATEGORY)
        self.assertEqual(self.price_category.price, 1)
        self.assertEqual(self.price_category.currency, "EUR")
        self.assertEqual(self.price_category.category_tag, "en:apples")
        self.assertEqual(self.price_category.labels_tags, [])
        self.assertEqual(self.price_category.origins_tags, [])
        # update category_tag
        response = self.client.patch(
            self.url_price_category,
            {
                "category_tag": "en:tomatoes",
                "labels_tags": ["en:organic"],
                "origins_tags": ["en:france"],
            },
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price"], 1)  # unchanged
        self.assertEqual(response.data["currency"], "EUR")  # unchanged
        self.assertEqual(response.data["category_tag"], "en:tomatoes")
        self.assertEqual(response.data["labels_tags"], ["en:organic"])
        self.assertEqual(response.data["origins_tags"], ["en:france"])
        # cannot add 'product' fields to a 'category' price
        response = self.client.patch(
            self.url_price_category,
            {"product_code": "8001505005707"},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        # cannot change the price type into 'product'
        response = self.client.patch(
            self.url_price_category,
            {"type": price_constants.TYPE_PRODUCT, "product_code": "8001505005707"},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_price_update_history(self):
        self.assertEqual(Price.history.filter(id=self.price_product.id).count(), 1)
        response = self.client.patch(
            self.url_price_product,
            {"currency": "USD"},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Price.history.filter(id=self.price_product.id).count(), 2)
        self.assertEqual(
            Price.history.filter(id=self.price_product.id).first().history_type, "~"
        )
        self.assertEqual(
            Price.history.filter(id=self.price_product.id).first().history_user_id,
            self.user_session_1.user.user_id,
        )


class PriceDeleteApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.price = PriceFactory(
            **PRICE_8001505005707, owner=cls.user_session_1.user.user_id
        )
        cls.url = reverse("api:prices-detail", args=[cls.price.id])

    def test_price_delete_authentication_errors(self):
        # anonymous
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 403)
        # wrong token
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_1.token}X"}
        )
        self.assertEqual(response.status_code, 403)
        # not price owner and not moderator
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_2.token}"}
        )
        self.assertEqual(response.status_code, 403)

    def test_price_delete_ok_if_owner(self):
        # authenticated
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_1.token}"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.data, None)
        self.assertEqual(
            Price.objects.filter(owner=self.user_session_1.user.user_id).count(), 0
        )

    def test_price_delete_ok_if_moderator(self):
        # set user as moderator
        self.user_session_2.user.is_moderator = True
        self.user_session_2.user.save()
        # authenticated as moderator
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_2.token}"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.data, None)
        self.assertEqual(
            Price.objects.filter(owner=self.user_session_1.user.user_id).count(), 0
        )

    def test_price_delete_history(self):
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_1.token}"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Price.history.filter(id=self.price.id).count(), 2)
        self.assertEqual(
            Price.history.filter(id=self.price.id).first().history_type, "-"
        )
        self.assertEqual(
            Price.history.filter(id=self.price.id).first().history_user_id,
            self.user_session_1.user.user_id,
        )


class PriceStatsApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-stats")
        cls.product = ProductFactory()
        PriceFactory(
            product_code=cls.product.code,
            price=15,
            price_is_discounted=True,
            price_without_discount=20,
        )
        PriceFactory(product_code=cls.product.code, price=25)
        PriceFactory(product_code=cls.product.code, price=30)
        PriceFactory(
            type=price_constants.TYPE_CATEGORY,
            category_tag="en:apples",
            price=2,
            price_per=price_constants.PRICE_PER_KILOGRAM,
        )
        # prices with a location country, a proof and a recent date
        cls.today = timezone.now().date()
        cls.location_fr = LocationFactory(osm_address_country_code="FR")
        cls.location_it = LocationFactory(osm_address_country_code="IT")
        cls.proof_1 = ProofFactory()
        cls.proof_2 = ProofFactory()
        PriceFactory(
            price=10,
            location_osm_id=cls.location_fr.osm_id,
            location_osm_type=cls.location_fr.osm_type,
            proof_id=cls.proof_1.id,
            date=cls.today - timedelta(days=30),  # last day of the 30-day window
        )
        PriceFactory(
            price=20,
            location_osm_id=cls.location_fr.osm_id,
            location_osm_type=cls.location_fr.osm_type,
            proof_id=cls.proof_1.id,  # same proof
            date=cls.today - timedelta(days=31),  # outside the 30-day window
        )
        PriceFactory(
            price=30,
            location_osm_id=cls.location_fr.osm_id,
            location_osm_type=cls.location_fr.osm_type,
            proof_id=cls.proof_2.id,
            date=cls.today,
        )
        PriceFactory(
            price=50,
            location_osm_id=cls.location_it.osm_id,
            location_osm_type=cls.location_it.osm_type,
            proof_id=cls.proof_2.id,
            date=cls.today - timedelta(days=1),
        )

    def test_price_stats(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price__count"], 8)
        self.assertEqual(response.data["price__min"], 2)
        self.assertEqual(response.data["price__max"], 50)
        self.assertEqual(response.data["price__avg"], Decimal("22.75"))
        self.assertEqual(response.data["proof__count"], 2)  # distinct
        self.assertEqual(
            response.data["last_30_days"],
            {
                "price__count": 3,
                "price__min": 10,
                "price__max": 50,
                "price__avg": 30,
                "proof__count": 2,
            },
        )
        url = self.url + "?price_is_discounted=False"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price__count"], 7)
        self.assertEqual(response.data["price__avg"], Decimal("23.86"))
        url = self.url + f"?price_is_discounted=false&product_code={self.product.code}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price__count"], 2)
        self.assertEqual(response.data["price__avg"], Decimal(27.5))
        self.assertEqual(response.data["proof__count"], 0)
        self.assertEqual(response.data["last_30_days"]["price__count"], 0)

    def test_price_stats_filter_by_country(self):
        # FR: 3 prices, 2 distinct proofs, 2 prices in the last 30 days
        url = self.url + "?location__osm_address_country_code=FR"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price__count"], 3)
        self.assertEqual(response.data["price__min"], 10)
        self.assertEqual(response.data["price__max"], 30)
        self.assertEqual(response.data["price__avg"], 20)
        self.assertEqual(response.data["proof__count"], 2)
        self.assertEqual(
            response.data["last_30_days"],
            {
                "price__count": 2,
                "price__min": 10,
                "price__max": 30,
                "price__avg": 20,
                "proof__count": 2,
            },
        )
        # IT: 1 price
        url = self.url + "?location__osm_address_country_code=IT"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price__count"], 1)
        self.assertEqual(response.data["price__avg"], 50)
        self.assertEqual(response.data["proof__count"], 1)
        self.assertEqual(response.data["last_30_days"]["price__count"], 1)
        # combined with other filters
        url = self.url + "?location__osm_address_country_code=FR&price__gte=20"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price__count"], 2)
        self.assertEqual(response.data["last_30_days"]["price__count"], 1)
        # unknown country: empty result
        url = self.url + "?location__osm_address_country_code=XX"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            {
                "price__count": 0,
                "price__min": None,
                "price__max": None,
                "price__avg": None,
                "proof__count": 0,
                "last_30_days": {
                    "price__count": 0,
                    "price__min": None,
                    "price__max": None,
                    "price__avg": None,
                    "proof__count": 0,
                },
            },
        )


class PriceHistoryApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.price = PriceFactory(
            **PRICE_8001505005707, owner=cls.user_session_1.user.user_id
        )
        cls.url = reverse("api:prices-history", args=[cls.price.id])

    def test_price_history_unknown(self):
        url = reverse("api:prices-history", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["detail"], "No Price matches the given query.")

    def test_price_history(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["history_type"], "+")
        self.assertEqual(response.data[0]["changes"], [])


class PriceFlagApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.price = PriceFactory(
            **PRICE_8001505005707, owner=cls.user_session_1.user.user_id
        )
        cls.url = reverse("api:prices-flag", args=[cls.price.id])

    def test_price_flag_authentication_errors(self):
        # anonymous
        response = self.client.post(self.url, {"reason": FlagReason.OTHER})
        self.assertEqual(response.status_code, 403)
        # wrong token
        response = self.client.post(
            self.url,
            {"reason": FlagReason.OTHER},
            headers={"Authorization": f"Bearer {self.user_session_1.token}X"},
        )
        self.assertEqual(response.status_code, 403)

    def test_price_flag_ok_if_owner(self):
        response = self.client.post(
            self.url,
            {
                "reason": FlagReason.OTHER,
                "comment": "This price is spam",
            },
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["object_id"], self.price.id)
        self.assertEqual(response.data["content_type"], "PRICE")
        self.assertEqual(response.data["reason"], FlagReason.OTHER)
        self.assertEqual(response.data["comment"], "This price is spam")
        self.assertEqual(response.data["status"], FlagStatus.OPEN)
        self.assertEqual(response.data["owner"], self.user_session_1.user.user_id)

    def test_price_flag_ok_if_moderator(self):
        # set user as moderator
        self.user_session_2.user.is_moderator = True
        self.user_session_2.user.save()
        # authenticated as moderator
        response = self.client.post(
            self.url,
            {
                "reason": FlagReason.OTHER,
                "comment": "This price is spam",
            },
            headers={"Authorization": f"Bearer {self.user_session_2.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["object_id"], self.price.id)
        self.assertEqual(response.data["owner"], self.user_session_2.user.user_id)

    def test_price_flag_ok_if_not_owner_nor_moderator(self):
        response = self.client.post(
            self.url,
            {
                "reason": FlagReason.OTHER,
                "comment": "This price is spam",
            },
            headers={"Authorization": f"Bearer {self.user_session_2.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["object_id"], self.price.id)
        self.assertEqual(response.data["owner"], self.user_session_2.user.user_id)
