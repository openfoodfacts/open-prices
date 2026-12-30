import datetime
import gzip
import json
from decimal import Decimal
from unittest.mock import MagicMock, patch

import jwt
import requests
from django.conf import settings
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from freezegun import freeze_time
from openfoodfacts import Flavor
from rest_framework.test import APIRequestFactory

from open_prices.common import history
from open_prices.common import openfoodfacts as common_openfoodfacts
from open_prices.common.authentication import (
    decode_keycloak_token,
    get_token_from_cookie,
    get_token_from_header,
    has_token_from_cookie_or_header,
)
from open_prices.common.middleware import custom_exception_handler
from open_prices.common.utils import (
    is_date_in_future,
    is_float,
    match_decimal_with_float,
    truncate_decimal,
    url_add_missing_https,
    url_keep_only_domain,
)
from open_prices.products.factories import ProductFactory
from open_prices.products.models import Product
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.factories import ProofFactory
from open_prices.proofs.models import Proof
from open_prices.users.factories import SessionFactory

PRICE_8001505005707 = {
    "product_code": "8001505005707",
    "price": 15,
    "currency": "EUR",
    "date": "2024-01-01",
}


class AuthenticationTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        cls.user_session = SessionFactory()

    def test_get_token_from_cookie(self):
        # wrong format & wrong token
        request = APIRequestFactory().get(self.url)
        request.COOKIES["Test"] = "Test"
        self.assertEqual(get_token_from_cookie(request), None)
        # wrong format & valid token
        request = APIRequestFactory().get(self.url)
        request.COOKIES["Test"] = self.user_session.token
        self.assertEqual(get_token_from_cookie(request), None)
        # valid format & wrong token
        request = APIRequestFactory().get(self.url)
        request.COOKIES[settings.SESSION_COOKIE_NAME] = "Test"
        self.assertEqual(get_token_from_cookie(request), "Test")
        # valid format & valid token
        request = APIRequestFactory().get(self.url)
        request.COOKIES[settings.SESSION_COOKIE_NAME] = self.user_session.token
        self.assertEqual(get_token_from_cookie(request), self.user_session.token)

    def test_get_token_from_header(self):
        # wrong format & wrong token
        request = APIRequestFactory().get(
            self.url,
            headers={"Authorization": "Test"},
        )
        self.assertEqual(get_token_from_header(request), None)
        # wrong format & valid token
        request = APIRequestFactory().get(
            self.url,
            headers={"Authorization": f"{self.user_session.token}"},  # "Bearer" missing
        )
        self.assertEqual(get_token_from_header(request), None)
        # valid format & wrong token
        request = APIRequestFactory().get(
            self.url,
            headers={"Authorization": "Bearer Test"},
        )
        self.assertEqual(get_token_from_header(request), "Test")
        # valid format & valid token
        request = APIRequestFactory().get(
            self.url,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(get_token_from_header(request), self.user_session.token)
        # token is case-insensitive
        request = APIRequestFactory().get(
            self.url,
            headers={"Authorization": f"beAreR {self.user_session.token}"},
        )
        self.assertEqual(get_token_from_header(request), self.user_session.token)

    def test_has_token_from_cookie_or_header(self):
        # no token
        request = APIRequestFactory().get(self.url)
        self.assertFalse(has_token_from_cookie_or_header(request))
        # token in cookie
        request = APIRequestFactory().get(self.url)
        request.COOKIES[settings.SESSION_COOKIE_NAME] = "Test"
        self.assertTrue(has_token_from_cookie_or_header(request))
        # token in header
        request = APIRequestFactory().get(
            self.url, headers={"Authorization": "Bearer Test"}
        )
        self.assertTrue(has_token_from_cookie_or_header(request))

    def test_decode_keycloak_token_handles_jwt_errors(self):
        oidc_config = {
            "id_token_signing_alg_values_supported": ["RS256"],
            "issuer": "https://auth.example.com",
            "jwks_uri": "https://auth.example.com/certs",
        }
        for jwt_error in [
            jwt.ExpiredSignatureError("expired"),
            jwt.InvalidSignatureError("bad sig"),
            jwt.InvalidAudienceError("bad aud"),
            jwt.InvalidIssuerError("bad iss"),
        ]:
            with (
                self.subTest(jwt_error=type(jwt_error).__name__),
                patch(
                    "open_prices.common.authentication.cache.get",
                    return_value=oidc_config,
                ),
                patch("open_prices.common.authentication.jwt.PyJWKClient"),
                patch(
                    "open_prices.common.authentication.jwt.decode",
                    side_effect=jwt_error,
                ),
            ):
                self.assertIsNone(decode_keycloak_token("fake.jwt.token"))


class OpenFoodFactsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        pass

    @patch("open_prices.common.openfoodfacts.API")
    def test_create_or_update_product_in_off_code_and_comment_not_overridden(
        self, mock_api
    ):
        update_params = {
            "product_name": "Test product",
            "countries": "fr",
            "code": "3017620422003",
            "comment": "not me",
        }
        common_openfoodfacts.create_or_update_product_in_off(
            "8001505005707", owner="user", update_params=update_params
        )
        mock_api.return_value.product.update.assert_called_once_with(
            {
                "product_name": "Test product",
                "countries": "en:france",
                "code": "8001505005707",
                "comment": "[Open Prices, user: user]",
            }
        )
        # the update_params passed are not modified
        self.assertEqual(update_params["countries"], "fr")

    def test_barcode_is_valid(self):
        for BARCODE_OK in ["8001505005707"]:
            self.assertTrue(common_openfoodfacts.barcode_is_valid(BARCODE_OK))
        for BARCODE_NOT_OK in [
            "",
            " ",
            "a",
            "1234",
            "377247/3560071227302/480",
            "632461L236",
        ]:
            self.assertFalse(common_openfoodfacts.barcode_is_valid(BARCODE_NOT_OK))

    def test_barcode_fix_short_codes_from_usa(self):
        for BARCODE_TUPLE in [
            ("9948252990", "0099482529901"),  # 10 digits (proof_id 49190)
            ("71627004002", "0716270040027"),  # 11 digits (proof_id 48443)
            ("471058718081", "4710587180816"),  # 12 digits (proof_id 48849)
            ("2006050050833", "2006050050833"),  # 13 digits valid
            ("S123456789", "S123456789"),  # non-numeric barcode should return as-is
        ]:
            with self.subTest(BARCODE_TUPLE=BARCODE_TUPLE):
                self.assertEqual(
                    common_openfoodfacts.barcode_fix_short_codes_from_usa(
                        BARCODE_TUPLE[0]
                    ),
                    BARCODE_TUPLE[1],
                )

    def test_normalize_language_code(self):
        for language_code, expected_result in [
            ("fr", "fr"),
            ("FR", "fr"),
            ("nl_BE", "nl"),
            ("pt-BR", "pt"),
            ("ach", None),
            ("", None),
            (None, None),
        ]:
            with self.subTest(language_code=language_code):
                self.assertEqual(
                    common_openfoodfacts.normalize_language_code(language_code),
                    expected_result,
                )

    def test_get_smoothie_app_version(self):
        for source, expected_result in [
            (None, (None, None)),
            ("", (None, None)),
            ("Open Prices Web App - /proofs/add/single", (None, None)),
            ("API", (None, None)),
            (
                "Smoothie - OpenFoodFacts (4.20.0+1478) (android+U1TLS34.115-16-1-7-4)",
                (4, 20),
            ),
            ("Smoothie - OpenFoodFacts (4.20.1+1481) (android+2025070800)", (4, 20)),
            (
                "Smoothie - OpenFoodFacts (4.21.0+1500) (ios+Version 18.5 (Build 22F76))",
                (4, 21),
            ),
        ]:
            result = common_openfoodfacts.get_smoothie_app_version(source)
            self.assertEqual(result, expected_result)

    def test_is_smoothie_app_version_4_20(self):
        for source, expected_result in [
            (None, False),
            ("", False),
            ("Open Prices Web App - /proofs/add/single", False),
            ("API", False),
            (
                "Smoothie - OpenFoodFacts (4.20.0+1478) (android+U1TLS34.115-16-1-7-4)",
                True,
            ),
            ("Smoothie - OpenFoodFacts (4.20.1+1481) (android+2025070800)", True),
            (
                "Smoothie - OpenFoodFacts (4.21.0+1500) (ios+Version 18.5 (Build 22F76))",
                False,
            ),
        ]:
            result = common_openfoodfacts.is_smoothie_app_version_4_20(source)
            self.assertEqual(result, expected_result)

    def test_is_smoothie_app_version_leq_4_20(self):
        for source, expected_result in [
            (None, False),
            ("", False),
            ("Open Prices Web App - /proofs/add/single", False),
            ("API", False),
            (
                "Smoothie - OpenFoodFacts (4.19.9+1450) (ios+Version 18.5 (Build 22F76))",
                True,
            ),
            (
                "Smoothie - OpenFoodFacts (4.20.0+1478) (android+U1TLS34.115-16-1-7-4)",
                True,
            ),
            ("Smoothie - OpenFoodFacts (4.20.1+1481) (android+2025070800)", True),
            (
                "Smoothie - OpenFoodFacts (4.21.0+1500) (ios+Version 18.5 (Build 22F76))",
                False,
            ),
        ]:
            result = common_openfoodfacts.is_smoothie_app_version_leq_4_20(source)
            self.assertEqual(result, expected_result)


class GenerateMainImageUrlTest(TestCase):
    CODE = "3017620422003"

    def generate(self, images, lang="fr"):
        return common_openfoodfacts.generate_main_image_url(self.CODE, images, lang)

    def test_legacy_images_schema(self):
        images = {"1": {}, "front_en": {"rev": "3"}, "front_fr": {"rev": "5"}}
        self.assertTrue(self.generate(images).endswith("/front_fr.5.400.jpg"))
        # no front image in the product language: another one
        self.assertTrue(
            self.generate(images, lang="de").endswith("/front_en.3.400.jpg")
        )
        self.assertIsNone(self.generate({"1": {}, "ingredients_fr": {"rev": "4"}}))

    def test_new_images_schema(self):
        # Product Opener schema 1002+ (openfoodfacts-server#11818)
        images = {
            "uploaded": {"1": {}, "2": {}},
            "selected": {
                "front": {
                    "en": {"imgid": "1", "rev": "3"},
                    "fr": {"imgid": "2", "rev": "5"},
                },
                "ingredients": {"fr": {"imgid": "2", "rev": "6"}},
            },
        }
        self.assertTrue(self.generate(images).endswith("/front_fr.5.400.jpg"))
        # no front image in the product language: another one
        self.assertTrue(
            self.generate(images, lang="de").endswith("/front_en.3.400.jpg")
        )
        # no front image
        self.assertIsNone(
            self.generate(
                {
                    "uploaded": {"1": {}},
                    "selected": {"ingredients": {"fr": {"rev": "6"}}},
                }
            )
        )
        self.assertIsNone(self.generate({"uploaded": {"1": {}}}))
        self.assertIsNone(self.generate({}))


class ImportProductDbTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.product_off = ProductFactory(
            code="3017620422003", source=Flavor.off, product_name="OFF product"
        )
        cls.product_opff = ProductFactory(
            code="8001505005707",
            source=Flavor.opff,
            product_name="OPFF product",
            creator=None,
        )

    def test_import_product_db_force_update(self):
        last_modified_t = int(
            datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC).timestamp()
        )
        dataset = [
            # existing product from another flavor: skipped
            {
                "code": "3017620422003",
                "product_type": "petfood",
                "product_name": "OPFF product with the OFF code",
                "last_modified_t": last_modified_t,
            },
            # existing product from the same flavor: updated
            {
                "code": "8001505005707",
                "product_type": "petfood",
                "product_name": "OPFF product",
                "creator": "open-prices",
                "last_modified_t": last_modified_t,
            },
            # stale copy of a product moved to another flavor: skipped
            {
                "code": "5449000000996",
                "product_type": "beauty",
                "product_name": "OBF product",
                "last_modified_t": last_modified_t,
            },
            # new product without product_type: created
            {
                "code": "3274080005003",
                "product_name": "New OPFF product",
                "last_modified_t": last_modified_t,
            },
        ]
        with patch.object(common_openfoodfacts, "ProductDataset", return_value=dataset):
            result = common_openfoodfacts.import_product_db(
                flavor=Flavor.opff, force_update=True
            )
        self.assertEqual(result, {"added": 1, "updated": 1})
        self.product_off.refresh_from_db()
        self.assertEqual(self.product_off.source, Flavor.off)
        self.assertEqual(self.product_off.product_name, "OFF product")
        self.product_opff.refresh_from_db()
        self.assertEqual(self.product_opff.creator, "open-prices")
        self.assertFalse(Product.objects.filter(code="5449000000996").exists())
        self.assertEqual(Product.objects.get(code="3274080005003").source, Flavor.opff)

    def test_import_product_db_not_modified_since_last_sync(self):
        last_synced = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)
        ProductFactory(
            code="3274080005003",
            source=Flavor.opff,
            source_last_synced=last_synced,
            product_name="Synced product",
        )
        ProductFactory(
            code="5449000000996",
            source=Flavor.opff,
            source_last_synced=last_synced,
            product_name="Old product",
            price_count=3,
        )
        dataset = [
            # not modified since the last sync: skipped
            {
                "code": "3274080005003",
                "product_name": "Synced product (new name)",
                "last_modified_t": int(last_synced.timestamp()),
            },
            # modified since the last sync: updated (other fields kept)
            {
                "code": "5449000000996",
                "product_name": "Modified product",
                "last_modified_t": int(
                    (last_synced + datetime.timedelta(days=1)).timestamp()
                ),
            },
        ]
        with patch.object(common_openfoodfacts, "ProductDataset", return_value=dataset):
            common_openfoodfacts.import_product_db(flavor=Flavor.opff, batch_size=1)
        self.assertEqual(
            Product.objects.get(code="3274080005003").product_name, "Synced product"
        )
        product = Product.objects.get(code="5449000000996")
        self.assertEqual(product.product_name, "Modified product")
        self.assertEqual(product.price_count, 3)

    def test_import_product_db_stream(self):
        dataset = [
            {
                "code": "3274080005003",
                "product_type": "petfood",
                "product_name": "New OPFF product",
                "last_modified_t": int(
                    datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC).timestamp()
                ),
            },
        ]
        with (
            patch.object(common_openfoodfacts, "ProductDataset") as mock_dataset,
            patch.object(
                common_openfoodfacts, "StreamingProductDataset", return_value=dataset
            ) as mock_streaming_dataset,
        ):
            result = common_openfoodfacts.import_product_db(
                flavor=Flavor.opff, stream=True
            )
        mock_dataset.assert_not_called()
        mock_streaming_dataset.assert_called_once_with(
            flavor=Flavor.opff, obsolete=False
        )
        self.assertEqual(result, {"added": 1, "updated": 0})
        self.assertEqual(Product.objects.get(code="3274080005003").source, Flavor.opff)


