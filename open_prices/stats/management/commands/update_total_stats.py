from django.core.management.base import BaseCommand

from open_prices.stats.models import TotalStats


class Command(BaseCommand):
    help = "Update the TotalStats counts."

    def handle(self, *args, **options) -> str:  # type: ignore
        TotalStats.update_task()
        total_stats = TotalStats.get_solo()
        # returned: printed, and stored as the task result when run by Django Q
        return (
            f"Total stats updated: {total_stats.price_count} prices, "
            f"{total_stats.product_count} products, "
            f"{total_stats.location_count} locations, "
            f"{total_stats.proof_count} proofs, "
            f"{total_stats.user_count} users"
        )
