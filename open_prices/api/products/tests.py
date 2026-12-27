from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from open_prices.prices.factories import PriceFactory
from open_prices.products.factories import ProductFactory
from open_prices.users.factories import SessionFactory

PRODUCT_8001505005707 = {
    "code": "8001505005707",
    "product_name": "Nocciolata",
    "categories_tags": ["en:breakfasts", "en:spreads"],
    "labels_tags": ["en:no-gluten", "en:organic"],
    "brands_tags": ["rigoni-di-asiago"],
    "price_count": 15,
    "source": "off",
}


class ProductListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:products-list")
        ProductFactory(price_count=15)
        ProductFactory(price_count=0)
        ProductFactory(price_count=50)

    def test_product_list(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertIn("id", response.data["items"][0])


class ProductListPaginationApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:products-list")
        ProductFactory(price_count=15)
        ProductFactory(price_count=0)
        ProductFactory(price_count=50)

    def test_product_list_size(self):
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


class ProductListOrderApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:products-list")
        cls.product_1 = ProductFactory(price_count=15)
        cls.product_2 = ProductFactory(price_count=0)
        cls.product_3 = ProductFactory(price_count=50)

    def test_product_list_default_order_by_id(self):
        response = self.client.get(self.url)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["items"][0]["id"], self.product_1.id)

    def test_product_list_order_by(self):
        url = self.url + "?order_by=-price_count"
        response = self.client.get(url)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["items"][0]["price_count"], 50)
        self.assertEqual(response.data["items"][0]["id"], self.product_3.id)


class ProductListFilterApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:products-list")
        ProductFactory(**PRODUCT_8001505005707)
        ProductFactory(
            code="0022314010100", product_name="Chestnut spread 100 g", price_count=0
        )
        ProductFactory(
            code="8000215204219", product_name="Vitariz Rice Drink", price_count=50
        )

    def test_product_list_filter_by_code(self):
        url = self.url + "?code=8001505005707"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["code"], "8001505005707")
        # code__in
        url = self.url + "?code__in=8001505005707,8000215204219"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        url = self.url + "?code__in=8001505005707,0000000000000"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        url = self.url + "?code__in=8001505005707,%208000215204219"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        url = self.url + "?code__in=8001505005707,%00"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)

    def test_product_list_filter_by_product_name(self):
        url = self.url + "?product_name__like=rice"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["product_name"], "Vitariz Rice Drink"
        )

    def test_product_list_filter_by_tags(self):
        # categories_tags
        url = self.url + "?categories_tags__contains=en:breakfasts"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["categories_tags"],
            ["en:breakfasts", "en:spreads"],
        )
        # labels_tags
        url = self.url + "?labels_tags__contains=en:no-gluten"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["labels_tags"], ["en:no-gluten", "en:organic"]
        )
        # brands_tags
        url = self.url + "?brands_tags__contains=rigoni-di-asiago"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["brands_tags"], ["rigoni-di-asiago"])

    def test_product_list_filter_by_price_count(self):
        # exact price_count
        url = self.url + "?price_count=15"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["price_count"], 15)
        # lte / gte
        url = self.url + "?price_count__gte=20"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["price_count"], 50)
        url = self.url + "?price_count__lte=20"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(response.data["items"][0]["price_count"], 15)

    def test_product_list_filter_by_source(self):
        # exact
        url = self.url + "?source=off"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # isnull True / False
        url = self.url + "?source__isnull=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        url = self.url + "?source__isnull=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)


class ProductDetailApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.product = ProductFactory(**PRODUCT_8001505005707)
        cls.url = reverse("api:products-detail", args=[cls.product.id])

    def test_product_detail_unknown(self):
        url = reverse("api:products-detail", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["detail"], "No Product matches the given query.")

    def test_product_detail(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.product.id)

    def test_product_detail_by_code_unknown(self):
        url = reverse("api:products-get-by-code", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["detail"], "No Product matches the given query.")

    def test_product_detail_by_code(self):
        url = reverse("api:products-get-by-code", args=[self.product.code])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.product.id)
        # with normalization
        ProductFactory(code="0123456789100")
        url = reverse("api:products-get-by-code", args=["123456789100"])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["code"], "0123456789100")


class ProductCreateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.url = reverse("api:products-list")
        cls.data = {"code": "8001505005707", "product_name": "Nocciolata"}

    def test_product_create_not_allowed(self):
        # anonymous
        response = self.client.post(
            self.url, self.data, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)  # 405 ?
        # authenticated
        response = self.client.post(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 405)


class ProductUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.product = ProductFactory(**PRODUCT_8001505005707)
        cls.url = reverse("api:products-detail", args=[cls.product.id])
        cls.data = {"product_name": "Nutella"}

    def test_product_update_not_allowed(self):
        # anonymous
        response = self.client.patch(
            self.url, self.data, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)  # 405 ?
        # authenticated
        response = self.client.patch(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 405)


class ProductDeleteApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.product = ProductFactory(**PRODUCT_8001505005707)
        cls.url = reverse("api:products-detail", args=[cls.product.id])

    def test_product_delete_not_allowed(self):
        # anonymous
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 403)  # 405 ?
        # authenticated
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session.token}"}
        )
        self.assertEqual(response.status_code, 405)


class ProductOffCreateOrUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.product = ProductFactory(**PRODUCT_8001505005707)
        cls.url = reverse(
            "api:products-create-or-update-in-off", args=[cls.product.code]
        )

    def test_product_off_create_or_update(self):
        # anonymous
        response = self.client.post(self.url, {}, content_type="application/json")
        self.assertEqual(response.status_code, 403)
        # authenticated
        # response = self.client.post(
        #     self.url,
        #     {},
        #     headers={"Authorization": f"Bearer {self.user_session.token}"},
        #     content_type="application/json",
        # )
        # self.assertEqual(response.status_code, 200)

    def test_product_off_create_or_update_invalid_language_code(self):
        for language_code in ["ach", "", True]:
            with self.subTest(language_code=language_code):
                response = self.client.patch(
                    self.url,
                    {"product_language_code": language_code},
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("product_language_code", response.data)

    def test_product_off_create_or_update_invalid_payload(self):
        for data, field in [
            ({"flavor": "unknown"}, "flavor"),
            ({"update_params": "unknown"}, "update_params"),
        ]:
            with self.subTest(data=data):
                response = self.client.patch(
                    self.url,
                    data,
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)


class ProductLastPriceApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.product_with_prices = ProductFactory(code="8001505005707")
        cls.product_without_prices = ProductFactory(code="3017620422003")
        cls.older_price = PriceFactory(
            product=cls.product_with_prices,
            product_code=cls.product_with_prices.code,
            price=2.50,
            currency="EUR",
            date="2025-01-01",
        )
        cls.latest_price = PriceFactory(
            product=cls.product_with_prices,
            product_code=cls.product_with_prices.code,
            price=3.25,
            currency="EUR",
            date="2025-02-01",
        )
        cls.duplicate_newer_price = PriceFactory(
            product=cls.product_with_prices,
            product_code=cls.product_with_prices.code,
            price=9.99,
            currency="EUR",
            date="2025-03-01",
            duplicate_of=cls.latest_price,
        )

    def test_product_list_includes_last_price(self):
        response = self.client.get(reverse("api:products-list"))
        self.assertEqual(response.status_code, 200)
        items_by_id = {item["id"]: item for item in response.data["items"]}
        self.assertEqual(
            items_by_id[self.product_with_prices.id]["last_price"]["id"],
            self.latest_price.id,
        )
        self.assertEqual(
            items_by_id[self.product_with_prices.id]["last_price"]["price"],
            3.25,
        )
        self.assertIsNone(items_by_id[self.product_without_prices.id]["last_price"])

    def test_product_detail_and_get_by_code_include_last_price(self):
        detail_response = self.client.get(
            reverse("api:products-detail", args=[self.product_with_prices.id])
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.data["last_price"]["id"], self.latest_price.id)

        by_code_response = self.client.get(
            reverse("api:products-get-by-code", args=[self.product_with_prices.code])
        )
        self.assertEqual(by_code_response.status_code, 200)
        self.assertEqual(
            by_code_response.data["last_price"]["id"], self.latest_price.id
        )

        no_price_response = self.client.get(
            reverse("api:products-get-by-code", args=[self.product_without_prices.code])
        )
        self.assertEqual(no_price_response.status_code, 200)
        self.assertIsNone(no_price_response.data["last_price"])


class ProductOffUploadImageApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.product = ProductFactory(**PRODUCT_8001505005707)
        cls.url = reverse("api:products-upload-image-in-off", args=[cls.product.code])

    def test_product_off_upload_image(self):
        # anonymous
        response = self.client.post(self.url, {}, content_type="application/json")
        self.assertEqual(response.status_code, 403)
        # authenticated
        # response = self.client.post(
        #     self.url,
        #     {},
        #     headers={"Authorization": f"Bearer {self.user_session.token}"},
        #     content_type="application/json",
        # )
        # self.assertEqual(response.status_code, 200)

    @patch(
        "open_prices.api.products.views.upload_product_image_in_off",
        return_value={"status": "ok"},
    )
    def test_product_off_upload_image_large_payload(self, mock_upload):
        large_payload = {"image_data_base64": "a" * (3 * 1024 * 1024)}
        response = self.client.patch(
            self.url,
            large_payload,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        mock_upload.assert_called_once()
        self.assertEqual(
            mock_upload.call_args.kwargs["image_data_base64"],
            large_payload["image_data_base64"],
        )

    def test_product_off_upload_image_invalid_language_code(self):
        for language_code in ["ach", "", True]:
            with self.subTest(language_code=language_code):
                response = self.client.patch(
                    self.url,
                    {"product_language_code": language_code},
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("product_language_code", response.data)

    def test_product_off_upload_image_invalid_payload(self):
        for data, field in [
            ({"flavor": "unknown", "image_data_base64": "data"}, "flavor"),
            ({}, "image_data_base64"),
        ]:
            with self.subTest(data=data):
                response = self.client.patch(
                    self.url,
                    data,
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)


class ProductLastPriceApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.product_with_prices = ProductFactory(code="8001505005707")
        cls.product_without_prices = ProductFactory(code="3017620422003")
        cls.older_price = PriceFactory(
            product=cls.product_with_prices,
            product_code=cls.product_with_prices.code,
            price=2.50,
            currency="EUR",
            date="2025-01-01",
        )
        cls.latest_price = PriceFactory(
            product=cls.product_with_prices,
            product_code=cls.product_with_prices.code,
            price=3.25,
            currency="EUR",
            date="2025-02-01",
        )
        cls.duplicate_newer_price = PriceFactory(
            product=cls.product_with_prices,
            product_code=cls.product_with_prices.code,
            price=9.99,
            currency="EUR",
            date="2025-03-01",
            duplicate_of=cls.latest_price,
        )

    def test_product_list_includes_last_price(self):
        response = self.client.get(reverse("api:products-list"))
        self.assertEqual(response.status_code, 200)
        items_by_id = {item["id"]: item for item in response.data["items"]}
        self.assertEqual(
            items_by_id[self.product_with_prices.id]["last_price"]["id"],
            self.latest_price.id,
        )
        self.assertEqual(
            items_by_id[self.product_with_prices.id]["last_price"]["price"],
            3.25,
        )
        self.assertIsNone(items_by_id[self.product_without_prices.id]["last_price"])

    def test_product_detail_and_get_by_code_include_last_price(self):
        detail_response = self.client.get(
            reverse("api:products-detail", args=[self.product_with_prices.id])
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.data["last_price"]["id"], self.latest_price.id)

        by_code_response = self.client.get(
            reverse("api:products-get-by-code", args=[self.product_with_prices.code])
        )
        self.assertEqual(by_code_response.status_code, 200)
        self.assertEqual(
            by_code_response.data["last_price"]["id"], self.latest_price.id
        )

        no_price_response = self.client.get(
            reverse("api:products-get-by-code", args=[self.product_without_prices.code])
        )
        self.assertEqual(no_price_response.status_code, 200)
        self.assertIsNone(no_price_response.data["last_price"])
