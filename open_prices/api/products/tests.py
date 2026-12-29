from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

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

    @patch("open_prices.common.openfoodfacts.API")
    def test_product_off_create_or_update_allowed_fields(self, mock_api):
        mock_update = mock_api.return_value.product.update
        mock_update.return_value = {"status": 1}
        response = self.client.patch(
            self.url,
            {
                "update_params": {
                    "product_name": "Test product",
                    "brands": "Brand A,Brand B",
                    "quantity": "500 g",
                    "categories": "en:pastas",
                    "stores": None,  # null: not sent
                    "countries": "fr,be",
                    "lang": "fr",
                }
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        mock_update.assert_called_once_with(
            {
                "product_name": "Test product",
                "brands": "Brand A,Brand B",
                "quantity": "500 g",
                "categories": "en:pastas",
                "countries": "en:france,en:belgium",
                "lang": "fr",
                "code": self.product.code,
                "comment": f"[Open Prices, user: {self.user_session.user.user_id}]",
            }
        )

    @patch("open_prices.common.openfoodfacts.API")
    def test_product_off_create_or_update_unknown_field(self, mock_api):
        # a JSON-serializable result: a MagicMock would be serialized endlessly
        # by DRF if the request ever reached the OFF client
        mock_api.return_value.product.update.return_value = {"status": 1}
        for update_params in [
            {"code": "3017620422003"},
            {"comment": "not me"},
            {"product_name": "ok", "ingredients_text_fr": "eau"},
            {"product_code": "8001505005707", "flavor": "off"},
        ]:
            with self.subTest(update_params=update_params):
                response = self.client.patch(
                    self.url,
                    {"update_params": update_params},
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("update_params", response.data)
        mock_api.return_value.product.update.assert_not_called()

    @patch("open_prices.common.openfoodfacts.API")
    def test_product_off_create_or_update_invalid_payload(self, mock_api):
        # never call OFF, and keep a JSON-serializable result (not a MagicMock)
        mock_api.return_value.product.update.return_value = {"status": 1}
        for data, field in [
            ({"flavor": "unknown"}, "flavor"),
            ({"update_params": "unknown"}, "update_params"),
            ({"update_params": {"brands": ["Brand A", "Brand B"]}}, "update_params"),
            ({"update_params": {"quantity": {"value": 500}}}, "update_params"),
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
        mock_api.return_value.product.update.assert_not_called()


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
