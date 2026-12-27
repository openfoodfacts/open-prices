import logging
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from django.utils import timezone
from google.genai import errors

from open_prices.common import google as common_google
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.ml.price_tags import (
    crop_image,
    extract_from_price_tag,
    fix_extracted_barcode,
)
from open_prices.proofs.ml.receipts import extract_from_receipt
from open_prices.proofs.models import (
    PriceTag,
    PriceTagPrediction,
    Proof,
    ProofPrediction,
)
from open_prices.proofs.utils import open_proof_image_cv2

logger = logging.getLogger(__name__)

EVAL_TYPE_PRICE_TAG_EXTRACTION = "price_tag_extraction"
EVAL_TYPE_RECEIPT_EXTRACTION = "receipt_extraction"
ALL_EVAL_TYPES = (
    EVAL_TYPE_PRICE_TAG_EXTRACTION,
    EVAL_TYPE_RECEIPT_EXTRACTION,
)


def _normalize_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip().casefold()
    return text or None


def _prices_match(
    expected: Any, actual: Any, tolerance: Decimal = Decimal("0.01")
) -> bool:
    if expected is None and actual is None:
        return True
    if expected is None or actual is None:
        return False
    try:
        return abs(Decimal(str(expected)) - Decimal(str(actual))) < tolerance
    except (InvalidOperation, TypeError, ValueError):
        return False


def compare_price_tag_extraction(
    expected: dict[str, Any], actual: dict[str, Any]
) -> dict[str, bool]:
    """Compare key fields between baseline and newly extracted price tag data."""
    expected_selected_price = expected.get("selected_price") or {}
    actual_selected_price = actual.get("selected_price") or {}

    return {
        "type": expected.get("type") == actual.get("type"),
        "barcode": _normalize_text(expected.get("barcode"))
        == _normalize_text(actual.get("barcode")),
        "category": _normalize_text(expected.get("category"))
        == _normalize_text(actual.get("category")),
        "product_name": _normalize_text(expected.get("product_name"))
        == _normalize_text(actual.get("product_name")),
        "price": _prices_match(
            expected_selected_price.get("price"),
            actual_selected_price.get("price"),
        ),
        "currency": _normalize_text(expected_selected_price.get("currency"))
        == _normalize_text(actual_selected_price.get("currency")),
    }


def compare_receipt_extraction(
    expected: dict[str, Any], actual: dict[str, Any]
) -> dict[str, bool]:
    """Compare key fields between baseline and newly extracted receipt data."""
    expected_items = expected.get("items")
    actual_items = actual.get("items")
    expected_count = (
        len(expected_items)
        if isinstance(expected_items, list)
        else expected.get("item_count")
    )
    actual_count = (
        len(actual_items)
        if isinstance(actual_items, list)
        else actual.get("item_count")
    )
    return {
        "date": expected.get("date") == actual.get("date"),
        "currency": _normalize_text(expected.get("currency"))
        == _normalize_text(actual.get("currency")),
        "total_price": _prices_match(
            expected.get("total_price"),
            actual.get("total_price"),
        ),
        "item_count": expected_count == actual_count,
    }


def _aggregate_field_accuracy(
    results: list[dict[str, Any]], fields: tuple[str, ...]
) -> tuple[dict[str, float], float]:
    if not results:
        return {field: 0.0 for field in fields}, 0.0

    field_accuracy: dict[str, float] = {}
    for field in fields:
        matches = sum(
            1 for item in results if item.get("field_matches", {}).get(field) is True
        )
        field_accuracy[field] = round(matches / len(results), 4)

    overall_accuracy = round(
        sum(item.get("accuracy", 0.0) for item in results) / len(results),
        4,
    )
    return field_accuracy, overall_accuracy


def _get_reference_price_tags(
    price_tag_ids: list[int] | None, limit: int
) -> list[PriceTag]:
    queryset = (
        PriceTag.objects.select_related("proof", "proof__location")
        .filter(
            predictions__type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            proof__ready_for_llm_processing=True,
        )
        .distinct()
        .order_by("id")
    )
    if price_tag_ids:
        queryset = queryset.filter(id__in=price_tag_ids)
    return list(queryset[:limit])


