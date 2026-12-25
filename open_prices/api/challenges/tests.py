from django.test import TestCase
from django.urls import reverse
from freezegun import freeze_time

from open_prices.challenges import constants as challenge_constants
from open_prices.challenges.factories import ChallengeFactory
from open_prices.challenges.models import Challenge
from open_prices.locations.factories import LocationFactory


class ChallengeListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:challenges-list")
        cls.challenge_1 = ChallengeFactory()
        cls.challenge_2 = ChallengeFactory()

    def test_challenge_list(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(len(response.data["items"]), 2)
        # extra fields: status, tag
        self.assertIn("status", response.data["items"][0])
        self.assertIn("tag", response.data["items"][0])
        # big fields excluded
        self.assertNotIn("categories_full", response.data["items"][0])
        self.assertNotIn("labels_full", response.data["items"][0])

    def test_challenge_list_query_count(self):
        location_1 = LocationFactory()
        location_2 = LocationFactory()
        ChallengeFactory(locations=[location_1, location_2])
        ChallengeFactory(locations=[location_1])
        # count + challenges + locations (prefetched): no query per challenge
        with self.assertNumQueries(3):
            response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 4)
        self.assertEqual(
            sorted(len(challenge["locations"]) for challenge in response.data["items"]),
            [0, 0, 1, 2],
        )


class ChallengeListPaginationApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:challenges-list")
        ChallengeFactory()
        ChallengeFactory()
        ChallengeFactory()

    def test_challenge_list_size(self):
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


class ChallengeListOrderApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:challenges-list")
        cls.challenge_1 = ChallengeFactory()
        cls.challenge_2 = ChallengeFactory()

    def test_challenge_list_default_order_by_id(self):
        response = self.client.get(self.url)
        self.assertEqual(len(response.data["items"]), 2)
        self.assertEqual(response.data["items"][0]["id"], self.challenge_1.id)

    def test_challenge_list_order_by(self):
        url = self.url + "?order_by=-id"
        response = self.client.get(url)
        self.assertEqual(len(response.data["items"]), 2)
        self.assertEqual(response.data["items"][0]["id"], self.challenge_2.id)


class ChallengeListFilterApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:challenges-list")
        cls.challenge_draft_upcoming = ChallengeFactory(
            is_published=False, start_date="2025-01-20", end_date="2025-02-20"
        )
        cls.challenge_ongoing = ChallengeFactory(
            is_published=True, start_date="2024-12-30", end_date="2025-01-30"
        )
        cls.challenge_completed = ChallengeFactory(
            is_published=True, start_date="2024-06-30", end_date="2024-07-30"
        )

    def test_challenge_list_without_filter(self):
        self.assertEqual(Challenge.objects.count(), 3)
        response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 3)

    def test_challenge_list_filter_by_id(self):
        response = self.client.get(self.url + "?id=" + str(self.challenge_ongoing.id))
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["id"], self.challenge_ongoing.id)

    def test_challenge_list_filter_by_start_date(self):
        response = self.client.get(self.url + "?start_date__gte=" + "2025-01-01")
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["id"], self.challenge_draft_upcoming.id
        )

    def test_challenge_list_filter_by_end_date(self):
        response = self.client.get(self.url + "?end_date__lt=" + "2025-01-01")
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["id"], self.challenge_completed.id)

    def test_challenge_list_filter_by_is_published(self):
        response = self.client.get(self.url + "?is_published=true")
        self.assertEqual(response.data["total"], 2)
        response = self.client.get(self.url + "?is_published=false")
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["id"], self.challenge_draft_upcoming.id
        )

    @freeze_time("2025-01-01")
    def test_challenge_list_filter_by_status(self):
        response = self.client.get(self.url)
        response = self.client.get(
            self.url + f"?status={challenge_constants.CHALLENGE_STATUS_DRAFT}"
        )
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["id"], self.challenge_draft_upcoming.id
        )
        response = self.client.get(
            self.url + f"?status={challenge_constants.CHALLENGE_STATUS_UPCOMING}"
        )
        self.assertEqual(response.data["total"], 0)
        # change the challenge_draft_upcoming to challenge_upcoming
        self.challenge_draft_upcoming.is_published = True
        self.challenge_draft_upcoming.save()
        response = self.client.get(
            self.url + f"?status={challenge_constants.CHALLENGE_STATUS_UPCOMING}"
        )
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["id"], self.challenge_draft_upcoming.id
        )
        response = self.client.get(
            self.url + f"?status={challenge_constants.CHALLENGE_STATUS_ONGOING}"
        )  # noqa
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["id"], self.challenge_ongoing.id)  # noqa
        response = self.client.get(
            self.url + f"?status={challenge_constants.CHALLENGE_STATUS_COMPLETED}"
        )  # noqa
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["id"], self.challenge_completed.id)  # noqa


class ChallengeDetailApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.challenge = ChallengeFactory()
        cls.url = reverse("api:challenges-detail", args=[cls.challenge.id])

    def test_challenge_detail_unknown(self):
        url = reverse("api:challenges-detail", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.data["detail"], "No Challenge matches the given query."
        )

    def test_challenge_detail(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.challenge.id)
        # big fields included
        self.assertIn("categories_full", response.data)
        self.assertIn("labels_full", response.data)


class ChallengeUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.challenge = ChallengeFactory()
        cls.url = reverse("api:challenges-detail", args=[cls.challenge.id])

    def test_cannot_update_challenge(self):
        response = self.client.put(self.url, data={"name": "Updated Challenge Name"})
        self.assertEqual(response.status_code, 405)


class ChallengeDeleteApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.challenge = ChallengeFactory()
        cls.url = reverse("api:challenges-detail", args=[cls.challenge.id])

    def test_cannot_delete_challenge(self):
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 405)
