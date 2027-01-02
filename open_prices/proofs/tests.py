import gzip
import hashlib
import io
import json
import os
import shutil
import tempfile
import unittest
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from django.conf import settings
from django.core import management
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone
from freezegun import freeze_time
from google.genai import types
from openfoodfacts.ml.object_detection import ObjectDetectionRawResult
from PIL import Image
from simple_history.utils import bulk_update_with_history

from open_prices.challenges.factories import ChallengeFactory
from open_prices.common import constants
from open_prices.common import google as common_google
from open_prices.locations import constants as location_constants
from open_prices.locations.factories import LocationFactory
from open_prices.moderation.models import Flag, FlagReason, FlagStatus
from open_prices.prices import constants as price_constants
from open_prices.prices.factories import PriceFactory
from open_prices.prices.models import Price
from open_prices.products.factories import ProductFactory
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.factories import (
    PriceTagFactory,
    ProofFactory,
    ProofPredictionFactory,
    ReceiptItemFactory,
)
from open_prices.proofs.ml.classification import (
    proof_classification_model_config,
    run_and_save_proof_type_prediction,
)
from open_prices.proofs.ml.common import DiscountType, Unit
from open_prices.proofs.ml.ocr import fetch_and_save_ocr_data
from open_prices.proofs.ml.price_tags import (
    PRICE_TAG_DETECTOR_MODEL_NAME,
    PRICE_TAG_DETECTOR_MODEL_VERSION,
    Label,
    LabelPrice,
    create_price_tags_from_proof_prediction,
    extract_from_price_tag,
    fix_extracted_barcode,
    run_and_save_price_tag_classification_from_id,
    run_and_save_price_tag_detection,
    run_and_save_price_tag_extraction,
    update_price_tag_extraction,
)
from open_prices.proofs.ml.receipt_anonymization import (
    AnonymizationResult,
    run_and_save_receipt_anonymization_prediction,
)
from open_prices.proofs.ml.receipt_location import (
    get_location_suggestions,
    get_user_location_counts,
    normalize,
)
from open_prices.proofs.ml.receipts import (
    RECEIPT_IMAGE_MAX_SIZE,
    RECEIPT_ITEMS_CREATED_AT_KEY,
    RECEIPT_SCHEMA_VERSION,
    RECEIPT_TALL_IMAGE_MEDIA_RESOLUTION,
    Receipt,
    create_receipt_items_from_proof_prediction,
    create_receipt_items_if_missing,
    extract_from_receipt,
    get_product_codes_from_existing_prices,
    get_receipt_image_media_resolution,
    run_and_save_receipt_extraction_prediction,
)
from open_prices.proofs.models import (
    PriceTag,
    PriceTagPrediction,
    Proof,
    ProofPrediction,
    ReceiptItem,
)
from open_prices.proofs.utils import (
    compute_file_md5,
    convert_image,
    crop_image,
    generate_image_thumbnail_cv2,
    match_category_price_tag_with_category_price,
    match_product_price_tag_with_product_price,
    match_proof_price_tags_with_prices,
    match_proof_receipt_items_with_prices,
    open_proof_image_cv2,
    save_anonymized_receipt,
    select_proof_image_dir,
)
from open_prices.users.factories import SessionFactory

PRODUCT_8001505005707 = {
    "code": "8001505005707",
    "product_name": "Nocciolata",
    "categories_tags": ["en:breakfasts", "en:spreads"],
    "labels_tags": ["en:no-gluten", "en:organic"],
    "brands_tags": ["rigoni-di-asiago"],
    "price_count": 15,
}

PRODUCT_8850187002197 = {
    "code": "8850187002197",
    "product_name": "Riz 20 kg",
    "categories_tags": ["en:rices"],
    "labels_tags": [],
    "brands_tags": ["royal-umbrella"],
    "price_count": 10,
}

LOCATION_OSM_NODE_652825274 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 652825274,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_name": "Monoprix",
    "osm_address_country": "France",
}
LOCATION_OSM_NODE_6509705997 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 6509705997,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_name": "Carrefour",
}


class ProofForeignKeyIndexTest(TestCase):
    def test_location_foreign_key_has_a_single_index(self):
        # see migration 0034: the index name must be the one Django generates
        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(cursor, "proofs")
        indexes = [
            name
            for name, c in constraints.items()
            if c["index"] and c["columns"] == ["location_id"]
        ]
        self.assertEqual(len(indexes), 1, indexes)


class ProofDraftQuerySetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof_not_draft = ProofFactory()
        cls.proof_draft = ProofFactory(draft=True)
        with freeze_time(timezone.now() - timedelta(minutes=30)):
            cls.proof_draft_recent = ProofFactory(draft=True)
        with freeze_time(timezone.now() - timedelta(hours=2)):
            cls.proof_draft_old = ProofFactory(draft=True)

    def test_all_objects(self):
        self.assertEqual(Proof.objects.count(), 1)
        self.assertEqual(Proof.all_objects.count(), 4)

    def test_draft(self):
        self.assertEqual(Proof.objects.is_draft().count(), 0)
        self.assertEqual(Proof.all_objects.is_draft().count(), 3)

    def test_draft_to_delete(self):
        self.assertEqual(Proof.objects.draft_to_delete().count(), 0)
        self.assertEqual(Proof.all_objects.draft_to_delete().count(), 1)

    def test_cleanup_draft_proofs_command(self):
        # deleted with the proof (cascade), but not counted as a proof
        ProofPredictionFactory(proof=self.proof_draft_old)
        result = management.call_command("cleanup_draft_proofs")
        self.assertEqual(result, "Deleted 1 draft proofs")
        self.assertEqual(Proof.all_objects.count(), 3)
        self.assertFalse(Proof.all_objects.filter(id=self.proof_draft_old.id).exists())


class ProofQuerySetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof_without_price_1 = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG, source="Open Prices Web App"
        )
        PriceTagFactory(proof=cls.proof_without_price_1)
        cls.proof_without_price_2 = ProofFactory(
            type=proof_constants.TYPE_RECEIPT, source="Open Prices Web App"
        )
        ReceiptItemFactory(proof=cls.proof_without_price_2)
        cls.proof_without_price_3 = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            owner_consumption=True,
            source="Open Prices Web App",
        )
        cls.proof_with_price = ProofFactory(
            type=proof_constants.TYPE_GDPR_REQUEST,
            owner_consumption=True,
            tags=["challenge-1"],
        )
        PriceFactory(proof_id=cls.proof_with_price.id, price=1.0)

    def test_has_type_group_single_shop(self):
        self.assertEqual(Proof.objects.count(), 4)
        self.assertEqual(Proof.objects.has_type_group_single_shop().count(), 3)

    def test_has_kind_community(self):
        self.assertEqual(Proof.objects.count(), 4)
        self.assertEqual(Proof.objects.has_kind_community().count(), 2)

    def test_has_kind_consumption(self):
        self.assertEqual(Proof.objects.count(), 4)
        self.assertEqual(Proof.objects.has_kind_consumption().count(), 2)

    def test_has_prices(self):
        self.assertEqual(Proof.objects.count(), 4)
        self.assertEqual(Proof.objects.has_prices().count(), 1)

    def with_extra_fields(self):
        self.assertEqual(Proof.objects.count(), 4)
        self.assertEqual(Proof.objects.with_extra_fields().count(), 4)
        self.assertEqual(
            Proof.objects.with_extra_fields()
            .filter(kind_annotated=constants.KIND_COMMUNITY)
            .count(),
            2,
        )
        self.assertEqual(
            Proof.objects.with_extra_fields()
            .filter(source_annotated=constants.SOURCE_WEB)
            .count(),
            2,
        )

    def test_with_stats(self):
        proof = Proof.objects.with_stats().get(id=self.proof_without_price_1.id)
        self.assertEqual(proof.price_count_annotated, 0)
        self.assertEqual(proof.price_count, 0)
        self.assertEqual(proof.price_tag_count_annotated, 1)
        self.assertEqual(proof.receipt_item_count_annotated, 0)
        proof = Proof.objects.with_stats().get(id=self.proof_without_price_2.id)
        self.assertEqual(proof.price_count_annotated, 0)
        self.assertEqual(proof.price_count, 0)
        self.assertEqual(proof.price_tag_count_annotated, 0)
        self.assertEqual(proof.receipt_item_count_annotated, 1)
        proof = Proof.objects.with_stats().get(id=self.proof_with_price.id)
        self.assertEqual(proof.price_count_annotated, 1)
        self.assertEqual(proof.price_count, 1)
        self.assertEqual(proof.price_tag_count_annotated, 0)
        self.assertEqual(proof.receipt_item_count_annotated, 0)

    def test_has_tag(self):
        self.assertEqual(Proof.objects.count(), 4)
        self.assertEqual(Proof.objects.has_tag("challenge-1").count(), 1)
        self.assertEqual(Proof.objects.has_tag("unknown").count(), 0)


class ProofChallengeQuerySetAndPropertyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.challenge_ongoing = ChallengeFactory(
            is_published=True,
            start_date="2024-12-30",
            end_date="2025-01-30",
            categories=["en:breakfasts"],
        )
        cls.proof_in_challenge = ProofFactory()
        cls.proof_not_in_challenge = ProofFactory()
        cls.product_8001505005707 = ProductFactory(
            **PRODUCT_8001505005707
        )  # in challenge
        cls.product_8850187002197 = ProductFactory(**PRODUCT_8850187002197)
        with freeze_time("2025-01-01"):  # during the challenge
            PriceFactory(proof=cls.proof_not_in_challenge)
            PriceFactory(
                product_code="8001505005707",
                product=cls.product_8001505005707,
                proof=cls.proof_in_challenge,
            )
            PriceFactory(
                product_code="8850187002197", product=cls.product_8850187002197
            )

    def test_in_challenge_queryset(self):
        self.assertEqual(Proof.objects.count(), 2)
        self.assertEqual(Proof.objects.in_challenge(self.challenge_ongoing).count(), 1)

    def test_in_challenge_property(self):
        self.assertEqual(
            self.proof_in_challenge.in_challenge(self.challenge_ongoing), True
        )
        self.assertEqual(
            self.proof_not_in_challenge.in_challenge(self.challenge_ongoing), False
        )

    def test_on_price_create_signal(self):
        self.proof_in_challenge.refresh_from_db()
        self.proof_not_in_challenge.refresh_from_db()
        self.assertIn(
            f"challenge-{self.challenge_ongoing.id}", self.proof_in_challenge.tags
        )
        self.assertNotIn(
            f"challenge-{self.challenge_ongoing.id}", self.proof_not_in_challenge.tags
        )


class ProofDuplicatesQuerySetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        location_osm = LocationFactory()
        location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        cls.proof_1_1 = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_id=location_osm.id,
            location_osm_id=location_osm.osm_id,
            location_osm_type=location_osm.osm_type,
            date="2024-01-01",
            owner="user_1",
        )
        cls.proof_1_2 = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_id=location_osm.id,
            location_osm_id=location_osm.osm_id,
            location_osm_type=location_osm.osm_type,
            date="2024-01-01",
            owner="user_1",
        )
        ProofFactory(
            type=proof_constants.TYPE_RECEIPT,  # changed
            location_id=location_osm.id,
            location_osm_id=location_osm.osm_id,
            location_osm_type=location_osm.osm_type,
            date="2024-01-01",
            owner="user_1",
        )
        ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_id=location_online.id,  # changed
            date="2024-01-01",
            owner="user_1",
        )
        ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_id=location_osm.id,
            location_osm_id=location_osm.osm_id,
            location_osm_type=location_osm.osm_type,
            date="2024-01-02",  # changed
            owner="user_1",
        )
        ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_id=location_osm.id,
            location_osm_id=location_osm.osm_id,
            location_osm_type=location_osm.osm_type,
            date="2024-01-01",
            owner="user_2",  # changed
        )

    def test_duplicates(self):
        self.assertEqual(Proof.objects.count(), 6)
        duplicates = Proof.objects.duplicates(self.proof_1_1)
        self.assertEqual(duplicates.count(), 1)
        self.assertEqual(duplicates.first().id, self.proof_1_2.id)


class ProofModelSaveTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        pass

    def test_proof_date_validation(self):
        for DATE_OK in [None, "2024-01-01", "20240101", "2024-1-1", "1000-01-01"]:
            ProofFactory(date=DATE_OK)
        with self.assertRaises(ValidationError) as cm:
            ProofFactory(date="3000-01-01")
        self.assertEqual(
            cm.exception.message_dict,
            {"date": ["Should not be in the future"]},
        )
        with self.assertRaises(ValidationError) as cm:
            ProofFactory(date="01-01-2000")
        self.assertIn(
            "Parsing error. Expected format: YYYY-MM-DD",
            cm.exception.message_dict["date"],
        )
        with freeze_time("2025-01-01"):
            ProofFactory(date="2025-01-01")  # today
            ProofFactory(date="2025-01-02")  # tomorrow accepted as well
            with self.assertRaises(ValidationError) as cm:
                ProofFactory(date="2025-01-03")
            self.assertEqual(
                cm.exception.message_dict,
                {"date": ["Should not be in the future"]},
            )

    def test_proof_location_validation(self):
        location_osm = LocationFactory()
        location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        # both location_osm_id & location_osm_type not set
        ProofFactory(location_osm_id=None, location_osm_type=None)
        # location_osm_id
        for LOCATION_OSM_ID_OK in location_constants.OSM_ID_OK_LIST:
            ProofFactory(
                location_osm_id=LOCATION_OSM_ID_OK,
                location_osm_type=location_constants.OSM_TYPE_NODE,
            )
        for LOCATION_OSM_ID_NOT_OK in location_constants.OSM_ID_NOT_OK_LIST:
            self.assertRaises(
                ValidationError,
                ProofFactory,
                location_osm_id=LOCATION_OSM_ID_NOT_OK,
                location_osm_type=location_constants.OSM_TYPE_NODE,
            )
        with self.assertRaises(ValidationError) as cm:
            ProofFactory(
                location_osm_id=None,
                location_osm_type=location_constants.OSM_TYPE_NODE,
            )
        self.assertEqual(
            cm.exception.message_dict,
            {"location_osm_id": ["Should be set if `location_osm_type` is filled"]},
        )
        # location_osm_type
        for LOCATION_OSM_TYPE_OK in location_constants.OSM_TYPE_OK_LIST:
            ProofFactory(
                location_osm_id=652825274, location_osm_type=LOCATION_OSM_TYPE_OK
            )
        for LOCATION_OSM_TYPE_NOT_OK in location_constants.OSM_TYPE_NOT_OK_LIST:
            self.assertRaises(
                ValidationError,
                ProofFactory,
                location_osm_id=652825274,
                location_osm_type=LOCATION_OSM_TYPE_NOT_OK,
            )
        with self.assertRaises(ValidationError) as cm:
            ProofFactory(
                location_osm_id=652825274,
                location_osm_type=None,
            )
        self.assertEqual(
            cm.exception.message_dict,
            {"location_osm_type": ["Should be set if `location_osm_id` is filled"]},
        )
        # location_id unknown
        with self.assertRaises(ValidationError) as cm:
            ProofFactory(
                location_id=999,
                location_osm_id=None,
                location_osm_type=None,
            )
        self.assertEqual(
            cm.exception.message_dict,
            {
                "location": [
                    "Location instance with id 999 is not a valid choice.",
                    "Location not found",
                ]
            },
        )
        # cannot mix location_id & location_osm_id/type
        with self.assertRaises(ValidationError) as cm:
            ProofFactory(
                location_id=location_osm.id,
                location_osm_id=None,  # needed
                location_osm_type=None,  # needed
            )
        self.assertEqual(
            cm.exception.message_dict,
            {
                "location": [
                    f"Location location_osm_id ({location_osm.osm_id}) does not match the proof location_osm_id (None)",
                    f"Location location_osm_type ({location_osm.osm_type}) does not match the proof location_osm_type (None)",
                ]
            },
        )
        with self.assertRaises(ValidationError) as cm:
            ProofFactory(
                location_id=location_online.id,
                location_osm_id=LOCATION_OSM_ID_OK,  # should be None
            )
        self.assertEqual(
            cm.exception.message_dict,
            {
                "location_osm_id": [
                    f"Should not be set (location type is {location_constants.TYPE_ONLINE})"
                ]
            },
        )
        with self.assertRaises(ValidationError) as cm:
            ProofFactory(
                location_id=location_online.id,
                location_osm_id=LOCATION_OSM_ID_OK,  # should be None
                location_osm_type=location_constants.OSM_TYPE_NODE,  # should be None
            )
        self.assertEqual(
            cm.exception.message_dict,
            {
                "location_osm_id": [
                    f"Should not be set (location type is {location_constants.TYPE_ONLINE})"
                ],
                "location_osm_type": [
                    f"Should not be set (location type is {location_constants.TYPE_ONLINE})"
                ],
            },
        )
        # location_id ok
        ProofFactory(
            location_id=location_osm.id,
            location_osm_id=location_osm.osm_id,
            location_osm_type=location_osm.osm_type,
        )
        ProofFactory(
            location_id=location_online.id, location_osm_id=None, location_osm_type=None
        )

    def test_proof_price_tag_fields(self):
        # ready_for_price_tag_validation
        self.assertRaises(
            ValidationError,
            ProofFactory,
            ready_for_price_tag_validation=True,
            type=proof_constants.TYPE_RECEIPT,
        )
        ProofFactory(
            ready_for_price_tag_validation=True,
            type=proof_constants.TYPE_PRICE_TAG,
        )
        # ready_for_price_tag_validation & ready_for_llm_processing
        self.assertRaises(
            ValidationError,
            ProofFactory,
            ready_for_price_tag_validation=True,
            ready_for_llm_processing=False,
            type=proof_constants.TYPE_PRICE_TAG,
        )
        ProofFactory(
            ready_for_price_tag_validation=False,
            ready_for_llm_processing=False,
            type=proof_constants.TYPE_PRICE_TAG,
        )

    def test_proof_receipt_fields(self):
        # receipt_price_count
        for RECEIPT_PRICE_COUNT_NOT_OK in [-5]:  # Decimal("45.10")
            with self.subTest(RECEIPT_PRICE_COUNT_NOT_OK=RECEIPT_PRICE_COUNT_NOT_OK):
                self.assertRaises(
                    ValidationError,
                    ProofFactory,
                    receipt_price_count=RECEIPT_PRICE_COUNT_NOT_OK,
                    type=proof_constants.TYPE_RECEIPT,
                )
        for RECEIPT_PRICE_COUNT_OK in [None, 0, 5]:
            with self.subTest(RECEIPT_PRICE_COUNT_OK=RECEIPT_PRICE_COUNT_OK):
                ProofFactory(
                    receipt_price_count=RECEIPT_PRICE_COUNT_OK,
                    type=proof_constants.TYPE_RECEIPT,
                )
        self.assertRaises(
            ValidationError,
            ProofFactory,
            receipt_price_count=5,
            type=proof_constants.TYPE_PRICE_TAG,
        )
        # receipt_price_total
        for RECEIPT_PRICE_TOTAL_NOT_OK in [-5]:
            with self.subTest(RECEIPT_PRICE_TOTAL_NOT_OK=RECEIPT_PRICE_TOTAL_NOT_OK):
                self.assertRaises(
                    ValidationError,
                    ProofFactory,
                    receipt_price_total=RECEIPT_PRICE_TOTAL_NOT_OK,
                    type=proof_constants.TYPE_RECEIPT,
                )
        for RECEIPT_PRICE_TOTAL_OK in [None, 0, 5, Decimal("45.10")]:
            with self.subTest(RECEIPT_PRICE_TOTAL_OK=RECEIPT_PRICE_TOTAL_OK):
                ProofFactory(
                    receipt_price_total=RECEIPT_PRICE_TOTAL_OK,
                    type=proof_constants.TYPE_RECEIPT,
                )
        self.assertRaises(
            ValidationError,
            ProofFactory,
            receipt_price_total=5,
            type=proof_constants.TYPE_PRICE_TAG,
        )
        # receipt_online_delivery_costs
        for RECEIPT_ONLINE_DELIVERY_COSTS_NOT_OK in [-5]:
            with self.subTest(
                RECEIPT_ONLINE_DELIVERY_COSTS_NOT_OK=RECEIPT_ONLINE_DELIVERY_COSTS_NOT_OK
            ):
                self.assertRaises(
                    ValidationError,
                    ProofFactory,
                    receipt_online_delivery_costs=RECEIPT_ONLINE_DELIVERY_COSTS_NOT_OK,
                    type=proof_constants.TYPE_RECEIPT,
                )
        for RECEIPT_ONLINE_DELIVERY_COSTS_OK in [None, 0, 5, Decimal("45.10")]:
            with self.subTest(
                RECEIPT_ONLINE_DELIVERY_COSTS_OK=RECEIPT_ONLINE_DELIVERY_COSTS_OK
            ):
                ProofFactory(
                    receipt_online_delivery_costs=RECEIPT_ONLINE_DELIVERY_COSTS_OK,
                    type=proof_constants.TYPE_RECEIPT,
                )
        self.assertRaises(
            ValidationError,
            ProofFactory,
            receipt_online_delivery_costs=5,
            type=proof_constants.TYPE_PRICE_TAG,
        )

    def test_proof_owner_fields(self):
        # owner_consumption: can be set only for consumption-type proofs
        for OWNER_CONSUMPTION_OK in [None, True, False]:
            for PROOF_TYPE in proof_constants.TYPE_GROUP_CONSUMPTION_LIST:
                with self.subTest(OWNER_CONSUMPTION_OK=OWNER_CONSUMPTION_OK):
                    ProofFactory(
                        type=PROOF_TYPE,
                        owner_consumption=OWNER_CONSUMPTION_OK,
                    )
        for OWNER_CONSUMPTION_OK in [None, False]:  # False: no effect
            for PROOF_TYPE in proof_constants.TYPE_GROUP_COMMUNITY_LIST:
                with self.subTest(OWNER_CONSUMPTION_OK=OWNER_CONSUMPTION_OK):
                    ProofFactory(
                        type=PROOF_TYPE,
                        owner_consumption=OWNER_CONSUMPTION_OK,
                    )
        for OWNER_CONSUMPTION_NOT_OK in [True]:
            for PROOF_TYPE in proof_constants.TYPE_GROUP_COMMUNITY_LIST:
                with self.subTest(OWNER_CONSUMPTION_NOT_OK=OWNER_CONSUMPTION_NOT_OK):
                    self.assertRaises(
                        ValidationError,
                        ProofFactory,
                        type=PROOF_TYPE,
                        owner_consumption=OWNER_CONSUMPTION_NOT_OK,
                    )
        # owner_comment
        for OWNER_COMMENT_OK in [None, "", "test"]:
            ProofFactory(owner_comment=OWNER_COMMENT_OK)

    def test_proof_count_increment(self):
        user_session = SessionFactory()
        location = LocationFactory()
        # before
        self.assertEqual(user_session.user.proof_count, 0)
        self.assertEqual(location.proof_count, 0)
        # create proof
        ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=location.osm_id,
            location_osm_type=location.osm_type,
            date="2024-01-01",
            owner=user_session.user.user_id,
        )
        # after
        user_session.user.refresh_from_db()
        location.refresh_from_db()
        self.assertEqual(user_session.user.proof_count, 1)
        self.assertEqual(location.proof_count, 1)

    def test_proof_post_save_delete_receipt_anonymization_prediction_non_draft_proof(
        self,
    ):
        """Receipt anonymization predictions must be deleted once a proof is not a draft
        anymore."""
        # create draft proof (receipt)
        proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            draft=True,
        )
        # create a receipt anonymization prediction
        ProofPredictionFactory(
            proof=proof,
            type=proof_constants.PROOF_PREDICTION_RECEIPT_ANONYMIZATION_TYPE,
        )
        proof.draft = False
        proof.save()
        self.assertIsNone(
            ProofPrediction.objects.filter(
                proof=proof,
                type=proof_constants.PROOF_PREDICTION_RECEIPT_ANONYMIZATION_TYPE,
            ).first()
        )


class ProofPropertyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location_osm_1 = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_osm_2 = LocationFactory(**LOCATION_OSM_NODE_6509705997)
        cls.proof_price_tag = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=cls.location_osm_1.osm_id,
            location_osm_type=cls.location_osm_1.osm_type,
        )
        PriceFactory(
            proof_id=cls.proof_price_tag.id,
            location_osm_id=cls.proof_price_tag.location.osm_id,
            location_osm_type=cls.proof_price_tag.location.osm_type,
            price=1.0,
        )
        PriceFactory(
            proof_id=cls.proof_price_tag.id,
            location_osm_id=cls.proof_price_tag.location.osm_id,
            location_osm_type=cls.proof_price_tag.location.osm_type,
            price=2.0,
        )
        cls.proof_receipt = ProofFactory(
            type=proof_constants.TYPE_RECEIPT, owner_consumption=True
        )
        PriceFactory(
            proof_id=cls.proof_receipt.id,
            location_osm_id=cls.location_osm_1.osm_id,
            location_osm_type=cls.location_osm_1.osm_type,
            price=2.0,
            currency="EUR",
            date="2024-06-30",
        )

    def test_is_type_single_shop(self):
        self.assertTrue(self.proof_price_tag.is_type_single_shop)

    def test_kind(self):
        self.assertEqual(self.proof_price_tag.kind, constants.KIND_COMMUNITY)
        self.assertEqual(self.proof_receipt.kind, constants.KIND_CONSUMPTION)

    def test_update_price_count(self):
        self.proof_price_tag.refresh_from_db()
        self.assertEqual(self.proof_price_tag.price_count, 2)  # price post_save
        # bulk delete prices to skip signals
        self.proof_price_tag.prices.all().delete()
        self.assertEqual(self.proof_price_tag.price_count, 2)  # should be 0
        # update_price_count() should fix price_count
        self.proof_price_tag.update_price_count()
        self.assertEqual(self.proof_price_tag.price_count, 0)  # all deleted

    def test_update_location(self):
        # existing
        self.proof_price_tag.refresh_from_db()
        self.location_osm_1.refresh_from_db()
        self.assertEqual(self.proof_price_tag.price_count, 2)
        self.assertEqual(self.proof_price_tag.location.id, self.location_osm_1.id)
        self.assertEqual(self.location_osm_1.price_count, 2 + 1)
        # update location
        self.proof_price_tag.update_location(
            location_osm_id=self.location_osm_2.osm_id,
            location_osm_type=self.location_osm_2.osm_type,
        )
        # check changes
        self.proof_price_tag.refresh_from_db()
        self.location_osm_1.refresh_from_db()
        self.location_osm_2.refresh_from_db()
        self.assertEqual(self.proof_price_tag.location, self.location_osm_2)
        self.assertEqual(self.proof_price_tag.price_count, 2)  # same
        self.assertEqual(self.proof_price_tag.location.price_count, 2)
        self.assertEqual(self.location_osm_1.price_count, 3 - 2)
        self.assertEqual(self.location_osm_2.price_count, 2)
        # update again, same location
        self.proof_price_tag.update_location(
            location_osm_id=self.location_osm_2.osm_id,
            location_osm_type=self.location_osm_2.osm_type,
        )
        self.proof_price_tag.refresh_from_db()
        self.location_osm_1.refresh_from_db()
        self.location_osm_2.refresh_from_db()
        self.assertEqual(self.proof_price_tag.location, self.location_osm_2)
        self.assertEqual(self.proof_price_tag.price_count, 2)
        self.assertEqual(self.proof_price_tag.location.price_count, 2)
        self.assertEqual(self.location_osm_1.price_count, 1)
        self.assertEqual(self.location_osm_2.price_count, 2)

    def test_set_missing_fields_from_prices(self):
        self.proof_receipt.refresh_from_db()
        self.assertTrue(self.proof_receipt.location is None)
        self.assertTrue(self.proof_receipt.date is None)
        self.assertTrue(self.proof_receipt.currency is None)
        self.assertEqual(self.proof_receipt.price_count, 1)
        self.assertTrue(self.proof_receipt.set_missing_fields_from_prices())
        self.assertEqual(self.proof_receipt.location, self.location_osm_1)
        self.assertEqual(
            self.proof_receipt.date, self.proof_receipt.prices.first().date
        )
        self.assertEqual(
            self.proof_receipt.currency, self.proof_receipt.prices.first().currency
        )

    def test_set_missing_fields_from_prices_without_location(self):
        proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        PriceFactory(proof_id=proof.id, location_osm_id=None, location_osm_type=None)
        proof.refresh_from_db()
        self.assertTrue(proof.location is None)
        proof.set_missing_fields_from_prices()  # does not crash
        proof.refresh_from_db()
        self.assertTrue(proof.location is None)
        self.assertEqual(proof.date, proof.prices.first().date)
        self.assertEqual(proof.currency, proof.prices.first().currency)

    def test_set_missing_fields_from_prices_with_online_location(self):
        location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        PriceFactory(
            proof_id=proof.id,
            location_id=location_online.id,
            location_osm_id=None,
            location_osm_type=None,
        )
        proof.refresh_from_db()
        self.assertTrue(proof.set_missing_fields_from_prices())  # date & currency
        # the location can't be filled from the ONLINE location: nothing to do
        self.assertFalse(proof.set_missing_fields_from_prices())


class ProofModelUpdateTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location_osm_1 = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_osm_2 = LocationFactory(**LOCATION_OSM_NODE_6509705997)
        cls.proof_price_tag = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=cls.location_osm_1.osm_id,
            location_osm_type=cls.location_osm_1.osm_type,
            currency="EUR",
            date="2024-06-30",
        )
        PriceFactory(
            proof_id=cls.proof_price_tag.id,
            location_osm_id=cls.proof_price_tag.location.osm_id,
            location_osm_type=cls.proof_price_tag.location.osm_type,
            price=1.0,
            currency="EUR",
            date="2024-06-30",
        )

    def test_proof_update(self):
        self.assertEqual(self.proof_price_tag.prices.count(), 1)
        # currency
        self.assertEqual(self.proof_price_tag.currency, "EUR")
        self.proof_price_tag.currency = "USD"
        self.proof_price_tag.save()
        self.proof_price_tag.refresh_from_db()
        self.assertEqual(self.proof_price_tag.currency, "USD")
        self.assertEqual(self.proof_price_tag.prices.first().currency, "USD")
        # date
        self.assertEqual(str(self.proof_price_tag.prices.first().date), "2024-06-30")
        self.proof_price_tag.date = "2024-07-01"
        self.proof_price_tag.save()
        self.proof_price_tag.refresh_from_db()
        self.assertEqual(str(self.proof_price_tag.date), "2024-07-01")
        self.assertEqual(str(self.proof_price_tag.prices.first().date), "2024-07-01")
        # location
        self.location_osm_1.refresh_from_db()
        self.assertEqual(self.proof_price_tag.location, self.location_osm_1)
        self.assertEqual(self.location_osm_1.proof_count, 1)
        self.proof_price_tag.location_osm_id = self.location_osm_2.osm_id
        self.proof_price_tag.location_osm_type = self.location_osm_2.osm_type
        self.proof_price_tag.save()
        self.proof_price_tag.refresh_from_db()
        self.assertEqual(self.proof_price_tag.location, self.location_osm_2)
        self.assertEqual(
            self.proof_price_tag.prices.first().location, self.location_osm_2
        )
        self.location_osm_1.refresh_from_db()
        self.location_osm_2.refresh_from_db()
        self.assertEqual(self.location_osm_1.proof_count, 1)  # TODO: should be 0
        self.assertEqual(self.location_osm_2.proof_count, 0)  # TODO: should be 1


class ProofModelDeleteTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.location = LocationFactory()
        cls.proof = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=cls.location.osm_id,
            location_osm_type=cls.location.osm_type,
            date="2024-01-01",
            owner=cls.user_session.user.user_id,
        )

    def test_proof_count_decrement(self):
        # before
        self.user_session.user.refresh_from_db()
        self.location.refresh_from_db()
        self.assertEqual(self.user_session.user.proof_count, 1)
        self.assertEqual(self.location.proof_count, 1)
        # delete proof
        self.proof.delete()
        # after
        self.user_session.user.refresh_from_db()
        self.location.refresh_from_db()
        self.assertEqual(self.user_session.user.proof_count, 0)
        self.assertEqual(self.location.proof_count, 0)

    def test_flags_are_kept_and_closed(self):
        proof_id = self.proof.id
        flag = Flag.objects.create(
            content_object=self.proof, reason=FlagReason.WRONG_TYPE
        )
        self.assertEqual(self.proof.flags.count(), 1)
        # delete proof
        self.proof.delete()
        # flag is kept (for moderation history) and closed
        self.assertEqual(Flag.objects.count(), 1)
        flag.refresh_from_db()
        self.assertEqual(flag.status, FlagStatus.CLOSED)
        self.assertEqual(flag.object_id, proof_id)
        self.assertIsNone(flag.content_object)

    def test_flags_are_kept_and_closed_on_queryset_delete(self):
        flag = Flag.objects.create(
            content_object=self.proof, reason=FlagReason.WRONG_TYPE
        )
        Proof.objects.filter(id=self.proof.id).delete()
        flag.refresh_from_db()
        self.assertEqual(flag.status, FlagStatus.CLOSED)


class ProofModelHistoryTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.location_osm_1 = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_osm_2 = LocationFactory(**LOCATION_OSM_NODE_6509705997)
        cls.proof = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=cls.location_osm_1.osm_id,
            location_osm_type=cls.location_osm_1.osm_type,
            date="2024-01-01",
            owner=cls.user_session.user.user_id,
        )

    def test_proof_history(self):
        self.assertEqual(self.proof.history.count(), 1)
        self.assertEqual(self.proof.history.first().history_type, "+")
        self.assertEqual(self.proof.history.first().history_user_id, None)
        # update the proof (date & location)
        self.proof.date = "2024-06-15"
        self.proof.location_osm_id = self.location_osm_2.osm_id
        self.proof.location_osm_type = self.location_osm_2.osm_type
        self.proof.save()
        self.assertEqual(self.proof.history.count(), 2)
        self.assertEqual(self.proof.history.first().history_type, "~")
        self.assertEqual(self.proof.history.first().history_user_id, None)
        fields_changed_list = [
            change.field
            for change in self.proof.history.first()
            .diff_against(self.proof.history.first().prev_record)
            .changes
        ]
        self.assertEqual(fields_changed_list, ["date", "location", "location_osm_id"])
        # update the proof on a field that does not trigger history
        self.proof.price_count += 1
        self.proof.save(update_fields=["price_count"])
        self.assertEqual(self.proof.history.count(), 3)  # empty change
        fields_changed_list = [
            change.field
            for change in self.proof.history.first()
            .diff_against(self.proof.history.first().prev_record)
            .changes
        ]
        self.assertEqual(fields_changed_list, [])
        # command to cleanup historical instances with 0 changes
        management.call_command("clean_duplicate_history", "--auto")
        self.assertEqual(Proof.history.filter(id=self.proof.id).count(), 2)  # removed
        # bulk update the proof (date)
        self.proof.date = "2024-08-30"
        bulk_update_with_history(
            [self.proof], Proof, ["date"], default_user="moderator-2"
        )
        self.assertEqual(self.proof.history.count(), 3)
        self.assertEqual(self.proof.history.first().history_type, "~")
        self.assertEqual(self.proof.history.first().history_user_id, "moderator-2")
        fields_changed_list = [
            change.field
            for change in self.proof.history.first()
            .diff_against(self.proof.history.first().prev_record)
            .changes
        ]
        self.assertEqual(fields_changed_list, ["date"])
        # delete the proof
        proof_id = self.proof.id
        self.proof._history_user = "moderator-3"
        self.proof.delete()
        self.assertEqual(Proof.history.filter(id=proof_id).count(), 4)
        self.assertEqual(Proof.history.filter(id=proof_id).first().history_type, "-")
        self.assertEqual(
            Proof.history.filter(id=proof_id).first().history_user_id, "moderator-3"
        )

    def test_proof_get_history_list(self):
        history_list = self.proof.get_history_list()
        self.assertEqual(len(history_list), 1)
        self.assertEqual(history_list[0]["history_type"], "+")
        self.assertEqual(len(history_list[0]["changes"]), 0)
        # update the proof
        self.proof.date = "2024-06-15"
        self.proof.save()
        history_list = self.proof.get_history_list()
        self.assertEqual(len(history_list), 2)
        self.assertEqual(history_list[0]["history_type"], "~")
        self.assertEqual(len(history_list[0]["changes"]), 1)
        self.assertEqual(history_list[0]["changes"][0]["field"], "date")
        self.assertEqual(str(history_list[0]["changes"][0]["old"]), "2024-01-01")
        self.assertEqual(str(history_list[0]["changes"][0]["new"]), "2024-06-15")
        # save the proof without changes
        self.proof.save()
        history_list = self.proof.get_history_list()
        self.assertEqual(len(history_list), 2)  # empty history entry ignored


class RunOCRTaskTest(TestCase):
    def test_fetch_and_save_ocr_data_success(self):
        response_data = {"responses": [{"textAnnotations": [{"description": "test"}]}]}
        with self.settings(GOOGLE_CLOUD_VISION_API_KEY="test_api_key"):
            # mock call to run_ocr_on_image
            with unittest.mock.patch(
                "open_prices.proofs.ml.ocr.run_ocr_on_image",
                return_value=response_data,
            ) as mock_run_ocr_on_image:
                with tempfile.TemporaryDirectory() as tmpdirname:
                    image_path = Path(f"{tmpdirname}/test.jpg")
                    with image_path.open("w") as f:
                        f.write("test")
                    output = fetch_and_save_ocr_data(image_path)
                    self.assertTrue(output)
                    mock_run_ocr_on_image.assert_called_once_with(
                        image_path, "test_api_key"
                    )
                    ocr_path = image_path.with_suffix(".json.gz")
                    self.assertTrue(ocr_path.is_file())

                    with gzip.open(ocr_path, "rt") as f:
                        actual_data = json.loads(f.read())
                        self.assertEqual(
                            set(actual_data.keys()), {"responses", "created_at"}
                        )
                        self.assertIsInstance(actual_data["created_at"], int)
                        self.assertEqual(
                            actual_data["responses"], response_data["responses"]
                        )

    def test_fetch_and_save_ocr_data_invalid_extension(self):
        with self.settings(GOOGLE_CLOUD_VISION_API_KEY="test_api_key"):
            with tempfile.TemporaryDirectory() as tmpdirname:
                image_path = Path(f"{tmpdirname}/test.bin")
                with image_path.open("w") as f:
                    f.write("test")
                output = fetch_and_save_ocr_data(image_path)
                self.assertFalse(output)


class MLModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create a white blank image
        cls.image = np.ones((100, 100, 3), dtype=np.uint8) * 255

    def test_open_proof_image_cv2(self):
        # file not found: error log
        proof = ProofFactory()
        with self.assertLogs("open_prices.proofs.utils", level="ERROR") as cm:
            self.assertIsNone(open_proof_image_cv2(proof))
            self.assertEqual(
                cm.output,
                [
                    f"ERROR:open_prices.proofs.utils:Proof file not found: {proof.file_path_full}"
                ],
            )
        with tempfile.TemporaryDirectory() as tmpdirname:
            NEW_IMAGE_DIR = Path(tmpdirname)
            with self.settings(IMAGE_DIR=NEW_IMAGE_DIR):
                # not a supported image type
                pdf_file_path = NEW_IMAGE_DIR / "1.pdf"
                pdf_file_path.write_text("test")
                proof = ProofFactory(file_path=pdf_file_path)
                self.assertIsNone(open_proof_image_cv2(proof))
                # supported image type
                file_path = NEW_IMAGE_DIR / "1.jpg"
                cv2.imwrite(file_path.as_posix(), self.image)
                proof = ProofFactory(file_path=file_path)
                image = open_proof_image_cv2(proof)
                self.assertEqual(image.shape, self.image.shape)

    def test_run_and_save_price_tag_detection_proof_deleted(self):
        proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        proof_id = proof.id
        proof.delete()
        from open_prices.proofs.models import Proof

        deleted_proof = Proof(id=proof_id)
        detect_price_tags_response = ObjectDetectionRawResult(
            num_detections=1,
            detection_boxes=np.array([[0.5, 0.5, 1.0, 1.0]]),
            detection_classes=np.array([0], dtype=int),
            detection_scores=np.array([0.98], dtype=np.float32),
            label_names=["price-tag"],
        )
        with unittest.mock.patch(
            "open_prices.proofs.ml.price_tags.detect_price_tags",
            return_value=detect_price_tags_response,
        ):
            result = run_and_save_price_tag_detection(self.image, deleted_proof)
            self.assertIsNone(result)

    def test_run_ml_models_for_receipt_proof(self):
        predict_proof_type_response = [
            ("RECEIPT", 0.9786477088928223),
            ("PRICE_TAG", 0.021345501765608788),
        ]

        # We save the image to a temporary file
        with tempfile.TemporaryDirectory() as tmpdirname:
            NEW_IMAGE_DIR = Path(tmpdirname)
            file_path = NEW_IMAGE_DIR / "1.jpg"
            cv2.imwrite(file_path.as_posix(), self.image)

            # change temporarily settings.IMAGE_DIR
            with self.settings(IMAGE_DIR=NEW_IMAGE_DIR):
                proof = ProofFactory(
                    file_path=file_path, type=proof_constants.TYPE_RECEIPT, draft=True
                )

                # Patch predict_proof_type to return a fixed response
                with (
                    unittest.mock.patch(
                        "open_prices.proofs.ml.classification.predict_proof_type",
                        return_value=predict_proof_type_response,
                    ) as mock_predict_proof_type,
                    unittest.mock.patch(
                        "open_prices.proofs.ml.price_tags.detect_price_tags",
                        return_value=None,
                    ) as mock_detect_price_tags,
                    unittest.mock.patch(
                        "open_prices.proofs.ml.receipt_anonymization.anonymize_receipt",
                        return_value=AnonymizationResult(words=[]),
                    ) as mock_anonymize_receipt,
                ):
                    # the image is read from the proof file
                    run_and_save_proof_type_prediction(None, proof)
                    run_and_save_price_tag_detection(None, proof)
                    run_and_save_receipt_anonymization_prediction(None, proof)
                    mock_predict_proof_type.assert_called_once()
                    # not a price tag proof
                    mock_detect_price_tags.assert_not_called()
                    mock_anonymize_receipt.assert_called_once()

                    proof_type_prediction = proof.predictions.filter(
                        type=proof_constants.PROOF_PREDICTION_CLASSIFICATION_TYPE
                    ).first()
                self.assertIsNotNone(proof_type_prediction)
                self.assertEqual(
                    proof_type_prediction.type,
                    proof_constants.PROOF_PREDICTION_CLASSIFICATION_TYPE,
                )

                self.assertEqual(
                    proof_type_prediction.model_name, "price_proof_classification"
                )
                self.assertEqual(
                    proof_type_prediction.model_version,
                    "price_proof_classification-1.0",
                )
                self.assertEqual(proof_type_prediction.value, "RECEIPT")
                self.assertEqual(
                    proof_type_prediction.max_confidence, 0.9786477088928223
                )
                self.assertEqual(
                    proof_type_prediction.data,
                    {
                        "prediction": [
                            {"label": "RECEIPT", "score": 0.9786477088928223},
                            {"label": "PRICE_TAG", "score": 0.021345501765608788},
                        ]
                    },
                )

                price_tag_prediction = proof.predictions.filter(
                    type=proof_constants.PROOF_PREDICTION_OBJECT_DETECTION_TYPE
                ).first()
                self.assertIsNone(price_tag_prediction)

                receipt_anonymization_prediction = proof.predictions.filter(
                    type=proof_constants.PROOF_PREDICTION_RECEIPT_ANONYMIZATION_TYPE
                ).first()
                self.assertIsNotNone(receipt_anonymization_prediction)

                # prediction_count was incremented
                proof.refresh_from_db()
                # 2 predictions: one price tag prediction, one receipt anonymization
                self.assertEqual(proof.prediction_count, 2)

                # cleanup
                proof_type_prediction.delete()
                receipt_anonymization_prediction.delete()
                proof.delete()

    def test_run_ml_models_for_price_tag_proof(self):
        predict_proof_type_response = [
            ("SHELF", 0.9786477088928223),
            ("PRICE_TAG", 0.021345501765608788),
        ]
        detect_price_tags_response = ObjectDetectionRawResult(
            num_detections=1,
            detection_boxes=np.array([[0.5, 0.5, 1.0, 1.0]]),
            detection_classes=np.array([0], dtype=int),
            detection_scores=np.array([0.98], dtype=np.float32),
            label_names=["price-tag"],
        )

        # We save the image to a temporary file
        with tempfile.TemporaryDirectory() as tmpdirname:
            NEW_IMAGE_DIR = Path(tmpdirname)
            file_path = NEW_IMAGE_DIR / "1.jpg"
            cv2.imwrite(file_path.as_posix(), self.image)

            # change temporarily settings.IMAGE_DIR
            with self.settings(IMAGE_DIR=NEW_IMAGE_DIR):
                proof = ProofFactory(
                    file_path=file_path, type=proof_constants.TYPE_PRICE_TAG
                )

                # Patch predict_proof_type to return a fixed response
                with (
                    unittest.mock.patch(
                        "open_prices.proofs.ml.classification.predict_proof_type",
                        return_value=predict_proof_type_response,
                    ) as mock_predict_proof_type,
                    unittest.mock.patch(
                        "open_prices.proofs.ml.price_tags.detect_price_tags",
                        return_value=detect_price_tags_response,
                    ) as mock_detect_price_tags,
                ):
                    # the image is read from the proof file
                    run_and_save_proof_type_prediction(None, proof)
                    run_and_save_price_tag_detection(None, proof)
                    mock_predict_proof_type.assert_called_once()
                    mock_detect_price_tags.assert_called_once()

                proof_type_prediction = proof.predictions.filter(
                    type=proof_constants.PROOF_PREDICTION_CLASSIFICATION_TYPE
                ).first()
                self.assertIsNotNone(proof_type_prediction)
                self.assertEqual(
                    proof_type_prediction.type,
                    proof_constants.PROOF_PREDICTION_CLASSIFICATION_TYPE,
                )

                self.assertEqual(
                    proof_type_prediction.model_name, "price_proof_classification"
                )
                self.assertEqual(
                    proof_type_prediction.model_version,
                    "price_proof_classification-1.0",
                )
                self.assertEqual(proof_type_prediction.value, "SHELF")
                self.assertEqual(
                    proof_type_prediction.max_confidence, 0.9786477088928223
                )
                self.assertEqual(
                    proof_type_prediction.data,
                    {
                        "prediction": [
                            {"label": "SHELF", "score": 0.9786477088928223},
                            {"label": "PRICE_TAG", "score": 0.021345501765608788},
                        ]
                    },
                )

                price_tag_objects_prediction = proof.predictions.filter(
                    type=proof_constants.PROOF_PREDICTION_OBJECT_DETECTION_TYPE
                ).first()
                self.assertIsNotNone(price_tag_objects_prediction)
                self.assertEqual(
                    price_tag_objects_prediction.type,
                    proof_constants.PROOF_PREDICTION_OBJECT_DETECTION_TYPE,
                )
                self.assertEqual(
                    price_tag_objects_prediction.model_name, "price_tag_detection"
                )
                self.assertEqual(
                    price_tag_objects_prediction.model_version,
                    "price_tag_detection-1.0",
                )
                self.assertIsNone(price_tag_objects_prediction.value)
                self.assertAlmostEqual(
                    price_tag_objects_prediction.max_confidence, 0.98
                )
                self.assertIn("objects", price_tag_objects_prediction.data)
                objects = price_tag_objects_prediction.data["objects"]
                self.assertEqual(len(objects), 1)
                self.assertEqual(objects[0]["label"], "price-tag")
                self.assertAlmostEqual(objects[0]["score"], 0.98)
                self.assertEqual(objects[0]["bounding_box"], [0.5, 0.5, 1.0, 1.0])

                # the detected price tag was created
                self.assertEqual(PriceTag.objects.filter(proof=proof).count(), 1)
                # price tag ML models are run in the PriceTag post_save signal
                # (muted in tests)
                self.assertFalse(
                    PriceTagPrediction.objects.filter(price_tag__proof=proof).exists()
                )

                # prediction_count was incremented
                proof.refresh_from_db()
                self.assertEqual(proof.prediction_count, 2)

                # cleanup
                proof_type_prediction.delete()
                price_tag_objects_prediction.delete()
                proof.delete()

    def test_run_and_save_proof_type_prediction_already_exists(self):
        proof = ProofFactory()
        ProofPredictionFactory(
            proof=proof,
            type=proof_constants.PROOF_PREDICTION_CLASSIFICATION_TYPE,
            model_name=proof_classification_model_config.model_name,
            model_version=proof_classification_model_config.model_version,
        )
        result = run_and_save_proof_type_prediction(self.image, proof)
        self.assertIsNone(result)

    def test_run_and_save_price_tag_detection_already_exists(self):
        with tempfile.TemporaryDirectory() as tmpdirname:
            NEW_IMAGE_DIR = Path(tmpdirname)
            file_path = NEW_IMAGE_DIR / "1.jpg"
            cv2.imwrite(file_path.as_posix(), self.image)

            # change temporarily settings.IMAGE_DIR
            with self.settings(IMAGE_DIR=NEW_IMAGE_DIR):
                proof = ProofFactory(
                    file_path=file_path, type=proof_constants.TYPE_PRICE_TAG
                )
                ProofPredictionFactory(
                    proof=proof,
                    type=proof_constants.PROOF_PREDICTION_OBJECT_DETECTION_TYPE,
                    model_name=PRICE_TAG_DETECTOR_MODEL_NAME,
                    model_version=PRICE_TAG_DETECTOR_MODEL_VERSION,
                    data={
                        "objects": [
                            {
                                "label": "price_tag",
                                "score": 0.98,
                                "bounding_box": [0.5, 0.5, 1.0, 1.0],
                            },
                            {
                                "label": "price_tag",
                                "score": 0.8,
                                "bounding_box": [0.1, 0.1, 0.2, 0.2],
                            },
                        ]
                    },
                )

                result = run_and_save_price_tag_detection(self.image, proof)
        self.assertIsNone(result)
        price_tags = PriceTag.objects.filter(proof=proof).all()
        self.assertEqual(len(price_tags), 2)
        self.assertEqual(price_tags[0].bounding_box, [0.5, 0.5, 1.0, 1.0])
        self.assertEqual(price_tags[1].bounding_box, [0.1, 0.1, 0.2, 0.2])
        # classification is run in the PriceTag post_save signal (muted in tests)
        self.assertEqual(price_tags[0].tags, [])
        self.assertEqual(price_tags[1].tags, [])

    def test_create_price_tags_from_proof_prediction(self):
        with tempfile.TemporaryDirectory() as tmpdirname:
            NEW_IMAGE_DIR = Path(tmpdirname)
            file_path = NEW_IMAGE_DIR / "1.jpg"
            cv2.imwrite(file_path.as_posix(), self.image)

            # change temporarily settings.IMAGE_DIR
            with self.settings(IMAGE_DIR=NEW_IMAGE_DIR):
                proof = ProofFactory(
                    file_path=file_path, type=proof_constants.TYPE_PRICE_TAG
                )
                proof_prediction = ProofPredictionFactory(
                    proof=proof,
                    type=proof_constants.PROOF_PREDICTION_OBJECT_DETECTION_TYPE,
                    model_name=PRICE_TAG_DETECTOR_MODEL_NAME,
                    model_version=PRICE_TAG_DETECTOR_MODEL_VERSION,
                    data={
                        "objects": [
                            {
                                "label": "price_tag",
                                "score": 0.98,
                                "bounding_box": [0.5, 0.5, 1.0, 1.0],
                            },
                            {
                                "label": "price_tag",
                                "score": 0.45,
                                "bounding_box": [0.1, 0.1, 0.2, 0.2],
                            },
                            {
                                "label": "price_tag",
                                "score": 0.4,
                                "bounding_box": [0.1, 0.1, 0.2, 0.2],
                            },
                        ]
                    },
                )
                before = timezone.now()

                results = create_price_tags_from_proof_prediction(
                    proof, proof_prediction, threshold=0.41
                )
        after = timezone.now()
        self.assertEqual(len(results), 2)
        price_tags = PriceTag.objects.filter(proof=proof).all()
        self.assertEqual(len(price_tags), 2)

        price_tag = results[0]
        self.assertEqual(price_tag.bounding_box, [0.5, 0.5, 1.0, 1.0])
        self.assertGreater(price_tag.created, before)
        self.assertLess(price_tag.created, after)
        self.assertGreater(price_tag.updated, before)
        self.assertLess(price_tag.updated, after)
        self.assertEqual(price_tag.status, None)
        self.assertEqual(price_tag.created_by, None)
        self.assertEqual(price_tag.updated_by, None)
        # classification is run in the PriceTag post_save signal (muted in tests)
        self.assertEqual(price_tag.tags, [])

    def test_run_and_save_price_tag_classification_from_id(self):
        with tempfile.TemporaryDirectory() as tmpdirname:
            NEW_IMAGE_DIR = Path(tmpdirname)
            file_path = NEW_IMAGE_DIR / "1.jpg"
            cv2.imwrite(file_path.as_posix(), self.image)

            # change temporarily settings.IMAGE_DIR
            with self.settings(IMAGE_DIR=NEW_IMAGE_DIR):
                proof = ProofFactory(
                    file_path=file_path, type=proof_constants.TYPE_PRICE_TAG
                )
                price_tag = PriceTagFactory(
                    proof=proof, bounding_box=[0.5, 0.5, 1.0, 1.0]
                )
                with unittest.mock.patch(
                    "open_prices.proofs.ml.price_tags.predict_price_tag_type",
                    return_value=[
                        ("high-quality", 0.96),
                        ("medium-quality", 0.03),
                        ("invalid", 0.01),
                    ],
                ):
                    run_and_save_price_tag_classification_from_id(price_tag.id)
        price_tag.refresh_from_db()
        self.assertEqual(price_tag.tags, ["high-quality"])
        self.assertTrue(
            PriceTagPrediction.objects.filter(
                price_tag=price_tag,
                type=proof_constants.PRICE_TAG_CLASSIFICATION_TYPE,
            ).exists()
        )

    def test_extract_from_price_tag(self):
        with unittest.mock.patch(
            "open_prices.proofs.ml.price_tags.genai.Client"
        ) as mock_client_class:
            mock_generate_content = unittest.mock.MagicMock()
            mock_client = unittest.mock.MagicMock()
            mock_client.models.generate_content = mock_generate_content
            # we use a context manager around Client() to open/close the underlying
            # connection. That's why we need to set the return value of __enter__
            # to our mock_client, so that when the context manager is entered, it
            # returns our mock_client that has the mocked generate_content method.
            mock_client_class.return_value.__enter__.return_value = mock_client
            extract_from_price_tag(self.image)
            client_creation_kwargs = mock_client_class.call_args.kwargs
            self.assertEqual(
                set(client_creation_kwargs.keys()), {"credentials", "project"}
            )
            self.assertEqual(client_creation_kwargs["project"], "robotoff")

            generate_content_kwargs = mock_generate_content.call_args.kwargs
            self.assertEqual(
                set(generate_content_kwargs.keys()), {"model", "contents", "config"}
            )
            self.assertEqual(generate_content_kwargs["model"], "gemini-3-flash-preview")
            self.assertEqual(len(generate_content_kwargs["contents"]), 2)
            self.assertEqual(
                generate_content_kwargs["contents"][0],
                "Here is one picture containing a price label, extract information from it. If you cannot decode an attribute, set it to an empty string.",
            )
            # Validate the image part is now a genai.types.Part with WebP bytes
            self.assertIsInstance(generate_content_kwargs["contents"][1], types.Part)
            self.assertEqual(
                generate_content_kwargs["contents"][1].inline_data.mime_type,
                "image/webp",
            )
            self.assertEqual(
                generate_content_kwargs["config"].thinking_config.thinking_level.name,
                "MINIMAL",
            )

    def test_extract_from_price_tag_image_not_compressed_again(self):
        # a noisy image: changed by any lossy compression
        image = np.random.default_rng(0).integers(
            0, 256, size=(300, 2000, 3), dtype=np.uint8
        )
        with unittest.mock.patch(
            "open_prices.proofs.ml.price_tags.genai.Client"
        ) as mock_client_class:
            mock_client = mock_client_class.return_value.__enter__.return_value
            extract_from_price_tag(image)
        image_part = mock_client.models.generate_content.call_args.kwargs["contents"][1]
        sent_image = cv2.imdecode(
            np.frombuffer(image_part.inline_data.data, dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )
        # resized (max 1024), then sent in lossless WebP
        self.assertEqual(sent_image.shape[:2], (153, 1024))
        self.assertTrue(
            np.array_equal(sent_image, generate_image_thumbnail_cv2(image, 1024))
        )

    def test_run_and_save_price_tag_extraction(self):
        ProductFactory(code="3017620422003")
        label = Label(
            type="PRODUCT",
            prices=[LabelPrice(price=2.5, currency="EUR", price_per=Unit.UNIT)],
            origin=None,
            organic=False,
            barcode="3017620422003",
            product_name="Nutella",
        )
        gemini_response = unittest.mock.MagicMock(parsed=label, text="", candidates=[])
        with tempfile.TemporaryDirectory() as tmpdirname:
            NEW_IMAGE_DIR = Path(tmpdirname)
            file_path = NEW_IMAGE_DIR / "1.jpg"
            cv2.imwrite(file_path.as_posix(), self.image)

            # change temporarily settings.IMAGE_DIR
            with self.settings(IMAGE_DIR=NEW_IMAGE_DIR):
                proof = ProofFactory(
                    file_path=file_path, type=proof_constants.TYPE_PRICE_TAG
                )
                price_tag = PriceTagFactory(
                    proof=proof, bounding_box=[0.5, 0.5, 1.0, 1.0]
                )
                with unittest.mock.patch(
                    "open_prices.proofs.ml.price_tags.extract_from_price_tag",
                    return_value=gemini_response,
                ) as mock_extract:
                    prediction = run_and_save_price_tag_extraction(price_tag)
                    mock_extract.assert_called_once()
        self.assertIsNotNone(prediction)
        self.assertEqual(prediction.price_tag, price_tag)
        self.assertEqual(prediction.type, proof_constants.PRICE_TAG_EXTRACTION_TYPE)
        self.assertEqual(prediction.data["barcode"], "3017620422003")
        self.assertEqual(prediction.data["raw_barcode"], "3017620422003")
        # the barcode exists in DB: no similar barcodes search
        self.assertEqual(prediction.data["similar_barcodes"], [])

    def test_run_and_save_price_tag_extraction_failed(self):
        gemini_response = unittest.mock.MagicMock(parsed=None, text="error")
        with tempfile.TemporaryDirectory() as tmpdirname:
            NEW_IMAGE_DIR = Path(tmpdirname)
            file_path = NEW_IMAGE_DIR / "1.jpg"
            cv2.imwrite(file_path.as_posix(), self.image)

            # change temporarily settings.IMAGE_DIR
            with self.settings(IMAGE_DIR=NEW_IMAGE_DIR):
                proof = ProofFactory(
                    file_path=file_path, type=proof_constants.TYPE_PRICE_TAG
                )
                price_tag = PriceTagFactory(proof=proof)
                with unittest.mock.patch(
                    "open_prices.proofs.ml.price_tags.extract_from_price_tag",
                    return_value=gemini_response,
                ):
                    prediction = run_and_save_price_tag_extraction(price_tag)
        self.assertIsNone(prediction)
        self.assertFalse(
            PriceTagPrediction.objects.filter(
                price_tag=price_tag, type=proof_constants.PRICE_TAG_EXTRACTION_TYPE
            ).exists()
        )


class PriceTagFixExtractedBarcodeTest(TestCase):
    def test_fix_extracted_barcode(self):
        for currency, barcode, expected_barcode in [
            # USA & Canada: add the missing check digit
            ("USD", "9948252990", "0099482529901"),  # 10 digits
            ("CAD", "9948252440", "0099482524401"),  # 10 digits (price_tag_id 345747)
            ("CAD", "66159400032", "0661594000328"),  # 11 digits (price_tag_id 345991)
            # already valid: unchanged
            ("CAD", "0099482524401", "0099482524401"),
            # other currencies: only normalized
            ("EUR", "9948252440", "0009948252440"),
            (None, "9948252440", "0009948252440"),
        ]:
            with self.subTest(currency=currency, barcode=barcode):
                self.assertEqual(
                    fix_extracted_barcode(barcode, Proof(currency=currency)),
                    expected_barcode,
                )


class PriceTagExtractionNotReadyForLLMProcessingTest(TestCase):
    def setUp(self):
        # a real image: the extraction would otherwise stop before the model
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        file_path = Path(tmp_dir.name) / "1.jpg"
        cv2.imwrite(file_path.as_posix(), np.zeros((100, 100, 3), dtype=np.uint8))
        self.proof = ProofFactory(
            file_path=file_path,
            type=proof_constants.TYPE_PRICE_TAG,
            ready_for_llm_processing=False,
        )
        self.price_tag = PriceTagFactory(
            proof=self.proof, bounding_box=[0.5, 0.5, 1.0, 1.0]
        )

    def test_run_and_save_price_tag_extraction(self):
        with unittest.mock.patch(
            "open_prices.proofs.ml.price_tags.extract_from_price_tag"
        ) as mock_extract:
            self.assertIsNone(run_and_save_price_tag_extraction(self.price_tag))
        mock_extract.assert_not_called()

    def test_update_price_tag_extraction(self):
        PriceTagPrediction.objects.create(
            price_tag=self.price_tag,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            model_name="gemini",
            model_version="1",
            data={},
        )
        with unittest.mock.patch(
            "open_prices.proofs.ml.price_tags.extract_from_price_tag"
        ) as mock_extract:
            self.assertIsNone(update_price_tag_extraction(self.price_tag.id))
        mock_extract.assert_not_called()


class LabelSelectedPriceTest(TestCase):
    def build_label(self, type, prices):
        return Label(
            type=type,
            prices=[
                LabelPrice(price=price, currency="EUR", price_per=price_per)
                for (price, price_per) in prices
            ],
            origin=None,
            organic=False,
            barcode="",
            product_name="",
        )

    def test_selected_price_category(self):
        for prices, expected in [
            # price per KILOGRAM first
            ([(3, Unit.UNIT), (2, Unit.KILOGRAM)], (2, Unit.KILOGRAM)),
            ([(10, Unit.LITER), (2, Unit.KILOGRAM)], (2, Unit.KILOGRAM)),
            # then price per LITER (no longer converted to KILOGRAM)
            ([(10, Unit.LITER)], (10, Unit.LITER)),
            ([(5, Unit.UNIT), (10, Unit.LITER)], (10, Unit.LITER)),
            # then price per UNIT
            ([(3, Unit.UNIT)], (3, Unit.UNIT)),
        ]:
            with self.subTest(prices=prices):
                selected_price = self.build_label("CATEGORY", prices).selected_price
                self.assertEqual(selected_price.price, expected[0])
                self.assertEqual(selected_price.price_per, expected[1])

    def test_selected_price_category_discounted_per_liter(self):
        label = self.build_label("CATEGORY", [(10, Unit.LITER), (8, Unit.LITER)])
        label.prices[1].price_is_discounted = True
        label.prices[1].discount_type = DiscountType.SALE
        selected_price = label.selected_price
        self.assertEqual(selected_price.price, 8)
        self.assertEqual(selected_price.price_per, Unit.LITER)
        self.assertTrue(selected_price.price_is_discounted)
        self.assertEqual(selected_price.price_without_discount, 10)

    def test_selected_price_product(self):
        # only the price per UNIT is considered
        selected_price = self.build_label(
            "PRODUCT", [(15, Unit.LITER), (3, Unit.UNIT)]
        ).selected_price
        self.assertEqual(selected_price.price, 3)
        self.assertEqual(selected_price.price_per, Unit.UNIT)
        self.assertIsNone(
            self.build_label("PRODUCT", [(15, Unit.LITER)]).selected_price
        )


class TestSelectProofImageDir(TestCase):
    def test_select_proof_image_dir_no_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            images_dir = Path(tmpdir) / "images"
            images_dir.mkdir()
            selected_dir = select_proof_image_dir(images_dir)
            self.assertEqual(selected_dir, images_dir / "0001")

    def test_select_proof_image_dir_existing_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            images_dir = Path(tmpdir) / "images"
            images_dir.mkdir()
            (images_dir / "0001").mkdir()
            selected_dir = select_proof_image_dir(images_dir)
            self.assertEqual(selected_dir, images_dir / "0001")

    def test_select_proof_image_dir_existing_dir_second_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            images_dir = Path(tmpdir) / "images"
            images_dir.mkdir()
            (images_dir / "0001").mkdir()
            (images_dir / "0002").mkdir()
            selected_dir = select_proof_image_dir(images_dir)
            self.assertEqual(selected_dir, images_dir / "0002")

    def test_select_proof_image_dir_existing_dir_create_new_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            images_dir = Path(tmpdir) / "images"
            images_dir.mkdir()
            (images_dir / "0001").mkdir()
            (images_dir / "0001" / "0001.jpg").touch()
            selected_dir = select_proof_image_dir(images_dir, max_images_per_dir=1)
            self.assertEqual(selected_dir, images_dir / "0002")


class PriceTagQuerySetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.price_product = PriceFactory(
            type=price_constants.TYPE_PRODUCT,
            product_code="0123456789100",
            price=1.5,
            proof=cls.proof,
            location=cls.proof.location,
            # product_name="NAME",
        )
        cls.price_tag_product = PriceTagFactory(
            bounding_box=[0.1, 0.1, 0.2, 0.2],
            proof=cls.proof,
            price=cls.price_product,
            status=proof_constants.PriceTagStatus.linked_to_price.value,
            tags=["prediction-found-product"],
        )
        PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_product,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": {
                    "price": 1.5,
                    "wit_vat": True,
                    "currency": "EUR",
                    "price_per": "UNIT",
                    "price_is_discounted": False,
                },
                "barcode": "0123456789100",
                "category": "other",
                "product_name": "NAME",
            },
        )
        PriceTagFactory(
            bounding_box=[0.1, 0.1, 0.2, 0.2],
            proof=cls.proof,
        )

    def test_status_unknown(self):
        self.assertEqual(PriceTag.objects.count(), 2)
        self.assertEqual(PriceTag.objects.status_unknown().count(), 1)

    def test_status_linked_to_price(self):
        self.assertEqual(PriceTag.objects.count(), 2)
        self.assertEqual(PriceTag.objects.status_linked_to_price().count(), 1)

    def test_has_price_product_name_empty(self):
        self.assertEqual(PriceTag.objects.count(), 2)
        self.assertEqual(PriceTag.objects.has_price_product_name_empty().count(), 2)
        Price.objects.filter(id=self.price_product.id).update(product_name="NAME")
        self.assertEqual(PriceTag.objects.has_price_product_name_empty().count(), 1)

    def test_has_tag(self):
        self.assertEqual(PriceTag.objects.count(), 2)
        self.assertEqual(
            PriceTag.objects.has_tag("prediction-found-product").count(), 1
        )
        self.assertEqual(PriceTag.objects.has_tag("unknown").count(), 0)