def _get_reference_receipt_proofs(
    proof_ids: list[int] | None, limit: int
) -> list[Proof]:
    queryset = (
        Proof.objects.filter(
            type=proof_constants.TYPE_RECEIPT,
            predictions__type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
            ready_for_llm_processing=True,
        )
        .distinct()
        .order_by("id")
    )
    if proof_ids:
        queryset = queryset.filter(id__in=proof_ids)
    return list(queryset[:limit])


def evaluate_price_tags(
    price_tag_ids: list[int] | None = None,
    limit: int = 10,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Re-run Gemini price tag extraction on reference PriceTags without
    modifying stored predictions, and compare against the latest baseline.
    """
    price_tags = _get_reference_price_tags(price_tag_ids=price_tag_ids, limit=limit)
    fields = ("type", "barcode", "category", "product_name", "price", "currency")
    if dry_run:
        return {
            "total": len(price_tags),
            "evaluated": 0,
            "failed": 0,
            "reference_ids": [pt.id for pt in price_tags],
            "field_accuracy": {field: 0.0 for field in fields},
            "overall_accuracy": 0.0,
            "results": [],
        }

    results: list[dict[str, Any]] = []
    failed = 0

    for price_tag in price_tags:
        baseline = (
            PriceTagPrediction.objects.filter(
                price_tag=price_tag,
                type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            )
            .order_by("-created")
            .first()
        )
        if baseline is None:
            failed += 1
            results.append(
                {
                    "price_tag_id": price_tag.id,
                    "status": "baseline_missing",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue

        if not isinstance(baseline.data, dict) or not baseline.data:
            failed += 1
            results.append(
                {
                    "price_tag_id": price_tag.id,
                    "status": "baseline_invalid",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue

        proof = price_tag.proof
        if proof.file_path_full is None or not Path(proof.file_path_full).exists():
            logger.warning("Proof file not found for price_tag %s", price_tag.id)
            failed += 1
            results.append(
                {
                    "price_tag_id": price_tag.id,
                    "status": "missing_file",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue

        cropped_image = crop_image(proof.file_path_full, price_tag.bounding_box)
        try:
            response = extract_from_price_tag(cropped_image)
        except errors.APIError:
            logger.exception("Gemini API error for price_tag %s", price_tag.id)
            failed += 1
            results.append(
                {
                    "price_tag_id": price_tag.id,
                    "status": "extraction_failed",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue
        if response.parsed is None:
            failed += 1
            results.append(
                {
                    "price_tag_id": price_tag.id,
                    "status": "extraction_failed",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue

        actual_data = response.parsed.model_dump()
        if actual_data.get("barcode"):
            actual_data["barcode"] = fix_extracted_barcode(
                actual_data["barcode"], proof
            )
        field_matches = compare_price_tag_extraction(baseline.data, actual_data)
        item_accuracy = round(
            sum(1 for matched in field_matches.values() if matched) / len(fields),
            4,
        )
        results.append(
            {
                "price_tag_id": price_tag.id,
                "baseline_model_version": baseline.model_version,
                "status": "ok",
                "field_matches": field_matches,
                "accuracy": item_accuracy,
            }
        )

    field_accuracy, overall_accuracy = _aggregate_field_accuracy(results, fields)
    return {
        "total": len(price_tags),
        "evaluated": len(results),
        "failed": failed,
        "reference_ids": [pt.id for pt in price_tags],
        "field_accuracy": field_accuracy,
        "overall_accuracy": overall_accuracy,
        "results": results,
    }


def evaluate_receipts(
    proof_ids: list[int] | None = None,
    limit: int = 10,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Re-run Gemini receipt extraction on reference Proofs without modifying
    stored predictions, and compare against the latest baseline.
    """
    proofs = _get_reference_receipt_proofs(proof_ids=proof_ids, limit=limit)
    fields = ("date", "currency", "total_price", "item_count")
    if dry_run:
        return {
            "total": len(proofs),
            "evaluated": 0,
            "failed": 0,
            "reference_ids": [p.id for p in proofs],
            "field_accuracy": {field: 0.0 for field in fields},
            "overall_accuracy": 0.0,
            "results": [],
        }

    results: list[dict[str, Any]] = []
    failed = 0

    for proof in proofs:
        baseline = (
            ProofPrediction.objects.filter(
                proof=proof,
                type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
            )
            .order_by("-created")
            .first()
        )
        if baseline is None:
            failed += 1
            results.append(
                {
                    "proof_id": proof.id,
                    "status": "baseline_missing",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue

        if not isinstance(baseline.data, dict) or not baseline.data:
            failed += 1
            results.append(
                {
                    "proof_id": proof.id,
                    "status": "baseline_invalid",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue

        image = open_proof_image_cv2(proof)
        if image is None:
            logger.warning("Proof file not found for receipt proof %s", proof.id)
            failed += 1
            results.append(
                {
                    "proof_id": proof.id,
                    "status": "missing_file",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue

        try:
            actual_data = extract_from_receipt(image)
        except errors.APIError:
            logger.exception("Gemini API error for receipt proof %s", proof.id)
            failed += 1
            results.append(
                {
                    "proof_id": proof.id,
                    "status": "extraction_failed",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue
        if not isinstance(actual_data, dict) or not actual_data:
            failed += 1
            results.append(
                {
                    "proof_id": proof.id,
                    "status": "extraction_failed",
                    "field_matches": {field: False for field in fields},
                    "accuracy": 0.0,
                }
            )
            continue

        field_matches = compare_receipt_extraction(baseline.data, actual_data)
        item_accuracy = round(
            sum(1 for matched in field_matches.values() if matched) / len(fields),
            4,
        )
        results.append(
            {
                "proof_id": proof.id,
                "baseline_model_version": baseline.model_version,
                "status": "ok",
                "field_matches": field_matches,
                "accuracy": item_accuracy,
            }
        )

    field_accuracy, overall_accuracy = _aggregate_field_accuracy(results, fields)
    return {
        "total": len(proofs),
        "evaluated": len(results),
        "failed": failed,
        "reference_ids": [p.id for p in proofs],
        "field_accuracy": field_accuracy,
        "overall_accuracy": overall_accuracy,
        "results": results,
    }


def run_genai_evaluation(
    types: list[str] | None = None,
    price_tag_ids: list[int] | None = None,
    proof_ids: list[int] | None = None,
    limit: int = 10,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Run Gemini evaluation across selected prediction types and return a
    structured report.
    """
    selected_types = types or list(ALL_EVAL_TYPES)
    pipelines: dict[str, dict[str, Any]] = {}

    if EVAL_TYPE_PRICE_TAG_EXTRACTION in selected_types:
        pipelines[EVAL_TYPE_PRICE_TAG_EXTRACTION] = evaluate_price_tags(
            price_tag_ids=price_tag_ids,
            limit=limit,
            dry_run=dry_run,
        )
    if EVAL_TYPE_RECEIPT_EXTRACTION in selected_types:
        pipelines[EVAL_TYPE_RECEIPT_EXTRACTION] = evaluate_receipts(
            proof_ids=proof_ids,
            limit=limit,
            dry_run=dry_run,
        )

    evaluated_pipelines = [
        report for report in pipelines.values() if report["evaluated"] > 0
    ]
    if evaluated_pipelines:
        total_evaluated = sum(report["evaluated"] for report in evaluated_pipelines)
        overall_accuracy = round(
            sum(
                report["overall_accuracy"] * report["evaluated"]
                for report in evaluated_pipelines
            )
            / total_evaluated,
            4,
        )
    else:
        overall_accuracy = 0.0

    return {
        "timestamp": timezone.now().isoformat(),
        "model_name": common_google.GEMINI_MODEL_NAME,
        "model_version": common_google.GEMINI_MODEL_VERSION,
        "dry_run": dry_run,
        "overall_accuracy": overall_accuracy,
        "pipelines": pipelines,
    }
