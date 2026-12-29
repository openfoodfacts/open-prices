import copy
import difflib
import json
import logging
import re
from typing import Literal

import numpy as np
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from google import genai
from openfoodfacts.types import JSONType
from pydantic import BaseModel, Field

from open_prices.common import google as common_google
from open_prices.prices import constants as price_constants
from open_prices.prices.models import Price
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.ml.common import DiscountType, RawCategory, Unit
from open_prices.proofs.ml.receipt_location import get_location_suggestions
from open_prices.proofs.models import Proof, ProofPrediction, ReceiptItem
from open_prices.proofs.utils import (
    convert_image,
    generate_image_thumbnail_cv2,
    open_proof_image_cv2,
)

logger = logging.getLogger(__name__)


# The schema version must be changed every time we introduce a breaking change
# in the Receipt model.
RECEIPT_SCHEMA_VERSION = "2.2"

# Gemini model max payload size is 20MB: to prevent the payload from being too
# large, we resize the images before upload.
# Receipts are often long & narrow: with a smaller image (ex: 1024), the text
# becomes too small to read (missing items, wrong dates & totals).
# Note: the number of input tokens doesn't depend on the image size, but on the
# media resolution (see below)
RECEIPT_IMAGE_MAX_SIZE = 2048
# The media resolution sets the number of tokens used by the model to "see" the
# image (default: HIGH). ULTRA_HIGH: ~+1100 input tokens, but much better
# results on long receipts. On the existing predictions, the issues (missing
# items, wrong dates) increase from a height/width ratio of 2.5 (~13% of the
# receipts): ULTRA_HIGH is only used for these tall receipts.
# See https://github.com/openfoodfacts/open-prices/wiki/Benchmark-receipt-metadata-prediction
RECEIPT_TALL_IMAGE_RATIO = 2.5
RECEIPT_TALL_IMAGE_MEDIA_RESOLUTION = (
    genai.types.PartMediaResolutionLevel.MEDIA_RESOLUTION_ULTRA_HIGH
)