class PriceTagModelTest(TestCase):
    def test_create_price_tag_invalid_bounding_box_length(self):
        with self.assertRaises(ValidationError) as cm:
            PriceTagFactory(
                bounding_box=[0.1, 0.2], proof__type=proof_constants.TYPE_PRICE_TAG
            )
        self.assertEqual(
            str(cm.exception),
            "{'bounding_box': ['Should have 4 values.']}",
        )

    def test_create_price_tag_invalid_bounding_box_value(self):
        with self.assertRaises(ValidationError) as cm:
            PriceTagFactory(
                bounding_box=None, proof__type=proof_constants.TYPE_PRICE_TAG
            )
        self.assertEqual(
            str(cm.exception),
            "{'bounding_box': ['This field cannot be null.']}",
        )

        with self.assertRaises(ValidationError) as cm:
            PriceTagFactory(
                bounding_box=["st", 0.2, 0.3, 0.4],
                proof__type=proof_constants.TYPE_PRICE_TAG,
            )
        self.assertEqual(
            str(cm.exception),
            "{'bounding_box': ['Values should be floats.']}",
        )

        with self.assertRaises(ValidationError) as cm:
            PriceTagFactory(
                bounding_box=[0.1, 1.2, 0.3, 0.4],
                proof__type=proof_constants.TYPE_PRICE_TAG,
            )
        self.assertEqual(
            str(cm.exception),
            "{'bounding_box': ['Values should be between 0 and 1.']}",
        )

        with self.assertRaises(ValidationError) as cm:
            PriceTagFactory(
                bounding_box=[0.5, 0.1, 0.4, 0.4],
                proof__type=proof_constants.TYPE_PRICE_TAG,
            )
        self.assertEqual(
            str(cm.exception),
            "{'bounding_box': ['Values should be in the format [y_min, x_min, y_max, x_max].']}",
        )

    def test_create_price_tag_invalid_proof_type(self):
        with self.assertRaises(ValidationError) as cm:
            PriceTagFactory(
                bounding_box=[0.1, 0.1, 0.2, 0.2],
                proof__type=proof_constants.TYPE_RECEIPT,
            )
        self.assertEqual(
            str(cm.exception),
            "{'proof': ['Should have type PRICE_TAG.']}",
        )

    def test_delete_price_should_update_price_tag(self):
        proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        price_tag = PriceTagFactory(proof=proof)
        price = PriceFactory(proof=proof, location=proof.location)
        price_tag.price_id = price.id
        price_tag.status = proof_constants.PriceTagStatus.linked_to_price.value
        price_tag.save()
        # delete price
        price.delete()
        price_tag.refresh_from_db()
        self.assertIsNone(price_tag.price_id)
        self.assertIsNone(price_tag.status)


class PriceTagPropertyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        ProductFactory(**PRODUCT_8001505005707)
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.price_tag_product = PriceTagFactory(
            bounding_box=[0.1, 0.1, 0.2, 0.2],
            proof=cls.proof,
        )
        PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_product,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": {
                    "price": 10,
                    "wit_vat": True,
                    "currency": "EUR",
                    "price_per": "UNIT",
                    "price_is_discounted": False,
                },
                "barcode": "8001505005707",
                "category": "other",
                "product_name": "NOCCIOLATA 700G",
            },
        )
        cls.price_tag_category = PriceTagFactory(
            bounding_box=[0.2, 0.2, 0.3, 0.3],
            proof=cls.proof,
        )
        PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_category,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": {
                    "price": 2.5,
                    "wit_vat": True,
                    "currency": "EUR",
                    "price_per": "KILOGRAM",
                    "price_is_discounted": False,
                },
                "barcode": "",
                "category": "en:tomatoes",
                "product_name": "TOMATES",
            },
        )
        cls.price_tag_empty = PriceTagFactory(
            bounding_box=[0.3, 0.3, 0.4, 0.4],
            proof=cls.proof,
        )
        PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_category,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={},
        )

        cls.price_tag_with_multiple_predictions = PriceTagFactory(
            bounding_box=[0.1, 0.1, 0.2, 0.2],
            proof=cls.proof,
        )
        PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_with_multiple_predictions,
            type=proof_constants.PRICE_TAG_CLASSIFICATION_TYPE,
            data={
                "prediction": [
                    {"label": "high-quality", "score": 0.96},
                    {"label": "medium-quality", "score": 0.03},
                    {"label": "invalid", "score": 0.01},
                ]
            },
        )
        PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_with_multiple_predictions,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": {
                    "price": 10,
                    "wit_vat": True,
                    "currency": "EUR",
                    "price_per": "UNIT",
                    "price_is_discounted": False,
                },
                "barcode": "8001505005707",
                "category": "other",
                "product_name": "NOCCIOLATA 700G",
            },
        )

    def test_get_predicted_price(self):
        self.assertEqual(self.price_tag_product.get_predicted_price(), 10)
        self.assertEqual(self.price_tag_category.get_predicted_price(), 2.5)
        self.assertEqual(self.price_tag_empty.get_predicted_price(), None)
        self.assertEqual(
            self.price_tag_with_multiple_predictions.get_predicted_price(), 10
        )

    def test_get_predicted_barcode(self):
        self.assertEqual(
            self.price_tag_product.get_predicted_barcode(), "8001505005707"
        )
        self.assertEqual(self.price_tag_category.get_predicted_barcode(), "")
        self.assertEqual(self.price_tag_empty.get_predicted_barcode(), None)
        self.assertEqual(
            self.price_tag_with_multiple_predictions.get_predicted_barcode(),
            "8001505005707",
        )

    def test_get_predicted_category(self):
        self.assertEqual(self.price_tag_product.get_predicted_category(), "other")
        self.assertEqual(
            self.price_tag_category.get_predicted_category(), "en:tomatoes"
        )
        self.assertEqual(self.price_tag_empty.get_predicted_category(), None)
        self.assertEqual(
            self.price_tag_with_multiple_predictions.get_predicted_category(), "other"
        )

    def test_get_predicted_product_name(self):
        self.assertEqual(
            self.price_tag_product.get_predicted_product_name(),
            "NOCCIOLATA 700G",
        )
        self.assertEqual(
            self.price_tag_category.get_predicted_product_name(), "TOMATES"
        )
        self.assertEqual(self.price_tag_empty.get_predicted_product_name(), None)
        self.assertEqual(
            self.price_tag_with_multiple_predictions.get_predicted_product_name(),
            "NOCCIOLATA 700G",
        )


class PriceTagPredictionTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        ProductFactory(**PRODUCT_8001505005707)
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.price_tag_product = PriceTagFactory(
            bounding_box=[0.1, 0.1, 0.2, 0.2],
            proof=cls.proof,
        )
        cls.price_tag_product_prediction = PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_product,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": {
                    "price": 10,
                    "wit_vat": True,
                    "currency": "EUR",
                    "price_per": "UNIT",
                    "price_is_discounted": False,
                },
                "barcode": "8001505005707",
                "category": "other",
                "product_name": "NOCCIOLATA 700G",
            },
        )
        cls.price_tag_category = PriceTagFactory(
            bounding_box=[0.2, 0.2, 0.3, 0.3],
            proof=cls.proof,
        )
        cls.price_tag_category_prediction = PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_category,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": {
                    "price": 2.5,
                    "wit_vat": True,
                    "currency": "EUR",
                    "price_per": "KILOGRAM",
                    "price_is_discounted": False,
                },
                "barcode": "",
                "category": "en:tomatoes",  # product in schema_version 1.0
                "product_name": "TOMATES",
            },
        )
        cls.price_tag_empty = PriceTagFactory(
            bounding_box=[0.3, 0.3, 0.4, 0.4],
            proof=cls.proof,
        )
        cls.price_tag_empty_prediction = PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_empty,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={},
        )
        cls.price_tag_without = PriceTagFactory(
            bounding_box=[0.4, 0.4, 0.5, 0.5],
            proof=cls.proof,
        )

    def test_on_create_signal(self):
        # price_tag.prediction_count
        for price_tag in PriceTag.objects.all():  # refresh_from_db
            if price_tag in [self.price_tag_without]:
                self.assertEqual(price_tag.prediction_count, 0)
            else:
                self.assertEqual(price_tag.prediction_count, 1)
        # price_tag.tags
        self.assertIn("prediction-barcode-valid", self.price_tag_product.tags)
        self.assertIn("prediction-product-exists", self.price_tag_product.tags)
        self.assertNotIn("prediction-category-tag-valid", self.price_tag_product.tags)
        self.assertNotIn("prediction-barcode-valid", self.price_tag_category.tags)
        self.assertNotIn("prediction-product-exists", self.price_tag_category.tags)
        self.assertIn("prediction-category-tag-valid", self.price_tag_category.tags)
        self.assertNotIn("prediction-barcode-valid", self.price_tag_empty.tags)
        self.assertNotIn("prediction-product-exists", self.price_tag_empty.tags)
        self.assertNotIn("prediction-category-tag-valid", self.price_tag_empty.tags)
        self.assertNotIn("prediction-barcode-valid", self.price_tag_without.tags)
        self.assertNotIn("prediction-product-exists", self.price_tag_without.tags)
        self.assertNotIn("prediction-category-tag-valid", self.price_tag_without.tags)

    def test_has_predicted_barcode_valid(self):
        self.assertTrue(self.price_tag_product_prediction.has_predicted_barcode_valid())
        self.assertFalse(
            self.price_tag_category_prediction.has_predicted_barcode_valid()
        )
        self.assertFalse(self.price_tag_empty_prediction.has_predicted_barcode_valid())

    def test_has_predicted_product_exists(self):
        self.assertTrue(
            self.price_tag_product_prediction.has_predicted_product_exists()
        )
        self.assertFalse(
            self.price_tag_category_prediction.has_predicted_product_exists()
        )
        self.assertFalse(self.price_tag_empty_prediction.has_predicted_product_exists())

    def test_has_predicted_barcode_valid_and_product_exists(self):
        self.assertTrue(
            self.price_tag_product_prediction.has_predicted_barcode_valid_and_product_exists()
        )
        self.assertFalse(
            self.price_tag_category_prediction.has_predicted_barcode_valid_and_product_exists()
        )
        self.assertFalse(
            self.price_tag_empty_prediction.has_predicted_barcode_valid_and_product_exists()
        )

    def test_has_predicted_category_tag_valid(self):
        self.assertFalse(
            self.price_tag_product_prediction.has_predicted_category_tag_valid()
        )
        self.assertTrue(
            self.price_tag_category_prediction.has_predicted_category_tag_valid()
        )
        self.assertFalse(
            self.price_tag_empty_prediction.has_predicted_category_tag_valid()
        )


class PriceTagMatchingUtilsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.price_tag_product = PriceTagFactory(
            bounding_box=[0.1, 0.1, 0.2, 0.2],
            proof=cls.proof,
        )
        PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_product,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": {
                    "price": 1.5,
                    "wit_vat": True,
                    "currency": "EUR",
                    "price_per": "UNIT",
                    "price_is_discounted": False,
                },
                "barcode": "0123456789100",
                "category": "",
            },
        )
        cls.price_product = PriceFactory(
            type=price_constants.TYPE_PRODUCT,
            product_code="0123456789100",
            price=1.5,
            proof=cls.proof,
            location=cls.proof.location,
        )
        cls.price_tag_category = PriceTagFactory(
            bounding_box=[0.2, 0.2, 0.3, 0.3],
            proof=cls.proof,
        )
        PriceTagPrediction.objects.create(
            price_tag=cls.price_tag_category,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": {
                    "price": 2.5,
                    "wit_vat": True,
                    "currency": "EUR",
                    "price_per": "KILOGRAM",
                    "price_is_discounted": False,
                },
                "barcode": "",
                "category": "en:tomatoes",
                "product_name": "TOMATES",
            },
        )
        cls.price_category = PriceFactory(
            type=price_constants.TYPE_CATEGORY,
            category_tag="en:tomatoes",
            price=2.5,
            price_per=price_constants.PRICE_PER_KILOGRAM,
            proof=cls.proof,
            location=cls.proof.location,
        )

    def test_match_product_price_tag_with_product_price(self):
        self.assertTrue(
            match_product_price_tag_with_product_price(
                self.price_tag_product, self.price_product
            )
        )
        self.assertFalse(
            match_product_price_tag_with_product_price(
                self.price_tag_product, self.price_category
            )
        )
        self.assertFalse(
            match_product_price_tag_with_product_price(
                self.price_tag_category, self.price_category
            )
        )
        self.assertFalse(
            match_product_price_tag_with_product_price(
                self.price_tag_category, self.price_product
            )
        )

        # Test when the selected_price field is null
        price_tag_2 = PriceTagFactory(
            bounding_box=[0.1, 0.1, 0.2, 0.2],
            proof=self.proof,
        )
        PriceTagPrediction.objects.create(
            price_tag=price_tag_2,
            type=proof_constants.PRICE_TAG_EXTRACTION_TYPE,
            schema_version="2.0",
            data={
                "selected_price": None,
                "barcode": "0123456789100",
                "category": "",
            },
        )
        self.assertFalse(
            match_product_price_tag_with_product_price(
                self.price_tag_category, self.price_product
            )
        )

    def test_match_category_price_tag_with_category_price(self):
        self.assertFalse(
            match_category_price_tag_with_category_price(
                self.price_tag_product, self.price_product
            )
        )
        self.assertFalse(
            match_category_price_tag_with_category_price(
                self.price_tag_product, self.price_category
            )
        )
        self.assertTrue(
            match_category_price_tag_with_category_price(
                self.price_tag_category, self.price_category
            )
        )
        self.assertFalse(
            match_category_price_tag_with_category_price(
                self.price_tag_category, self.price_product
            )
        )

    def test_match_proof_price_tags_with_prices(self):
        # dry run: matches are returned, but not saved
        matches = match_proof_price_tags_with_prices(self.proof, dry_run=True)
        self.assertEqual(
            [(pt.id, p.id, match_type) for pt, p, match_type in matches],
            [
                (self.price_tag_product.id, self.price_product.id, "product"),
                (self.price_tag_category.id, self.price_category.id, "category"),
            ],
        )
        self.assertEqual(self.proof.price_tags.filter(price__isnull=False).count(), 0)
        # real run
        match_proof_price_tags_with_prices(self.proof)
        self.price_tag_product.refresh_from_db()
        self.assertEqual(self.price_tag_product.price_id, self.price_product.id)
        self.assertEqual(
            self.price_tag_product.status,
            proof_constants.PriceTagStatus.linked_to_price,
        )
        self.price_tag_category.refresh_from_db()
        self.assertEqual(self.price_tag_category.price_id, self.price_category.id)
        # nothing left to match
        self.assertEqual(match_proof_price_tags_with_prices(self.proof), [])

    def test_match_proof_price_tags_with_prices_price_only(self):
        # wrong barcode prediction: fallback on the price (unique in the proof)
        PriceTagPrediction.objects.filter(price_tag=self.price_tag_product).update(
            data={"selected_price": {"price": 1.5}, "barcode": "0123456789999"}
        )
        matches = match_proof_price_tags_with_prices(self.proof, dry_run=True)
        self.assertIn(
            (self.price_tag_product, self.price_product, "price_only"), matches
        )
        # same price twice in the proof: no price-only match
        PriceFactory(
            type=price_constants.TYPE_PRODUCT,
            product_code="0123456789101",
            price=1.5,
            proof=self.proof,
            location=self.proof.location,
        )
        matches = match_proof_price_tags_with_prices(self.proof, dry_run=True)
        self.assertEqual([match_type for _, _, match_type in matches], ["category"])

    def test_match_proof_price_tags_with_prices_skip_handled(self):
        # price tag already handled by a user (ex: deleted): skipped
        self.price_tag_product.status = proof_constants.PriceTagStatus.deleted
        self.price_tag_product.save()
        # price already linked to another price tag: skipped
        PriceTagFactory(
            bounding_box=[0.3, 0.3, 0.4, 0.4],
            proof=self.proof,
            price=self.price_category,
            status=proof_constants.PriceTagStatus.linked_to_price,
        )
        self.assertEqual(
            match_proof_price_tags_with_prices(self.proof, dry_run=True), []
        )

    def test_match_proof_price_tags_with_prices_without_prediction(self):
        # price tag without extraction prediction (no barcode): no crash
        PriceTagFactory(bounding_box=[0.3, 0.3, 0.4, 0.4], proof=self.proof)
        matches = match_proof_price_tags_with_prices(self.proof, dry_run=True)
        self.assertEqual(len(matches), 2)

    def test_match_price_tags_with_existing_prices_command(self):
        output = management.call_command(
            "match_price_tags_with_existing_prices", "--dry-run", stdout=io.StringIO()
        )
        self.assertEqual(
            output,
            "(dry run) Matched 2 price tags on 1 proofs "
            "(product: 1, category: 1, price_only: 0)",
        )
        self.assertEqual(self.proof.price_tags.filter(price__isnull=False).count(), 0)
        output = management.call_command(
            "match_price_tags_with_existing_prices", stdout=io.StringIO()
        )
        self.assertTrue(output.startswith("Matched 2 price tags on 1 proofs"))
        self.assertEqual(self.proof.price_tags.filter(price__isnull=False).count(), 2)

    def test_match_price_tags_with_existing_prices_command_days(self):
        # no recent activity on the proof: skipped with --days
        old = timezone.now() - timedelta(days=10)
        Price.objects.filter(proof=self.proof).update(created=old)
        PriceTag.objects.filter(proof=self.proof).update(created=old)
        output = management.call_command(
            "match_price_tags_with_existing_prices", "--days=8", "--verbosity=0"
        )
        self.assertTrue(output.startswith("Matched 0 price tags on 0 proofs"))
        # a new price: the proof is processed again
        Price.objects.filter(id=self.price_product.id).update(created=timezone.now())
        output = management.call_command(
            "match_price_tags_with_existing_prices", "--days=8", "--verbosity=0"
        )
        self.assertTrue(output.startswith("Matched 2 price tags on 1 proofs"))


class GetProductCodesFromExistingPricesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_other = LocationFactory()
        cls.proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            location_osm_id=cls.location.osm_id,
            location_osm_type=cls.location.osm_type,
        )
        for product_name, product_code, location in [
            ("NUTELLA 400G", "3017620422003", cls.location),
            ("COCA COLA 1.5L", "5449000054227", cls.location),
            ("COCA COLA 1.5L", "5449000054227", cls.location),  # same code
            ("EVIAN 1L", "3068320114453", cls.location_other),  # other location
        ]:
            PriceFactory(
                product_name=product_name,
                product_code=product_code,
                location_osm_id=location.osm_id,
                location_osm_type=location.osm_type,
            )

    def test_get_product_codes_from_existing_prices(self):
        product_lookup = get_product_codes_from_existing_prices(
            self.proof, ["NUTELLA 400G", "COCA COLA 1.5L", "EVIAN 1L", "UNKNOWN"]
        )
        self.assertEqual(
            product_lookup,
            {"NUTELLA 400G": "3017620422003", "COCA COLA 1.5L": "5449000054227"},
        )

    def test_get_product_codes_from_existing_prices_multiple_codes(self):
        # several product codes for the same product name: the last one is kept
        PriceFactory(
            product_name="NUTELLA 400G",
            product_code="3017620425035",
            location_osm_id=self.location.osm_id,
            location_osm_type=self.location.osm_type,
        )
        product_lookup = get_product_codes_from_existing_prices(
            self.proof, ["NUTELLA 400G"]
        )
        self.assertIn(
            product_lookup["NUTELLA 400G"], ["3017620422003", "3017620425035"]
        )

    def test_get_product_codes_from_existing_prices_no_product_names(self):
        self.assertEqual(get_product_codes_from_existing_prices(self.proof, []), {})


class CreateReceiptItemsFromProofPredictionTest(TestCase):
    def test_location_organic_only_sets_organic_for_category_items(self):
        location = LocationFactory(
            **LOCATION_OSM_NODE_652825274,
            osm_tags=[location_constants.OSM_TAG_ORGANIC_ONLY],
        )
        proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            location_osm_id=location.osm_id,
            location_osm_type=location.osm_type,
        )
        proof_prediction = ProofPredictionFactory(
            proof=proof,
            type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
            model_name=common_google.GEMINI_MODEL_NAME,
            data={
                "items": [
                    {"type": "CATEGORY", "product_name": "Apples", "organic": False},
                    {"type": "PRODUCT", "product_name": "Nutella", "organic": False},
                ]
            },
        )
        created = create_receipt_items_from_proof_prediction(proof, proof_prediction)
        self.assertEqual(len(created), 2)
        category_item = next(
            item for item in created if item.predicted_data["type"] == "CATEGORY"
        )
        product_item = next(
            item for item in created if item.predicted_data["type"] == "PRODUCT"
        )
        self.assertTrue(category_item.predicted_data["organic"])
        self.assertFalse(product_item.predicted_data["organic"])

    def test_location_non_organic_only_leaves_organic_untouched(self):
        location = LocationFactory(**LOCATION_OSM_NODE_652825274, osm_tags=[])
        proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            location_osm_id=location.osm_id,
            location_osm_type=location.osm_type,
        )
        proof_prediction = ProofPredictionFactory(
            proof=proof,
            type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
            model_name=common_google.GEMINI_MODEL_NAME,
            data={
                "items": [
                    {"type": "CATEGORY", "product_name": "Apples", "organic": False},
                ]
            },
        )
        created = create_receipt_items_from_proof_prediction(proof, proof_prediction)
        self.assertFalse(created[0].predicted_data["organic"])

    def test_location_empty_leaves_organic_untouched(self):
        proof = ProofFactory(type=proof_constants.TYPE_RECEIPT, location=None)
        proof_prediction = ProofPredictionFactory(
            proof=proof,
            type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
            model_name=common_google.GEMINI_MODEL_NAME,
            data={
                "items": [
                    {"type": "CATEGORY", "product_name": "Apples", "organic": False},
                ]
            },
        )
        created = create_receipt_items_from_proof_prediction(proof, proof_prediction)
        self.assertFalse(created[0].predicted_data["organic"])


class ExtractFromReceiptTest(TestCase):
    def test_receipt_schema(self):
        self.assertEqual(RECEIPT_SCHEMA_VERSION, "2.2")
        self.assertIn("item_count", Receipt.model_json_schema()["properties"])

    def test_get_receipt_image_media_resolution(self):
        for height, width, media_resolution in [
            (6000, 1000, RECEIPT_TALL_IMAGE_MEDIA_RESOLUTION),
            (2500, 1000, RECEIPT_TALL_IMAGE_MEDIA_RESOLUTION),  # ratio 2.5
            (2499, 1000, None),
            (1500, 1000, None),
            (1000, 1500, None),  # landscape
        ]:
            with self.subTest(height=height, width=width):
                image = np.zeros((height, width, 3), dtype=np.uint8)
                self.assertEqual(
                    get_receipt_image_media_resolution(image), media_resolution
                )

    def extract(self, image):
        with unittest.mock.patch(
            "open_prices.proofs.ml.receipts.genai.Client"
        ) as mock_client_class:
            mock_client = mock_client_class.return_value.__enter__.return_value
            mock_client.models.generate_content.return_value.text = json.dumps(
                {"store_name": "Monoprix", "item_count": 12, "items": []}
            )
            data = extract_from_receipt(image)
        call_kwargs = mock_client.models.generate_content.call_args.kwargs
        prompt, image_part = call_kwargs["contents"]
        self.assertIn("null", prompt)
        self.assertEqual(call_kwargs["config"].response_schema, Receipt)
        self.assertEqual(image_part.inline_data.mime_type, "image/webp")
        sent_image = cv2.imdecode(
            np.frombuffer(image_part.inline_data.data, dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )
        return data, image_part, sent_image

    def test_extract_from_receipt_tall_image(self):
        # long & narrow receipt: resized & sent with a higher media resolution
        image = np.zeros((6000, 1000, 3), dtype=np.uint8)
        data, image_part, sent_image = self.extract(image)
        self.assertEqual(sent_image.shape[:2], (RECEIPT_IMAGE_MAX_SIZE, 341))
        self.assertEqual(
            image_part.media_resolution.level, RECEIPT_TALL_IMAGE_MEDIA_RESOLUTION
        )
        self.assertEqual(
            data,
            {
                "store_name": "Monoprix",
                "item_count": 12,
                "items": [],
                "image_media_resolution": "MEDIA_RESOLUTION_ULTRA_HIGH",
            },
        )

    def test_extract_from_receipt_short_image(self):
        # short receipt: not resized (smaller than the max size), default media
        # resolution
        image = np.zeros((1500, 1000, 3), dtype=np.uint8)
        data, image_part, sent_image = self.extract(image)
        self.assertEqual(sent_image.shape[:2], (1500, 1000))
        self.assertIsNone(image_part.media_resolution)
        self.assertIsNone(data["image_media_resolution"])

    def test_extract_from_receipt_image_not_compressed_again(self):
        # a noisy image: changed by any lossy compression
        rng = np.random.default_rng(0)
        for height, width in [(300, 200), (3000, 2000)]:
            with self.subTest(height=height, width=width):
                image = rng.integers(0, 256, size=(height, width, 3), dtype=np.uint8)
                data, image_part, sent_image = self.extract(image)
                # resized if needed, then sent in lossless WebP
                self.assertTrue(
                    np.array_equal(
                        sent_image,
                        generate_image_thumbnail_cv2(image, RECEIPT_IMAGE_MAX_SIZE),
                    )
                )


class RunAndSaveReceiptExtractionPredictionTest(TestCase):
    def setUp(self):
        self.proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        self.image = np.zeros((10, 10, 3), dtype=np.uint8)

    def run_extraction(self, proof, **kwargs):
        with unittest.mock.patch(
            "open_prices.proofs.ml.receipts.extract_from_receipt",
            return_value={"store_name": "Monoprix", "items": []},
        ) as mock_extract_from_receipt:
            proof_prediction = run_and_save_receipt_extraction_prediction(
                self.image, proof, **kwargs
            )
        return proof_prediction, mock_extract_from_receipt

    def test_not_a_receipt(self):
        proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        proof_prediction, mock_extract_from_receipt = self.run_extraction(proof)
        self.assertIsNone(proof_prediction)
        mock_extract_from_receipt.assert_not_called()

    def test_not_ready_for_llm_processing(self):
        proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT, ready_for_llm_processing=False
        )
        proof_prediction, mock_extract_from_receipt = self.run_extraction(proof)
        self.assertIsNone(proof_prediction)
        mock_extract_from_receipt.assert_not_called()

    def test_existing_prediction(self):
        existing_proof_prediction = ProofPredictionFactory(
            proof=self.proof,
            type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
            model_name=common_google.GEMINI_MODEL_NAME,
            data={"items": []},
        )
        # without overwrite: skipped
        proof_prediction, mock_extract_from_receipt = self.run_extraction(self.proof)
        self.assertIsNone(proof_prediction)
        mock_extract_from_receipt.assert_not_called()
        # with overwrite: replaced
        proof_prediction, mock_extract_from_receipt = self.run_extraction(
            self.proof, overwrite=True
        )
        mock_extract_from_receipt.assert_called_once()
        self.assertEqual(proof_prediction.data["store_name"], "Monoprix")
        self.assertFalse(
            ProofPrediction.objects.filter(id=existing_proof_prediction.id).exists()
        )

    def test_other_prediction_types_are_ignored(self):
        # ex: the proof type classification prediction
        ProofPredictionFactory(proof=self.proof)
        proof_prediction, mock_extract_from_receipt = self.run_extraction(self.proof)
        mock_extract_from_receipt.assert_called_once()
        self.assertEqual(
            proof_prediction.type,
            proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
        )
        self.assertEqual(self.proof.predictions.count(), 2)

    def test_create_receipt_items_from_other_prediction_type(self):
        proof_prediction = ProofPredictionFactory(proof=self.proof)  # classification
        self.assertEqual(
            create_receipt_items_from_proof_prediction(self.proof, proof_prediction),
            [],
        )


