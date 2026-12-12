from django.core.management.base import BaseCommand

from open_prices.moderation.rules import create_flags_from_price_outliers
from open_prices.prices.models import PriceStatistics5y


class Command(BaseCommand):
    help = """
    Create a flag for each price outlier, among the prices created the day before.
    Then refresh the `price_statistics_5y` materialized view.
    """

    def handle(self, *args, **options) -> str:  # type: ignore
        self.stdout.write("Creating flags from price outliers...")
        created_count = create_flags_from_price_outliers()
        self.stdout.write("Refreshing the materialized view...")
        PriceStatistics5y.refresh_materialized_view()
        # returned: printed, and stored as the task result when run by Django Q
        return f"{created_count} flags created, materialized view refreshed"