def mock_dump_response(content: bytes, status_code: int = 206, fail_after=None):
    """A streamed HTTP response, that can drop the connection after N bytes"""
    response = MagicMock(status_code=status_code)
    response.__enter__.return_value = response

    def iter_content(chunk_size):
        sent = 0
        for i in range(0, len(content), 10):
            if fail_after is not None and sent >= fail_after:
                raise requests.ConnectionError("connection dropped")
            chunk = content[i : i + 10]
            sent += len(chunk)
            yield chunk

    response.iter_content.side_effect = iter_content
    return response


class StreamJsonlTest(TestCase):
    URL = "https://static.openfoodfacts.org/data/openfoodfacts-products.jsonl.gz"
    PRODUCTS = [{"code": str(i), "product_name": f"Product {i}"} for i in range(20)]

    def gzip_lines(self, products):
        return gzip.compress(
            "".join(json.dumps(product) + "\n" for product in products).encode()
        )

    def test_get_dump_url(self):
        self.assertEqual(common_openfoodfacts.get_dump_url(Flavor.off), self.URL)
        self.assertEqual(
            common_openfoodfacts.get_dump_url(Flavor.off, obsolete=True),
            "https://static.openfoodfacts.org/data/openfoodfacts-products_obsolete.jsonl.gz",
        )
        self.assertEqual(
            common_openfoodfacts.get_dump_url(Flavor.opff),
            "https://static.openpetfoodfacts.org/data/openpetfoodfacts-products.jsonl.gz",
        )

    def test_stream_jsonl(self):
        response = mock_dump_response(self.gzip_lines(self.PRODUCTS))
        with patch.object(
            common_openfoodfacts.http_session, "get", return_value=response
        ) as mock_get:
            products = list(common_openfoodfacts.stream_jsonl(self.URL))
        self.assertEqual(products, self.PRODUCTS)
        mock_get.assert_called_once()
        self.assertEqual(mock_get.call_args.kwargs["headers"], {"Range": "bytes=0-"})

    def test_stream_jsonl_multi_member_gzip(self):
        content = self.gzip_lines(self.PRODUCTS[:10]) + self.gzip_lines(
            self.PRODUCTS[10:]
        )
        response = mock_dump_response(content)
        with patch.object(
            common_openfoodfacts.http_session, "get", return_value=response
        ):
            products = list(common_openfoodfacts.stream_jsonl(self.URL))
        self.assertEqual(products, self.PRODUCTS)

    def test_stream_jsonl_resume_after_connection_dropped(self):
        content = self.gzip_lines(self.PRODUCTS)
        responses = [
            mock_dump_response(content, fail_after=50),
            mock_dump_response(content[50:]),
        ]
        with (
            patch.object(
                common_openfoodfacts.http_session, "get", side_effect=responses
            ) as mock_get,
            patch.object(common_openfoodfacts.time, "sleep"),
        ):
            products = list(common_openfoodfacts.stream_jsonl(self.URL))
        self.assertEqual(products, self.PRODUCTS)
        self.assertEqual(mock_get.call_count, 2)
        self.assertEqual(mock_get.call_args.kwargs["headers"], {"Range": "bytes=50-"})

    def test_stream_jsonl_max_retries(self):
        with (
            patch.object(
                common_openfoodfacts.http_session,
                "get",
                side_effect=requests.ConnectionError("down"),
            ) as mock_get,
            patch.object(common_openfoodfacts.time, "sleep"),
        ):
            with self.assertRaises(requests.ConnectionError):
                list(common_openfoodfacts.stream_jsonl(self.URL, max_retries=2))
        self.assertEqual(mock_get.call_count, 3)

    def test_stream_jsonl_unexpected_status(self):
        # e.g. 200: the server ignored the Range header (no resume possible)
        response = mock_dump_response(b"", status_code=200)
        with patch.object(
            common_openfoodfacts.http_session, "get", return_value=response
        ):
            with self.assertRaises(RuntimeError):
                list(common_openfoodfacts.stream_jsonl(self.URL))

    def test_streaming_product_dataset(self):
        dataset = common_openfoodfacts.StreamingProductDataset(
            flavor=Flavor.off, obsolete=True
        )
        self.assertEqual(
            dataset.url, common_openfoodfacts.get_dump_url(Flavor.off, obsolete=True)
        )
        with patch.object(
            common_openfoodfacts, "stream_jsonl", return_value=iter(self.PRODUCTS)
        ) as mock_stream_jsonl:
            self.assertEqual(list(dataset), self.PRODUCTS)
        mock_stream_jsonl.assert_called_once_with(dataset.url)


