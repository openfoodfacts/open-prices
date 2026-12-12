from django.core.management.base import BaseCommand

from open_prices.proofs.models import Proof


class Command(BaseCommand):
    help = """
    Proofs uploaded via the (old) mobile app lack location/date/currency fields.
    Fill these fields using the proof's prices.
    """

    def handle(self, *args, **options) -> str:  # type: ignore
        fixed_count = sum(
            proof.set_missing_fields_from_prices()
            for proof in Proof.objects.with_stats().filter(
                price_count_annotated__gte=1, location=None
            )
        )
        # returned: printed, and stored as the task result when run by Django Q
        return f"{fixed_count} proofs fixed"
