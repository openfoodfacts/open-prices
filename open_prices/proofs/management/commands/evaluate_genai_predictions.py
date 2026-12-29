import argparse
import json
import logging
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from open_prices.proofs.ml.evaluation import (
    ALL_EVAL_TYPES,
    run_genai_evaluation,
)

logger = logging.getLogger(__name__)


def _parse_int_list(raw_value: str | None, option_name: str) -> list[int] | None:
    if raw_value is None:
        return None
    values = [int(item.strip()) for item in raw_value.split(",") if item.strip()]
    if not values:
        raise CommandError(f"{option_name} must contain at least one ID.")
    return values


class Command(BaseCommand):
    """
    Usage:
    - python manage.py evaluate_genai_predictions --dry-run
    - python manage.py evaluate_genai_predictions --types price_tag_extraction --limit 5
    - python manage.py evaluate_genai_predictions --min-accuracy 0.85 --output-json eval_report.json
    """

    help = (
        "Re-run Gemini extraction on reference proofs/price tags without modifying "
        "stored predictions, and report accuracy against baseline predictions."
    )

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--types",
            type=str,
            help=(
                "Comma-separated evaluation types. Supported values: "
                f"{', '.join(ALL_EVAL_TYPES)}."
            ),
        )
        parser.add_argument(
            "--price-tag-ids",
            type=str,
            help="Comma-separated PriceTag IDs to evaluate.",
        )
        parser.add_argument(
            "--proof-ids",
            type=str,
            help="Comma-separated receipt Proof IDs to evaluate.",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=10,
            help="Maximum number of reference items per evaluation type.",
        )
        parser.add_argument(
            "--min-accuracy",
            type=float,
            help=(
                "Minimum overall accuracy threshold in [0.0, 1.0]. Raises "
                "CommandError if overall accuracy falls below this threshold."
            ),
        )
        parser.add_argument(
            "--output-json",
            type=str,
            help="Optional file path to write the full JSON evaluation report.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            help="Select reference items without calling Gemini.",
        )

    def handle(self, *args, **options) -> None:  # type: ignore
        types_str = options["types"]
        if types_str is not None:
            types = list(
                dict.fromkeys(t.strip() for t in types_str.split(",") if t.strip())
            )
            if not types:
                raise CommandError("--types must contain at least one type.")
        else:
            types = list(ALL_EVAL_TYPES)
        if not all(t in ALL_EVAL_TYPES for t in types):
            raise CommandError(
                f"Invalid type(s) provided: '{types}', allowed: {list(ALL_EVAL_TYPES)}"
            )

        min_accuracy = options["min_accuracy"]
        if min_accuracy is not None and not (0.0 <= min_accuracy <= 1.0):
            raise CommandError("--min-accuracy must be between 0.0 and 1.0.")

        limit = options["limit"]
        if limit < 0:
            raise CommandError("--limit must be 0 or greater.")

        price_tag_ids = _parse_int_list(options["price_tag_ids"], "--price-tag-ids")
        proof_ids = _parse_int_list(options["proof_ids"], "--proof-ids")
        dry_run = options["dry_run"]
        output_json = options["output_json"]

        report = run_genai_evaluation(
            types=types,
            price_tag_ids=price_tag_ids,
            proof_ids=proof_ids,
            limit=limit,
            dry_run=dry_run,
        )

        if output_json:
            output_path = Path(output_json)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

        self.stdout.write(
            f"Gen AI evaluation ({report['model_name']} / {report['model_version']}): "
            f"overall_accuracy={report['overall_accuracy']:.4f}"
        )
        for pipeline_name, pipeline_report in report["pipelines"].items():
            self.stdout.write(
                f"  - {pipeline_name}: evaluated={pipeline_report['evaluated']}/"
                f"{pipeline_report['total']}, failed={pipeline_report['failed']}, "
                f"overall_accuracy={pipeline_report['overall_accuracy']:.4f}, "
                f"field_accuracy={pipeline_report['field_accuracy']}"
            )

        if not dry_run and min_accuracy is not None:
            total_evaluated = sum(p["evaluated"] for p in report["pipelines"].values())
            if total_evaluated == 0:
                raise CommandError(
                    "No reference predictions were evaluated; cannot verify --min-accuracy."
                )
            if report["overall_accuracy"] < min_accuracy:
                logger.error(
                    "Gen AI accuracy %.4f fell below threshold %.4f",
                    report["overall_accuracy"],
                    min_accuracy,
                )
                raise CommandError(
                    f"Gen AI overall accuracy {report['overall_accuracy']:.4f} "
                    f"is below --min-accuracy {min_accuracy:.4f}."
                )
