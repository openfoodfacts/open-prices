import datetime

from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from freezegun import freeze_time
from rest_framework.test import APITestCase

from open_prices.locations.factories import LocationFactory
from open_prices.locations.models import Location
from open_prices.prices.factories import PriceFactory
from open_prices.prices.models import Price
from open_prices.proofs.factories import ProofFactory
from open_prices.proofs.models import Proof
from open_prices.stats.models import TotalStats
from open_prices.users.factories import UserFactory
from open_prices.users.models import User


class StatsTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:stats")

    def test_get_total_stats(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json().keys()), len(TotalStats.COUNT_FIELDS) + 1)


@freeze_time("2026-12-21 12:00:00")  # fixtures & requests on the same day
class TodayStatsTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:stats-today")
        # today: 2 prices, 1 proof (+ 1 draft), 1 location & 1 user with prices
        # (+ 1 location & 1 user without prices)
        price_today_1 = PriceFactory()
        price_today_2 = PriceFactory()
        PriceFactory()
        proof_today = ProofFactory()
        ProofFactory()
        ProofFactory(draft=True)
        location_today = LocationFactory(price_count=1)
        location_today_without_price = LocationFactory(price_count=0)
        LocationFactory(price_count=1)
        user_today = UserFactory(price_count=1)
        user_today_without_price = UserFactory(price_count=0)
        UserFactory(price_count=1)
        # everything else: 3 days ago
        three_days_ago = timezone.now() - datetime.timedelta(days=3)
        Price.objects.exclude(id__in=[price_today_1.id, price_today_2.id]).update(
            created=three_days_ago
        )
        Proof.all_objects.exclude(draft=True).exclude(id=proof_today.id).update(
            created=three_days_ago
        )
        Location.objects.exclude(
            id__in=[location_today.id, location_today_without_price.id]
        ).update(created=three_days_ago)
        User.objects.exclude(
            user_id__in=[user_today.user_id, user_today_without_price.user_id]
        ).update(created=three_days_ago)

    def setUp(self):
        cache.clear()

    def test_get_today_stats(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["price_count"], 2)
        self.assertEqual(data["proof_count"], 1)
        self.assertEqual(data["location_with_price_count"], 1)
        self.assertEqual(data["user_with_price_count"], 1)
        # default: start of the current UTC day
        self.assertEqual(data["created__gte"], "2026-12-21T00:00:00Z")

    def test_get_today_stats_created__gte(self):
        created__gte = timezone.now() - datetime.timedelta(hours=23)
        response = self.client.get(self.url, {"created__gte": created__gte.isoformat()})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["price_count"], 2)
        self.assertEqual(data["user_with_price_count"], 1)
        self.assertEqual(
            datetime.datetime.fromisoformat(data["created__gte"]), created__gte
        )

    def test_get_today_stats_created__gte_25_hour_day(self):
        # DST end: local midnight can be up to 25 hours ago
        created__gte = timezone.now() - datetime.timedelta(hours=24, minutes=30)
        response = self.client.get(self.url, {"created__gte": created__gte.isoformat()})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["price_count"], 2)

    def test_get_today_stats_created__gte_rounded(self):
        for created__gte, created__gte_rounded in [
            ("2026-12-21T07:07:23Z", "2026-12-21T07:00:00Z"),
            ("2026-12-21T07:59:59.999Z", "2026-12-21T07:45:00Z"),
            # Nepal (UTC+05:45) midnight: unchanged, in UTC
            ("2026-12-21T00:00:00+05:45", "2026-12-20T18:15:00Z"),
        ]:
            with self.subTest(created__gte=created__gte):
                response = self.client.get(self.url, {"created__gte": created__gte})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["created__gte"], created__gte_rounded)

    def test_get_today_stats_created__gte_invalid(self):
        now = timezone.now()
        for created__gte in [
            "not-a-date",
            (now - datetime.timedelta(hours=26)).isoformat(),  # not today
            (now - datetime.timedelta(hours=47)).isoformat(),
            (now + datetime.timedelta(hours=1)).isoformat(),  # in the future
        ]:
            with self.subTest(created__gte=created__gte):
                response = self.client.get(self.url, {"created__gte": created__gte})
                self.assertEqual(response.status_code, 400)
                self.assertIn("created__gte", response.json())
