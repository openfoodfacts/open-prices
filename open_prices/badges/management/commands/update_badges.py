from django.core.management.base import BaseCommand

from open_prices.badges.models import Badge
from open_prices.users.models import User


class Command(BaseCommand):
    help = "Give the badges to the users (based on their counts), then update the Badge & User badge counts."

    def handle(self, *args, **options) -> str:  # type: ignore
        given_count = Badge.update_task()
        User.update_badge_count_task()
        # returned: printed, and stored as the task result when run by Django Q
        return f"{given_count} badges given"
