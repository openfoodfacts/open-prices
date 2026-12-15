import base64
from unittest import mock

from django.core.cache import cache
from django.db.models.signals import post_save
from django.test import TestCase
from django.urls import reverse
from factory.django import mute_signals
from rest_framework.throttling import AnonRateThrottle

from open_prices.api.prices.views import PriceViewSet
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


class ThrottlingTest(TestCase):
    """
    Throttling is disabled in tests (see DEFAULT_THROTTLE_CLASSES in settings),
    so we enable it here on the Price list endpoint.
    """

    ANON_RATE = 15  # see DEFAULT_THROTTLE_RATES in settings

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:prices-list")
        cls.user_session = SessionFactory()

    def setUp(self):
        cache.clear()  # throttle counters are stored in the cache
        self.addCleanup(cache.clear)
        patcher = mock.patch.object(
            PriceViewSet, "throttle_classes", [AnonRateThrottle]
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def get_with_ip(self, ip):
        # scaleway-proxy sets the client IP, the app nginx appends its own
        return self.client.get(
            self.url, headers={"X-Forwarded-For": f"{ip}, 172.19.0.1"}
        )

    def test_anonymous_get_is_throttled(self):
        for _ in range(self.ANON_RATE):
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 429)

    def test_throttle_per_client_ip(self):
        for _ in range(self.ANON_RATE):
            self.assertEqual(self.get_with_ip("1.1.1.1").status_code, 200)
        self.assertEqual(self.get_with_ip("1.1.1.1").status_code, 429)
        # another client IP has its own counter
        self.assertEqual(self.get_with_ip("2.2.2.2").status_code, 200)
        # a spoofed X-Forwarded-For value is ignored (the proxies append theirs)
        response = self.client.get(
            self.url, headers={"X-Forwarded-For": "3.3.3.3, 1.1.1.1, 172.19.0.1"}
        )
        self.assertEqual(response.status_code, 429)

    def test_authenticated_write_is_not_throttled(self):
        for _ in range(self.ANON_RATE + 1):
            self.client.get(self.url)
        # same IP, over the anonymous limit: the authenticated POST still goes through
        # (400 because of the empty payload, but not 429)
        response = self.client.post(
            self.url,
            {},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