class CustomExceptionHandlerTest(TestCase):
    def test_django_validation_error(self):
        for exc, data in [
            (ValidationError({"type": ["invalid"]}), {"type": ["invalid"]}),
            (ValidationError("invalid"), {"detail": ["invalid"]}),
            (
                ValidationError(["invalid 1", "invalid 2"]),
                {"detail": ["invalid 1", "invalid 2"]},
            ),
        ]:
            with self.subTest(exc=exc):
                response = custom_exception_handler(exc, {})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.data, data)


class UtilsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        pass

    def test_is_float(self):
        for PRICE_OK in [0, 1.5, 10, "0", "1.5", "10.00"]:
            self.assertTrue(is_float(PRICE_OK))
        for PRICE_NOT_OK in ["", " ", "a", "1,5", "1.5.0"]:
            self.assertFalse(is_float(PRICE_NOT_OK))

    def test_truncate_decimal(self):
        # input: string
        self.assertEqual(truncate_decimal("0.1234567"), "0.1234567")
        self.assertEqual(truncate_decimal("0.123456789"), "0.1234567")
        self.assertEqual(
            truncate_decimal("0.123456789", max_decimal_places=9), "0.123456789"
        )
        # input: float
        self.assertEqual(truncate_decimal(0.123456789), Decimal("0.1234567"))
        # input: Decimal
        self.assertEqual(truncate_decimal(Decimal("0.123456789")), Decimal("0.1234567"))

    def test_match_decimal_with_float(self):
        self.assertTrue(match_decimal_with_float(Decimal("1"), 1))
        self.assertTrue(match_decimal_with_float(Decimal("1"), 1.0))
        self.assertTrue(match_decimal_with_float(Decimal("1.0"), 1))
        self.assertTrue(match_decimal_with_float(Decimal("1.0"), 1.0))
        self.assertTrue(match_decimal_with_float(Decimal("1.0"), 1.00))

    def test_is_date_in_future(self):
        with freeze_time("2025-01-01 23:59:59"):  # just before midnight UTC
            self.assertFalse(is_date_in_future(datetime.date(2024, 12, 31)))
            self.assertFalse(is_date_in_future(datetime.date(2025, 1, 1)))
            self.assertFalse(is_date_in_future(datetime.date(2025, 1, 2)))
            self.assertTrue(is_date_in_future(datetime.date(2025, 1, 3)))

    def url_add_missing_https(self):
        self.assertEqual(
            url_add_missing_https("http://abc.hostname.com/somethings/anything/"),
            "http://abc.hostname.com/somethings/anything/",
        )
        self.assertEqual(
            url_add_missing_https("abc.hostname.com/somethings/anything/"),
            "https://abc.hostname.com/somethings/anything/",
        )

    def test_url_keep_only_domain(self):
        self.assertEqual(
            url_keep_only_domain("http://abc.hostname.com/somethings/anything/"),
            "http://abc.hostname.com",
        )
        self.assertEqual(
            url_keep_only_domain("https://abc.hostname.com/somethings/anything/"),
            "https://abc.hostname.com",
        )
        self.assertEqual(
            url_keep_only_domain("abc.hostname.com/somethings/anything/"),
            "https://abc.hostname.com",
        )
        self.assertEqual(
            url_keep_only_domain("abc.hostname.com/"),
            "https://abc.hostname.com",
        )
        self.assertEqual(
            url_keep_only_domain("abc.hostname.com"),
            "https://abc.hostname.com",
        )


