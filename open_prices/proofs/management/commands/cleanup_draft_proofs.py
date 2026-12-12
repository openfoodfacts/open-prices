from django.core.management.base import BaseCommand

from open_prices.proofs.models import Proof


class Command(BaseCommand):
    help = "Delete the draft proofs older than 1 hour."

    def handle(self, *args, **options) -> str:  # type: ignore
        deleted_count, _ = Proof.all_objects.draft_to_delete().delete()
        # returned: printed, and stored as the task result when run by Django Q
        return f"Deleted {deleted_count} draft proofs"