class ReceiptItemType(BaseModel):
    type: Literal["PRODUCT", "CATEGORY"] = Field(
        ...,
        description="The type of product the receipt entry is referring to. The type must be "
        "`CATEGORY` only if the entry is sold per weight (priced per kilogram or per liter) "
        "- typically fruits, vegetables and other raw/bulk products. Every other entry must "
        "be `PRODUCT`, regardless of whether a barcode is visible: barcodes are usually not "
        "displayed on receipts, so their absence must not be used to infer `CATEGORY`.",
    )
    category_group: str | None = Field(
        ...,
        description="if indicated on the receipt, the name of the category group "
        "of the product entry. Indeed, products are sometimes grouped by category "
        "on the receipt, e.g. 'Fruits & Vegetables', 'Dairy', 'Meat', etc. Set to "
        "null if not displayed.",
    )
    product_code: str | None = Field(
        ...,
        description="the barcode of the product entry, if detected. Product barcodes are "
        "rarely displayed on receipts, but some receipts do show them. If type is `CATEGORY` "
        "or if not detected, set to null.",
    )
    category: str | None = Field(
        None,
        description="The category of the product entry. If type=CATEGORY, this should be set to the "
        "category of the product, such as Apples, Bananas, Tomatoes, etc. The category must be in English, "
        "even if the category is displayed in another language on the price tag. "
        "The category must be the most precise category possible: for example, if the entry label says 'Red Onions', "
        "category should be 'Red onions', and not 'Onions'. "
        "If unknown, or if TYPE=PRODUCT, this should be set to null.",
    )
    category_tag: RawCategory | None = Field(
        ...,
        description="the category of the product entry, mapped to Open Food Facts "
        "category taxonomy. This must only be set if type is `CATEGORY`. "
        "if type is `PRODUCT`, set to null. If no suitable category exists in the mapping, set to"
        "'other'.",
    )
    price_total: float | None = Field(
        ...,
        description="the total price for the product entry. On receipts, we "
        "often have a single line when we buy more than one single product, "
        "with the quantity being displayed next to the price. This field "
        "captures this total price for the entry. Set to null if not "
        "detected.",
    )
    price: float | None = Field(
        ...,
        description="the price of a single item, as displayed on this product "
        "entry. It can be the price per unit (if type is 'PRODUCT' or 'CATEGORY'), or "
        "the price per kilogram/per liter (for type 'CATEGORY' only). Set to null if "
        "not detected.",
    )
    price_without_discount: float | None = Field(
        ...,
        description="the price of a single item, before an optional discount. "
        "It can be the price per unit (if type is 'PRODUCT' or 'CATEGORY'), or "
        "the price per kilogram/per liter (for type 'CATEGORY' only). Set to null if "
        "not detected. If there is no discount (=if `price_is_discounted` is false), "
        "also set this to null.",
    )
    price_is_discounted: bool = Field(
        False,
        description="true if this particular price entry is a discounted price, false otherwise",
    )
    discount_type: DiscountType = Field(
        DiscountType.NO_DISCOUNT,
        description="The type of discount applied to the price entry, if any. "
        "If no discount is applied, this should be set to NO_DISCOUNT. "
        "Possible discount types are: "
        " - QUANTITY: example: buy 1 get 1 free, "
        " - SALE: example: 50% off, "
        " - SEASONAL: example: Christmas sale, "
        " - LOYALTY_PROGRAM: example: 10% off for members, "
        " - EXPIRES_SOON: example: 30% off expiring soon, "
        " - PICK_IT_YOURSELF: example: 5% off for pick-up, "
        " - SECOND_HAND: example: second hand books or clothes, "
        " - OTHER: other types of discounts.",
    )
    quantity: float | int | None = Field(
        ...,
        description="the quantity for the product entry. It is a number, either an integer "
        "(for packaged goods or for fruits and vegetables that can be bought "
        "individually), or a float representing the weight (per kg or per liter), for "
        "fruits, vegetables and raw foods that are sold by weight. Set to "
        "null if not detected.",
    )
    price_per: Unit | None = Field(
        ...,
        description="Unit of the price. Can be one of: KILOGRAM: price is per kg, only if type = CATEGORY; "
        "LITER: price is per liter, only if type = CATEGORY; "
        "UNIT: price is per unit (available for both CATEGORY and PRODUCT types). "
        "If the unit displayed is not a SI unit (ex: ounce, pound), it must be converted to the closest SI unit. "
        "Set to null if not detected.",
    )
    product_name: str | None = Field(
        ...,
        description="the label describing the product entry on the receipt. "
        "Set to null if not detected.",
    )
    uncertain: bool = Field(
        False,
        description="true if the price entry is uncertain: "
        "1) if the entry is occluded (even partially), or blurred, "
        "2) if there is a reflection preventing accurate price of product name reading, "
        "3) if the image quality is not good enough to read the price. "
        "Otherwise, the value must be false.",
    )
    organic: bool = Field(
        False,
        description="true if the product entry is organic. Receipts rarely show "
        "enough detail to detect this from the image; this is not extracted from "
        "the image and defaults to false, but may be set afterwards based on "
        "shop context (e.g. an organic-only store).",
    )


class Receipt(BaseModel):
    store_name: str | None = Field(
        ...,
        description="the name of the store. It should be null if the store is not "
        "known. Example: 'Walmart', 'Monoprix', 'Carrefour Express'",
    )
    store_address: str | None = Field(
        ...,
        description="the address of the store. It should be null if the address is "
        "not known. Example: '44 rue du Midi'",
    )
    store_city_name: str | None = Field(
        ...,
        description="the city of the store location. It should be null if the city "
        "is not known. Example: 'Paris'",
    )
    store_postal_code: str | None = Field(
        ...,
        description="the postal code of the store location. It should be null if "
        "the postal code is not known. Example: '75015'",
    )
    store_phone_number: str | None = Field(
        ...,
        description="the phone number of the store. It should be null if the "
        "phone number is not known. Example: '+33123456789'",
    )
    date: str | None = Field(
        ...,
        description="the date when the receipt was issued, in ISO 8601 format "
        "(YYYY-MM-DD). It should be null if the date is not known. Example: "
        "'2023-10-15'",
    )
    hour: str | None = Field(
        ...,
        description="the hour when the receipt was issued, in HH:MM format. "
        "It should be null if the hour is not known. Example: '14:30'",
    )
    total_price: float | None = Field(
        ...,
        description="the total price of the bought products, after discount, "
        "as displayed on the receipt. It should be null if the total price is "
        "not known. Example: 23.45",
    )
    currency: str | None = Field(
        ...,
        description="the currency of the prices on the receipt, in ISO 4217 "
        "format (e.g. 'USD', 'EUR'). It should be null if the currency is not "
        "known. Example: 'EUR'",
    )
    item_count: int | None = Field(
        ...,
        description="the number of articles (products) bought, as printed on the "
        "receipt (ex: '15 ARTICLES'). It counts the quantities (2 x milk = 2), "
        "not the receipt lines. It should be null if not printed on the receipt "
        "(don't compute it from the items).",
    )
    items: list[ReceiptItemType] = Field(
        ...,
        description="the list of items bought. It should be an empty list if no "
        "items are detected.",
    )