class TaskSchedulesTest(TestCase):
    def test_sync_scheduled_commands(self):
        from django_q.models import Schedule

        from open_prices.common.scheduled_commands import (
            COMMAND_FUNC,
            get_scheduled_commands,
            sync_scheduled_commands,
        )

        Schedule.objects.all().delete()
        # former task (replaced by a command)
        Schedule.objects.create(
            name="update_badge_task",
            func="open_prices.common.tasks.update_badge_task",
            schedule_type=Schedule.CRON,
            cron="5 2 * * *",
        )
        # command with an outdated cron
        Schedule.objects.create(
            name="update_total_stats",
            func=COMMAND_FUNC,
            args="('update_total_stats',)",
            schedule_type=Schedule.CRON,
            cron="0 0 * * *",
        )
        # command with outdated args
        Schedule.objects.create(
            name="import_product_db_opf",
            func=COMMAND_FUNC,
            args="('import_product_db', '--flavor=opf', '--old-option')",
            schedule_type=Schedule.CRON,
            cron="20 15 * * *",
        )
        # command edited in the admin (wrong func & schedule type)
        Schedule.objects.create(
            name="update_badges",
            func="open_prices.common.tasks.update_badge_task",
            args="('update_badges',)",
            schedule_type=Schedule.ONCE,
            cron="5 2 * * *",
        )
        # removed command
        Schedule.objects.create(
            name="removed_command",
            func=COMMAND_FUNC,
            args="('removed_command',)",
            schedule_type=Schedule.CRON,
            cron="0 3 * * *",
        )
        # other schedules (e.g. created before the admin was read-only)
        Schedule.objects.create(
            name="other_task", func="other.module.task", schedule_type=Schedule.ONCE
        )
        Schedule.objects.create(
            name="admin_command",
            func="django.core.management.call_command",
            args="('remove_duplicate_prices', '--apply')",
            schedule_type=Schedule.ONCE,
        )

        with self.settings(ENABLE_IMPORT_OPF_DB_TASK=True):
            scheduled_commands = get_scheduled_commands()
            sync_scheduled_commands()

        self.assertFalse(Schedule.objects.filter(name="update_badge_task").exists())
        self.assertFalse(Schedule.objects.filter(name="removed_command").exists())
        self.assertFalse(Schedule.objects.filter(name="other_task").exists())
        self.assertFalse(Schedule.objects.filter(name="admin_command").exists())
        self.assertEqual(Schedule.objects.count(), len(scheduled_commands))
        self.assertIn("import_product_db_opf", scheduled_commands)
        for schedule_name, (schedule_cron, command_args) in scheduled_commands.items():
            command_schedule = Schedule.objects.get(name=schedule_name)
            self.assertEqual(command_schedule.func, COMMAND_FUNC)
            self.assertEqual(command_schedule.schedule_type, Schedule.CRON)
            self.assertEqual(command_schedule.cron, schedule_cron)
            self.assertEqual(command_schedule.args, str(tuple(command_args)))
        # running it again does not change anything
        next_runs = dict(Schedule.objects.values_list("name", "next_run"))
        with self.settings(ENABLE_IMPORT_OPF_DB_TASK=True):
            sync_scheduled_commands()
        self.assertEqual(
            dict(Schedule.objects.values_list("name", "next_run")), next_runs
        )

    def test_new_schedules_wait_for_their_cron(self):
        """New (or renamed) schedules are not run right away"""
        from django.utils import timezone
        from django_q.models import Schedule

        from open_prices.common.scheduled_commands import sync_scheduled_commands

        Schedule.objects.all().delete()
        with self.settings(ENABLE_IMPORT_OPF_DB_TASK=True):
            sync_scheduled_commands()
        command_schedule = Schedule.objects.get(name="import_product_db_opf")
        self.assertGreater(command_schedule.next_run, timezone.now())
        self.assertEqual(
            (command_schedule.next_run.hour, command_schedule.next_run.minute),
            (15, 20),
        )

    def test_import_product_db_schedules(self):
        """The import schedules depend on the ENABLE_IMPORT_*_DB_TASK settings"""
        from django_q.models import Schedule

        from open_prices.common.scheduled_commands import (
            get_scheduled_commands,
            sync_scheduled_commands,
        )

        IMPORT_SCHEDULES = [
            "import_product_db_obf",
            "import_product_db_opff",
            "import_product_db_opf",
            "import_product_db_off",
            "import_product_db_off_obsolete",
        ]
        with self.settings(
            ENABLE_IMPORT_OFF_DB_TASK=True,
            ENABLE_IMPORT_OBF_DB_TASK=True,
            ENABLE_IMPORT_OPFF_DB_TASK=True,
            ENABLE_IMPORT_OPF_DB_TASK=True,
        ):
            sync_scheduled_commands()
            self.assertEqual(
                get_scheduled_commands()["import_product_db_off_obsolete"][1],
                ["import_product_db", "--flavor=off", "--obsolete"],
            )
        for schedule_name in IMPORT_SCHEDULES:
            self.assertTrue(Schedule.objects.filter(name=schedule_name).exists())
        # disabled (e.g. in production): unscheduled
        with self.settings(
            ENABLE_IMPORT_OFF_DB_TASK=False,
            ENABLE_IMPORT_OBF_DB_TASK=True,
            ENABLE_IMPORT_OPFF_DB_TASK=False,
            ENABLE_IMPORT_OPF_DB_TASK=False,
        ):
            sync_scheduled_commands()
        self.assertEqual(
            list(
                Schedule.objects.filter(name__in=IMPORT_SCHEDULES).values_list(
                    "name", flat=True
                )
            ),
            ["import_product_db_obf"],
        )

    def test_command_schedule_runs_the_command(self):
        """Django Q's scheduler runs the command
        (the tests run with Q2_SYNC=True: tasks are run synchronously)"""
        from django.utils import timezone
        from django_q.models import Schedule, Success
        from django_q.scheduler import scheduler

        from open_prices.common.scheduled_commands import sync_scheduled_commands

        with self.settings(ENABLE_IMPORT_OPF_DB_TASK=True):
            sync_scheduled_commands()
        Schedule.objects.exclude(name="import_product_db_opf").update(repeats=0)
        Schedule.objects.filter(name="import_product_db_opf").update(
            next_run=timezone.now() - datetime.timedelta(minutes=1)
        )
        with patch(
            "open_prices.products.management.commands.import_product_db.import_product_db",
            return_value={"added": 1, "updated": 2},
        ) as mock_import_product_db:
            scheduler()
        mock_import_product_db.assert_called_once()
        self.assertEqual(mock_import_product_db.call_args.kwargs["flavor"], Flavor.opf)
        self.assertTrue(Success.objects.filter(group="import_product_db_opf").exists())

    def test_clean_duplicate_history_schedule(self):
        """The django-simple-history command runs with the scheduled options"""
        from django.core.management import call_command

        from open_prices.common.scheduled_commands import get_scheduled_commands

        _, command_args = get_scheduled_commands()["clean_duplicate_history"]
        call_command(*command_args)

    def test_matching_and_duplicates_schedules(self):
        """The weekly matching & duplicates commands only return a summary
        (--verbosity=0), stored as the task result"""
        from open_prices.common.scheduled_commands import (
            get_scheduled_commands,
            run_scheduled_command,
        )

        scheduled_commands = get_scheduled_commands()
        for schedule_name, summary_start in [
            ("remove_duplicate_prices", "Deleted "),
            ("match_price_tags_with_existing_prices", "Matched "),
            ("match_receipt_items_with_existing_prices", "Matched "),
        ]:
            with self.subTest(schedule_name=schedule_name):
                _, command_args = scheduled_commands[schedule_name]
                output = run_scheduled_command(*command_args).strip()
                self.assertTrue(output.startswith(summary_start))
                self.assertNotIn("\n", output)

    def test_command_schedule_stores_the_command_result(self):
        """The value returned by the command is stored as the task result"""
        from django.utils import timezone
        from django_q.models import Schedule, Success
        from django_q.scheduler import scheduler

        from open_prices.common.scheduled_commands import sync_scheduled_commands

        sync_scheduled_commands()
        Schedule.objects.exclude(name="update_total_stats").update(repeats=0)
        Schedule.objects.filter(name="update_total_stats").update(
            next_run=timezone.now() - datetime.timedelta(minutes=1)
        )
        scheduler()
        task = Success.objects.get(group="update_total_stats")
        self.assertTrue(task.result.startswith("Total stats updated: "))


