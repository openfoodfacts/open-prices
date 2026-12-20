from django.core.management.base import BaseCommand

from open_prices.challenges.models import Challenge


class Command(BaseCommand):
    help = "Update the challenges: categories_full, labels_full, price/proof tags & stats (completed challenges are frozen after a delay)."

    def handle(self, *args, **options) -> str:  # type: ignore
        updated_count = Challenge.update_task()
        # returned: printed, and stored as the task result when run by Django Q
        return f"{updated_count} challenges updated"