def get_receipt_image_media_resolution(
    image: np.ndarray,
) -> genai.types.PartMediaResolutionLevel | None:
    """Return the media resolution to use for a receipt image: higher for tall
    receipts (see RECEIPT_TALL_IMAGE_RATIO), None (default) otherwise.

    :param image: the (original) image, as a numpy array
    """
    height, width = image.shape[:2]
    if width and height / width >= RECEIPT_TALL_IMAGE_RATIO:
        return RECEIPT_TALL_IMAGE_MEDIA_RESOLUTION
    return None


def extract_from_receipt(image: np.ndarray) -> JSONType | None:
    """Extract receipt information from an image.

    The media resolution used is added to the extracted data
    (`image_media_resolution`).
    """
    media_resolution = get_receipt_image_media_resolution(image)
    image = generate_image_thumbnail_cv2(image, RECEIPT_IMAGE_MAX_SIZE)
    prompt = "Extract all relevant information, use null for unknown values."
    with genai.Client(
        credentials=common_google.get_google_credentials(),
        project=settings.GOOGLE_PROJECT,
    ) as client:
        response = client.models.generate_content(
            model=common_google.GEMINI_MODEL_VERSION,
            contents=[
                prompt,
                genai.types.Part(
                    inline_data=genai.types.Blob(
                        data=convert_image(image, format="webp", quality=80),
                        mime_type="image/webp",
                    ),
                    media_resolution=(
                        genai.types.PartMediaResolution(level=media_resolution)
                        if media_resolution
                        else None
                    ),
                ),
            ],
            config=common_google.get_generation_config(
                Receipt, thinking_level="minimal"
            ),
        )
    # Sometimes the response is not valid JSON, we try to parse it and return
    # None
    try:
        data = json.loads(response.text) if response.text else None
    except json.JSONDecodeError:
        logger.warning("Error decoding receipt extraction response: %s", response.text)
        return None
    if data:
        data["image_media_resolution"] = (
            media_resolution.value if media_resolution else None
        )
    return data


RECEIPT_PRODUCT_NAME_FUZZY_MATCH_THRESHOLD = 0.85


def _normalize_product_name(product_name: str) -> str:
    return re.sub(r"[^\w]+", " ", product_name.casefold()).strip()