class CountsTest(TestCase):
    def test_bulk_update_counts(self):
        from django.db.models import Value

        from open_prices.common.counts import bulk_update_counts
        from open_prices.products.factories import ProductFactory

        products = [ProductFactory(code=f"012345678910{i}") for i in range(3)]
        Product.objects.filter(id=products[0].id).update(price_count=5)
        queryset = Product.objects.annotate(price_count_annotated=Value(0))
        # batch_size=1: one batch per product
        self.assertEqual(bulk_update_counts(queryset, ["price_count"], batch_size=1), 1)
        products[0].refresh_from_db()
        self.assertEqual(products[0].price_count, 0)
        # nothing changed
        self.assertEqual(bulk_update_counts(queryset, ["price_count"], batch_size=2), 0)

    def test_sync_scheduled_commands_command(self):
        from django.core.management import call_command
        from django_q.models import Schedule

        from open_prices.common.scheduled_commands import (
            COMMAND_FUNC,
            get_scheduled_commands,
        )

        Schedule.objects.all().delete()
        with patch("builtins.print"):
            call_command("sync_scheduled_commands")
        self.assertEqual(
            set(Schedule.objects.values_list("name", flat=True)),
            set(get_scheduled_commands().keys()),
        )
        self.assertFalse(Schedule.objects.exclude(func=COMMAND_FUNC).exists())

    def test_import_does_not_sync(self):
        """The schedules are synced at deploy (make sync-scheduled-commands)"""
        import importlib

        from django_q.models import Schedule

        import open_prices.common.scheduled_commands

        Schedule.objects.all().delete()
        importlib.reload(open_prices.common.scheduled_commands)
        self.assertFalse(Schedule.objects.exists())