class ReceiptItemsCreationDraftProofTest(TestCase):
    """Draft proofs: the receipt items are created once the proof is finalized
    (with its location), whatever finishes last (extraction or finalization)."""

    @classmethod
    def setUpTestData(cls):
        cls.location = LocationFactory(**LOCATION_OSM_NODE_652825274)
        PriceFactory(
            product_name="NUTELLA 400G",
            product_code="3017620422003",
            location_osm_id=cls.location.osm_id,
            location_osm_type=cls.location.osm_type,
        )
        cls.image = np.zeros((10, 10, 3), dtype=np.uint8)

    def run_extraction(self, proof):
        with unittest.mock.patch(
            "open_prices.proofs.ml.receipts.extract_from_receipt",
            return_value={
                "items": [
                    {"product_name": "NUTELLA 400G", "type": "PRODUCT", "price": 3.5}
                ]
            },
        ):
            return run_and_save_receipt_extraction_prediction(self.image, proof)

    def finalize(self, proof):
        proof.location_osm_id = self.location.osm_id
        proof.location_osm_type = self.location.osm_type
        proof.draft = False
        proof.save()

    def assert_receipt_item_enriched(self, proof):
        self.assertEqual(proof.receipt_items.count(), 1)
        self.assertEqual(
            proof.receipt_items.first().predicted_data["predicted_product_code"],
            "3017620422003",
        )

    def test_non_draft_proof(self):
        proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            location_osm_id=self.location.osm_id,
            location_osm_type=self.location.osm_type,
        )
        self.run_extraction(proof)
        self.assert_receipt_item_enriched(proof)

    def test_draft_proof_extraction_then_finalization(self):
        proof = ProofFactory(type=proof_constants.TYPE_RECEIPT, draft=True)
        self.assertIsNotNone(self.run_extraction(proof))
        self.assertEqual(proof.receipt_items.count(), 0)
        self.finalize(proof)
        self.assert_receipt_item_enriched(proof)
        # saving the proof again doesn't create duplicates
        proof.save()
        self.assertEqual(proof.receipt_items.count(), 1)

    def test_draft_proof_without_items(self):
        proof = ProofFactory(type=proof_constants.TYPE_RECEIPT, draft=True)
        ProofPredictionFactory(
            proof=proof,
            type=proof_constants.PROOF_PREDICTION_RECEIPT_EXTRACTION_TYPE,
            data={"items": []},
        )
        self.finalize(proof)
        # only the prediction is read
        with self.assertNumQueries(1):
            self.assertEqual(create_receipt_items_if_missing(proof), [])
        self.assertEqual(proof.receipt_items.count(), 0)

    def test_receipt_items_created_once(self):
        proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            location_osm_id=self.location.osm_id,
            location_osm_type=self.location.osm_type,
        )
        proof_prediction = self.run_extraction(proof)
        self.assert_receipt_item_enriched(proof)
        # the prediction is flagged, its data is not enriched
        proof_prediction.refresh_from_db()
        self.assertIn(RECEIPT_ITEMS_CREATED_AT_KEY, proof_prediction.data)
        self.assertNotIn("predicted_product_code", proof_prediction.data["items"][0])
        # no rerun: only the prediction is read
        with self.assertNumQueries(1):
            self.assertEqual(create_receipt_items_if_missing(proof), [])
        # deleted items are not created again
        proof.receipt_items.all().delete()
        proof.save()
        self.assertEqual(proof.receipt_items.count(), 0)

    def test_draft_proof_finalization_then_extraction(self):
        proof = ProofFactory(type=proof_constants.TYPE_RECEIPT, draft=True)
        # the extraction task got the proof before its finalization
        outdated_proof = Proof.all_objects.get(id=proof.id)
        self.finalize(proof)
        self.assertEqual(proof.receipt_items.count(), 0)
        self.run_extraction(outdated_proof)
        self.assert_receipt_item_enriched(proof)


class ReceiptLocationSuggestionsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location_carrefour_market = LocationFactory(
            osm_name="Carrefour Market",
            osm_brand="Carrefour",
            osm_display_name="Carrefour Market, 12, Rue Gambetta, Grenoble, 38000, France",
        )
        cls.location_carrefour_city = LocationFactory(
            osm_name="Carrefour City",
            osm_brand="Carrefour",
            osm_display_name="Carrefour City, 5, Avenue Alsace, Grenoble, 38000, France",
        )
        cls.location_monoprix = LocationFactory(
            osm_name="Monoprix",
            osm_brand="Monoprix",
            osm_display_name="Monoprix, 3, Rue du Midi, Grenoble, 38000, France",
        )
        cls.location_lidl = LocationFactory(osm_name="Lidl", osm_brand="Lidl")
        cls.location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        # user_1 receipts: carrefour market x1, carrefour city x1, monoprix x2, online x1
        for location in [
            cls.location_carrefour_market,
            cls.location_carrefour_city,
            cls.location_monoprix,
            cls.location_monoprix,
        ]:
            cls.create_proof("user_1", location)
        ProofFactory(
            owner="user_1",
            type=proof_constants.TYPE_RECEIPT,
            location_id=cls.location_online.id,
            location_osm_id=None,
            location_osm_type=None,
        )
        # user_1 other proof types (ignored): lidl
        for proof_type in [
            proof_constants.TYPE_PRICE_TAG,
            proof_constants.TYPE_SHOP_IMPORT,
        ]:
            cls.create_proof("user_1", cls.location_lidl, type=proof_type)
        # user_2 history: lidl
        cls.create_proof("user_2", cls.location_lidl)
        # the receipt (no location yet)
        cls.proof_receipt = ProofFactory(
            owner="user_1", type=proof_constants.TYPE_RECEIPT
        )

    @classmethod
    def create_proof(cls, owner, location, **kwargs):
        return ProofFactory(
            owner=owner,
            location_osm_id=location.osm_id,
            location_osm_type=location.osm_type,
            **{"type": proof_constants.TYPE_RECEIPT, **kwargs},
        )

    def test_normalize(self):
        self.assertEqual(normalize(None), "")
        self.assertEqual(normalize("  E.Leclerc   DRIVE "), "e leclerc drive")
        self.assertEqual(normalize("Géant Casino"), "geant casino")
        self.assertEqual(normalize("ΆλφαΜέγα"), "αλφαμεγα")  # non-latin kept

    def test_get_user_location_counts(self):
        counts = get_user_location_counts(self.proof_receipt)
        # other users, other proof types & online locations are ignored
        self.assertEqual(
            dict(counts),
            {
                self.location_carrefour_market.id: 1,
                self.location_carrefour_city.id: 1,
                self.location_monoprix.id: 2,
            },
        )
        # the proof itself is ignored
        proof = self.create_proof("user_3", self.location_lidl)
        self.assertEqual(get_user_location_counts(proof), {})
        # anonymous user: no history
        proof_anonymous = ProofFactory(owner=settings.ANONYMOUS_USER_ID)
        self.create_proof(settings.ANONYMOUS_USER_ID, self.location_lidl)
        self.assertEqual(get_user_location_counts(proof_anonymous), {})

    def test_get_user_location_counts_before(self):
        proof_old = self.create_proof(
            "user_4",
            self.location_lidl,
            created=timezone.now() - timedelta(days=10),
        )
        self.create_proof("user_4", self.location_monoprix)
        proof_receipt = ProofFactory(owner="user_4")
        self.assertEqual(len(get_user_location_counts(proof_receipt)), 2)
        self.assertEqual(
            dict(
                get_user_location_counts(
                    proof_receipt, before=timezone.now() - timedelta(days=1)
                )
            ),
            {proof_old.location_id: 1},
        )

    def test_get_location_suggestions_exact_name(self):
        suggestions = get_location_suggestions(
            self.proof_receipt, {"store_name": "CARREFOUR MARKET"}
        )
        self.assertEqual(len(suggestions), 3)
        self.assertEqual(
            suggestions[0]["location_id"], self.location_carrefour_market.id
        )
        self.assertEqual(suggestions[0]["score"], 1.0)
        self.assertEqual(suggestions[0]["sources"], ["user"])
        scores = [suggestion["score"] for suggestion in suggestions]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_get_location_suggestions_brand_and_address(self):
        # same brand for both Carrefour: the address makes the difference
        suggestions = get_location_suggestions(
            self.proof_receipt,
            {"store_name": "CARREFOUR", "store_address": "5 avenue Alsace"},
        )
        self.assertEqual(suggestions[0]["location_id"], self.location_carrefour_city.id)
        self.assertEqual(
            suggestions[1]["location_id"], self.location_carrefour_market.id
        )

    def test_get_location_suggestions_without_store_details(self):
        # no store details: the location used the most by the user first
        suggestions = get_location_suggestions(self.proof_receipt, {})
        self.assertEqual(suggestions[0]["location_id"], self.location_monoprix.id)
        self.assertEqual(suggestions[0]["score"], 0)

    def test_get_location_suggestions_limit(self):
        suggestions = get_location_suggestions(
            self.proof_receipt, {"store_name": "Monoprix"}, limit=2
        )
        self.assertEqual(len(suggestions), 2)
        self.assertEqual(suggestions[0]["location_id"], self.location_monoprix.id)

    def test_get_location_suggestions_without_user_history(self):
        proof = ProofFactory(owner="user_5", type=proof_constants.TYPE_RECEIPT)
        self.assertEqual(get_location_suggestions(proof, {"store_name": "Lidl"}), [])

    def test_run_and_save_receipt_extraction_prediction(self):
        image = np.zeros((10, 10, 3), dtype=np.uint8)
        with unittest.mock.patch(
            "open_prices.proofs.ml.receipts.extract_from_receipt",
            return_value={"store_name": "Monoprix", "items": []},
        ):
            proof_prediction = run_and_save_receipt_extraction_prediction(
                image, self.proof_receipt
            )
        self.assertEqual(
            proof_prediction.data["schema_version"], RECEIPT_SCHEMA_VERSION
        )
        self.assertEqual(len(proof_prediction.data["predicted_locations"]), 3)
        self.assertEqual(
            proof_prediction.data["predicted_locations"][0]["location_id"],
            self.location_monoprix.id,
        )

    def test_run_and_save_receipt_extraction_prediction_suggestions_error(self):
        # an error in the location suggestions doesn't prevent saving the prediction
        image = np.zeros((10, 10, 3), dtype=np.uint8)
        with (
            unittest.mock.patch(
                "open_prices.proofs.ml.receipts.extract_from_receipt",
                return_value={"store_name": "Monoprix", "items": []},
            ),
            unittest.mock.patch(
                "open_prices.proofs.ml.receipts.get_location_suggestions",
                side_effect=Exception("error"),
            ),
        ):
            proof_prediction = run_and_save_receipt_extraction_prediction(
                image, self.proof_receipt
            )
        self.assertEqual(proof_prediction.data["store_name"], "Monoprix")
        self.assertNotIn("predicted_locations", proof_prediction.data)


class ReceiptItemModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        cls.price = PriceFactory(proof=cls.proof, location=cls.proof.location)
        cls.proof_2 = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        cls.price_2 = PriceFactory(proof=cls.proof_2, location=cls.proof_2.location)

    def test_create_receipt_item_invalid_proof_type(self):
        with self.assertRaises(ValidationError) as cm:
            ReceiptItemFactory(proof__type=proof_constants.TYPE_PRICE_TAG)
        self.assertEqual(str(cm.exception), "{'proof': ['Should have type RECEIPT.']}")

    def test_create_receipt_item_proof_prediction_of_another_proof(self):
        with self.assertRaises(ValidationError) as cm:
            ReceiptItemFactory(
                proof=self.proof,
                proof_prediction=ProofPredictionFactory(proof=self.proof_2),
            )
        self.assertEqual(
            str(cm.exception),
            "{'proof_prediction': ['Should belong to the same proof.']}",
        )

    def test_create_receipt_item_price_of_another_proof(self):
        with self.assertRaises(ValidationError) as cm:
            ReceiptItemFactory(proof=self.proof, price=self.price_2)
        self.assertEqual(
            str(cm.exception), "{'price': ['Should belong to the same proof.']}"
        )

    def test_create_receipt_item_with_price_sets_status(self):
        receipt_item = ReceiptItemFactory(proof=self.proof, price=self.price)
        self.assertEqual(
            receipt_item.status,
            proof_constants.ReceiptItemStatus.linked_to_price.value,
        )

    def test_create_receipt_item_with_price_invalid_status(self):
        with self.assertRaises(ValidationError) as cm:
            ReceiptItemFactory(
                proof=self.proof,
                price=self.price,
                status=proof_constants.ReceiptItemStatus.deleted.value,
            )
        self.assertEqual(
            str(cm.exception),
            "{'status': ['Should be `linked_to_price` when price_id is set.']}",
        )

    def test_create_receipt_item_empty_predicted_data(self):
        receipt_item = ReceiptItemFactory(proof=self.proof, predicted_data={})
        self.assertEqual(receipt_item.predicted_data, {})


class ReceiptItemQuerySetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        cls.price = PriceFactory(
            type=price_constants.TYPE_PRODUCT,
            product_code="8001505005707",
            price=10,
            proof=cls.proof,
            location=cls.proof.location,
        )
        cls.receipt_item = ReceiptItemFactory(
            predicted_data={"product_name": "NOCCIOLATA 700G", "price": 10},
            proof=cls.proof,
            price=cls.price,
            status=proof_constants.ReceiptItemStatus.linked_to_price.value,
        )
        ReceiptItemFactory(
            predicted_data={"product_name": "Nutella", "price": 5},
            proof=cls.proof,
        )

    def test_status_unknown(self):
        self.assertEqual(ReceiptItem.objects.count(), 2)
        self.assertEqual(ReceiptItem.objects.status_unknown().count(), 1)

    def test_status_linked_to_price(self):
        self.assertEqual(ReceiptItem.objects.count(), 2)
        self.assertEqual(ReceiptItem.objects.status_linked_to_price().count(), 1)

    def test_has_price_product_name_empty(self):
        self.assertEqual(ReceiptItem.objects.count(), 2)
        self.assertEqual(ReceiptItem.objects.has_price_product_name_empty().count(), 2)
        Price.objects.filter(id=self.price.id).update(product_name="NOCCIOLATA 700G")
        self.assertEqual(ReceiptItem.objects.has_price_product_name_empty().count(), 1)


class ReceiptItemPropertyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        cls.price = PriceFactory(
            type=price_constants.TYPE_PRODUCT,
            product_code="8001505005707",
            price=10,
            proof=cls.proof,
            location=cls.proof.location,
        )
        cls.receipt_item = ReceiptItemFactory(
            predicted_data={"product_name": "NOCCIOLATA 700G", "price": 10},
            proof=cls.proof,
            price=cls.price,
            status=proof_constants.ReceiptItemStatus.linked_to_price.value,
        )
        cls.receipt_item_empty = ReceiptItemFactory(
            predicted_data={},
            proof=cls.proof,
        )

    def test_get_predicted_price(self):
        self.assertEqual(self.receipt_item.get_predicted_price(), 10)
        self.assertEqual(self.receipt_item_empty.get_predicted_price(), None)

    def test_get_predicted_product_name(self):
        self.assertEqual(
            self.receipt_item.get_predicted_product_name(), "NOCCIOLATA 700G"
        )
        self.assertEqual(self.receipt_item_empty.get_predicted_product_name(), None)


class ReceiptItemMatchingUtilsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        cls.receipt_item = ReceiptItemFactory(
            predicted_data={"product_name": "NOCCIOLATA 700G", "price": 10},
            proof=cls.proof,
        )
        cls.price = PriceFactory(
            type=price_constants.TYPE_PRODUCT,
            product_code="8001505005707",
            price=10,
            proof=cls.proof,
            location=cls.proof.location,
        )

    def test_match_proof_receipt_items_with_prices(self):
        # dry run: matches are returned, but not saved
        self.assertEqual(
            match_proof_receipt_items_with_prices(self.proof, dry_run=True),
            [(self.receipt_item, self.price)],
        )
        self.assertEqual(
            self.proof.receipt_items.filter(price__isnull=False).count(), 0
        )
        # real run
        match_proof_receipt_items_with_prices(self.proof)
        self.receipt_item.refresh_from_db()
        self.assertEqual(self.receipt_item.price_id, self.price.id)
        self.assertEqual(
            self.receipt_item.status,
            proof_constants.ReceiptItemStatus.linked_to_price.value,
        )
        # nothing left to match
        self.assertEqual(match_proof_receipt_items_with_prices(self.proof), [])

    def test_match_proof_receipt_items_with_prices_not_unique(self):
        # same price twice in the proof: no match
        PriceFactory(
            type=price_constants.TYPE_PRODUCT,
            product_code="0123456789101",
            price=10,
            proof=self.proof,
            location=self.proof.location,
        )
        self.assertEqual(
            match_proof_receipt_items_with_prices(self.proof, dry_run=True), []
        )

    def test_match_proof_receipt_items_with_prices_skip_handled(self):
        # receipt item already handled by a user (ex: deleted): skipped
        self.receipt_item.status = proof_constants.ReceiptItemStatus.deleted.value
        self.receipt_item.save()
        # receipt item without predicted price: skipped
        ReceiptItemFactory(predicted_data={}, proof=self.proof)
        self.assertEqual(
            match_proof_receipt_items_with_prices(self.proof, dry_run=True), []
        )

    def test_match_proof_receipt_items_with_prices_skip_price_linked_elsewhere(self):
        # price already linked to a receipt item of another proof: skipped
        other_receipt_item = ReceiptItemFactory(
            proof=ProofFactory(type=proof_constants.TYPE_RECEIPT)
        )
        ReceiptItem.objects.filter(id=other_receipt_item.id).update(price=self.price)
        self.assertEqual(
            match_proof_receipt_items_with_prices(self.proof, dry_run=True), []
        )

    def test_match_receipt_items_with_existing_prices_command(self):
        output = management.call_command(
            "match_receipt_items_with_existing_prices",
            "--dry-run",
            stdout=io.StringIO(),
        )
        self.assertEqual(output, "(dry run) Matched 1 receipt items on 1 proofs")
        self.assertEqual(
            self.proof.receipt_items.filter(price__isnull=False).count(), 0
        )
        management.call_command(
            "match_receipt_items_with_existing_prices", stdout=io.StringIO()
        )
        self.assertEqual(
            self.proof.receipt_items.filter(price__isnull=False).count(), 1
        )

    def test_match_receipt_items_with_existing_prices_command_days(self):
        # no recent activity on the proof: skipped with --days
        old = timezone.now() - timedelta(days=10)
        Price.objects.filter(proof=self.proof).update(created=old)
        ReceiptItem.objects.filter(proof=self.proof).update(created=old)
        output = management.call_command(
            "match_receipt_items_with_existing_prices", "--days=8", "--verbosity=0"
        )
        self.assertEqual(output, "Matched 0 receipt items on 0 proofs")
        # without --days: all the proofs
        output = management.call_command(
            "match_receipt_items_with_existing_prices", "--verbosity=0"
        )
        self.assertEqual(output, "Matched 1 receipt items on 1 proofs")

    def test_match_receipt_items_with_existing_prices_command_batches(self):
        proof_2 = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        ReceiptItemFactory(predicted_data={"price": 5}, proof=proof_2)
        PriceFactory(price=5, proof=proof_2, location=proof_2.location)
        # 1 proof per batch: all the proofs are still processed
        out = io.StringIO()
        with unittest.mock.patch(
            "open_prices.proofs.management.commands.match_receipt_items_with_existing_prices.BATCH_SIZE",
            1,
        ):
            management.call_command(
                "match_receipt_items_with_existing_prices", stdout=out
            )
        self.assertEqual(
            ReceiptItem.objects.filter(
                proof__in=[self.proof, proof_2], price__isnull=False
            ).count(),
            2,
        )
        self.assertIn("Processed 1/2 proofs", out.getvalue())
        self.assertIn("Processed 2/2 proofs", out.getvalue())


class TestComputeFileMd5(TestCase):
    def test_compute_file_md5(self):
        # Create a temporary file with known content
        content = b"Hello, world!"
        expected_md5 = hashlib.md5(content).hexdigest()
        f = io.BytesIO(content)
        f.seek(0)
        django_file = InMemoryUploadedFile(
            file=f,
            field_name="file",
            name="test.txt",
            content_type="text/plain",
            size=len(content),
            charset=None,
        )
        # Compute MD5 using the function
        computed_md5 = compute_file_md5(django_file)
        self.assertEqual(computed_md5, expected_md5)


@override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
class PriceTagImageTest(TestCase):
    def setUp(self):
        self.temp_dir = settings.IMAGES_DIR

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_generate_price_tag_image(self):
        # Create a dummy proof image
        proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        proof.file_path = "proofs/test_proof.jpg"
        proof.save()

        os.makedirs(os.path.dirname(proof.file_path_full), exist_ok=True)

        # Create a 100x100 red image
        img = Image.new("RGB", (100, 100), color="red")
        img.save(proof.file_path_full)

        # Create a PriceTag with bounding box covering top-left quarter
        # [y_min, x_min, y_max, x_max]
        price_tag = PriceTagFactory(proof=proof, bounding_box=[0.0, 0.0, 0.5, 0.5])

        # Check if image is generated (signal runs synchronously)
        self.assertTrue(os.path.exists(price_tag.image_path_full))

        # Verify cropped image size
        with Image.open(price_tag.image_path_full) as cropped:
            self.assertEqual(cropped.size, (50, 50))

    def test_delete_price_tag_image(self):
        # Setup similar to above
        proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        proof.file_path = "proofs/test_proof.jpg"
        proof.save()

        os.makedirs(os.path.dirname(proof.file_path_full), exist_ok=True)
        img = Image.new("RGB", (100, 100), color="red")
        img.save(proof.file_path_full)

        price_tag = PriceTagFactory(proof=proof, bounding_box=[0.0, 0.0, 0.5, 0.5])

        self.assertTrue(os.path.exists(price_tag.image_path_full))

        # Delete price tag
        price_tag.delete()

        # Check if image is deleted (signal runs synchronously)
        self.assertFalse(os.path.exists(price_tag.image_path_full))


