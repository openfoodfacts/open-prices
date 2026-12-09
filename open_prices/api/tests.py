import base64
import os
from unittest.mock import patch

from django.conf import settings
from django.db.models.signals import post_save
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from factory.django import mute_signals

from config.settings import get_cors_settings
from open_prices.prices.factories import PriceFactory
from open_prices.users.factories import SessionFactory


class StatusTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:status")
        cls.user_session = SessionFactory()

    def test_get_status(self):
        for HEADERS_OK in [
            {},
            {"Authorization": f"Bearer {self.user_session.token}"},
            {"Authorization": f"Bearer {self.user_session.token}X"},
            {"Authorization": f"Basic {base64.b64encode(b'username:password')}"},
        ]:
            with self.subTest(HEADERS_OK=HEADERS_OK):
                response = self.client.get(self.url, headers=HEADERS_OK)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"status": "running"})


class PaginationTest(TestCase):
    """
    There are already *PaginationApiTest in the different API test files.
    Here we add more tests for our custom pagination class.
    We'll run these tests on the Price list endpoint.
    """

    @classmethod
    def setUpTestData(cls):
        with mute_signals(post_save):
            PriceFactory.create_batch(1000)
        cls.url = reverse("api:prices-list")

    def test_pagination_size(self):
        # default
        response = self.client.get(self.url)
        for pagination_key in ["items", "page", "pages", "size", "total"]:
            with self.subTest(pagination_key=pagination_key):
                self.assertIn(pagination_key, response.data)
        self.assertEqual(response.data["total"], 1000)
        self.assertEqual(len(response.data["items"]), 10)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 100)
        self.assertEqual(response.data["size"], 10)  # default
        # size=150
        url = self.url + "?size=150"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1000)
        self.assertEqual(len(response.data["items"]), 100)  # max to 100
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 10)
        self.assertEqual(response.data["size"], 100)  # max to 100
        # size=1
        url = self.url + "?size=1"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1000)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 1000)
        self.assertEqual(response.data["size"], 1)

    def test_pagination_page_number(self):
        # size=1 & page=1
        url = self.url + "?size=1&page=1"
        response = self.client.get(url)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 1000)
        # size=1 & page=500
        url = self.url + "?size=1&page=500"
        response = self.client.get(url)
        self.assertEqual(response.data["page"], 500)
        self.assertEqual(response.data["pages"], 1000)
        # size=1 & page=501
        url = self.url + "?size=1&page=501"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)  # max page is 500
        self.assertIn("Maximum page reached", response.json()["detail"])
        # size=10 & page=1 (default)
        response = self.client.get(self.url)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 100)
        # size=10 & page=1
        url = self.url + "?page=1"
        response = self.client.get(url)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 100)
        # size=10 & page=2
        url = self.url + "?page=2"
        response = self.client.get(url)
        self.assertEqual(response.data["page"], 2)
        self.assertEqual(response.data["pages"], 100)
        # size=10 & page=100
        url = self.url + "?page=100"
        response = self.client.get(url)
        self.assertEqual(response.data["page"], 100)
        self.assertEqual(response.data["pages"], 100)
        # size=10 & page=101
        url = self.url + "?page=101"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)  # last page is 100
        # size=100 & page=1
        url = self.url + "?size=100&page=1"
        response = self.client.get(url)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 10)
        # size=100 & page=10
        url = self.url + "?size=100&page=10"
        response = self.client.get(url)
        self.assertEqual(response.data["page"], 10)
        self.assertEqual(response.data["pages"], 10)
        # size=100 & page=11
        url = self.url + "?size=100&page=11"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)  # last page is 10
        # page=last
        url = self.url + "?page=last"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)  # last page string is disabled
        self.assertIn("Invalid page", response.json()["detail"])
        # page=0
        url = self.url + "?page=0"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 400)  # invalid page number
        self.assertIn("Invalid page", response.json()["detail"])


