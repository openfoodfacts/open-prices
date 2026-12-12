from django.core.management.base import BaseCommand

from open_prices.moderation import rules as moderation_rules


class Command(BaseCommand):
    help = """
    Remove the products (and their prices) with a long or invalid barcode,
    unknown to Open Food Facts (see open_prices/moderation/rules.py).
    """

    def handle(self, *args, **options) -> str:  # type: ignore
        long_product_count, long_price_count = (
            moderation_rules.cleanup_products_with_long_barcodes()
        )
        invalid_product_count, invalid_price_count = (
            moderation_rules.cleanup_products_with_invalid_barcodes()
        )
        # returned: printed, and stored as the task result when run by Django Q
        return (
            f"Long barcodes: {long_product_count} products & {long_price_count} prices deleted. "
            f"Invalid barcodes: {invalid_product_count} products & {invalid_price_count} prices deleted"
        )
