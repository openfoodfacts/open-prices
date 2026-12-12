from datetime import timedelta
from unittest.mock import patch

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from open_prices.locations.factories import LocationFactory
from open_prices.moderation.models import Flag, FlagReason, FlagStatus
from open_prices.moderation.rules import (
    cleanup_products_with_invalid_barcodes,
    cleanup_products_with_long_barcodes,
    create_flags_from_price_outliers,
)
from open_prices.prices import constants as price_constants
from open_prices.prices.factories import PriceFactory
from open_prices.prices.models import Price, PriceStatistics5y
from open_prices.products import constants as product_constants
from open_prices.products.factories import ProductFactory
from open_prices.products.models import Product
from open_prices.proofs.factories import ProofFactory
from open_prices.proofs.models import Proof


class FlagModelSaveTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        barcode = "8001505005707"
        cls.product = ProductFactory(code=barcode, source=product_constants.SOURCE_OFF)
        cls.proof = ProofFactory()
        cls.price = PriceFactory(
            product_code=cls.product.code, proof_id=cls.proof.id, source="mobile"
        )

    def test_flag_reason_must_be_a_valid_choice(self):
        with self.assertRaises(ValidationError):
            Flag.objects.create(
                content_object=self.price,
                reason="INVALID_REASON",
            )

    def test_create_flag_price(self):
        # Using Flag.objects.create()
        flag = Flag.objects.create(
            content_object=self.price,
            reason=FlagReason.WRONG_PRICE_VALUE,
            comment="This price seems incorrect",
            owner="tester",
            source="unit-test",
        )
        self.assertEqual(Flag.objects.count(), 1)
        self.assertEqual(flag.content_type, ContentType.objects.get_for_model(Price))
        self.assertEqual(flag.object_id, self.price.id)
        self.assertEqual(flag.reason, FlagReason.WRONG_PRICE_VALUE)
        self.assertEqual(flag.comment, "This price seems incorrect")
        self.assertEqual(flag.status, FlagStatus.OPEN)  # default
        self.assertEqual(flag.owner, "tester")
        self.assertEqual(flag.source, "unit-test")
        self.assertEqual(self.price.flags.count(), 1)

    def test_create_flag_proof(self):
        # Using Flag.objects.create()
        flag = Flag.objects.create(
            content_type=ContentType.objects.get_for_model(Proof),
            object_id=self.proof.id,
            reason=FlagReason.WRONG_TYPE,
            comment="This proof seems incorrect",
            owner="tester",
            source="unit-test",
        )
        self.assertEqual(Flag.objects.count(), 1)
        self.assertEqual(flag.content_type, ContentType.objects.get_for_model(Proof))
        self.assertEqual(flag.object_id, self.proof.id)
        self.assertEqual(flag.reason, FlagReason.WRONG_TYPE)
        self.assertEqual(flag.comment, "This proof seems incorrect")
        self.assertEqual(flag.status, FlagStatus.OPEN)  # default
        self.assertEqual(flag.owner, "tester")
        self.assertEqual(flag.source, "unit-test")
        self.assertEqual(self.proof.flags.count(), 1)

    def test_restrict_flag_to_some_models(self):
        # Using Flag.objects.create() on unsupported model
        with self.assertRaises(ValidationError):
            Flag.objects.create(
                content_object=self.product,
                reason=FlagReason.WRONG_TYPE,
                comment="This product seems incorrect",
                owner="tester",
                source="unit-test",
            )
        # Using model.flags on unsupported model
        self.assertFalse(hasattr(self.product, "flags"))


class FlagModelQuerySetTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        barcode = "8001505005707"
        cls.product = ProductFactory(code=barcode, source=product_constants.SOURCE_OFF)
        cls.proof = ProofFactory()
        cls.price = PriceFactory(
            product_code=cls.product.code, proof_id=cls.proof.id, source="mobile"
        )
        cls.flag_price = Flag.objects.create(
            content_object=cls.price,
            reason=FlagReason.WRONG_PRICE_VALUE,
            owner="tester",
            source="unit-test",
        )
        cls.flag_proof = Flag.objects.create(
            content_object=cls.proof,
            reason=FlagReason.WRONG_TYPE,
            owner="tester",
            source="unit-test",
        )

    def test_filter_by_content_type_model(self):
        flag_price_qs = Flag.objects.filter_by_content_type_model("PRICE")
        self.assertEqual(flag_price_qs.count(), 1)
        self.assertEqual(flag_price_qs.first(), self.flag_price)
        flags_on_proof = Flag.objects.filter_by_content_type_model("PROOF")
        self.assertEqual(flags_on_proof.count(), 1)
        self.assertEqual(flags_on_proof.first(), self.flag_proof)

    def test_filter_by_content_type_model_list(self):
        # single
        flag_price_qs = Flag.objects.filter_by_content_type_model_list(["PRICE"])
        self.assertEqual(flag_price_qs.count(), 1)
        self.assertEqual(flag_price_qs.first(), self.flag_price)
        # multiple
        flag_price_proof_qs = Flag.objects.filter_by_content_type_model_list(
            ["PRICE", "PROOF"]
        )
        self.assertEqual(flag_price_proof_qs.count(), 2)
        self.assertIn(self.flag_price, flag_price_proof_qs)
        self.assertIn(self.flag_proof, flag_price_proof_qs)

    def test_filter_by_content_object(self):
        flag_price_qs = Flag.objects.filter_by_content_object(self.price)
        self.assertEqual(flag_price_qs.count(), 1)
        self.assertEqual(flag_price_qs.first(), self.flag_price)
        flag_proof_qs = Flag.objects.filter_by_content_object(self.proof)
        self.assertEqual(flag_proof_qs.count(), 1)
        self.assertEqual(flag_proof_qs.first(), self.flag_proof)

    def test_close(self):
        self.assertEqual(Flag.objects.filter(status=FlagStatus.OPEN).count(), 2)
        self.assertEqual(Flag.objects.filter_by_content_object(self.price).close(), 1)
        self.flag_price.refresh_from_db()
        self.assertEqual(self.flag_price.status, FlagStatus.CLOSED)
        self.flag_proof.refresh_from_db()
        self.assertEqual(self.flag_proof.status, FlagStatus.OPEN)
        # already closed: no-op
        self.assertEqual(Flag.objects.filter_by_content_object(self.price).close(), 0)


class FlagModelPropertyTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        barcode = "8001505005707"
        cls.product = ProductFactory(code=barcode, source=product_constants.SOURCE_OFF)
        cls.proof = ProofFactory()
        cls.price = PriceFactory(
            product_code=cls.product.code, proof_id=cls.proof.id, source="mobile"
        )
        cls.flag_proof = Flag.objects.create(
            content_object=cls.proof,
            reason=FlagReason.WRONG_CURRENCY,
            owner="tester",
            source="unit-test",
        )
        cls.flag_price = Flag.objects.create(
            content_object=cls.price,
            reason=FlagReason.WRONG_PRICE_VALUE,
            owner="tester",
            source="unit-test",
        )

    def test_content_type_display_property(self):
        self.assertEqual(self.flag_proof.content_type_display, "PROOF")
        self.assertEqual(self.flag_price.content_type_display, "PRICE")


class ModerationRulesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        barcode_ok = "8001505005707"
        cls.product_ok = ProductFactory(
            code=barcode_ok, source=product_constants.SOURCE_OFF
        )
        PriceFactory(product_code=cls.product_ok.code, source="mobile")
        PriceFactory(
            product_code=cls.product_ok.code,
            source="web - /prices/add/validate",
        )
        barcode_invalid = "0123456789100"
        cls.product_with_barcode_invalid = ProductFactory(
            code=barcode_invalid, source=None
        )
        PriceFactory(
            product_code=cls.product_with_barcode_invalid.code, source="mobile"
        )
        PriceFactory(
            product_code=cls.product_with_barcode_invalid.code,
            source="web - /experiments/price-validation-assistant",
        )
        barcode_long_and_invalid = "61234567891000"
        cls.product_with_barcode_long_and_invalid = ProductFactory(
            code=barcode_long_and_invalid, source=None
        )
        PriceFactory(
            product_code=cls.product_with_barcode_long_and_invalid.code,
            source="web - /experiments/price-validation-assistant",
        )

    def test_cleanup_products_with_long_barcodes(self):
        self.assertEqual(Product.objects.count(), 3)
        self.assertEqual(Price.objects.count(), 5)
        self.assertEqual(cleanup_products_with_long_barcodes(), (1, 1))
        self.assertEqual(Product.objects.count(), 2)  # 1 product deleted
        self.assertEqual(Price.objects.count(), 4)  # 1 price deleted

    def test_cleanup_products_with_invalid_barcodes(self):
        self.assertEqual(Product.objects.count(), 3)
        self.assertEqual(Price.objects.count(), 5)
        self.assertEqual(cleanup_products_with_invalid_barcodes(), (1, 2))
        self.assertEqual(Product.objects.count(), 2)  # 1 product deleted
        self.assertEqual(Price.objects.count(), 3)  # 2 prices deleted


class TestCreateFlagsFromPriceOutliers(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.product_code = "0123456789100"
        cls.product = ProductFactory(code=cls.product_code)
        cls.location = LocationFactory(osm_address_country_code="FR")
        product_base_price = {
            "product_code": cls.product_code,
            "product": cls.product,
            "type": price_constants.TYPE_PRODUCT,
            "location": cls.location,
            "location_osm_id": cls.location.osm_id,
            "location_osm_type": cls.location.osm_type,
            "price_per": None,
            "currency": "EUR",
            "created": (timezone.now() - timedelta(days=1)).date(),
        }
        cls.outlier_price = None
        for price in [
            "4.5",
            "5.0",
            # 6.0 is the median
            "6.0",
            "8.0",
            # 19 is an outlier with `median_threshold=3` (i.e. 3 times the median)
            "19",
        ]:
            price_obj = PriceFactory(price=price, **product_base_price)
            if price == "19":
                cls.outlier_price = price_obj
        PriceStatistics5y.refresh_materialized_view()

    def test_create_flags_from_price_outliers(self):
        self.assertEqual(Flag.objects.count(), 0)
        self.assertEqual(create_flags_from_price_outliers(), 1)
        flags = list(Flag.objects.all())
        self.assertEqual(len(flags), 1)
        flag = flags[0]
        self.assertEqual(flag.object_id, self.outlier_price.id)
        self.assertEqual(flag.reason, "WRONG_PRICE_VALUE")
        self.assertEqual(
            flag.comment, "Price is higher than 3 * median (price: 19.000, median: 6.0)"
        )


class ModerationCommandsTest(TestCase):
    def test_create_flags_from_price_outliers(self):
        with (
            patch(
                "open_prices.moderation.management.commands.create_flags_from_price_outliers.create_flags_from_price_outliers",
                return_value=2,
            ) as mock_create_flags,
            patch.object(
                PriceStatistics5y, "refresh_materialized_view"
            ) as mock_refresh_view,
        ):
            result = call_command("create_flags_from_price_outliers")
        mock_create_flags.assert_called_once_with()
        self.assertEqual(result, "2 flags created, materialized view refreshed")
        mock_refresh_view.assert_called_once_with()

    def test_cleanup_product_barcodes(self):
        with (
            patch(
                "open_prices.moderation.rules.cleanup_products_with_long_barcodes",
                return_value=(1, 2),
            ) as mock_long,
            patch(
                "open_prices.moderation.rules.cleanup_products_with_invalid_barcodes",
                return_value=(3, 4),
            ) as mock_invalid,
        ):
            result = call_command("cleanup_product_barcodes")
        mock_long.assert_called_once_with()
        mock_invalid.assert_called_once_with()
        self.assertEqual(
            result,
            "Long barcodes: 1 products & 2 prices deleted. "
            "Invalid barcodes: 3 products & 4 prices deleted",
        )
