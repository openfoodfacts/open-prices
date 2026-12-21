import datetime
import time
from collections import Counter

from django.core.management.base import BaseCommand, CommandParser
from django.db.models import Exists, OuterRef, QuerySet
from django.utils import timezone

from open_prices.prices.models import Price
from open_prices.proofs.models import PriceTag, Proof
from open_prices.proofs.utils import (
    PRICE_TAG_MATCH_TYPE_CATEGORY,
    PRICE_TAG_MATCH_TYPE_PRICE_ONLY,
    PRICE_TAG_MATCH_TYPE_PRODUCT,
    match_proof_price_tags_with_prices,
)

BATCH_SIZE = 500


def get_proof_queryset(days: int | None = None) -> QuerySet[Proof]:
    """
    PRICE_TAG proofs with at least 1 open price tag (no status, no price)
    and at least 1 price not linked to a price tag
    """
    proof_qs = (
        Proof.objects.has_type_price_tag()
        .filter(
            Exists(
                PriceTag.objects.filter(
                    proof_id=OuterRef("id"), status__isnull=True, price__isnull=True
                )
            ),
            Exists(
                Price.objects.filter(proof_id=OuterRef("id"), price_tags__isnull=True)
            ),
        )
        .order_by("id")
    )
    if days is not None:
        # only the proofs with recent activity (ex: for the scheduled runs)
        since = timezone.now() - datetime.timedelta(days=days)
        proof_qs = proof_qs.filter(
            Exists(Price.objects.filter(proof_id=OuterRef("id"), created__gte=since))
            | Exists(
                PriceTag.objects.filter(proof_id=OuterRef("id"), created__gte=since)
            )
        )
    return proof_qs


class Command(BaseCommand):
    """
    For each PRICE_TAG proof with open price tags & prices not linked to a price tag,
    try to match them (see match_proof_price_tags_with_prices)
    - price tags already handled (status set, ex: deleted) are skipped
    - use --dry-run to only count the matches, without saving them
    - use --verbosity 2 to print each match
    - use --days N to only process the proofs with recent activity (scheduled weekly)
    """

    help = "Match price tags with existing prices."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only count the matches, without saving them.",
        )
        parser.add_argument(
            "--days",
            type=int,
            help="Only the proofs with a price or a price tag created in the last N days "
            "(default: all the proofs).",
        )

    def stats(self, days: int | None = None) -> None:
        self.stdout.write(
            f"PriceTag per status: {dict(Counter(PriceTag.objects.values_list('status', flat=True)))}"
        )
        self.stdout.write(
            f"PRICE_TAG proofs with open price tags & unlinked prices: {get_proof_queryset(days).count()}"
        )

    def handle(self, *args, **options) -> str:  # type: ignore
        dry_run = options["dry_run"]
        days = options["days"]
        # verbosity 1 (default): stats & progress, 2: each match, 0: summary only
        verbosity = options["verbosity"]

        if verbosity >= 1:
            self.stdout.write("=== Stats before ===")
            self.stats(days)
            self.stdout.write(
                f"=== Running matching script{' (dry run)' if dry_run else ''}..."
            )
        # load the ids first: iterating the queryset directly (server-side cursor)
        # can take a very long time before returning the first proof
        proof_ids = list(get_proof_queryset(days).values_list("id", flat=True))
        start = time.monotonic()
        match_type_counter: Counter[str] = Counter()
        for batch_start in range(0, len(proof_ids), BATCH_SIZE):
            batch_ids = proof_ids[batch_start : batch_start + BATCH_SIZE]
            for proof in Proof.objects.filter(id__in=batch_ids).order_by("id"):
                matches = match_proof_price_tags_with_prices(proof, dry_run=dry_run)
                for price_tag, price, match_type in matches:
                    match_type_counter[match_type] += 1
                    if verbosity >= 2:
                        self.stdout.write(
                            f"Proof {proof.id}: PriceTag {price_tag.id} -> Price {price.id} ({match_type})"
                        )
            if verbosity >= 1:
                self.stdout.write(
                    f"Processed {batch_start + len(batch_ids)}/{len(proof_ids)} proofs "
                    f"({time.monotonic() - start:.0f}s): {dict(match_type_counter)}"
                )

        if verbosity >= 1:
            self.stdout.write("=== Stats after ===")
            self.stats(days)
        # returned: printed, and stored as the task result when run by Django Q
        match_types = ", ".join(
            f"{match_type}: {match_type_counter[match_type]}"
            for match_type in (
                PRICE_TAG_MATCH_TYPE_PRODUCT,
                PRICE_TAG_MATCH_TYPE_CATEGORY,
                PRICE_TAG_MATCH_TYPE_PRICE_ONLY,
            )
        )
        return (
            f"{'(dry run) ' if dry_run else ''}"
            f"Matched {match_type_counter.total()} price tags on {len(proof_ids)} proofs "
            f"({match_types})"
        )
