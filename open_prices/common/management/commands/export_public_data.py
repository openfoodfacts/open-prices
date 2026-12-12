from django.core.management.base import BaseCommand

from open_prices.common.export_data import export_public_data


class Command(BaseCommand):
    help = "Export the public data (locations, proofs, prices, products) as JSONL files to the data directory."

    def handle(self, *args, **options) -> str:  # type: ignore
        row_counts = export_public_data()
        # returned: printed, and stored as the task result when run by Django Q
        return "Exported: " + ", ".join(
            f"{row_count} {table_name}" for table_name, row_count in row_counts.items()
        )