class CorsTest(SimpleTestCase):
    def test_settings_disallow_wildcard_with_credentials(self):
        self.assertFalse(
            settings.CORS_ALLOW_ALL_ORIGINS and settings.CORS_ALLOW_CREDENTIALS
        )
        if not settings.DEBUG:
            self.assertFalse(settings.CORS_ALLOW_ALL_ORIGINS)

    def test_get_cors_settings_production_guards(self):
        # Empty env in production fails closed: no wildcard origins
        with patch.dict(os.environ, {}, clear=True):
            allow_all, allowed, allow_creds = get_cors_settings(debug=False)
            self.assertFalse(allow_all)
            self.assertEqual(allowed, [])
            self.assertTrue(allow_creds)

        # CORS_ALLOW_ALL_ORIGINS=True is ignored outside DEBUG mode
        with patch.dict(
            os.environ,
            {"CORS_ALLOW_ALL_ORIGINS": "True", "CORS_ALLOW_CREDENTIALS": "True"},
            clear=True,
        ):
            allow_all, allowed, allow_creds = get_cors_settings(debug=False)
            self.assertFalse(allow_all)
            self.assertEqual(allowed, [])
            self.assertTrue(allow_creds)

        # Explicit allowlist strips whitespace and skips empty items
        with patch.dict(
            os.environ,
            {
                "CORS_ALLOWED_ORIGINS": (
                    "https://prices.openfoodfacts.org, "
                    "https://openfoodfacts-explorer.vercel.app, "
                ),
            },
            clear=True,
        ):
            allow_all, allowed, allow_creds = get_cors_settings(debug=False)
            self.assertFalse(allow_all)
            self.assertEqual(
                allowed,
                [
                    "https://prices.openfoodfacts.org",
                    "https://openfoodfacts-explorer.vercel.app",
                ],
            )
            self.assertTrue(allow_creds)

    def test_get_cors_settings_debug_mode(self):
        # Default DEBUG mode allows explicit local dev origins with credentials
        with patch.dict(os.environ, {}, clear=True):
            allow_all, allowed, allow_creds = get_cors_settings(debug=True)
            self.assertFalse(allow_all)
            self.assertEqual(
                allowed,
                [
                    "http://localhost:5173",
                    "http://127.0.0.1:5173",
                    "http://localhost:8000",
                    "http://127.0.0.1:8000",
                ],
            )
            self.assertTrue(allow_creds)

        # Enabling CORS_ALLOW_ALL_ORIGINS in DEBUG disables credentials
        with patch.dict(
            os.environ,
            {"CORS_ALLOW_ALL_ORIGINS": "True", "CORS_ALLOW_CREDENTIALS": "True"},
            clear=True,
        ):
            allow_all, _, allow_creds = get_cors_settings(debug=True)
            self.assertTrue(allow_all)
            self.assertFalse(allow_creds)

    def test_cors_middleware_headers(self):
        url = reverse("api:status")
        trusted_origin = "https://prices.openfoodfacts.org"
        untrusted_origin = "https://evil.example"

        with override_settings(
            CORS_ALLOW_ALL_ORIGINS=False,
            CORS_ALLOWED_ORIGINS=[trusted_origin],
            CORS_ALLOW_CREDENTIALS=True,
        ):
            allowed_response = self.client.get(url, headers={"Origin": trusted_origin})
            self.assertEqual(allowed_response.status_code, 200)
            self.assertEqual(
                allowed_response["Access-Control-Allow-Origin"], trusted_origin
            )
            self.assertEqual(
                allowed_response["Access-Control-Allow-Credentials"], "true"
            )

            preflight_response = self.client.options(
                url,
                headers={
                    "Origin": trusted_origin,
                    "Access-Control-Request-Method": "POST",
                },
            )
            self.assertEqual(preflight_response.status_code, 200)
            self.assertEqual(
                preflight_response["Access-Control-Allow-Origin"], trusted_origin
            )
            self.assertEqual(
                preflight_response["Access-Control-Allow-Credentials"], "true"
            )

            blocked_response = self.client.get(
                url, headers={"Origin": untrusted_origin}
            )
            self.assertEqual(blocked_response.status_code, 200)
            self.assertNotIn("Access-Control-Allow-Origin", blocked_response)
            self.assertNotIn("Access-Control-Allow-Credentials", blocked_response)

        with override_settings(
            CORS_ALLOW_ALL_ORIGINS=False,
            CORS_ALLOWED_ORIGINS=[],
            CORS_ALLOW_CREDENTIALS=True,
        ):
            empty_allowlist_response = self.client.get(
                url, headers={"Origin": untrusted_origin}
            )
            self.assertEqual(empty_allowlist_response.status_code, 200)
            self.assertNotIn("Access-Control-Allow-Origin", empty_allowlist_response)
            self.assertNotIn(
                "Access-Control-Allow-Credentials", empty_allowlist_response
            )