class CropImageTest(TestCase):
    def test_crop_image_full_image(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = Path(tmpdir) / "test.png"
            image = np.zeros((100, 200, 3), dtype=np.uint8)
            image[:, :] = [255, 0, 0]
            cv2.imwrite(image_path.as_posix(), image)
            result = crop_image(image_path, (0.0, 0.0, 1.0, 1.0))
            self.assertEqual(result.shape, (100, 200, 3))
            # check that the image is in BGR format (OpenCV default)
            self.assertTrue(np.all(result[:, :, 0] == 255))
            self.assertTrue(np.all(result[:, :, 1] == 0))
            self.assertTrue(np.all(result[:, :, 2] == 0))

    def test_crop_image_half_image(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = Path(tmpdir) / "test.png"
            image = np.zeros((100, 200, 3), dtype=np.uint8)
            image[:, :] = [255, 0, 0]
            cv2.imwrite(image_path.as_posix(), image)

            result = crop_image(image_path, (0.0, 0.0, 0.5, 0.5))

            self.assertEqual(result.shape, (50, 100, 3))

    def test_crop_image_center(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = Path(tmpdir) / "test.png"
            image = np.zeros((100, 200, 3), dtype=np.uint8)
            image[25:75, 50:150] = [255, 0, 0]
            cv2.imwrite(image_path.as_posix(), image)

            result = crop_image(image_path, (0.25, 0.25, 0.75, 0.75))

            self.assertEqual(result.shape, (50, 100, 3))
            self.assertTrue(np.all(result == [255, 0, 0]))

    def test_crop_image_small_bbox(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = Path(tmpdir) / "test.png"
            image = np.zeros((100, 200, 3), dtype=np.uint8)
            image[10:20, 20:30] = [0, 255, 0]
            cv2.imwrite(image_path.as_posix(), image)

            result = crop_image(image_path, (0.1, 0.1, 0.2, 0.15))

            self.assertEqual(result.shape, (10, 10, 3))
            self.assertTrue(np.all(result == [0, 255, 0]))

    def test_crop_image_with_pathlib(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = Path(tmpdir) / "test.png"
            image = np.zeros((100, 100, 3), dtype=np.uint8)
            cv2.imwrite(image_path.as_posix(), image)

            result = crop_image(image_path, (0.0, 0.0, 1.0, 1.0))

            self.assertEqual(result.shape, (100, 100, 3))

    def test_crop_image_returns_bgr_format(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            image_path = Path(tmpdir) / "test.png"
            image = np.zeros((50, 50, 3), dtype=np.uint8)
            image[:, :] = [255, 128, 64]
            cv2.imwrite(image_path.as_posix(), image)

            result = crop_image(image_path, (0.0, 0.0, 1.0, 1.0))

            self.assertEqual(result[0, 0, 0], 255)
            self.assertEqual(result[0, 0, 1], 128)
            self.assertEqual(result[0, 0, 2], 64)


class GenerateImageThumbnailCv2Test(TestCase):
    def test_image_smaller_than_max_size_returns_unchanged(self):
        image = np.ones((100, 100, 3), dtype=np.uint8) * 255
        result = generate_image_thumbnail_cv2(image, max_size=200)
        self.assertEqual(result.shape, (100, 100, 3))

    def test_image_equal_to_max_size_returns_unchanged(self):
        image = np.ones((100, 100, 3), dtype=np.uint8) * 255
        result = generate_image_thumbnail_cv2(image, max_size=100)
        self.assertEqual(result.shape, (100, 100, 3))

    def test_image_wider_than_max_size_resizes_proportionally(self):
        image = np.ones((100, 200, 3), dtype=np.uint8) * 255
        result = generate_image_thumbnail_cv2(image, max_size=100)
        self.assertEqual(result.shape[0], 50)
        self.assertEqual(result.shape[1], 100)

    def test_image_taller_than_max_size_resizes_proportionally(self):
        image = np.ones((200, 100, 3), dtype=np.uint8) * 255
        result = generate_image_thumbnail_cv2(image, max_size=100)
        self.assertEqual(result.shape[0], 100)
        self.assertEqual(result.shape[1], 50)

    def test_image_larger_than_max_size_both_dimensions_resizes_proportionally(self):
        image = np.ones((400, 600, 3), dtype=np.uint8) * 255
        result = generate_image_thumbnail_cv2(image, max_size=200)
        self.assertEqual(result.shape[0], 133)
        self.assertEqual(result.shape[1], 200)


class ConvertImageTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        # a noisy image: changed by any lossy compression
        cls.image = np.random.default_rng(0).integers(
            0, 256, size=(100, 150, 3), dtype=np.uint8
        )

    def decode(self, image_bytes):
        return cv2.imdecode(
            np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR
        )

    def test_convert_image_lossless(self):
        image_bytes = convert_image(self.image, format="webp", lossless=True)
        self.assertEqual(image_bytes[8:12], b"WEBP")
        self.assertTrue(np.array_equal(self.decode(image_bytes), self.image))
        # lossy
        for format, quality in [("webp", 80), ("webp", 100), ("jpeg", 100)]:
            with self.subTest(format=format, quality=quality):
                image_bytes = convert_image(self.image, format=format, quality=quality)
                decoded_image = self.decode(image_bytes)
                self.assertEqual(decoded_image.shape, self.image.shape)
                self.assertFalse(np.array_equal(decoded_image, self.image))

    def test_convert_image_lossless_jpeg(self):
        with self.assertRaises(ValueError):
            convert_image(self.image, format="jpeg", lossless=True)


class TestSaveAnonymizedReceipt(unittest.TestCase):
    def test_save_anonymized_receipt(self):
        with tempfile.TemporaryDirectory() as tmpdir_str:
            # Save as JPEG
            root_dir = Path(tmpdir_str)
            proof_dir = root_dir / "0002"
            proof_dir.mkdir(parents=True)
            full_image_path = proof_dir / "full.jpg"
            # Create a test image (white color)
            height = 400
            width = 600
            image = np.ones((height, width, 3), dtype=np.uint8) * 255
            cv2.imwrite(str(full_image_path), image)
            cv2.imwrite(str(proof_dir / "thumbnail.jpg"), cv2.resize(image, (400, 400)))
            bounding_boxes = [
                [0.2, 0.5, 0.25, 0.60],  # absolute: (120, 200, 150, 240)
                [0.3, 0.6, 0.40, 0.65],  # absolute: (180, 240, 240, 260)
            ]
            new_image_path, new_thumb_path = save_anonymized_receipt(
                image_path=Path("0002/full.jpg"),
                image_thumb_path=Path("0002/thumbnail.jpg"),
                bounding_boxes=bounding_boxes,
                root_dir=root_dir,
            )

            # Check that new files are now WEBP images, with relative paths preserved
            self.assertEqual(str(new_image_path), "0002/full.webp")
            self.assertEqual(str(new_thumb_path), "0002/thumbnail.webp")
            new_image = cv2.imread(str(root_dir / new_image_path))
            self.assertIsNotNone(new_image)
            self.assertIsNotNone(cv2.imread(str(root_dir / new_thumb_path)))
            self.assertEqual(new_image.shape[0], height)
            self.assertEqual(new_image.shape[1], width)
            # check that the areas corresponding to the bounding boxes are in black color
            for box in bounding_boxes:
                x_min, y_min, x_max, y_max = box
                x_min, y_min, x_max, y_max = (
                    int(x_min * width),
                    int(y_min * height),
                    int(x_max * width),
                    int(y_max * height),
                )
                area = new_image[y_min:y_max, x_min:x_max]
                self.assertTrue(np.all(area == 0))


class RunMLModelsCommandTest(TestCase):
    command_module = "open_prices.proofs.management.commands.run_ml_models"

    def test_price_tag_jobs_skip_price_tags_created_during_the_run(self):
        proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        price_tag_existing = PriceTagFactory(proof=proof)

        def fake_run_and_save_price_tag_detection(image, proof):
            # simulate the price tag detection creating a new price tag
            PriceTagFactory(proof=proof)

        with (
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_proof_type_prediction"
            ),
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_price_tag_detection",
                side_effect=fake_run_and_save_price_tag_detection,
            ),
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_receipt_extraction_prediction"
            ),
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_price_tag_classification_from_id"
            ) as mock_classification,
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_price_tag_extraction"
            ) as mock_extraction,
        ):
            management.call_command(
                "run_ml_models", "--apply", "--delay", "0", stdout=io.StringIO()
            )
        self.assertEqual(PriceTag.objects.filter(proof=proof).count(), 2)
        # only the price tag that existed before the run is processed
        mock_classification.assert_called_once_with(price_tag_existing.id)
        mock_extraction.assert_called_once_with(price_tag_existing)

    def test_proof_jobs_only_run_the_requested_types(self):
        proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        with (
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_proof_type_prediction"
            ) as mock_classification,
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_price_tag_detection"
            ) as mock_detection,
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_receipt_extraction_prediction"
            ) as mock_receipt_extraction,
        ):
            management.call_command(
                "run_ml_models",
                "--apply",
                "--delay",
                "0",
                "--types",
                "proof_receipt_extraction",
                stdout=io.StringIO(),
            )
        mock_classification.assert_not_called()
        mock_detection.assert_not_called()
        mock_receipt_extraction.assert_called_once_with(None, proof)

    def test_llm_models_skip_proofs_not_ready_for_llm_processing(self):
        receipt_proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT, ready_for_llm_processing=False
        )
        price_tag_proof = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG, ready_for_llm_processing=False
        )
        price_tag = PriceTagFactory(proof=price_tag_proof)
        with (
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_proof_type_prediction"
            ) as mock_classification,
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_price_tag_detection"
            ),
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_receipt_extraction_prediction"
            ) as mock_receipt_extraction,
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_price_tag_classification_from_id"
            ) as mock_price_tag_classification,
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_price_tag_extraction"
            ) as mock_price_tag_extraction,
        ):
            management.call_command(
                "run_ml_models", "--apply", "--delay", "0", stdout=io.StringIO()
            )
        # our own models still run
        mock_classification.assert_any_call(None, receipt_proof)
        mock_price_tag_classification.assert_called_once_with(price_tag.id)
        # the LLM models are skipped
        mock_receipt_extraction.assert_not_called()
        mock_price_tag_extraction.assert_not_called()

    def test_llm_models_limit_not_filled_by_proofs_not_ready_for_llm_processing(
        self,
    ):
        # created in this order: the ones not ready are the newest
        price_tag = PriceTagFactory(
            proof=ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        )
        PriceTagFactory(
            proof=ProofFactory(
                type=proof_constants.TYPE_PRICE_TAG, ready_for_llm_processing=False
            )
        )
        receipt_proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        ProofFactory(type=proof_constants.TYPE_RECEIPT, ready_for_llm_processing=False)
        with (
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_receipt_extraction_prediction"
            ) as mock_receipt_extraction,
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_price_tag_extraction"
            ) as mock_price_tag_extraction,
        ):
            # the newest proof / price tag (not ready) doesn't take the only slot
            management.call_command(
                "run_ml_models",
                "--apply",
                "--delay",
                "0",
                "--types",
                "proof_receipt_extraction,price_tag_extraction",
                "--limit",
                "1",
                stdout=io.StringIO(),
            )
        mock_receipt_extraction.assert_called_once_with(None, receipt_proof)
        mock_price_tag_extraction.assert_called_once_with(price_tag)

    def test_llm_models_limit_with_duplicate_types(self):
        receipt_proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        # newest
        ProofFactory(type=proof_constants.TYPE_RECEIPT, ready_for_llm_processing=False)
        with unittest.mock.patch(
            f"{self.command_module}.run_and_save_receipt_extraction_prediction"
        ) as mock_receipt_extraction:
            management.call_command(
                "run_ml_models",
                "--apply",
                "--delay",
                "0",
                "--types",
                "proof_receipt_extraction,proof_receipt_extraction",
                "--limit",
                "1",
                stdout=io.StringIO(),
            )
        mock_receipt_extraction.assert_called_once_with(None, receipt_proof)

    def test_proof_jobs_limit_not_filled_by_classified_proofs_not_ready_for_llm_processing(
        self,
    ):
        receipt_proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        # newest: already classified, never gets the receipt extraction
        receipt_proof_not_ready = ProofFactory(
            type=proof_constants.TYPE_RECEIPT, ready_for_llm_processing=False
        )
        ProofPredictionFactory(
            proof=receipt_proof_not_ready,
            model_name=proof_classification_model_config.model_name,
        )
        with (
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_proof_type_prediction"
            ) as mock_classification,
            unittest.mock.patch(
                f"{self.command_module}.run_and_save_receipt_extraction_prediction"
            ) as mock_receipt_extraction,
        ):
            management.call_command(
                "run_ml_models",
                "--apply",
                "--delay",
                "0",
                "--types",
                "proof_classification,proof_receipt_extraction",
                "--limit",
                "1",
                stdout=io.StringIO(),
            )
        mock_classification.assert_called_once_with(None, receipt_proof)
        mock_receipt_extraction.assert_called_once_with(None, receipt_proof)


@override_settings(TESTING=False, ENABLE_ML_PREDICTIONS=True, ENABLE_OCR=False)
class ProofMLSignalTest(TestCase):
    def get_queued_tasks(self, **proof_kwargs):
        with unittest.mock.patch(
            "open_prices.proofs.models.async_task"
        ) as mock_async_task:
            proof = ProofFactory(**proof_kwargs)
            # an update doesn't run the models again
            proof.save()
        for call in mock_async_task.call_args_list:
            self.assertEqual(call.kwargs["proof"], proof)
        return [call.args[0].split(".")[-1] for call in mock_async_task.call_args_list]

    def test_price_tag_proof(self):
        self.assertEqual(
            self.get_queued_tasks(type=proof_constants.TYPE_PRICE_TAG),
            [
                "run_and_save_proof_type_prediction",
                "run_and_save_price_tag_detection",
            ],
        )

    def test_receipt_proof(self):
        self.assertEqual(
            self.get_queued_tasks(type=proof_constants.TYPE_RECEIPT),
            [
                "run_and_save_proof_type_prediction",
                "run_and_save_receipt_extraction_prediction",
            ],
        )

    def test_draft_receipt_proof(self):
        self.assertEqual(
            self.get_queued_tasks(type=proof_constants.TYPE_RECEIPT, draft=True),
            [
                "run_and_save_proof_type_prediction",
                "run_and_save_receipt_anonymization_prediction",
                "run_and_save_receipt_extraction_prediction",
            ],
        )

    def test_receipt_proof_not_ready_for_llm_processing(self):
        # the LLM models (receipt extraction & anonymization) are skipped
        self.assertEqual(
            self.get_queued_tasks(
                type=proof_constants.TYPE_RECEIPT, ready_for_llm_processing=False
            ),
            ["run_and_save_proof_type_prediction"],
        )

    def test_price_tag_proof_not_ready_for_llm_processing(self):
        # our own models still run
        self.assertEqual(
            self.get_queued_tasks(
                type=proof_constants.TYPE_PRICE_TAG, ready_for_llm_processing=False
            ),
            [
                "run_and_save_proof_type_prediction",
                "run_and_save_price_tag_detection",
            ],
        )

    @override_settings(ENABLE_ML_PREDICTIONS=False)
    def test_ml_predictions_disabled(self):
        self.assertEqual(self.get_queued_tasks(type=proof_constants.TYPE_RECEIPT), [])


@override_settings(TESTING=False, ENABLE_ML_PREDICTIONS=True, ENABLE_OCR=False)
class PriceTagMLSignalTest(TestCase):
    def get_queued_tasks(self, **proof_kwargs):
        with unittest.mock.patch(
            "open_prices.proofs.models.async_task"
        ) as mock_async_task:
            PriceTagFactory(
                proof=ProofFactory(type=proof_constants.TYPE_PRICE_TAG, **proof_kwargs)
            )
        return [call.args[0].split(".")[-1] for call in mock_async_task.call_args_list]

    def test_price_tag(self):
        queued_tasks = self.get_queued_tasks()
        self.assertIn("run_and_save_price_tag_classification_from_id", queued_tasks)
        self.assertIn("run_and_save_price_tag_extraction_from_id", queued_tasks)

    def test_price_tag_not_ready_for_llm_processing(self):
        # the LLM model (extraction) is skipped, the classification still runs
        queued_tasks = self.get_queued_tasks(ready_for_llm_processing=False)
        self.assertIn("run_and_save_price_tag_classification_from_id", queued_tasks)
        self.assertNotIn("run_and_save_price_tag_extraction_from_id", queued_tasks)

    @override_settings(ENABLE_ML_PREDICTIONS=False)
    def test_ml_predictions_disabled(self):
        self.assertEqual(self.get_queued_tasks(), [])


class FixProofFieldsCommandTest(TestCase):
    def test_fix_proof_fields(self):
        # only the proofs without location, but with prices
        proof_without_location = ProofFactory()
        PriceFactory(proof_id=proof_without_location.id)
        Proof.objects.filter(id=proof_without_location.id).update(location=None)
        ProofFactory()  # without prices
        with patch.object(
            Proof, "set_missing_fields_from_prices", autospec=True, return_value=True
        ) as mock_set_missing_fields:
            result = management.call_command("fix_proof_fields")
        self.assertEqual(result, "1 proofs fixed")
        mock_set_missing_fields.assert_called_once()
        self.assertEqual(
            mock_set_missing_fields.call_args.args[0].id, proof_without_location.id
        )


