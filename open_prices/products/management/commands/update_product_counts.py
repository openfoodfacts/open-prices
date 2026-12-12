from django.core.management.base import BaseCommand

from open_prices.products.models import Product


class Command(BaseCommand):
    help = "Update the Product count fields (only the products with changed counts)."

    def handle(self, *args, **options) -> str:  # type: ignore
        updated_count = Product.update_task()
        # returned: printed, and stored as the task result when run by Django Q
        return f"{updated_count} products updated"
