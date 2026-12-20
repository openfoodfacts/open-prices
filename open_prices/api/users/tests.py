import datetime

from django.test import TestCase
from django.urls import reverse

from open_prices.badges.factories import BadgeFactory
from open_prices.badges.models import Badge
from open_prices.users.factories import SessionFactory, UserFactory
from open_prices.users.models import User


class UserListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:users-list")
        UserFactory(user_id="dan", price_count=15)
        UserFactory(user_id="alice", price_count=0)
        UserFactory(user_id="bob", price_count=50)

    def test_user_list(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 2)  # only users with prices
        self.assertEqual(len(response.data["items"]), 2)
        self.assertNotIn("id", response.data["items"][0])
        for field_name in User.SERIALIZED_FIELDS:
            self.assertIn(field_name, response.data["items"][0])


class UserListOrderApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:users-list")
        cls.user_1 = UserFactory(user_id="dan", price_count=15)
        cls.user_2 = UserFactory(user_id="alice", price_count=0)
        cls.user_3 = UserFactory(
            user_id="bob",
            price_count=50,
            location_count=5,
            product_count=25,
            proof_count=10,
        )

    def test_user_list_default_order_by_user_id(self):
        response = self.client.get(self.url)
        self.assertEqual(response.data["total"], 2)  # only users with prices
        self.assertEqual(len(response.data["items"]), 2)
        self.assertEqual(response.data["items"][0]["user_id"], self.user_3.user_id)

    def test_user_list_order_by_price_count(self):
        url = self.url + "?order_by=-price_count"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)  # only users with prices
        self.assertEqual(response.data["items"][0]["price_count"], 50)
        self.assertEqual(response.data["items"][0]["user_id"], self.user_3.user_id)

    def test_user_list_order_by_location_count(self):
        url = self.url + "?order_by=-location_count"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)  # only users with prices
        self.assertEqual(response.data["items"][0]["location_count"], 5)
        self.assertEqual(response.data["items"][0]["user_id"], self.user_3.user_id)

    def test_user_list_order_by_product_count(self):
        url = self.url + "?order_by=-product_count"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)  # only users with prices
        self.assertEqual(response.data["items"][0]["product_count"], 25)
        self.assertEqual(response.data["items"][0]["user_id"], self.user_3.user_id)

    def test_user_list_order_by_proof_count(self):
        url = self.url + "?order_by=-proof_count"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)  # only users with prices
        self.assertEqual(response.data["items"][0]["proof_count"], 10)
        self.assertEqual(response.data["items"][0]["user_id"], self.user_3.user_id)


class UserListFilterApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:users-list")
        cls.user_1 = UserFactory(price_count=15)
        cls.user_2 = UserFactory(price_count=0)
        cls.user_3 = UserFactory(price_count=50)

    def test_user_list_filter_by_price_count(self):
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
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["price_count"], 15)

    def test_user_list_filter_by_created(self):
        User.objects.filter(user_id=self.user_1.user_id).update(
            created=datetime.datetime(2024, 1, 1, tzinfo=datetime.UTC)
        )
        for created in ["2025-01-01", "2025-01-01T00:00:00Z"]:
            with self.subTest(created=created):
                # created__gte (only users with prices)
                url = self.url + f"?created__gte={created}"
                response = self.client.get(url)
                self.assertEqual(response.data["total"], 1)
                self.assertEqual(
                    response.data["items"][0]["user_id"], self.user_3.user_id
                )
                # created__lte
                url = self.url + f"?created__lte={created}"
                response = self.client.get(url)
                self.assertEqual(response.data["total"], 1)
                self.assertEqual(
                    response.data["items"][0]["user_id"], self.user_1.user_id
                )


class UserDetailApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.url = reverse("api:users-detail", args=[cls.user_session_1.user.user_id])

    def test_user_detail_unknown(self):
        # anonymous
        url = reverse("api:users-detail", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        # authenticated
        response = self.client.get(
            url, headers={"Authorization": f"Bearer {self.user_session_1.token}"}
        )
        self.assertEqual(response.status_code, 404)

    def test_user_detail(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        # authenticated, but not owner
        response = self.client.get(
            self.url, headers={"Authorization": f"Bearer {self.user_session_2.token}"}
        )
        self.assertEqual(response.status_code, 200)
        # authenticated and owner
        response = self.client.get(
            self.url, headers={"Authorization": f"Bearer {self.user_session_1.token}"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user_id"], self.user_session_1.user.user_id)


class UserBadgeListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = UserFactory(price_count=15)
        cls.badge = BadgeFactory(metric="price_count", threshold=10)
        cls.url = reverse("api:users-badges", args=[cls.user.user_id])

    def test_user_unknown(self):
        url = reverse("api:users-badges", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_user_badges_list(self):
        # Update user badges and count
        Badge.update_task()
        self.user.refresh_from_db()
        user_badge = self.user.user_badges.first()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items"][0]["id"], user_badge.id)
        self.assertEqual(response.data["items"][0]["badge"]["id"], self.badge.id)
        self.assertEqual(response.data["items"][0]["user"], self.user.user_id)
        self.assertIn("achieved_at", response.data["items"][0])

    def test_user_badges_list_empty(self):
        # Make the user not meet the threshold for the badge
        self.user.price_count = 5
        self.user.save()

        # Update user badges and count
        Badge.update_task()
        self.user.refresh_from_db()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["items"]), 0)

    def test_user_badges_list_only_returns_achieved_badges(self):
        # Create a badge that the user has not achieved
        BadgeFactory(metric="price_count", threshold=20)

        # Update user badges and count
        Badge.update_task()
        self.user.refresh_from_db()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items"][0]["badge"]["id"], self.badge.id)

    def test_user_badges_list_pagination(self):
        # Create additional badges that the user has achieved
        BadgeFactory.create_batch(15, metric="price_count", threshold=5)

        # Update user badges and count
        Badge.update_task()
        self.user.refresh_from_db()

        url = self.url + "?size=1"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1 + 15)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["pages"], 16)

        url = self.url + "?size=1&page=2"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1 + 15)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["page"], 2)
        self.assertEqual(response.data["pages"], 16)


class UserBadgeCreateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = UserFactory(price_count=15)
        cls.badge = BadgeFactory(metric="price_count", threshold=10)
        cls.url = reverse("api:users-badges", args=[cls.user.user_id])

    def test_cannot_create_user_badge(self):
        response = self.client.post(self.url, data={"badge": self.badge.id})

        self.assertEqual(response.status_code, 405)