class ConvertProofImagesToWebpCommandTest(TestCase):
    COMMAND = "convert_proof_images_to_webp"

    def setUp(self):
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.images_dir = Path(tmp_dir.name)
        self.enterContext(override_settings(IMAGES_DIR=self.images_dir))

    def create_proof(self, file_path, mimetype, image=None, content=None, **kwargs):
        """Create a proof with its stored file (& thumbnail for images)."""
        proof = ProofFactory(**kwargs)
        full_path = self.images_dir / file_path
        full_path.parent.mkdir(exist_ok=True, parents=True)
        image_thumb_path = None
        if image is not None:
            image.save(full_path, **image.info)
            image_thumb_path = str(
                Path(file_path).with_suffix(f".400{full_path.suffix}")
            )
            image.resize((10, 10)).save(self.images_dir / image_thumb_path)
        elif content is not None:
            full_path.write_bytes(content)
        Proof.all_objects.filter(id=proof.id).update(
            file_path=file_path, mimetype=mimetype, image_thumb_path=image_thumb_path
        )
        return Proof.all_objects.get(id=proof.id)

    def get_stored_files(self):
        return sorted(
            str(path.relative_to(self.images_dir))
            for path in self.images_dir.rglob("*")
            if path.is_file()
        )

    def call_command(self, *args):
        stdout = io.StringIO()
        result = management.call_command(self.COMMAND, *args, stdout=stdout)
        return result, stdout.getvalue()

    def test_convert_jpeg_and_png(self):
        image_jpeg = Image.new("RGB", (800, 600), color="red")
        exif = Image.Exif()
        exif[0x0112] = 6  # orientation: rotated
        exif[0x010F] = "Camera maker"
        image_jpeg.info["exif"] = exif.tobytes()
        proof_jpeg = self.create_proof("0001/abcdefghij.jpg", "image/jpeg", image_jpeg)
        proof_png = self.create_proof(
            "0002/klmnopqrst.png",
            "image/png",
            Image.new("RGBA", (600, 800), color=(0, 255, 0, 128)),
        )
        # OCR data: stored next to the image (same name)
        (self.images_dir / "0001/abcdefghij.json.gz").write_bytes(b"ocr")
        history_count = Proof.history.count()

        result, stdout = self.call_command()

        self.assertIn("2 proofs converted", result)
        self.assertIn("0 skipped", result)
        self.assertEqual(
            self.get_stored_files(),
            [
                "0001/abcdefghij.400.webp",
                "0001/abcdefghij.json.gz",
                "0001/abcdefghij.webp",
                "0002/klmnopqrst.400.webp",
                "0002/klmnopqrst.webp",
            ],
        )
        for proof, size, mode in [
            (proof_jpeg, (600, 800), "RGB"),  # rotated
            (proof_png, (600, 800), "RGBA"),  # transparency kept
        ]:
            updated = proof.updated
            file_path = Path(proof.file_path).with_suffix(".webp")
            proof.refresh_from_db()
            self.assertEqual(proof.file_path, str(file_path))
            self.assertEqual(
                proof.image_thumb_path, str(file_path.with_suffix(".400.webp"))
            )
            self.assertEqual(proof.mimetype, "image/webp")
            self.assertEqual(proof.updated, updated)
            with Image.open(proof.file_path_full) as img:
                self.assertEqual(img.format, "WEBP")
                self.assertEqual(img.size, size)
                self.assertEqual(img.mode, mode)
                # metadata removed
                self.assertEqual(len(img.getexif()), 0)
            with Image.open(self.images_dir / proof.image_thumb_path) as img_thumb:
                self.assertEqual(img_thumb.format, "WEBP")
                self.assertEqual(max(img_thumb.size), settings.THUMBNAIL_SIZE)
        # a history entry per proof
        self.assertEqual(Proof.history.count(), history_count + 2)
        history = proof_jpeg.history.first()
        self.assertEqual(
            history.history_change_reason, "convert_proof_images_to_webp command"
        )
        self.assertEqual(history.file_path, "0001/abcdefghij.webp")
        self.assertEqual(history.mimetype, "image/webp")
        # run again: nothing left to convert
        result, stdout = self.call_command()
        self.assertIn("0 proofs converted", result)

    def test_png_first_and_limit(self):
        proof_jpeg = self.create_proof(
            "0001/abcdefghij.jpg", "image/jpeg", Image.new("RGB", (100, 100))
        )
        proof_png = self.create_proof(
            "0001/klmnopqrst.png", "image/png", Image.new("RGB", (100, 100))
        )
        result, stdout = self.call_command("--limit=1")
        self.assertIn("1 proofs converted", result)
        proof_jpeg.refresh_from_db()
        proof_png.refresh_from_db()
        self.assertEqual(proof_jpeg.file_path, "0001/abcdefghij.jpg")
        self.assertEqual(proof_png.file_path, "0001/klmnopqrst.webp")

    def test_dry_run(self):
        proof = self.create_proof(
            "0001/abcdefghij.jpg", "image/jpeg", Image.new("RGB", (100, 100))
        )
        stored_files = self.get_stored_files()
        result, stdout = self.call_command("--dry-run")
        self.assertIn("Dry run: 1 proofs to convert", result)
        self.assertEqual(self.get_stored_files(), stored_files)
        proof.refresh_from_db()
        self.assertEqual(proof.file_path, "0001/abcdefghij.jpg")
        self.assertEqual(proof.mimetype, "image/jpeg")

    def test_skipped(self):
        # already WebP (even with an outdated mimetype): not selected
        proof_webp = self.create_proof(
            "0001/aaaaaaaaaa.webp", "image/jpeg", Image.new("RGB", (100, 100))
        )
        # not an image
        proof_json = self.create_proof(
            "0001/bbbbbbbbbb.json", "application/json", content=b"{}"
        )
        # file not found
        proof_missing = self.create_proof("0001/cccccccccc.jpg", "image/jpeg")
        # broken image (truncated)
        proof_broken = self.create_proof(
            "0001/dddddddddd.png", "image/png", Image.new("RGB", (100, 100))
        )
        broken_path = self.images_dir / proof_broken.file_path
        broken_path.write_bytes(broken_path.read_bytes()[:60])
        # the new file name is the image of another proof
        proof_same_name = self.create_proof(
            "0001/aaaaaaaaaa.jpg", "image/jpeg", Image.new("RGB", (100, 100))
        )
        proofs = [proof_webp, proof_json, proof_missing, proof_broken, proof_same_name]
        stored_files = self.get_stored_files()
        webp_content = (self.images_dir / proof_webp.file_path).read_bytes()

        # dry run: same checks, they are not counted as proofs to convert
        # (but the truncated image: the images are not decoded)
        result, stdout = self.call_command("--dry-run")
        self.assertIn("Dry run: 1 proofs to convert", result)
        self.assertIn("3 skipped", result)
        self.assertIn(
            f"proof {proof_json.id} (0001/bbbbbbbbbb.json): not a JPEG", stdout
        )

        result, stdout = self.call_command()

        self.assertIn("0 proofs converted", result)
        self.assertIn("4 skipped", result)
        self.assertIn(
            f"proof {proof_json.id} (0001/bbbbbbbbbb.json): not a JPEG", stdout
        )
        self.assertIn(
            f"proof {proof_missing.id} (0001/cccccccccc.jpg): file not", stdout
        )
        self.assertIn(f"proof {proof_broken.id} (0001/dddddddddd.png): ", stdout)
        self.assertIn(f"proof {proof_same_name.id} (0001/aaaaaaaaaa.jpg): ", stdout)
        # nothing changed: files (no partial file left) & proofs
        self.assertEqual(self.get_stored_files(), stored_files)
        self.assertEqual(
            (self.images_dir / proof_webp.file_path).read_bytes(), webp_content
        )
        for proof in proofs:
            file_path, mimetype = proof.file_path, proof.mimetype
            proof.refresh_from_db()
            self.assertEqual(proof.file_path, file_path)
            self.assertEqual(proof.mimetype, mimetype)

    def test_proof_changed_during_conversion(self):
        proof = self.create_proof(
            "0001/abcdefghij.jpg", "image/jpeg", Image.new("RGB", (100, 100))
        )
        stored_files = self.get_stored_files()

        def change_proof(image, *args, **kwargs):
            # the temporary thumbnail is written, like generate_thumbnail does
            image.save(self.images_dir / "0001/abcdefghij.tmp.400.webp")
            Proof.all_objects.filter(id=proof.id).update(file_path="0001/other.webp")
            return "0001/abcdefghij.tmp.400.webp"

        with patch(
            "open_prices.proofs.management.commands.convert_proof_images_to_webp.generate_thumbnail",
            side_effect=change_proof,
        ):
            result, stdout = self.call_command()
        self.assertIn("1 skipped", result)
        self.assertIn("proof changed or deleted during the conversion", stdout)
        # the old files are kept, the new ones are removed
        self.assertEqual(self.get_stored_files(), stored_files)
        proof.refresh_from_db()
        self.assertEqual(proof.file_path, "0001/other.webp")

    def test_file_left_by_a_stopped_run_is_overwritten(self):
        proof = self.create_proof(
            "0001/abcdefghij.jpg", "image/jpeg", Image.new("RGB", (100, 100))
        )
        (self.images_dir / "0001/abcdefghij.webp").write_bytes(b"partial")
        result, stdout = self.call_command()
        self.assertIn("1 proofs converted", result)
        self.assertEqual(
            self.get_stored_files(),
            ["0001/abcdefghij.400.webp", "0001/abcdefghij.webp"],
        )
        proof.refresh_from_db()
        with Image.open(proof.file_path_full) as img:
            self.assertEqual(img.format, "WEBP")

    def test_include_webp(self):
        # stored WebP files: only converted if they have metadata (EXIF,
        # XMP) or an animation, and only with --include-webp
        image = Image.new("RGB", (800, 600), color="red")
        proof_clean = self.create_proof("0001/aaaaaaaaaa.webp", "image/webp", image)
        exif = Image.Exif()
        exif[0x0112] = 6  # orientation: rotated
        exif[0x010F] = "Camera maker"
        image.info["exif"] = exif.tobytes()
        proof_exif = self.create_proof("0001/bbbbbbbbbb.webp", "image/webp", image)
        proof_jpeg = self.create_proof("0001/cccccccccc.jpg", "image/jpeg", image)
        stored_files = self.get_stored_files()
        clean_content = (self.images_dir / proof_clean.file_path).read_bytes()
        exif_content = (self.images_dir / proof_exif.file_path).read_bytes()
        history_count = Proof.history.count()

        result, stdout = self.call_command("--dry-run", "--include-webp")
        self.assertIn("Dry run: 2 proofs to convert", result)
        self.assertIn("1 WebP left as is", result)
        self.assertEqual(self.get_stored_files(), stored_files)

        # without the option: WebP files are not checked
        result, stdout = self.call_command()
        self.assertIn("1 proofs converted", result)
        self.assertIn("0 WebP left as is", result)
        self.assertEqual(
            (self.images_dir / proof_exif.file_path).read_bytes(), exif_content
        )
        proof_jpeg.refresh_from_db()
        self.assertEqual(proof_jpeg.file_path, "0001/cccccccccc.webp")

        result, stdout = self.call_command("--include-webp")
        self.assertIn("1 proofs converted", result)
        self.assertIn("0 skipped", result)
        # the clean ones: the proof converted above too
        self.assertIn("2 WebP left as is", result)
        # same files (no temporary file left)
        self.assertEqual(
            self.get_stored_files(),
            [
                "0001/aaaaaaaaaa.400.webp",
                "0001/aaaaaaaaaa.webp",
                "0001/bbbbbbbbbb.400.webp",
                "0001/bbbbbbbbbb.webp",
                "0001/cccccccccc.400.webp",
                "0001/cccccccccc.webp",
            ],
        )
        # clean WebP: untouched
        self.assertEqual(
            (self.images_dir / proof_clean.file_path).read_bytes(), clean_content
        )
        self.assertEqual(proof_clean.history.count(), 1)
        # WebP with metadata: replaced (same path), with a history entry
        proof_exif.refresh_from_db()
        self.assertEqual(proof_exif.file_path, "0001/bbbbbbbbbb.webp")
        self.assertEqual(proof_exif.image_thumb_path, "0001/bbbbbbbbbb.400.webp")
        new_content = (self.images_dir / proof_exif.file_path).read_bytes()
        self.assertNotEqual(new_content, exif_content)
        with Image.open(proof_exif.file_path_full) as img:
            self.assertEqual(img.size, (600, 800))  # rotated
            self.assertEqual(len(img.getexif()), 0)
        with Image.open(self.images_dir / proof_exif.image_thumb_path) as img_thumb:
            self.assertEqual(max(img_thumb.size), settings.THUMBNAIL_SIZE)
        self.assertEqual(
            proof_exif.history.first().history_change_reason,
            "convert_proof_images_to_webp command",
        )
        self.assertEqual(Proof.history.count(), history_count + 2)
        # run again: nothing left to convert
        result, stdout = self.call_command("--include-webp")
        self.assertIn("0 proofs converted", result)
        self.assertIn("3 WebP left as is", result)

    def test_draft_not_converted(self):
        # drafts: their image can be replaced at any time (anonymization)
        proof = self.create_proof(
            "0001/abcdefghij.jpg",
            "image/jpeg",
            Image.new("RGB", (100, 100)),
            draft=True,
        )
        stored_files = self.get_stored_files()
        result, stdout = self.call_command("--include-webp")
        self.assertIn("0 proofs converted", result)
        self.assertIn("0 skipped", result)
        self.assertEqual(self.get_stored_files(), stored_files)
        proof.refresh_from_db()
        self.assertEqual(proof.file_path, "0001/abcdefghij.jpg")
        # once finalized: converted
        Proof.all_objects.filter(id=proof.id).update(draft=False)
        result, stdout = self.call_command()
        self.assertIn("1 proofs converted", result)

    def test_repair_old_paths_saved_back(self):
        # an update of the proof that started before its conversion saved the
        # old paths back: the WebP files exist, the old ones are deleted
        image = Image.new("RGB", (100, 100))
        proof = self.create_proof("0001/abcdefghij.jpg", "image/jpeg", image)
        result, stdout = self.call_command()
        self.assertIn("1 proofs converted", result)
        Proof.all_objects.filter(id=proof.id).update(
            file_path="0001/abcdefghij.jpg",
            image_thumb_path="0001/abcdefghij.400.jpg",
            mimetype="image/jpeg",
        )
        # not repaired: the WebP file is the image of another proof
        proof_same_name = self.create_proof("0001/klmnopqrst.png", "image/png")
        other = self.create_proof("0001/klmnopqrst.webp", "image/webp", image)
        stored_files = self.get_stored_files()
        history_count = proof.history.count()

        result, stdout = self.call_command("--dry-run")
        self.assertIn("1 to repair", result)
        proof.refresh_from_db()
        self.assertEqual(proof.file_path, "0001/abcdefghij.jpg")

        result, stdout = self.call_command()
        self.assertIn("0 proofs converted", result)
        self.assertIn("1 repaired", result)
        self.assertIn("1 skipped", result)
        self.assertIn(f"proof {proof_same_name.id} (0001/klmnopqrst.png): file", stdout)
        self.assertEqual(self.get_stored_files(), stored_files)
        proof.refresh_from_db()
        self.assertEqual(proof.file_path, "0001/abcdefghij.webp")
        self.assertEqual(proof.image_thumb_path, "0001/abcdefghij.400.webp")
        self.assertEqual(proof.mimetype, "image/webp")
        self.assertEqual(proof.history.count(), history_count + 1)
        other.refresh_from_db()
        self.assertEqual(other.file_path, "0001/klmnopqrst.webp")

    def test_include_webp_replacement_stopped(self):
        # the thumbnail is replaced first: if it stops before replacing the
        # image, the stored WebP is unchanged, and converted by the next run
        image = Image.new("RGB", (800, 600), color="red")
        exif = Image.Exif()
        exif[0x010F] = "Camera maker"
        image.info["exif"] = exif.tobytes()
        proof = self.create_proof("0001/abcdefghij.webp", "image/webp", image)
        content = (self.images_dir / proof.file_path).read_bytes()
        history_count = proof.history.count()
        replaced = []

        def replace_thumbnail_only(src, dst):
            if not str(dst).endswith(".400.webp"):
                raise OSError("No space left on device")
            replaced.append(str(dst))
            os.rename(src, dst)

        with patch(
            "open_prices.proofs.management.commands.convert_proof_images_to_webp.os.replace",
            side_effect=replace_thumbnail_only,
        ):
            result, stdout = self.call_command("--include-webp")
        self.assertIn("1 skipped", result)
        self.assertIn("OSError: No space left on device", stdout)
        self.assertEqual(len(replaced), 1)
        self.assertEqual((self.images_dir / proof.file_path).read_bytes(), content)
        self.assertEqual(
            self.get_stored_files(),
            ["0001/abcdefghij.400.webp", "0001/abcdefghij.webp"],
        )
        self.assertEqual(proof.history.count(), history_count)
        result, stdout = self.call_command("--include-webp")
        self.assertIn("1 proofs converted", result)
        self.assertEqual(proof.history.count(), history_count + 1)

    def test_include_webp_file_error_during_check(self):
        # a file that can't be read doesn't stop the command
        image = Image.new("RGB", (100, 100))
        proof_error = self.create_proof("0001/aaaaaaaaaa.webp", "image/webp", image)
        proof_ok = self.create_proof("0001/bbbbbbbbbb.webp", "image/webp", image)
        # not an OSError (ex: image above Pillow's limit)
        proof_too_big = self.create_proof("0001/cccccccccc.webp", "image/webp", image)

        def has_webp_metadata_error(full_path):
            if full_path.name == "aaaaaaaaaa.webp":
                raise OSError("Input/output error")
            if full_path.name == "cccccccccc.webp":
                raise Image.DecompressionBombError("Image size exceeds limit")
            return False

        with patch(
            "open_prices.proofs.management.commands.convert_proof_images_to_webp.has_webp_metadata",
            side_effect=has_webp_metadata_error,
        ):
            result, stdout = self.call_command("--include-webp")
        self.assertIn("2 skipped", result)
        self.assertIn("1 WebP left as is", result)
        self.assertIn(
            f"proof {proof_error.id} (0001/aaaaaaaaaa.webp): OSError: Input", stdout
        )
        self.assertIn(
            f"proof {proof_too_big.id} (0001/cccccccccc.webp): "
            "DecompressionBombError: Image size",
            stdout,
        )
        self.assertIsNotNone(proof_ok)

    def test_old_file_not_deleted(self):
        # the proof is converted, the old files that can't be deleted are listed
        proof = self.create_proof(
            "0001/abcdefghij.jpg", "image/jpeg", Image.new("RGB", (100, 100))
        )
        unlink = Path.unlink

        def unlink_error(path, *args, **kwargs):
            if path.suffix == ".jpg":
                raise PermissionError("Permission denied")
            return unlink(path, *args, **kwargs)

        with patch.object(Path, "unlink", autospec=True, side_effect=unlink_error):
            result, stdout = self.call_command()
        self.assertIn("1 proofs converted", result)
        self.assertIn("0 skipped", result)
        self.assertIn(f"Old file not deleted: proof {proof.id}: ", stdout)
        self.assertIn("abcdefghij.jpg: PermissionError: Permission denied", stdout)
        self.assertIn("abcdefghij.400.jpg: PermissionError: Permission", stdout)
        proof.refresh_from_db()
        self.assertEqual(proof.file_path, "0001/abcdefghij.webp")

    def test_include_webp_deletes_old_files_left(self):
        # the command was stopped after updating the proof, before deleting
        # its old files: deleted when the WebP files are checked
        image = Image.new("RGB", (100, 100))
        proof = self.create_proof("0001/abcdefghij.webp", "image/webp", image)
        for name in ["abcdefghij.png", "abcdefghij.400.png"]:
            image.save(self.images_dir / "0001" / name)
        # not deleted: the image of another proof
        self.create_proof("0001/klmnopqrst.webp", "image/webp", image)
        other = self.create_proof("0001/klmnopqrst.jpg", "image/jpeg", image)
        stored_files = self.get_stored_files()

        # not without the option (WebP files are not checked)
        result, stdout = self.call_command("--dry-run")
        self.assertIn("0 old files to delete", result)

        result, stdout = self.call_command("--dry-run", "--include-webp")
        self.assertIn("2 old files to delete", result)
        self.assertEqual(self.get_stored_files(), stored_files)

        result, stdout = self.call_command("--include-webp", "--limit=0")
        self.assertIn("0 proofs converted", result)
        self.assertEqual(self.get_stored_files(), stored_files)

        Proof.all_objects.filter(id=other.id).update(draft=True)  # not converted
        result, stdout = self.call_command("--include-webp")
        self.assertIn("2 old files deleted", result)
        self.assertIn(f"Old file deleted: proof {proof.id}: ", stdout)
        self.assertEqual(
            self.get_stored_files(),
            [name for name in stored_files if not name.endswith(".png")],
        )