def get_product_codes_from_existing_prices(
    proof: Proof, product_names: list[str]
) -> dict[str, str]:
    """Look up the existing (product) prices of the proof location with exact,
    normalized, or fuzzy-matched product names, to get their product codes.

    :param proof: the Proof instance (its location is used)
    :param product_names: the predicted product names
    :return: a lookup table matching product names and product codes. If
        several product codes are found for the same product name, the last
        one returned is kept (no guaranteed order).
    """
    if not proof.location or not product_names:
        return {}

    matching_prices = (
        Price.objects.filter(
            location=proof.location,
            type=price_constants.TYPE_PRODUCT,
        )
        .has_product_name()
        .exclude(product_code__isnull=True)
        .exclude(product_code="")
        .values_list("product_name", "product_code")
    )

    exact_lookup: dict[str, str] = {}
    normalized_lookup: dict[str, str] = {}
    ambiguous_normalized_names: set[str] = set()
    for existing_name, product_code in matching_prices:
        if (
            existing_name in exact_lookup
            and exact_lookup[existing_name] != product_code
        ):
            logger.warning(
                "Multiple products with the same name found: %s", existing_name
            )
        exact_lookup[existing_name] = product_code
        normalized_name = _normalize_product_name(existing_name)
        if not normalized_name or normalized_name in ambiguous_normalized_names:
            continue
        if (
            normalized_name in normalized_lookup
            and normalized_lookup[normalized_name] != product_code
        ):
            logger.warning(
                "Multiple products with the same normalized name found: %s",
                normalized_name,
            )
            ambiguous_normalized_names.add(normalized_name)
            del normalized_lookup[normalized_name]
        else:
            normalized_lookup[normalized_name] = product_code

    product_lookup: dict[str, str] = {}
    for product_name in product_names:
        if not product_name:
            continue
        if product_name in exact_lookup:
            product_lookup[product_name] = exact_lookup[product_name]
            continue

        normalized_query = _normalize_product_name(product_name)
        if not normalized_query:
            continue
        if normalized_query in normalized_lookup:
            product_lookup[product_name] = normalized_lookup[normalized_query]
            continue

        query_numbers = re.findall(r"\d+", normalized_query)
        best_code: str | None = None
        best_ratio = 0.0
        for normalized_candidate, candidate_code in normalized_lookup.items():
            candidate_numbers = re.findall(r"\d+", normalized_candidate)
            if (query_numbers or candidate_numbers) and (
                query_numbers != candidate_numbers
            ):
                continue
            matcher = difflib.SequenceMatcher(
                None, normalized_query, normalized_candidate
            )
            if matcher.real_quick_ratio() < RECEIPT_PRODUCT_NAME_FUZZY_MATCH_THRESHOLD:
                continue
            ratio = matcher.ratio()
            if (
                ratio >= RECEIPT_PRODUCT_NAME_FUZZY_MATCH_THRESHOLD
                and ratio > best_ratio
            ):
                best_ratio = ratio
                best_code = candidate_code
        if best_code is not None:
            product_lookup[product_name] = best_code

    return product_lookup


def create_receipt_items_from_proof_prediction(
    proof: Proof, proof_prediction: ProofPrediction
) -> list[ReceiptItem]:
    """Create receipt items from a proof prediction containing receipt item
    detections.
    Also enriches the predicted items:
    - product code: looks up Prices table for similar product name and location
    - organic: for raw products (type=CATEGORY), if the location is organic only

    :param proof: the Proof instance to associate the ReceiptItems with
    :param proof_prediction: the ProofPrediction instance containing the
        receipt items detections
    :return: the list of ReceiptItem instances created
    """
    if (
        proof_prediction.type
        != proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE
    ):
        logger.error(
            "Proof prediction %s (type %s) is not a receipt extraction",
            proof_prediction.id,
            proof_prediction.type,
        )
        return []

    predicted_items = proof_prediction.data.get("items", [])
    # For every predicted item product name, look up a corresponding Price
    product_names = [
        item.get("product_name") for item in predicted_items if item.get("product_name")
    ]
    product_lookup = get_product_codes_from_existing_prices(proof, product_names)

    # raw/unbranded items (type=CATEGORY) rarely show enough detail on a
    # receipt to detect they're organic: trust the shop (if organic only)
    location_is_organic_only = bool(proof.location and proof.location.is_organic_only)

    created = []
    for index, predicted_item in enumerate(predicted_items):
        # Check if we have a matching product code
        # for the predicted product name
        matching_product_code = product_lookup.get(predicted_item.get("product_name"))
        if matching_product_code:
            predicted_item["predicted_product_code"] = matching_product_code

        if location_is_organic_only and predicted_item.get("type") == "CATEGORY":
            predicted_item["organic"] = True

        receipt_item = ReceiptItem.objects.create(
            proof=proof,
            proof_prediction=proof_prediction,
            price=None,
            order=index + 1,
            predicted_data=predicted_item,
            status=None,
            schema_version=proof_prediction.data.get("schema_version"),
        )
        created.append(receipt_item)
    return created


# key set in the receipt extraction prediction data once its receipt items
# are created: they are never created again (even if they are deleted)
RECEIPT_ITEMS_CREATED_AT_KEY = "receipt_items_created_at"


