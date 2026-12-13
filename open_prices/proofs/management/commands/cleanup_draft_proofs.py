from django.core.management.base import BaseCommand

from open_prices.proofs.models import Proof


class Command(BaseCommand):
    help = "Delete the draft proofs older than 1 hour."

    def handle(self, *args, **options) -> str:  # type: ignore
        # the total count also includes the related rows (e.g. ProofPrediction)
        _, deleted_count_per_model = Proof.all_objects.draft_to_delete().delete()
        deleted_count = deleted_count_per_model.get(Proof._meta.label, 0)
        # returned: printed, and stored as the task result when run by Django Q
        return f"Deleted {deleted_count} draft proofs"
