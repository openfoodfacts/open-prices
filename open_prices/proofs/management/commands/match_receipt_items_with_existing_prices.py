from collections import Counter

from django.core.management.base import BaseCommand, CommandParser
from django.db.models import Exists, OuterRef, QuerySet

from open_prices.prices.models import Price
from open_prices.proofs.models import Proof, ReceiptItem
from open_prices.proofs.utils import match_proof_receipt_items_with_prices


def get_proof_queryset() -> QuerySet[Proof]:
    """
    RECEIPT proofs with at least 1 open receipt item (no status, no price)
    and at least 1 price not linked to a receipt item
    """
    return (
        Proof.objects.has_type_receipt()
        .filter(
            Exists(
                ReceiptItem.objects.filter(
                    proof_id=OuterRef("id"), status__isnull=True, price__isnull=True
                )
            ),
            Exists(
                Price.objects.filter(
                    proof_id=OuterRef("id"), receipt_items__isnull=True
                )
            ),
        )
        .order_by("id")
    )


class Command(BaseCommand):
    """
    For each RECEIPT proof with open receipt items & prices not linked to a receipt item,
    try to match them (see match_proof_receipt_items_with_prices)
    - receipt items already handled (status set, ex: deleted) are skipped
    - use --dry-run to only count the matches, without saving them
    - use --verbosity 2 to print each match
    """

    help = "Match receipt items with existing prices."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only count the matches, without saving them.",
        )

    def stats(self) -> None:
        self.stdout.write(
            f"ReceiptItem per status: {dict(Counter(ReceiptItem.objects.values_list('status', flat=True)))}"
        )
        self.stdout.write(
            f"RECEIPT proofs with open receipt items & unlinked prices: {get_proof_queryset().count()}"
        )

    def handle(self, *args, **options) -> None:  # type: ignore
        dry_run = options["dry_run"]
        verbose = options["verbosity"] >= 2

        self.stdout.write("=== Stats before ===")
        self.stats()

        self.stdout.write(
            f"=== Running matching script{' (dry run)' if dry_run else ''}..."
        )
        match_count = 0
        for index, proof in enumerate(get_proof_queryset().iterator()):
            matches = match_proof_receipt_items_with_prices(proof, dry_run=dry_run)
            match_count += len(matches)
            if verbose:
                for receipt_item, price in matches:
                    self.stdout.write(
                        f"Proof {proof.id}: ReceiptItem {receipt_item.id} -> Price {price.id}"
                    )
            if index % 500 == 0:
                self.stdout.write(f"Processed {index} proofs")
        self.stdout.write(f"Matches: {match_count}")

        self.stdout.write("=== Stats after ===")
        self.stats()