class ScheduleAdminTest(TestCase):
    """The Django Q schedules are read-only in the admin"""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from django_q.models import Schedule

        self.client.force_login(
            get_user_model().objects.create_superuser("admin", "admin@example.com")
        )
        self.schedule = Schedule.objects.create(
            name="update_total_stats",
            func="open_prices.common.scheduled_commands.run_scheduled_command",
            args="('update_total_stats',)",
            schedule_type=Schedule.CRON,
            cron="10 2 * * *",
        )

    def test_list_and_view(self):
        response = self.client.get(reverse("admin:django_q_schedule_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "update_total_stats")
        self.assertNotContains(response, reverse("admin:django_q_schedule_add"))
        response = self.client.get(
            reverse("admin:django_q_schedule_change", args=[self.schedule.id])
        )
        self.assertEqual(response.status_code, 200)  # view only

    def test_no_add_change_delete(self):
        from django_q.models import Schedule

        response = self.client.get(reverse("admin:django_q_schedule_add"))
        self.assertEqual(response.status_code, 403)
        response = self.client.post(
            reverse("admin:django_q_schedule_change", args=[self.schedule.id]),
            {"name": "update_total_stats", "cron": "0 0 * * *"},
        )
        self.assertEqual(response.status_code, 403)
        response = self.client.post(
            reverse("admin:django_q_schedule_delete", args=[self.schedule.id]),
            {"post": "yes"},
        )
        self.assertEqual(response.status_code, 403)
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.cron, "10 2 * * *")
        # bulk "delete selected" action: not available
        response = self.client.post(
            reverse("admin:django_q_schedule_changelist"),
            {
                "action": "delete_selected",
                "_selected_action": [self.schedule.id],
                "post": "yes",
            },
        )
        self.assertTrue(Schedule.objects.filter(id=self.schedule.id).exists())


class RunScheduledCommandTest(TestCase):
    def test_returns_the_command_output(self):
        from open_prices.common.scheduled_commands import run_scheduled_command

        with patch(
            "open_prices.moderation.rules.cleanup_products_with_long_barcodes",
            side_effect=lambda: print("long barcodes: done") or (1, 2),
        ):
            output = run_scheduled_command("cleanup_product_barcodes")
        # print() & the returned value
        self.assertIn("long barcodes: done", output)
        self.assertIn("Long barcodes: 1 products & 2 prices deleted", output)

    def test_keeps_the_output_when_the_command_fails(self):
        from open_prices.common.scheduled_commands import run_scheduled_command

        def fail():
            print("long barcodes: started")
            raise ValueError("boom")

        with patch(
            "open_prices.moderation.rules.cleanup_products_with_long_barcodes",
            side_effect=fail,
        ):
            with self.assertRaises(ValueError) as cm:
                run_scheduled_command("cleanup_product_barcodes")
        self.assertEqual(
            cm.exception.__notes__, ["Command output:\nlong barcodes: started\n"]
        )

    def test_truncate_output(self):
        from open_prices.common.scheduled_commands import (
            OUTPUT_MAX_LENGTH,
            truncate_output,
        )

        self.assertEqual(truncate_output("short"), "short")
        output = truncate_output("a" * OUTPUT_MAX_LENGTH + "THE END")
        self.assertTrue(output.endswith("THE END"))
        self.assertIn("[...]", output)


class RunCommandAdminTest(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        self.url = reverse("admin:django_q_schedule_run_command")
        self.superuser = get_user_model().objects.create_superuser(
            "admin", "admin@example.com"
        )
        self.client.force_login(self.superuser)

    def test_button_and_form(self):
        response = self.client.get(reverse("admin:django_q_schedule_changelist"))
        self.assertContains(response, self.url)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        choices = [
            value for value, _ in response.context["form"].fields["command"].choices
        ]
        self.assertIn("remove_duplicate_prices", choices)
        self.assertIn("update_total_stats", choices)
        self.assertNotIn("run_update_listener", choices)
        self.assertNotIn("import_product_db", choices)
        self.assertNotIn("sync_scheduled_commands", choices)
        self.assertNotIn("migrate", choices)  # only the project commands

    def test_superuser_only(self):
        from django.contrib.auth import get_user_model

        staff = get_user_model().objects.create_user("staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_run_command(self):
        """The tests run with Q2_SYNC=True: the task is run right away"""
        from django_q.models import Success

        response = self.client.post(self.url, {"command": "update_total_stats"})
        self.assertRedirects(
            response,
            reverse("admin:django_q_success_changelist") + "?q=update_total_stats",
            fetch_redirect_response=False,
        )
        task = Success.objects.get(group="update_total_stats")
        self.assertEqual(task.name, "manual: update_total_stats (admin)")
        self.assertTrue(task.result.startswith("Total stats updated: "))

    def test_run_command_with_options(self):
        from django_q.models import Success

        self.client.post(
            self.url, {"command": "remove_duplicate_prices", "options": "--apply"}
        )
        task = Success.objects.get(group="remove_duplicate_prices")
        self.assertEqual(task.args, ("remove_duplicate_prices", "--apply"))

    def test_invalid_options(self):
        from django_q.models import OrmQ, Success

        response = self.client.post(
            self.url, {"command": "remove_duplicate_prices", "options": "--aply"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid options: unrecognized arguments: --aply")
        self.assertFalse(Success.objects.exists())
        self.assertFalse(OrmQ.objects.exists())

    def test_help_option(self):
        from django_q.models import OrmQ, Success

        for options in ["--help", "--version"]:
            response = self.client.post(
                self.url, {"command": "remove_duplicate_prices", "options": options}
            )
            self.assertContains(
                response, "Invalid options: --help and --version are not supported"
            )
        self.assertFalse(Success.objects.exists())
        self.assertFalse(OrmQ.objects.exists())

    def test_long_username(self):
        from django.contrib.auth import get_user_model
        from django_q.models import Success

        superuser = get_user_model().objects.create_superuser("a" * 150)
        self.client.force_login(superuser)
        self.client.post(self.url, {"command": "update_total_stats"})
        task = Success.objects.get(group="update_total_stats")
        self.assertEqual(len(task.name), 100)


class CacheTest(TestCase):
    """The cache is stored in the database (shared by all the workers)"""

    def test_cache_stored_in_database(self):
        from django.core.cache import cache
        from django.db import connection

        cache.clear()
        cache.set("test_key", {"count": 42}, timeout=60)
        self.assertEqual(cache.get("test_key"), {"count": 42})
        with connection.cursor() as cursor:
            cursor.execute("SELECT cache_key FROM cache")
            self.assertEqual(cursor.fetchall(), [(":1:test_key",)])


class AddTagsWithHistoryTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof_1 = ProofFactory(type=proof_constants.TYPE_RECEIPT, tags=[])
        cls.proof_2 = ProofFactory(type=proof_constants.TYPE_RECEIPT, tags=["tag-1"])
        cls.proof_3 = ProofFactory(
            type=proof_constants.TYPE_RECEIPT, tags=["tag-1", "tag-2"]
        )

    def test_add_tags_with_history(self):
        history.add_tags_with_history(
            Proof.objects.all(), ["tag-1", "tag-2"], change_reason="test"
        )
        for proof in [self.proof_1, self.proof_2, self.proof_3]:
            proof.refresh_from_db()
            self.assertEqual(proof.tags, ["tag-1", "tag-2"])  # no duplicate
        # a history entry per changed proof
        history_qs = Proof.history.filter(history_change_reason="test")
        self.assertEqual(history_qs.count(), 2)
        # run again: no change, no new history entry
        history.add_tags_with_history(
            Proof.objects.all(), ["tag-1", "tag-2"], change_reason="test"
        )
        self.assertEqual(history_qs.count(), 2)

    def test_add_tags_with_history_changes_after_id_list(self):
        get_id_list_without_tags = history.get_id_list_without_tags

        def get_id_list_then_change_proofs(queryset, tag_list):
            id_list = get_id_list_without_tags(queryset, tag_list)
            # proof_1: tagged in the meantime (e.g. by another task)
            Proof.objects.filter(id=self.proof_1.id).update(tags=tag_list)
            # proof_2: not in the queryset anymore
            Proof.objects.filter(id=self.proof_2.id).update(
                type=proof_constants.TYPE_PRICE_TAG
            )
            return id_list

        with patch(
            "open_prices.common.history.get_id_list_without_tags",
            side_effect=get_id_list_then_change_proofs,
        ):
            history.add_tags_with_history(
                Proof.objects.filter(type=proof_constants.TYPE_RECEIPT),
                ["tag-1", "tag-2"],
                change_reason="test",
            )
        self.proof_1.refresh_from_db()
        self.proof_2.refresh_from_db()
        # the tags are not added twice, the proof not in the queryset is not tagged
        self.assertEqual(self.proof_1.tags, ["tag-1", "tag-2"])
        self.assertEqual(self.proof_2.tags, ["tag-1"])
        self.assertFalse(Proof.history.filter(history_change_reason="test").exists())
