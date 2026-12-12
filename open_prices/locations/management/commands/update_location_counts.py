from django.core.management.base import BaseCommand

from open_prices.locations.models import Location


class Command(BaseCommand):
    help = "Update the Location count fields (only the locations with changed counts)."

    def handle(self, *args, **options) -> str:  # type: ignore
        updated_count = Location.update_task()
        # returned: printed, and stored as the task result when run by Django Q
        return f"{updated_count} locations updated"