def get_receipt_extraction_prediction_to_process(
    proof_id: int, lock: bool = False
) -> ProofPrediction | None:
    """Return the receipt extraction prediction of a proof, if its receipt
    items still have to be created (it has items, and they were not created
    yet).

    :param proof_id: the proof id
    :param lock: whether to lock the prediction row (inside a transaction)
    :return: the ProofPrediction instance, or None
    """
    queryset = ProofPrediction.objects.filter(
        proof_id=proof_id,
        type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
    )
    if lock:
        queryset = queryset.select_for_update()
    proof_prediction = queryset.first()
    # no prediction yet, nothing extracted (no items, or the model failed),
    # or items already created
    if proof_prediction is None:
        return None
    data = proof_prediction.data or {}
    if not data.get("items") or data.get(RECEIPT_ITEMS_CREATED_AT_KEY):
        return None
    return proof_prediction


def create_receipt_items_if_missing(proof: Proof) -> list[ReceiptItem]:
    """Create the receipt items of a receipt proof from its receipt extraction
    prediction, once: if the proof is not a draft, and the items were not
    created yet (flag in the prediction data, so that deleted items are not
    created again).

    Called at the end of the receipt extraction, and when a draft proof is
    finalized (see proof_post_save_create_receipt_items_non_draft_proof):
    the last one creates the items. Draft proofs have no location yet, so
    waiting for the finalization allows the items to be enriched with it.

    :param proof: the Proof instance
    :return: the list of ReceiptItem instances created
    """
    # cheap check first (1 query): this runs on every save of a non-draft
    # receipt
    if get_receipt_extraction_prediction_to_process(proof.id) is None:
        return []
    with transaction.atomic():
        # lock the prediction: concurrent calls (extraction & finalization)
        # wait here, then see the flag set by the first one
        proof_prediction = get_receipt_extraction_prediction_to_process(
            proof.id, lock=True
        )
        if proof_prediction is None:
            return []
        # read the proof from DB: the instance can be outdated (async task
        # started before the proof was finalized)
        proof = Proof.all_objects.filter(id=proof.id, draft=False).first()
        if proof is None:
            return []
        # copy: the items are enriched in place when creating the receipt
        # items, keep the prediction data as is
        data = copy.deepcopy(proof_prediction.data)
        receipt_items = create_receipt_items_from_proof_prediction(
            proof, proof_prediction
        )
        data[RECEIPT_ITEMS_CREATED_AT_KEY] = timezone.now().isoformat()
        proof_prediction.data = data
        proof_prediction.save(update_fields=["data"])
    return receipt_items


def run_and_save_receipt_extraction_prediction(
    image: np.ndarray | None, proof: Proof, overwrite: bool = False
) -> ProofPrediction | None:
    """Run the receipt extraction model and save the prediction in
    ProofPrediction table.

    :param image: the image to run the model on, as a numpy array (uint8, in BGR
        format).
    :param proof: the Proof instance to associate the ProofPrediction with
    :param overwrite: whether to overwrite existing prediction, defaults to
        False
    :return: the ProofPrediction instance created, or None if the prediction
        already exists and overwrite is False
    """
    if proof.type != proof_constants.TYPE_RECEIPT:
        logger.debug("Skipping proof %s, not of type RECEIPT", proof.id)
        return None

    if not proof.ready_for_llm_processing:
        logger.debug("Skipping proof %s, not ready for LLM processing", proof.id)
        return None

    existing_predictions = ProofPrediction.objects.filter(
        proof=proof, type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE
    )
    if existing_predictions.exists():
        if overwrite:
            logger.info(
                "Overwriting existing receipt extraction prediction for proof %s",
                proof.id,
            )
            existing_predictions.delete()
        else:
            logger.debug(
                "Proof %s already has a receipt extraction prediction", proof.id
            )
            return None

    if image is None:
        image = open_proof_image_cv2(proof)
        if image is None:
            return None
    # prediction may be None if the model failed to extract
    prediction = extract_from_receipt(image) or {}
    if prediction:
        prediction["schema_version"] = RECEIPT_SCHEMA_VERSION
        # suggest locations, using the extracted store details
        try:
            prediction["predicted_locations"] = get_location_suggestions(
                proof, prediction
            )
        except Exception as e:
            logger.exception(e)

    try:
        proof_prediction = ProofPrediction.objects.create(
            proof=proof,
            type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
            model_name=common_google.GEMINI_MODEL_NAME,
            model_version=common_google.GEMINI_MODEL_VERSION,
            data=prediction,
        )
        # draft proofs: the items are created once the proof is finalized
        create_receipt_items_if_missing(proof)
        return proof_prediction
    except Exception as e:
        logger.exception(e)
    return None
