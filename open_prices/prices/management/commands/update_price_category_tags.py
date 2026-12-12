from django.core.management.base import BaseCommand

from open_prices.prices.models import Price


class Command(BaseCommand):
    help = "Update the Price category_tag to the current canonical taxonomy id (in case it was renamed upstream)."

    def handle(self, *args, **options) -> str:  # type: ignore
        updated_count = Price.update_task()
        # returned: printed, and stored as the task result when run by Django Q
        return f"{updated_count} prices updated"
