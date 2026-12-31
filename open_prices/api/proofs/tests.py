import hashlib
import os
import shutil
import struct
import tempfile
import zlib
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
import pypdfium2 as pdfium
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import reverse
from freezegun import freeze_time
from PIL import ExifTags, Image, ImageCms, ImageColor

from open_prices.locations import constants as location_constants
from open_prices.locations.factories import LocationFactory
from open_prices.locations.models import Location
from open_prices.moderation.models import FlagReason, FlagStatus
from open_prices.prices import constants as price_constants
from open_prices.prices.factories import PriceFactory
from open_prices.prices.models import Price
from open_prices.proofs import constants as proof_constants
from open_prices.proofs import utils as proof_utils
from open_prices.proofs.factories import (
    PriceTagFactory,
    ProofFactory,
    ProofPredictionFactory,
    ReceiptItemFactory,
)
from open_prices.proofs.models import PriceTag, Proof
from open_prices.users.factories import SessionFactory

LOCATION_OSM_NODE_652825274 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 652825274,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_name": "Monoprix",
    "osm_address_country": "France",
    "osm_address_country_code": "FR",
    "osm_lat": "45.1805534",
    "osm_lon": "5.7153387",
}
LOCATION_OSM_NODE_6509705997 = {
    "type": location_constants.TYPE_OSM,
    "osm_id": 6509705997,
    "osm_type": location_constants.OSM_TYPE_NODE,
    "osm_name": "Carrefour",
}
PROOF_RECEIPT = {
    "type": proof_constants.TYPE_RECEIPT,
    "currency": "EUR",
    "date": "2024-06-30",
    "location_osm_id": LOCATION_OSM_NODE_652825274["osm_id"],
    "location_osm_type": LOCATION_OSM_NODE_652825274["osm_type"],
    "receipt_price_count": 5,
    "receipt_price_total": Decimal("45.10"),
    "owner_consumption": True,
}


def create_fake_image(color: float | tuple[float] | str | None = "black") -> bytes:
    fp = BytesIO()
    image = Image.new("RGB", (100, 100), color=color)
    image.save(fp, format="WEBP")
    fp.seek(0)
    return fp


def create_fake_pdf(page_sizes: list[tuple[float, float]]) -> bytes:
    """Create a PDF with blank pages of the given sizes (in points)."""
    pdf = pdfium.PdfDocument.new()
    for width, height in page_sizes:
        pdf.new_page(width, height)
    fp = BytesIO()
    pdf.save(fp)
    pdf.close()
    return fp.getvalue()


def create_fake_pdf_with_content(content: bytes, decoded_size_mb: int = 0) -> bytes:
    """Create a PDF with one page, and the given (compressed) page content,
    padded with spaces to reach the given size once decoded."""
    compressor = zlib.compressobj()
    compressed = compressor.compress(content)
    for _ in range(decoded_size_mb):
        compressed += compressor.compress(b" " * 1024 * 1024)
    compressed += compressor.flush()
    return (
        b"%%PDF-1.7\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 100 100]/Contents 4 0 R>>"
        b"endobj\n"
        b"4 0 obj<</Filter/FlateDecode/Length %d>>stream\n%s\nendstream endobj\n"
        b"trailer<</Root 1 0 R>>\n%%%%EOF" % (len(compressed), compressed)
    )


def clean_uploaded_proofs():
    """
    Remove all images created during the test and all proofs/locations in DB.
    """
    for file_name in os.listdir(settings.IMAGES_DIR):
        file_path = os.path.join(settings.IMAGES_DIR, file_name)
        if os.path.isfile(file_path):
            os.remove(file_path)
        else:
            shutil.rmtree(file_path)
    Proof.all_objects.all().delete()
    Location.objects.all().delete()


class ProofListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:proofs-list")
        cls.user_session = SessionFactory()
        cls.proof = ProofFactory(
            **PROOF_RECEIPT, price_count=15, owner=cls.user_session.user.user_id
        )
        # Draft proofs shouldn't be returned in the list
        cls.draft_proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            owner=cls.user_session.user.user_id,
            draft=True,
        )
        cls.proof_prediction = ProofPredictionFactory(
            proof=cls.proof, type="CLASSIFICATION"
        )
        ProofFactory(price_count=0)
        ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=652825274,
            location_osm_type=location_constants.OSM_TYPE_NODE,
            price_count=50,
            owner=cls.user_session.user.user_id,
        )

    def test_proof_list(self):
        # anonymous
        # thanks to select_related, we only have 2 queries:
        # - 1 to count the number of proofs of the user
        # - 1 to get the proofs and their associated location
        with self.assertNumQueries(2):
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            # Only 3 proofs, excluding the draft proof
            self.assertEqual(response.data["total"], 3)
            self.assertEqual(len(response.data["items"]), 3)
            item = response.data["items"][0]
            self.assertNotIn("predictions", item)  # not returned in "list"
            self.assertNotIn(
                self.draft_proof.id, [item["id"] for item in response.data["items"]]
            )


class ProofListOrderApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:proofs-list")
        cls.user_session = SessionFactory()
        cls.proof_1 = ProofFactory(
            **PROOF_RECEIPT, price_count=15, owner=cls.user_session.user.user_id
        )
        cls.proof_2 = ProofFactory(type=proof_constants.TYPE_PRICE_TAG, price_count=0)
        cls.proof_3 = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            price_count=50,
            owner=cls.user_session.user.user_id,
        )

    def test_proof_list_default_order_by_id(self):
        response = self.client.get(self.url)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["items"][0]["id"], self.proof_1.id)

    def test_proof_list_order_by(self):
        url = self.url + "?order_by=-price_count"
        response = self.client.get(url)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["items"][0]["price_count"], 50)
        self.assertEqual(response.data["items"][0]["id"], self.proof_3.id)


class ProofListFilterApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:proofs-list")
        cls.user_session = SessionFactory()
        cls.location_osm = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        cls.image_md5_hash = "d41d8cd98f00b204e9800998ecf8427e"
        cls.proof = ProofFactory(
            **PROOF_RECEIPT,
            # location_id=cls.location_osm.id,
            # currency="EUR",
            # date="2024-01-01",
            price_count=15,
            owner=cls.user_session.user.user_id,
            image_md5_hash=cls.image_md5_hash,
        )
        ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_id=cls.location_online.id,
            currency="USD",
            date="2025-01-01",
            price_count=0,
        )
        ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location=None,
            currency="EUR",
            date="2025-01-01",
            price_count=50,
            owner=cls.user_session.user.user_id,
            tags=["challenge-1"],
        )

    def test_proof_list_filter_by_type(self):
        self.assertEqual(Proof.objects.count(), 3)
        url = self.url + "?type=RECEIPT"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["price_count"], 15)
        url = self.url + "?type=PRICE_TAG"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        url = self.url + "?type=RECEIPT&type=PRICE_TAG"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 2)

    def test_proof_list_filter_by_kind(self):
        self.assertEqual(Proof.objects.count(), 3)
        url = self.url + "?kind=COMMUNITY"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        url = self.url + "?kind=CONSUMPTION"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)

    def test_proof_filter_filter_by_image_md5_hash(self):
        response = self.client.get(
            self.url, data={"image_md5_hash": self.image_md5_hash}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.data.keys()), ["items", "page", "pages", "size", "total"]
        )
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items"][0]["id"], self.proof.id)

        # Check with a non-existing hash
        response = self.client.get(
            self.url, data={"image_md5_hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data, {"items": [], "page": 1, "pages": 1, "size": 10, "total": 0}
        )

    def test_proof_list_filter_by_location(self):
        self.assertEqual(Proof.objects.count(), 3)
        # location_osm_id
        url = self.url + f"?location_osm_id={LOCATION_OSM_NODE_652825274['osm_id']}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location_osm_type
        url = self.url + f"?location_osm_type={LOCATION_OSM_NODE_652825274['osm_type']}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location_id
        url = self.url + f"?location_id={self.location_online.id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location_id__in
        url = (
            self.url
            + f"?location_id__in={self.location_osm.id},{self.location_online.id}"
        )
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)
        # location_id__isnull
        url = self.url + "?location_id__isnull=true"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        url = self.url + "?location_id__isnull=false"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1 + 1)
        # location__type
        url = self.url + f"?location__type={location_constants.TYPE_ONLINE}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # location__osm_address_country_code
        for country_code in ["FR", "fr"]:
            url = self.url + f"?location__osm_address_country_code={country_code}"
            response = self.client.get(url)
            self.assertEqual(response.data["total"], 1)
        url = self.url + "?location__osm_address_country_code=CH"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)

    def test_proof_list_filter_by_date(self):
        self.assertEqual(Proof.objects.count(), 3)
        # exact date
        url = self.url + "?date=2024-06-30"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # lte / gte
        url = self.url + "?date__gte=2024-06-01&date__lte=2024-06-30"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # month
        url = self.url + "?date__month=6"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # year
        url = self.url + "?date__year=2024"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)

    def test_proof_list_filter_by_currency(self):
        self.assertEqual(Proof.objects.count(), 3)
        url = self.url + "?currency=EUR"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        url = self.url + "?currency=USD"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)

    def test_proof_list_filter_by_tags(self):
        self.assertEqual(Proof.objects.count(), 3)
        # tags__contains
        url = self.url + "?tags__contains=challenge-1"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["tags"], ["challenge-1"])
        # tags__not_contains
        url = self.url + "?tags__not_contains=challenge-1"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)

    def test_proof_list_filter_by_owner(self):
        self.assertEqual(Proof.objects.count(), 3)
        url = self.url + f"?owner={self.user_session.user.user_id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(response.data["items"][0]["price_count"], 15)

    def test_proof_list_filter_by_created(self):
        # created__gte
        self.assertEqual(Proof.objects.count(), 3)
        url = self.url + "?created__gte=2024-01-01T00:00:00Z"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 3)
        # created__lte
        url = self.url + "?created__lte=2024-01-01T00:00:00Z"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 0)


class ProofDetailApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.proof = ProofFactory(
            **PROOF_RECEIPT, price_count=15, owner=cls.user_session_1.user.user_id
        )
        cls.proof_prediction = ProofPredictionFactory(
            proof=cls.proof, type="CLASSIFICATION"
        )
        cls.url = reverse("api:proofs-detail", args=[cls.proof.id])

    def test_proof_detail_unknown(self):
        url = reverse("api:proofs-detail", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["detail"], "No Proof matches the given query.")

    def test_proof_detail(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.proof.id)
        self.assertIn("predictions", response.data)  # returned in "detail"
        self.assertEqual(len(response.data["predictions"]), 1)
        prediction = response.data["predictions"][0]
        self.assertEqual(prediction["type"], self.proof_prediction.type)
        self.assertEqual(prediction["model_name"], self.proof_prediction.model_name)
        self.assertEqual(
            prediction["model_version"], self.proof_prediction.model_version
        )


class ProofUploadApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:proofs-upload")
        cls.user_session = SessionFactory()
        cls.data = {
            "file": create_fake_image(color="black"),
            **PROOF_RECEIPT,
            "price_count": 15,
            "source": "test",
        }

    @classmethod
    def tearDownClass(cls):
        clean_uploaded_proofs()
        super().tearDownClass()

    def test_proof_create_wrong_endpoint(self):
        # anonymous
        response = self.client.post(reverse("api:proofs-list"), self.data)
        self.assertEqual(response.status_code, 403)  # 405 ?
        # wrong token
        response = self.client.post(
            reverse("api:proofs-list"),
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}X"},
        )
        self.assertEqual(response.status_code, 403)  # 405 ?
        # authenticated
        response = self.client.post(
            reverse("api:proofs-list"),
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 405)

    def test_proof_create_wrong_token(self):
        response = self.client.post(
            self.url,
            # Create a different image to avoid duplicate detection
            {**self.data, "file": create_fake_image(color="blue")},
            headers={"Authorization": f"Bearer {self.user_session.token}X"},
        )
        self.assertEqual(response.status_code, 400)

    def test_proof_create_without_fields(self):
        # without file: NOK
        data = self.data.copy()
        del data["file"]
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # without type: NOK
        data = self.data.copy()
        del data["type"]
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # without currency: OK
        # (each upload reads the file: new image, different color to avoid duplicates)
        data = self.data.copy()
        del data["currency"]
        data["file"] = create_fake_image(color="red")
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["currency"], None)
        # without date: OK
        data = self.data.copy()
        del data["date"]
        data["file"] = create_fake_image(color="blue")
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["date"], None)
        # without location data: OK
        data = self.data.copy()
        del data["location_osm_id"]
        del data["location_osm_type"]
        data["file"] = create_fake_image(color="green")
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["location"], None)

    def test_proof_create_anonymous(self):
        response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["file_path"].endswith(".webp"))
        self.assertTrue(response.data["image_thumb_path"] is not None)
        self.assertEqual(response.data["currency"], "EUR")
        self.assertEqual(response.data["price_count"], 0)  # ignored
        self.assertEqual(response.data["owner"], settings.ANONYMOUS_USER_ID)
        self.assertEqual(Proof.objects.last().source, "API")  # default value

    def test_proof_create_authenticated(self):
        response = self.client.post(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["file_path"].endswith(".webp"))
        self.assertTrue(response.data["image_thumb_path"] is not None)
        self.assertEqual(response.data["currency"], "EUR")
        self.assertEqual(response.data["price_count"], 0)  # ignored
        self.assertEqual(response.data["owner"], self.user_session.user.user_id)
        self.assertEqual(Proof.objects.last().source, "API")  # default value

    def test_proof_create_with_location_id(self):
        location_osm = LocationFactory(**LOCATION_OSM_NODE_652825274)
        location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        # with location_id, location_osm_id & location_osm_type: OK
        response = self.client.post(
            self.url,
            {**self.data, "location_id": location_osm.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["location"]["id"], location_osm.id)
        # with just location_id (OSM): NOK
        data = self.data.copy()
        del data["location_osm_id"]
        del data["location_osm_type"]
        data["file"] = create_fake_image(color="blue")  # new image
        response = self.client.post(
            self.url,
            {**data, "location_id": location_osm.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("location", response.data)  # the location rule, not the file
        # with just location_id (ONLINE): OK
        data = self.data.copy()
        del data["location_osm_id"]
        del data["location_osm_type"]
        data["file"] = create_fake_image(color="red")  # new image
        response = self.client.post(
            self.url,
            {**data, "location_id": location_online.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["location"]["id"], location_online.id)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_with_invalid_image(self):
        # JPEG truncated in its body (valid header): only detected when decoding
        jpeg_fp = BytesIO()
        Image.effect_noise((200, 200), 50).convert("RGB").save(jpeg_fp, format="JPEG")
        jpeg_content = jpeg_fp.getvalue()
        # valid image, but not an allowed format
        gif_fp = BytesIO()
        Image.new("RGB", (100, 100)).save(gif_fp, format="GIF")

        # PNG with a broken chunk: Pillow raises a SyntaxError when decoding
        def png_chunk(chunk_type: bytes, chunk_data: bytes) -> bytes:
            return (
                struct.pack(">I", len(chunk_data))
                + chunk_type
                + chunk_data
                + struct.pack(">I", zlib.crc32(chunk_type + chunk_data))
            )

        # AVIF with a broken primary item ID: Pillow raises a RuntimeError
        avif_fp = BytesIO()
        Image.new("RGB", (100, 100), color="red").save(avif_fp, format="AVIF")
        malformed_avif_content = bytearray(avif_fp.getvalue())
        pitm_index = malformed_avif_content.find(b"pitm")
        malformed_avif_content[pitm_index + 8 : pitm_index + 10] = b"\xff\xff"

        png_pixels = zlib.compress(b"\x00" + b"\x00\x00\x00" * 4)
        malformed_png_content = (
            b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 1, 8, 2, 0, 0, 0))
            + png_chunk(b"IDAT", png_pixels[:5])
            + png_chunk(b"!!!!", png_pixels[5:])
            + png_chunk(b"IEND", b"")
        )
        for name, file_name, file_content, content_type in [
            ("not an image", "proof.webp", b"not an image", "image/webp"),
            (
                "HTML",
                "proof.html",
                b"<html><script>alert(document.domain)</script></html>",
                "text/html",
            ),
            (
                "SVG",
                "proof.svg",
                b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
                "image/svg+xml",
            ),
            ("invalid PDF", "proof.pdf", b"%PDF-1.4\n%%EOF", "application/pdf"),
            ("PDF without pages", "proof.pdf", create_fake_pdf([]), "application/pdf"),
            (
                "PDF with too many pages",
                "proof.pdf",
                create_fake_pdf(
                    [(595, 842)] * (proof_constants.PDF_MAX_PAGE_COUNT + 1)
                ),
                "application/pdf",
            ),
            ("GIF", "proof.gif", gif_fp.getvalue(), "image/gif"),
            (
                "malformed PNG",
                "proof",
                malformed_png_content,
                "application/octet-stream",
            ),
            (
                "truncated image",
                "proof.webp",
                create_fake_image().read()[:20],
                "image/webp",
            ),
            (
                "half-truncated JPEG",
                "proof.jpg",
                jpeg_content[: len(jpeg_content) // 2],
                "image/jpeg",
            ),
            (
                "malformed AVIF",
                "proof.avif",
                bytes(malformed_avif_content),
                "image/avif",
            ),
        ]:
            with self.subTest(name):
                response = self.client.post(
                    self.url,
                    {
                        **self.data,
                        "file": SimpleUploadedFile(
                            file_name, file_content, content_type=content_type
                        ),
                    },
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("file", response.data)
        self.assertEqual(Proof.objects.count(), 0)
        # nothing stored
        self.assertEqual(
            [path for path in settings.IMAGES_DIR.rglob("*") if path.is_file()], []
        )
        # valid image: OK
        response = self.client.post(
            self.url,
            {
                **self.data,
                "file": SimpleUploadedFile(
                    "proof.webp",
                    create_fake_image(color="white").read(),
                    content_type="image/webp",
                ),
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertIsNotNone(response.data["image_thumb_path"])

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_type_detected_from_content(self):
        # the content type sent by the client is ignored
        def png_content(color: str) -> bytes:
            fp = BytesIO()
            Image.new("RGB", (100, 100), color=color).save(fp, format="PNG")
            return fp.getvalue()

        mpo_fp = BytesIO()
        Image.new("RGB", (100, 100), color="blue").save(
            mpo_fp,
            format="MPO",
            save_all=True,
            append_images=[Image.new("RGB", (100, 100), color="green")],
        )
        for file_name, file_content, content_type, image_format in [
            ("proof.html", png_content("red"), "text/html", "PNG"),
            ("proof", png_content("yellow"), "application/octet-stream", "PNG"),
            ("proof.png", mpo_fp.getvalue(), "image/png", "MPO"),
            ("proof.jpg", create_fake_image("green").read(), "image/jpeg", "WEBP"),
        ]:
            with self.subTest(file_name=file_name, content_type=content_type):
                response = self.client.post(
                    self.url,
                    {
                        **self.data,
                        "file": SimpleUploadedFile(
                            file_name, file_content, content_type=content_type
                        ),
                    },
                )
                # the format detected is the one of the content
                with Image.open(BytesIO(file_content)) as image:
                    self.assertEqual(image.format, image_format)
                self.assertEqual(response.status_code, 201)
                # all the images are stored in WebP
                self.assertTrue(response.data["file_path"].endswith(".webp"))
                self.assertEqual(response.data["mimetype"], "image/webp")
                self.assertTrue(response.data["image_thumb_path"].endswith(".webp"))

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_webp_stored_as_is(self):
        # WebP: the stored file is the uploaded one (not compressed again)
        fp = BytesIO()
        Image.new("RGB", (100, 100), color="red").save(fp, format="WEBP")
        file_content = fp.getvalue()
        response = self.client.post(
            self.url,
            {**self.data, "file": SimpleUploadedFile("proof", file_content)},
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["file_path"].endswith(".webp"))
        stored_file_path = settings.IMAGES_DIR / response.data["file_path"]
        self.assertEqual(stored_file_path.read_bytes(), file_content)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_webp_with_color_profile_and_alpha_stored_as_is(self):
        # extended WebP (VP8X, ICCP, ALPH chunks) without metadata: also clean
        icc_profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        fp = BytesIO()
        Image.new("RGBA", (100, 100), color=(255, 0, 0, 128)).save(
            fp, format="WEBP", icc_profile=icc_profile
        )
        file_content = fp.getvalue()
        self.assertIn(b"ICCP", file_content)
        self.assertIn(b"ALPH", file_content)
        response = self.client.post(
            self.url,
            {**self.data, "file": SimpleUploadedFile("proof", file_content)},
        )
        self.assertEqual(response.status_code, 201)
        stored_file_path = settings.IMAGES_DIR / response.data["file_path"]
        self.assertEqual(stored_file_path.read_bytes(), file_content)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_webp_not_clean_converted(self):
        # WebP with something else than the image (metadata, animation,
        # unknown data): converted like the other formats
        def save_webp(**save_kwargs):
            fp = BytesIO()
            Image.new("RGB", (200, 100), color="red").save(
                fp, format="WEBP", **save_kwargs
            )
            return fp.getvalue()

        def add_chunk(file_content, chunk_type, chunk_data):
            content = file_content + chunk_type
            content += struct.pack("<I", len(chunk_data)) + chunk_data
            return content[:4] + struct.pack("<I", len(content) - 8) + content[8:]

        exif = Image.Exif()
        exif[ExifTags.Base.Orientation] = 6  # rotated 90°
        exif[ExifTags.Base.GPSInfo] = {ExifTags.GPS.GPSLatitude: (48.0, 51.0, 24.0)}
        junk = b"<script>alert(1)</script>" * 1000
        for name, file_content, size in [
            ("EXIF", save_webp(exif=exif.tobytes()), (100, 200)),
            (
                "XMP",
                save_webp(xmp=b'<x:xmpmeta xmlns:x="adobe:ns:meta/"></x:xmpmeta>'),
                (200, 100),
            ),
            (
                "animated",
                save_webp(
                    save_all=True, append_images=[Image.new("RGB", (200, 100), "blue")]
                ),
                (200, 100),
            ),
            ("data after the image", save_webp() + junk, (200, 100)),
            ("unknown chunk", add_chunk(save_webp(), b"JUNK", junk), (200, 100)),
            # a known chunk, but not where it is expected
            ("second image chunk", add_chunk(save_webp(), b"VP8 ", junk), (200, 100)),
            ("color profile last", add_chunk(save_webp(), b"ICCP", junk), (200, 100)),
        ]:
            with self.subTest(name):
                response = self.client.post(
                    self.url,
                    {**self.data, "file": SimpleUploadedFile("proof", file_content)},
                )
                self.assertEqual(response.status_code, 201)
                self.assertTrue(response.data["file_path"].endswith(".webp"))
                self.assertEqual(response.data["mimetype"], "image/webp")
                stored_content = (
                    settings.IMAGES_DIR / response.data["file_path"]
                ).read_bytes()
                self.assertNotEqual(stored_content, file_content)
                self.assertNotIn(b"script", stored_content)
                # only the image is left
                self.assertTrue(
                    proof_utils.is_clean_webp(
                        BytesIO(stored_content), len(stored_content)
                    )
                )
                with Image.open(BytesIO(stored_content)) as stored_image:
                    self.assertEqual(stored_image.format, "WEBP")
                    self.assertEqual(stored_image.size, size)
                    self.assertEqual(dict(stored_image.getexif()), {})
                    self.assertNotIn("xmp", stored_image.info)
                    self.assertFalse(stored_image.is_animated)
                    for stored, expected in zip(
                        stored_image.convert("RGB").getpixel((50, 50)),
                        ImageColor.getrgb("red"),
                        strict=True,
                    ):
                        self.assertAlmostEqual(stored, expected, delta=10)
                # the MD5 hash is the one of the uploaded file (duplicate detection)
                self.assertEqual(
                    Proof.objects.get(id=response.data["id"]).image_md5_hash,
                    hashlib.md5(file_content).hexdigest(),
                )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_image_too_large(self):
        # PNG declaring 20000x10000 pixels (200 MP) in its header: refused
        # before being decoded
        png_fp = BytesIO()
        Image.new("RGB", (1, 1)).save(png_fp, format="PNG")
        png_content = bytearray(png_fp.getvalue())
        # IHDR chunk: length (4) + type (4) + width (4) + height (4)... + CRC
        png_content[16:24] = struct.pack(">II", 20000, 10000)
        png_content[29:33] = struct.pack(">I", zlib.crc32(bytes(png_content[12:29])))
        for name, file_content, max_megapixels in [
            # above Pillow's own limit (DecompressionBombError)
            ("200 MP", bytes(png_content), proof_constants.IMAGE_MAX_MEGAPIXELS),
            # above our limit
            ("100x100 pixels, max 0.005 MP", create_fake_image().read(), 0.005),
        ]:
            with self.subTest(name):
                with patch.object(
                    proof_constants, "IMAGE_MAX_MEGAPIXELS", max_megapixels
                ):
                    response = self.client.post(
                        self.url,
                        {
                            **self.data,
                            "file": SimpleUploadedFile(
                                "proof.png", file_content, content_type="image/png"
                            ),
                        },
                    )
                self.assertEqual(response.status_code, 400)
                self.assertIn("Image too large", response.data["file"][0])
        self.assertEqual(Proof.objects.count(), 0)
        self.assertEqual(
            [path for path in settings.IMAGES_DIR.rglob("*") if path.is_file()], []
        )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_invalid_no_file_stored(self):
        # the image is only stored once the proof is valid
        for name, data, headers in [
            ("invalid field", {**self.data, "type": "UNKNOWN"}, {}),
            (
                "wrong token",
                self.data,
                {"Authorization": f"Bearer {self.user_session.token}X"},
            ),
        ]:
            with self.subTest(name):
                response = self.client.post(
                    self.url,
                    {**data, "file": create_fake_image(color="purple")},
                    headers=headers,
                )
                self.assertEqual(response.status_code, 400)
        self.assertEqual(Proof.objects.count(), 0)
        self.assertEqual(
            [path for path in settings.IMAGES_DIR.rglob("*") if path.is_file()], []
        )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_save_error_no_file_stored(self):
        # the stored image & its thumbnail are removed if the proof can't be saved
        with patch(
            "open_prices.api.proofs.views.ProofCreateSerializer.save",
            side_effect=DatabaseError("save failed"),
        ):
            with self.assertRaises(DatabaseError):
                self.client.post(
                    self.url,
                    {**self.data, "file": create_fake_image(color="orange")},
                )
        self.assertEqual(Proof.objects.count(), 0)
        self.assertEqual(
            [path for path in settings.IMAGES_DIR.rglob("*") if path.is_file()], []
        )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_post_save_error_no_proof_nor_file_stored(self):
        # error once the proof is inserted (post_save signals): rolled back
        with patch("open_prices.proofs.models.User") as mock_user:
            mock_user.objects.filter.side_effect = DatabaseError("update failed")
            with self.assertRaises(DatabaseError):
                self.client.post(
                    self.url,
                    {**self.data, "file": create_fake_image(color="orange")},
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )
        self.assertEqual(Proof.objects.count(), 0)
        self.assertEqual(
            [path for path in settings.IMAGES_DIR.rglob("*") if path.is_file()], []
        )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_store_error_no_file_stored(self):
        # partial files are removed if the image can't be stored entirely
        def save_partially(self, fp, *args, **kwargs):
            Path(fp).write_bytes(b"partial")
            raise OSError("No space left on device")

        for name, image_format in [
            ("thumbnail error", "WEBP"),
            ("conversion error", "JPEG"),
        ]:
            with self.subTest(name):
                fp = BytesIO()
                Image.new("RGB", (100, 100), color="red").save(fp, format=image_format)
                file = SimpleUploadedFile("proof", fp.getvalue())
                with patch.object(Image.Image, "save", save_partially):
                    with self.assertRaises(OSError):
                        self.client.post(self.url, {**self.data, "file": file})
                self.assertEqual(Proof.objects.count(), 0)
                self.assertEqual(
                    [p for p in settings.IMAGES_DIR.rglob("*") if p.is_file()], []
                )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_converted_to_webp(self):
        # all the formats but WebP are converted to WebP
        # (rotated according to the EXIF orientation, without the EXIF data)
        exif = Image.Exif()
        exif[ExifTags.Base.Orientation] = 6  # rotated 90°
        exif[ExifTags.Base.GPSInfo] = {ExifTags.GPS.GPSLatitude: (48.0, 51.0, 24.0)}
        xmp = b'<x:xmpmeta xmlns:x="adobe:ns:meta/"></x:xmpmeta>'
        for image_format, color, has_xmp in [
            ("JPEG", "green", True),
            ("PNG", "yellow", False),  # XMP not written by Pillow
            ("HEIF", "red", True),
            ("AVIF", "blue", True),
        ]:
            with self.subTest(image_format=image_format):
                fp = BytesIO()
                Image.new("RGB", (200, 100), color=color).save(
                    fp, format=image_format, exif=exif.tobytes(), xmp=xmp
                )
                file_content = fp.getvalue()
                # the uploaded file has EXIF (GPS position) & XMP data
                with Image.open(BytesIO(file_content)) as uploaded_image:
                    self.assertIn(ExifTags.Base.GPSInfo, uploaded_image.getexif())
                    self.assertEqual("xmp" in uploaded_image.info, has_xmp)
                response = self.client.post(
                    self.url,
                    {
                        **self.data,
                        "file": SimpleUploadedFile(
                            "proof.heic", file_content, content_type=""
                        ),
                    },
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )
                self.assertEqual(response.status_code, 201)
                self.assertTrue(response.data["file_path"].endswith(".webp"))
                self.assertEqual(response.data["mimetype"], "image/webp")
                self.assertTrue(response.data["image_thumb_path"].endswith(".webp"))
                with Image.open(
                    settings.IMAGES_DIR / response.data["file_path"]
                ) as stored_image:
                    self.assertEqual(stored_image.format, "WEBP")
                    self.assertEqual(stored_image.size, (100, 200))
                    self.assertEqual(dict(stored_image.getexif()), {})
                    self.assertNotIn("xmp", stored_image.info)
                    # same color (lossy compression: close enough)
                    for stored, expected in zip(
                        stored_image.convert("RGB").getpixel((50, 100)),
                        ImageColor.getrgb(color),
                        strict=True,
                    ):
                        self.assertAlmostEqual(stored, expected, delta=10)
                # the MD5 hash is the one of the uploaded file (duplicate detection)
                self.assertEqual(
                    Proof.objects.get(id=response.data["id"]).image_md5_hash,
                    hashlib.md5(file_content).hexdigest(),
                )
                # same file uploaded again: duplicate
                response = self.client.post(
                    self.url,
                    {
                        **self.data,
                        "file": SimpleUploadedFile(
                            "proof.heic", file_content, content_type=""
                        ),
                    },
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data.get("detail"), "duplicate")

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_converted_to_webp_transparency_and_size(self):
        # PNG with transparency (ex: screenshot): kept, at full resolution
        fp = BytesIO()
        Image.new("RGBA", (3000, 20), color=(255, 0, 0, 0)).save(fp, format="PNG")
        response = self.client.post(
            self.url, {**self.data, "file": SimpleUploadedFile("proof", fp.getvalue())}
        )
        self.assertEqual(response.status_code, 201)
        with Image.open(settings.IMAGES_DIR / response.data["file_path"]) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertEqual(image.size, (3000, 20))
            self.assertEqual(image.mode, "RGBA")
            self.assertEqual(image.getpixel((10, 10))[3], 0)

    def upload_and_open_stored_image(self, image, image_format, **save_kwargs):
        fp = BytesIO()
        image.save(fp, format=image_format, **save_kwargs)
        response = self.client.post(
            self.url, {**self.data, "file": SimpleUploadedFile("proof", fp.getvalue())}
        )
        self.assertEqual(response.status_code, 201)
        stored_image = Image.open(settings.IMAGES_DIR / response.data["file_path"])
        self.addCleanup(stored_image.close)
        return stored_image

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_converted_to_webp_16_bit_grayscale(self):
        # 16-bit grayscale PNG (ex: scan): scaled to 8 bits (not clipped at 255)
        pixels = np.repeat(np.array([0, 32768, 65535], dtype=np.uint16), 10)
        image = Image.fromarray(np.tile(pixels, (10, 1)))
        self.assertEqual(image.mode, "I;16")
        stored_image = self.upload_and_open_stored_image(image, "PNG")
        self.assertEqual(stored_image.mode, "RGB")
        for x, expected in [(5, 0), (15, 127), (25, 255)]:
            for value in stored_image.getpixel((x, 5)):
                self.assertAlmostEqual(value, expected, delta=10)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_converted_to_webp_transparent_color(self):
        # RGB PNG with a transparent color (no alpha channel): kept transparent
        image = Image.new("RGB", (20, 10), color=(255, 0, 255))
        image.paste((0, 255, 0), (10, 0, 20, 10))
        stored_image = self.upload_and_open_stored_image(
            image, "PNG", transparency=(255, 0, 255)
        )
        self.assertEqual(stored_image.mode, "RGBA")
        self.assertEqual(stored_image.getpixel((5, 5))[3], 0)
        self.assertEqual(stored_image.getpixel((15, 5))[3], 255)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_converted_to_webp_color_profile(self):
        # the color profile is only kept if the pixels are not converted
        # (a grayscale profile doesn't describe RGB pixels)
        icc_profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        for mode, kept in [("RGB", True), ("L", False), ("CMYK", False)]:
            with self.subTest(mode=mode):
                stored_image = self.upload_and_open_stored_image(
                    Image.new(mode, (20, 10)), "JPEG", icc_profile=icc_profile
                )
                self.assertEqual(stored_image.mode, "RGB")
                self.assertEqual(
                    stored_image.info.get("icc_profile"), icc_profile if kept else None
                )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_converted_to_webp_method(self):
        # huge images are converted with a faster compression method
        fp = BytesIO()
        Image.new("RGB", (200, 100), color="red").save(fp, format="JPEG")
        for min_megapixels, method in [
            (proof_constants.IMAGE_WEBP_FAST_METHOD_MIN_MEGAPIXELS, None),
            (0.01, proof_constants.IMAGE_WEBP_FAST_METHOD),  # 200x100 = 0.02 MP
        ]:
            with self.subTest(min_megapixels=min_megapixels):
                with (
                    patch.object(
                        proof_constants,
                        "IMAGE_WEBP_FAST_METHOD_MIN_MEGAPIXELS",
                        min_megapixels,
                    ),
                    patch.object(
                        Image.Image, "save", autospec=True, side_effect=Image.Image.save
                    ) as mock_save,
                ):
                    response = self.client.post(
                        self.url,
                        {
                            **self.data,
                            "date": f"2024-01-0{1 if method else 2}",
                            "file": SimpleUploadedFile("proof", fp.getvalue()),
                        },
                    )
                self.assertEqual(response.status_code, 201)
                # 1st save: the image (2nd: its thumbnail)
                save_kwargs = mock_save.call_args_list[0].kwargs
                self.assertEqual(save_kwargs["format"], "WEBP")
                self.assertEqual(save_kwargs.get("method"), method)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_pdf_converted_to_webp(self):
        # PDF: pages rendered one below the other, in a single WebP image
        for name, page_sizes, image_size in [
            # A4 at 200 DPI
            ("1 page", [(595, 842)], (1653, 2339)),
            ("2 pages", [(595, 842), (300, 1000)], (1653, 2339 + 2778)),
            # resolution lowered to fit the max width of the image
            ("huge page", [(14400, 14400)], (2000, 2000)),
            ("wide page", [(722, 300)], (2000, 832)),
            # resolution lowered to fit the max height of a WebP image
            ("long pages", [(595, 5000)] * 3, (650, 16380)),
            ("10 pages", [(595, 842)] * 10, (1157, 16380)),
        ]:
            with self.subTest(name):
                file_content = create_fake_pdf(page_sizes)
                response = self.client.post(
                    self.url,
                    {
                        **self.data,
                        "file": SimpleUploadedFile(
                            "proof.pdf", file_content, content_type="application/pdf"
                        ),
                    },
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )
                self.assertEqual(response.status_code, 201)
                self.assertTrue(response.data["file_path"].endswith(".webp"))
                self.assertEqual(response.data["mimetype"], "image/webp")
                self.assertTrue(response.data["image_thumb_path"].endswith(".webp"))
                with Image.open(
                    settings.IMAGES_DIR / response.data["file_path"]
                ) as stored_image:
                    self.assertEqual(stored_image.format, "WEBP")
                    self.assertEqual(stored_image.size, image_size)
                # the MD5 hash is the one of the uploaded file (duplicate detection)
                self.assertEqual(
                    Proof.objects.get(id=response.data["id"]).image_md5_hash,
                    hashlib.md5(file_content).hexdigest(),
                )
        # same PDF uploaded again: duplicate, not stored twice
        response = self.client.post(
            self.url,
            {
                **self.data,
                "file": SimpleUploadedFile(
                    "proof.pdf", file_content, content_type="application/pdf"
                ),
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.get("detail"), "duplicate")
        self.assertEqual(
            len([path for path in settings.IMAGES_DIR.rglob("*") if path.is_file()]),
            6 * 2,  # images & thumbnails of the 6 PDFs
        )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_pdf_render_limits(self):
        # rendered in another process, with limited memory & time
        small_pdf = create_fake_pdf_with_content(b"1 0 0 rg 0 0 100 100 re f")
        # a few hundred KB, but needs ~800 MB of RAM
        bomb_pdf = create_fake_pdf_with_content(b"", decoded_size_mb=400)
        self.assertLess(len(bomb_pdf), 1_000_000)
        for name, file_content, limits, status_code in [
            ("small PDF", small_pdf, {"PDF_RENDER_MAX_MEMORY_MB": 512}, 201),
            ("too much memory", bomb_pdf, {"PDF_RENDER_MAX_MEMORY_MB": 512}, 400),
            ("too long", small_pdf, {"PDF_RENDER_TIMEOUT_SECONDS": 0.001}, 400),
        ]:
            with self.subTest(name):
                with patch.multiple(proof_constants, **limits):
                    response = self.client.post(
                        self.url,
                        {
                            **self.data,
                            "file": SimpleUploadedFile("proof.pdf", file_content),
                        },
                    )
                self.assertEqual(response.status_code, status_code)
                if status_code == 400:
                    self.assertIn(
                        "Upload a valid image or PDF", response.data["file"][0]
                    )
        self.assertEqual(Proof.objects.count(), 1)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_pdf_form_fields_rendered(self):
        # page with only a filled form field
        appearance = b"0 0 0 rg 0 0 50 50 re f"
        pdf_content = (
            b"%%PDF-1.7\n"
            b"1 0 obj<</Type/Catalog/Pages 2 0 R/AcroForm<</Fields[4 0 R]>>>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 100 100]/Annots[4 0 R]>>"
            b"endobj\n"
            b"4 0 obj<</Type/Annot/Subtype/Widget/FT/Tx/T(total)/V(12.34)/F 4"
            b"/Rect[25 25 75 75]/P 3 0 R/AP<</N 5 0 R>>>>endobj\n"
            b"5 0 obj<</Type/XObject/Subtype/Form/BBox[0 0 50 50]/Length %d>>"
            b"stream\n%s\nendstream endobj\n"
            b"trailer<</Root 1 0 R>>\n%%%%EOF" % (len(appearance), appearance)
        )
        response = self.client.post(
            self.url,
            {**self.data, "file": SimpleUploadedFile("proof.pdf", pdf_content)},
        )
        self.assertEqual(response.status_code, 201)
        with Image.open(settings.IMAGES_DIR / response.data["file_path"]) as image:
            center = image.convert("L").getpixel((image.width // 2, image.height // 2))
            self.assertLess(center, 50)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_pdf_pages_order(self):
        # each page is rendered, in order: red, green, then blue
        pdf = pdfium.PdfDocument.new()
        for color in [b"1 0 0", b"0 1 0", b"0 0 1"]:
            page_pdf = pdfium.PdfDocument(
                create_fake_pdf_with_content(color + b" rg 0 0 100 100 re f")
            )
            pdf.import_pages(page_pdf)
            page_pdf.close()
        fp = BytesIO()
        pdf.save(fp)
        pdf.close()
        response = self.client.post(
            self.url,
            {**self.data, "file": SimpleUploadedFile("proof.pdf", fp.getvalue())},
        )
        self.assertEqual(response.status_code, 201)
        with Image.open(settings.IMAGES_DIR / response.data["file_path"]) as image:
            page_height = image.height // 3
            for index, channel in enumerate(["red", "green", "blue"]):
                with self.subTest(page=index + 1):
                    pixel = image.convert("RGB").getpixel(
                        (image.width // 2, page_height * index + page_height // 2)
                    )
                    self.assertEqual(pixel.index(max(pixel)), index, channel)
                    self.assertGreater(max(pixel), 200)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_pdf_detected_from_content(self):
        jpeg_fp = BytesIO()
        Image.new("RGB", (100, 100), color="red").save(jpeg_fp, format="JPEG")
        pdf_content = create_fake_pdf([(595, 842)])
        for name, file_content, image_size in [
            ("bytes before the PDF header", b"\r\n" + pdf_content, (1653, 2339)),
            # also readable as a PDF, but it's an image
            ("JPEG + PDF", jpeg_fp.getvalue() + pdf_content, (100, 100)),
        ]:
            with self.subTest(name):
                response = self.client.post(
                    self.url,
                    {
                        **self.data,
                        "file": SimpleUploadedFile("proof.jpg", file_content),
                    },
                )
                self.assertEqual(response.status_code, 201)
                with Image.open(
                    settings.IMAGES_DIR / response.data["file_path"]
                ) as stored_image:
                    self.assertEqual(stored_image.size, image_size)

    def test_proof_create_with_app_name(self):
        for params, image_color, result in [
            ("?", "black", "API"),
            ("?app_name=", "blue", ""),
            ("?app_name=test app&app_version=", "red", "test app"),
            ("?app_name=mobile&app_version=1.0", "yellow", "mobile (1.0)"),
            (
                "?app_name=web&app_version=&app_page=/prices/add/multiple",
                "green",
                "web - /prices/add/multiple",
            ),
        ]:
            with self.subTest(INPUT_OUPUT=(params, result)):
                # with empty app_name
                response = self.client.post(
                    self.url + params,
                    {**self.data, "file": create_fake_image(color=image_color)},
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )
                self.assertEqual(response.status_code, 201)
                self.assertEqual(response.data["source"], result)
                self.assertEqual(Proof.objects.last().source, result)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_create_duplicate(self):
        data_1 = self.data.copy()
        # We need to create again the image so that it's a different file
        # object
        data_2 = {**data_1, "file": create_fake_image(color="black")}  # same image
        data_3 = {
            **data_1,
            "file": create_fake_image(color="black"),
            "date": "2024-01-02",
        }  # different date
        data_4 = {
            **data_1,
            "file": create_fake_image(color="black"),
            "type": proof_constants.TYPE_PRICE_TAG,
        }  # different type
        # Remove receipt fields for price tag proof
        data_4.pop("receipt_price_count")
        data_4.pop("receipt_price_total")
        data_4.pop("owner_consumption")
        response = self.client.post(
            self.url,
            data_1,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        proof_id = response.data["id"]

        # This image is a duplicate (same MD5 hash, same owner, same type,
        # same date, same location)
        # We should get a HTTP 200 with the existing proof
        response = self.client.post(
            self.url,
            data_2,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], proof_id)
        self.assertEqual(response.data.get("detail"), "duplicate")
        # the duplicate image & its thumbnail are removed: only the first ones remain
        self.assertEqual(
            sorted(
                str(path.relative_to(settings.IMAGES_DIR))
                for path in settings.IMAGES_DIR.rglob("*")
                if path.is_file()
            ),
            sorted([response.data["file_path"], response.data["image_thumb_path"]]),
        )

        # Different date => create a new proof
        response = self.client.post(
            self.url,
            data_3,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)

        # Different type => create a new proof
        response = self.client.post(
            self.url,
            data_4,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)

    def test_proof_create_history(self):
        response = self.client.post(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        proof_id = response.data["id"]
        self.assertEqual(Proof.history.filter(id=proof_id).count(), 1)
        self.assertEqual(Proof.history.filter(id=proof_id).first().history_type, "+")
        self.assertEqual(
            Proof.history.filter(id=proof_id).first().history_user_id,
            self.user_session.user.user_id,
        )

    def test_proof_create_ready_for_llm_processing(self):
        # default: True
        response = self.client.post(
            self.url,
            {**self.data, "file": create_fake_image(color="purple")},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["ready_for_llm_processing"], True)
        # user opted out
        response = self.client.post(
            self.url,
            {
                **self.data,
                "file": create_fake_image(color="orange"),
                "ready_for_llm_processing": False,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["ready_for_llm_processing"], False)
        self.assertFalse(
            Proof.objects.get(id=response.data["id"]).ready_for_llm_processing
        )
        # cannot be ready for the price tag validation (relies on the extraction)
        response = self.client.post(
            self.url,
            {
                **self.data,
                "file": create_fake_image(color="yellow"),
                "type": proof_constants.TYPE_PRICE_TAG,
                "ready_for_llm_processing": False,
                "ready_for_price_tag_validation": True,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("ready_for_price_tag_validation", response.data)

    def test_proof_create_owner_consumption(self):
        data_price_tag = {
            **{
                key: value
                for key, value in self.data.items()
                if key
                not in [
                    "receipt_price_count",
                    "receipt_price_total",
                    "owner_consumption",
                ]
            },
            "type": proof_constants.TYPE_PRICE_TAG,
        }
        # consumption proof: can be set
        response = self.client.post(
            self.url,
            {**self.data, "file": create_fake_image(color="olive")},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["owner_consumption"], True)
        # community proof: False has no effect
        response = self.client.post(
            self.url,
            {
                **data_price_tag,
                "file": create_fake_image(color="navy"),
                "owner_consumption": False,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["owner_consumption"], False)
        # community proof: True is not allowed
        response = self.client.post(
            self.url,
            {
                **data_price_tag,
                "file": create_fake_image(color="teal"),
                "owner_consumption": True,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("owner_consumption", response.data)

    def test_proof_create_ready_for_price_tag_validation(self):
        data_price_tag = {
            **{
                key: value
                for key, value in self.data.items()
                if key
                not in [
                    "receipt_price_count",
                    "receipt_price_total",
                    "owner_consumption",
                ]
            },
            "type": proof_constants.TYPE_PRICE_TAG,
        }
        # price tag proof: can be set
        response = self.client.post(
            self.url,
            {
                **data_price_tag,
                "file": create_fake_image(color="maroon"),
                "ready_for_price_tag_validation": True,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["ready_for_price_tag_validation"], True)
        # other proof types: False has no effect
        response = self.client.post(
            self.url,
            {
                **self.data,
                "file": create_fake_image(color="lime"),
                "ready_for_price_tag_validation": False,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["ready_for_price_tag_validation"], False)
        # other proof types: True is not allowed
        response = self.client.post(
            self.url,
            {
                **self.data,
                "file": create_fake_image(color="coral"),
                "ready_for_price_tag_validation": True,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("ready_for_price_tag_validation", response.data)


class ProofUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.proof = ProofFactory(
            **PROOF_RECEIPT, price_count=15, owner=cls.user_session_1.user.user_id
        )
        cls.url = reverse("api:proofs-detail", args=[cls.proof.id])
        cls.data = {
            "location_osm_id": LOCATION_OSM_NODE_6509705997["osm_id"],
            "location_osm_type": LOCATION_OSM_NODE_6509705997["osm_type"],
            "currency": "USD",
            "receipt_price_count": 4,
            "price_count": 20,
        }

    def test_proof_update_authentication_errors(self):
        # anonymous
        response = self.client.patch(
            self.url, self.data, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)
        # wrong token
        response = self.client.patch(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session_1.token}X"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        # not proof owner and not moderator
        response = self.client.patch(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session_2.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_proof_update_ok_if_owner(self):
        # authenticated
        self.assertEqual(
            self.proof.location_osm_id, LOCATION_OSM_NODE_652825274["osm_id"]
        )
        self.assertEqual(self.proof.currency, "EUR")
        self.assertEqual(self.proof.receipt_price_count, 5)
        response = self.client.patch(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["location_osm_id"], LOCATION_OSM_NODE_6509705997["osm_id"]
        )
        self.assertEqual(response.data["currency"], "USD")
        self.assertEqual(response.data["receipt_price_count"], 4)
        self.assertEqual(Proof.objects.get(id=self.proof.id).price_count, 15)  # ignored

    def test_proof_update_ok_if_moderator(self):
        # set user as moderator
        self.user_session_2.user.is_moderator = True
        self.user_session_2.user.save()
        # authenticated as moderator
        self.assertEqual(
            self.proof.location_osm_id, LOCATION_OSM_NODE_652825274["osm_id"]
        )
        self.assertEqual(self.proof.currency, "EUR")
        self.assertEqual(self.proof.receipt_price_count, 5)
        response = self.client.patch(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session_2.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["location_osm_id"], LOCATION_OSM_NODE_6509705997["osm_id"]
        )
        self.assertEqual(response.data["currency"], "USD")
        self.assertEqual(response.data["receipt_price_count"], 4)
        self.assertEqual(Proof.objects.get(id=self.proof.id).price_count, 15)  # ignored

    def test_proof_update_date_tomorrow_with_prices(self):
        proof = ProofFactory(**PROOF_RECEIPT, owner=self.user_session_1.user.user_id)
        price = PriceFactory(
            proof_id=proof.id,
            location_osm_id=proof.location_osm_id,
            location_osm_type=proof.location_osm_type,
            date=proof.date,
            currency=proof.currency,
            owner=proof.owner,
        )
        with freeze_time("2025-01-01"):
            response = self.client.patch(
                reverse("api:proofs-detail", args=[proof.id]),
                {"date": "2025-01-02"},
                headers={"Authorization": f"Bearer {self.user_session_1.token}"},
                content_type="application/json",
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["date"], "2025-01-02")
        price.refresh_from_db()
        self.assertEqual(str(price.date), "2025-01-02")

    def test_proof_update_location_id_online(self):
        location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        proof = ProofFactory(**PROOF_RECEIPT, owner=self.user_session_1.user.user_id)
        price = PriceFactory(
            proof_id=proof.id,
            location_osm_id=proof.location_osm_id,
            location_osm_type=proof.location_osm_type,
            date=proof.date,
            currency=proof.currency,
            owner=proof.owner,
        )
        response = self.client.patch(
            reverse("api:proofs-detail", args=[proof.id]),
            {"location_id": location_online.id},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["location_id"], location_online.id)
        self.assertIsNone(response.data["location_osm_id"])
        self.assertIsNone(response.data["location_osm_type"])
        proof.refresh_from_db()
        self.assertEqual(proof.location, location_online)
        price.refresh_from_db()
        self.assertEqual(price.location, location_online)
        self.assertIsNone(price.location_osm_id)

    def test_proof_update_location_id_unknown(self):
        response = self.client.patch(
            self.url,
            {"location_id": 999999},
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_proof_update_history(self):
        response = self.client.patch(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Proof.history.filter(id=self.proof.id).count(), 2)
        self.assertEqual(
            Proof.history.filter(id=self.proof.id).first().history_type, "~"
        )
        self.assertEqual(
            Proof.history.filter(id=self.proof.id).first().history_user_id,
            self.user_session_1.user.user_id,
        )


class ProofDeleteApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.proof = ProofFactory(
            **PROOF_RECEIPT, price_count=15, owner=cls.user_session_1.user.user_id
        )
        PriceFactory(
            proof_id=cls.proof.id,
            # location_id=cls.proof.location_id,
            location_osm_id=cls.proof.location_osm_id,
            location_osm_type=cls.proof.location_osm_type,
            currency=cls.proof.currency,
            date=cls.proof.date,
            owner=cls.proof.owner,
        )
        cls.url = reverse("api:proofs-detail", args=[cls.proof.id])

    def test_proof_delete_authentication_errors(self):
        # anonymous
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 403)
        # wrong token
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_1.token}X"}
        )
        self.assertEqual(response.status_code, 403)
        # not proof owner and not moderator
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_2.token}"}
        )
        self.assertEqual(response.status_code, 403)

    def test_proof_delete_not_ok_if_has_prices(self):
        # has prices
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_1.token}"}
        )
        self.assertEqual(response.status_code, 403)

    def test_proof_delete_ok_if_owner(self):
        # delete proof's prices
        Price.objects.filter(proof=self.proof).delete()
        # authenticated and proof has no prices
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_1.token}"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.data, None)
        self.assertEqual(
            Proof.objects.filter(owner=self.user_session_1.user.user_id).count(), 0
        )

    def test_proof_delete_ok_if_moderator(self):
        # set user as moderator
        self.user_session_2.user.is_moderator = True
        self.user_session_2.user.save()
        # delete proof's prices
        Price.objects.filter(proof=self.proof).delete()
        # authenticated as moderator and proof has no prices
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_2.token}"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.data, None)
        self.assertEqual(
            Proof.objects.filter(owner=self.user_session_1.user.user_id).count(), 0
        )

    def test_proof_delete_history(self):
        Price.objects.filter(proof=self.proof).delete()
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_session_1.token}"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Proof.history.filter(id=self.proof.id).count(), 2)
        self.assertEqual(
            Proof.history.filter(id=self.proof.id).first().history_type, "-"
        )
        self.assertEqual(
            Proof.history.filter(id=self.proof.id).first().history_user_id,
            self.user_session_1.user.user_id,
        )


class ProofHistoryApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.proof = ProofFactory(
            **PROOF_RECEIPT, price_count=15, owner=cls.user_session_1.user.user_id
        )
        cls.url = reverse("api:proofs-history", args=[cls.proof.id])

    def test_proof_history_unknown(self):
        url = reverse("api:proofs-history", args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["detail"], "No Proof matches the given query.")

    def test_proof_history(self):
        # anonymous
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["history_type"], "+")
        self.assertEqual(response.data[0]["changes"], [])


class ProofFlagApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session_1 = SessionFactory()
        cls.user_session_2 = SessionFactory()
        cls.proof = ProofFactory(
            **PROOF_RECEIPT, price_count=15, owner=cls.user_session_1.user.user_id
        )
        cls.url = reverse("api:proofs-flag", args=[cls.proof.id])

    def test_proof_flag_authentication_errors(self):
        # anonymous
        response = self.client.post(self.url, {"reason": FlagReason.OTHER})
        self.assertEqual(response.status_code, 403)
        # wrong token
        response = self.client.post(
            self.url,
            {"reason": FlagReason.OTHER},
            headers={"Authorization": f"Bearer {self.user_session_1.token}X"},
        )
        self.assertEqual(response.status_code, 403)

    def test_proof_flag_ok_if_owner(self):
        response = self.client.post(
            self.url,
            {
                "reason": FlagReason.OTHER,
                "comment": "This proof is spam",
            },
            headers={"Authorization": f"Bearer {self.user_session_1.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["object_id"], self.proof.id)
        self.assertEqual(response.data["content_type"], "PROOF")
        self.assertEqual(response.data["reason"], FlagReason.OTHER)
        self.assertEqual(response.data["comment"], "This proof is spam")
        self.assertEqual(response.data["status"], FlagStatus.OPEN)
        self.assertEqual(response.data["owner"], self.user_session_1.user.user_id)

    def test_proof_flag_ok_if_moderator(self):
        # set user as moderator
        self.user_session_2.user.is_moderator = True
        self.user_session_2.user.save()
        # authenticated as moderator
        response = self.client.post(
            self.url,
            {
                "reason": FlagReason.OTHER,
                "comment": "This proof is spam",
            },
            headers={"Authorization": f"Bearer {self.user_session_2.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["object_id"], self.proof.id)
        self.assertEqual(response.data["owner"], self.user_session_2.user.user_id)

    def test_proof_flag_ok_if_not_owner_nor_moderator(self):
        response = self.client.post(
            self.url,
            {
                "reason": FlagReason.OTHER,
                "comment": "This proof is spam",
            },
            headers={"Authorization": f"Bearer {self.user_session_2.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["object_id"], self.proof.id)
        self.assertEqual(response.data["owner"], self.user_session_2.user.user_id)


class ProofDraftListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:proofs-drafts-list")
        cls.user_1_session = SessionFactory()
        cls.user_2_session = SessionFactory()
        cls.user_1_draft_proof = ProofFactory(
            draft=True, owner=cls.user_1_session.user.user_id
        )
        cls.user_2_draft_proof = ProofFactory(
            draft=True, owner=cls.user_2_session.user.user_id
        )
        cls.user_1_non_draft_proof = ProofFactory(
            **PROOF_RECEIPT, owner=cls.user_1_session.user.user_id
        )

    def test_proof_draft_list_unauthenticated_not_allowed(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_only_draft_proofs_returned(self):
        response = self.client.get(
            self.url, headers={"Authorization": f"Bearer {self.user_1_session.token}"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items"][0]["id"], self.user_1_draft_proof.id)
        self.assertNotEqual(
            response.data["items"][0]["id"], self.user_1_non_draft_proof.id
        )

    def test_only_owner_proofs_returned(self):
        response = self.client.get(
            self.url, headers={"Authorization": f"Bearer {self.user_2_session.token}"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items"][0]["id"], self.user_2_draft_proof.id)
        self.assertNotEqual(response.data["items"][0]["id"], self.user_1_draft_proof.id)


class ProofDraftRetrieveApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_1_session = SessionFactory()
        cls.user_2_session = SessionFactory()
        cls.user_1_draft_proof = ProofFactory(
            draft=True, owner=cls.user_1_session.user.user_id
        )
        cls.user_2_draft_proof = ProofFactory(
            draft=True, owner=cls.user_2_session.user.user_id
        )
        cls.user_1_non_draft_proof = ProofFactory(
            **PROOF_RECEIPT, owner=cls.user_1_session.user.user_id
        )

    def test_proof_draft_retrieve_unauthenticated_not_allowed(self):
        url = reverse("api:proofs-drafts-detail", args=[self.user_1_draft_proof.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_proof_draft_retrieve_not_returned_if_not_owner(self):
        url = reverse("api:proofs-drafts-detail", args=[self.user_2_draft_proof.id])
        response = self.client.get(
            url, headers={"Authorization": f"Bearer {self.user_1_session.token}"}
        )
        self.assertEqual(response.status_code, 404)

    def test_proof_draft_retrieve_not_returned_if_not_draft_proof(self):
        url = reverse("api:proofs-drafts-detail", args=[self.user_1_non_draft_proof.id])
        response = self.client.get(
            url, headers={"Authorization": f"Bearer {self.user_1_session.token}"}
        )
        self.assertEqual(response.status_code, 404)

    def test_proof_draft_retrieve_ok_if_draft_and_owner(self):
        url = reverse("api:proofs-drafts-detail", args=[self.user_1_draft_proof.id])
        response = self.client.get(
            url, headers={"Authorization": f"Bearer {self.user_1_session.token}"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.user_1_draft_proof.id)
        self.assertEqual(response.data["draft"], True)
        self.assertEqual(response.data["owner"], self.user_1_session.user.user_id)


class ProofDraftUploadApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:proofs-drafts-upload")
        cls.user_session = SessionFactory()
        cls.data = {
            "file": create_fake_image(color="black"),
            "type": proof_constants.TYPE_RECEIPT,
        }

    @classmethod
    def tearDownClass(cls):
        clean_uploaded_proofs()
        super().tearDownClass()

    def test_proof_draft_upload_unauthenticated_not_allowed(self):
        response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data,
            {"detail": "Authentication credentials were not provided."},
        )

    def test_proof_draft_upload_ok(self):
        response = self.client.post(
            self.url,
            self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertIsNotNone(response.data["file_path"])
        self.assertEqual(response.data["draft"], True)
        self.assertEqual(response.data["owner"], self.user_session.user.user_id)
        self.assertEqual(response.data["type"], proof_constants.TYPE_RECEIPT)

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_draft_upload_not_an_image(self):
        response = self.client.post(
            self.url,
            {
                **self.data,
                "file": SimpleUploadedFile(
                    "proof.html", b"<html></html>", content_type="text/html"
                ),
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("file", response.data)
        self.assertEqual(Proof.all_objects.count(), 0)
        self.assertEqual(
            [path for path in settings.IMAGES_DIR.rglob("*") if path.is_file()], []
        )

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_proof_draft_upload_not_ready_for_llm_processing_not_allowed(self):
        # the draft proofs are processed by the LLM models (AI-assisted pages)
        file = create_fake_image(color="green")
        file.name = "proof.webp"  # image mimetype: a thumbnail is generated
        response = self.client.post(
            self.url,
            {**self.data, "file": file, "ready_for_llm_processing": False},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("ready_for_llm_processing", response.data["detail"])
        self.assertEqual(Proof.all_objects.count(), 0)
        # the uploaded image & its thumbnail are deleted
        self.assertEqual(
            [path for path in settings.IMAGES_DIR.rglob("*") if path.is_file()], []
        )


class ProofDraftPartialUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_1_session = SessionFactory()
        cls.user_2_session = SessionFactory()
        cls.user_1_draft_proof = ProofFactory(
            draft=True, owner=cls.user_1_session.user.user_id
        )
        cls.user_2_draft_proof = ProofFactory(
            draft=True, owner=cls.user_2_session.user.user_id
        )
        cls.url = reverse("api:proofs-drafts-detail", args=[cls.user_1_draft_proof.id])

    @classmethod
    def tearDownClass(cls):
        clean_uploaded_proofs()
        super().tearDownClass()

    def test_proof_draft_partial_update_forbidden_if_not_owner(self):
        url = reverse("api:proofs-drafts-detail", args=[self.user_2_draft_proof.id])
        data = {
            "date": "2024-06-30",
            "currency": "EUR",
        }
        response = self.client.patch(
            url,
            data,
            headers={"Authorization": f"Bearer {self.user_1_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_proof_draft_partial_update_required_fields_only(self):
        data = {
            "date": "2024-06-30",
            "currency": "EUR",
        }
        response = self.client.patch(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_1_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["draft"], False)
        self.assertEqual(response.data["date"], "2024-06-30")
        self.assertEqual(response.data["currency"], "EUR")
        self.user_1_draft_proof.refresh_from_db()
        self.assertEqual(self.user_1_draft_proof.draft, False)

    def test_proof_draft_partial_update_all_fields(self):
        data = {
            "location_osm_id": LOCATION_OSM_NODE_652825274["osm_id"],
            "location_osm_type": LOCATION_OSM_NODE_652825274["osm_type"],
            "type": proof_constants.TYPE_RECEIPT,
            "currency": "USD",
            "date": "2024-07-15",
            "receipt_price_count": 10,
            "receipt_price_total": "50.00",
            "receipt_online_delivery_costs": "5.00",
            "owner_consumption": True,
            "owner_comment": "Test comment",
        }
        response = self.client.patch(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_1_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["draft"], False)
        self.assertEqual(response.data["currency"], "USD")
        self.assertEqual(response.data["date"], "2024-07-15")
        self.assertEqual(response.data["receipt_price_count"], 10)
        self.user_1_draft_proof.refresh_from_db()
        self.assertEqual(self.user_1_draft_proof.draft, False)

    def test_proof_draft_partial_update_online_location(self):
        location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        data = {
            "location_id": location_online.id,
            "type": proof_constants.TYPE_RECEIPT,
            "currency": "EUR",
            "date": "2024-07-15",
        }
        response = self.client.patch(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_1_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["location"]["id"], location_online.id)
        self.user_1_draft_proof.refresh_from_db()
        self.assertEqual(self.user_1_draft_proof.location, location_online)
        self.assertIsNone(self.user_1_draft_proof.location_osm_id)

    def test_proof_draft_partial_update_osm_to_online_location(self):
        location_online = LocationFactory(type=location_constants.TYPE_ONLINE)
        draft_proof = ProofFactory(
            draft=True,
            owner=self.user_1_session.user.user_id,
            location_osm_id=LOCATION_OSM_NODE_652825274["osm_id"],
            location_osm_type=LOCATION_OSM_NODE_652825274["osm_type"],
        )
        url = reverse("api:proofs-drafts-detail", args=[draft_proof.id])
        data = {
            "location_id": location_online.id,
            "currency": "EUR",
            "date": "2024-07-15",
        }
        response = self.client.patch(
            url,
            data,
            headers={"Authorization": f"Bearer {self.user_1_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        draft_proof.refresh_from_db()
        self.assertEqual(draft_proof.location, location_online)
        self.assertIsNone(draft_proof.location_osm_id)
        self.assertIsNone(draft_proof.location_osm_type)


class ProofDraftDeleteApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_1_session = SessionFactory()
        cls.user_2_session = SessionFactory()
        cls.user_1_draft_proof = ProofFactory(
            draft=True, owner=cls.user_1_session.user.user_id
        )
        cls.user_2_draft_proof = ProofFactory(
            draft=True, owner=cls.user_2_session.user.user_id
        )
        cls.url = reverse("api:proofs-drafts-detail", args=[cls.user_1_draft_proof.id])

    @classmethod
    def tearDownClass(cls):
        clean_uploaded_proofs()
        super().tearDownClass()

    def test_proof_draft_delete_forbidden_if_not_owner(self):
        url = reverse("api:proofs-drafts-detail", args=[self.user_2_draft_proof.id])
        response = self.client.delete(
            url, headers={"Authorization": f"Bearer {self.user_1_session.token}"}
        )
        self.assertEqual(response.status_code, 404)

    def test_proof_draft_delete_ok_if_owner(self):
        response = self.client.delete(
            self.url, headers={"Authorization": f"Bearer {self.user_1_session.token}"}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.data, None)
        self.assertEqual(Proof.objects.filter(id=self.user_1_draft_proof.id).count(), 0)


class ProofDraftAnonymizeApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.session = SessionFactory()
        cls.price_tag_draft_proof = ProofFactory(
            draft=True,
            owner=cls.session.user.user_id,
            type=proof_constants.TYPE_PRICE_TAG,
        )
        cls.receipt_non_draft_proof = ProofFactory(
            draft=False,
            owner=cls.session.user.user_id,
            type=proof_constants.TYPE_RECEIPT,
        )

    def test_anonymize_draft_price_tag_error(self):
        """Check that price tags cannot be anonymized."""
        url = reverse(
            "api:proofs-drafts-anonymize-receipt", args=[self.price_tag_draft_proof.id]
        )
        response = self.client.post(
            url, headers={"Authorization": f"Bearer {self.session.token}"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("detail", response.data)
        self.assertEqual(response.data["detail"], "Only receipts can be anonymized")

    def test_anonymize_non_draft_receipt_error(self):
        """Check that receipt proofs that are not draft cannot be anonymized."""
        url = reverse(
            "api:proofs-drafts-anonymize-receipt",
            args=[self.receipt_non_draft_proof.id],
        )
        response = self.client.post(
            url, headers={"Authorization": f"Bearer {self.session.token}"}
        )
        self.assertEqual(response.status_code, 404)
        self.assertIn("detail", response.data)
        self.assertEqual(response.data["detail"], "No Proof matches the given query.")

    @override_settings(IMAGES_DIR=Path(tempfile.mkdtemp()))
    def test_anonymize_draft_receipt(self):
        """Check the anonymized version of the receipt is saved on disk."""

        tmp_dir = settings.IMAGES_DIR
        proof_dir = tmp_dir / "0001"
        proof_dir.mkdir(parents=True, exist_ok=True)
        image_path = proof_dir / "1.jpg"
        image_thumb_path = proof_dir / "1.400.jpg"
        image = np.ones((1000, 1000, 3), dtype=np.uint8) * 255
        image_thumb = cv2.resize(image, (400, 400))
        cv2.imwrite(str(image_path), image)
        cv2.imwrite(str(image_thumb_path), image_thumb)

        receipt_draft_proof = ProofFactory(
            file_path=str(image_path),
            image_thumb_path=image_thumb_path,
            draft=True,
            owner=self.session.user.user_id,
            type=proof_constants.TYPE_RECEIPT,
        )
        url = reverse(
            "api:proofs-drafts-anonymize-receipt",
            args=[receipt_draft_proof.id],
        )
        bounding_boxes = [
            [0.1, 0.6, 0.15, 0.65],
            [0.4, 0.1, 0.45, 0.15],
        ]
        response = self.client.post(
            url,
            data={"bounding_boxes": bounding_boxes},
            headers={"Authorization": f"Bearer {self.session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        expected = {
            "id": receipt_draft_proof.id,
            "file_path": "0001/1.webp",
            "image_thumb_path": "0001/1.400.webp",
        }
        self.assertEqual({key: response.data.get(key) for key in expected}, expected)

        # We uploaded a JPEG image, check that it's not on disk anymore (converted to WEBP)
        self.assertFalse(image_path.exists())
        self.assertFalse(image_thumb_path.exists())

        image_path = image_path.with_suffix(".webp")
        image_thumb_path = image_thumb_path.with_suffix(".webp")
        image = cv2.imread(str(image_path))
        image_thumb = cv2.imread(str(image_thumb_path))
        # Check that the images were anonymized
        self.assertIsNotNone(image)
        self.assertIsNotNone(image_thumb)
        self.assertEqual(image.shape, (1000, 1000, 3))
        self.assertEqual(image_thumb.shape, (400, 400, 3))
        # Check that the areas corresponding to the bounding boxes
        # are in black color now
        self.assertEqual(image[600:650, 100:150].sum(), 0)
        self.assertEqual(image[100:150, 400:450].sum(), 0)

        # Retrieve the proof from DB
        proof = Proof.all_objects.get(id=receipt_draft_proof.id)
        self.assertEqual(proof.file_path, "0001/1.webp")
        self.assertEqual(proof.image_thumb_path, "0001/1.400.webp")


class PriceTagListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:price-tags-list")
        cls.user_session = SessionFactory()
        cls.location_osm = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.proof = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            location_osm_id=cls.location_osm.osm_id,
            location_osm_type=cls.location_osm.osm_type,
            owner=cls.user_session.user.user_id,
            ready_for_price_tag_validation=True,
        )
        cls.proof_2 = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG, ready_for_price_tag_validation=False
        )
        cls.price = PriceFactory(
            proof=cls.proof,
            location_osm_id=cls.proof.location_osm_id,
            location_osm_type=cls.proof.location_osm_type,
        )
        cls.price_tag_1 = PriceTagFactory(
            proof=cls.proof,
            price=cls.price,
            status=proof_constants.PriceTagStatus.linked_to_price.value,
            tags=["prediction-found-product"],
            prediction_count=2,
        )
        cls.price_tag_2 = PriceTagFactory(proof=cls.proof)
        cls.price_tag_3 = PriceTagFactory(
            proof=cls.proof_2,
            tags=["invalid"],
            status=proof_constants.PriceTagStatus.deleted,
        )
        cls.proof_draft = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG,
            owner=cls.user_session.user.user_id,
            draft=True,
        )
        cls.price_tag_draft = PriceTagFactory(proof=cls.proof_draft)

    def test_price_tag_list(self):
        # Check that we can access price tags anonymously
        # We only have 3 queries:
        # - 1 to count the number of price tags
        # - 1 to get the price tags and their associated proof
        # - 1 to get the price tag predictions (prefetch related)
        with self.assertNumQueries(3):
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["total"], 3)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertNotIn("price", response.data["items"][0])  # not returned in "list"
        self.assertEqual(response.data["items"][0]["price_id"], self.price.id)
        self.assertEqual(response.data["items"][1]["id"], self.price_tag_2.id)
        self.assertIsNone(response.data["items"][1]["price_id"])

    def test_price_tag_list_excludes_draft_proofs(self):
        for url in [
            self.url,
            self.url + f"?proof__owner={self.user_session.user.user_id}",
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn(
                    self.price_tag_draft.id,
                    [item["id"] for item in response.data["items"]],
                )
        # proof_id: draft proofs are not valid choices
        response = self.client.get(self.url + f"?proof_id={self.proof_draft.id}")
        self.assertEqual(response.status_code, 400)

    def test_price_tag_list_default_order_by_created(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 3)
        self.assertEqual(len(response.data["items"]), 3)
        self.assertEqual(response.data["items"][0]["id"], self.price_tag_1.id)

    def test_price_tag_list_filter_by_proof(self):
        # proof_id
        url = self.url + f"?proof_id={self.proof.id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        # proof__location__osm_address_country_code
        for country_code in ["FR", "fr"]:
            url = (
                self.url + f"?proof__location__osm_address_country_code={country_code}"
            )
            response = self.client.get(url)
            self.assertEqual(response.data["total"], 2)
        # proof__owner
        url = self.url + f"?proof__owner={self.user_session.user.user_id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        # proof__ready_for_price_tag_validation
        url = self.url + "?proof__ready_for_price_tag_validation=True"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)

    def test_price_tag_list_filter_by_price(self):
        # price_id
        url = self.url + f"?price_id={self.price.id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)

    def test_price_tag_list_filter_by_status(self):
        # exact
        url = self.url + "?status=0"  # deleted
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items"][0]["id"], self.price_tag_3.id)
        # isnull True / False
        url = self.url + "?status__isnull=True"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(len(response.data["items"]), 1)
        # Price tag 1 is linked to price, price tag 3 is deleted, so only
        # price tag 2 is returned
        self.assertEqual(response.data["items"][0]["id"], self.price_tag_2.id)
        url = self.url + "?status__isnull=False"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)

    def test_price_tag_list_filter_by_prediction_count(self):
        # exact
        url = self.url + "?prediction_count=2"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["items"][0]["id"], self.price_tag_1.id)
        # gte
        url = self.url + "?prediction_count__gte=1"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # lte
        url = self.url + "?prediction_count__lte=1"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)

    def test_price_tag_list_filter_by_tags(self):
        # tags__contains
        url = self.url + "?tags__contains=prediction-found-product"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(
            response.data["items"][0]["tags"], ["prediction-found-product"]
        )
        # tags__not_contains
        url = self.url + "?tags__not_contains=invalid"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)

    def test_price_tag_list_filter_by_created(self):
        for created in ["2024-01-01", "2024-01-01T00:00:00Z"]:
            with self.subTest(created=created):
                # created__gte
                url = self.url + f"?created__gte={created}"
                response = self.client.get(url)
                self.assertEqual(response.data["total"], 3)
                # created__lte
                url = self.url + f"?created__lte={created}"
                response = self.client.get(url)
                self.assertEqual(response.data["total"], 0)


class ReceiptItemListApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:receipt-items-list")
        cls.user_session = SessionFactory()
        cls.proof = ProofFactory(
            type=proof_constants.TYPE_RECEIPT, owner=cls.user_session.user.user_id
        )
        cls.receipt_item_1 = ReceiptItemFactory(
            proof=cls.proof,
            status=proof_constants.ReceiptItemStatus.linked_to_price.value,
        )
        cls.receipt_item_2 = ReceiptItemFactory(proof=cls.proof)
        cls.receipt_item_3 = ReceiptItemFactory(
            proof=ProofFactory(type=proof_constants.TYPE_RECEIPT)
        )
        cls.proof_draft = ProofFactory(
            type=proof_constants.TYPE_RECEIPT,
            owner=cls.user_session.user.user_id,
            draft=True,
        )
        cls.receipt_item_draft = ReceiptItemFactory(proof=cls.proof_draft)

    def test_receipt_item_list_excludes_draft_proofs(self):
        for url in [
            self.url,
            self.url + f"?proof__owner={self.user_session.user.user_id}",
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn(
                    self.receipt_item_draft.id,
                    [item["id"] for item in response.data["items"]],
                )
        # proof_id: draft proofs are not valid choices
        response = self.client.get(self.url + f"?proof_id={self.proof_draft.id}")
        self.assertEqual(response.status_code, 400)

    def test_receipt_item_list_filter_by_proof(self):
        # proof_id
        url = self.url + f"?proof_id={self.proof.id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        # proof__owner
        url = self.url + f"?proof__owner={self.user_session.user.user_id}"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)

    def test_receipt_item_list_filter_by_status(self):
        # status
        url = (
            self.url
            + f"?status={proof_constants.ReceiptItemStatus.linked_to_price.value}"
        )
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)
        # status__isnull
        url = self.url + "?status__isnull=True"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 2)
        url = self.url + "?status__isnull=False"
        response = self.client.get(url)
        self.assertEqual(response.data["total"], 1)

    def test_receipt_item_list_filter_by_created(self):
        for created in ["2024-01-01", "2024-01-01T00:00:00Z"]:
            with self.subTest(created=created):
                # created__gte
                url = self.url + f"?created__gte={created}"
                response = self.client.get(url)
                self.assertEqual(response.data["total"], 3)
                # created__lte
                url = self.url + f"?created__lte={created}"
                response = self.client.get(url)
                self.assertEqual(response.data["total"], 0)


class ReceiptItemCreateUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.proof = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        cls.price = PriceFactory(proof=cls.proof, location=cls.proof.location)
        cls.proof_2 = ProofFactory(type=proof_constants.TYPE_RECEIPT)
        cls.price_2 = PriceFactory(proof=cls.proof_2, location=cls.proof_2.location)
        cls.receipt_item = ReceiptItemFactory(proof=cls.proof)
        cls.url_list = reverse("api:receipt-items-list")
        cls.url_detail = reverse("api:receipt-items-detail", args=[cls.receipt_item.id])
        cls.proof_draft = ProofFactory(type=proof_constants.TYPE_RECEIPT, draft=True)
        cls.receipt_item_draft = ReceiptItemFactory(proof=cls.proof_draft)
        cls.url_detail_draft = reverse(
            "api:receipt-items-detail", args=[cls.receipt_item_draft.id]
        )

    def test_receipt_item_draft_proof_not_found(self):
        response = self.client.get(self.url_detail_draft)
        self.assertEqual(response.status_code, 404)
        response = self.client.patch(
            self.url_detail_draft,
            data={"order": 99},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        response = self.client.delete(
            self.url_detail_draft,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 404)
        self.receipt_item_draft.refresh_from_db()  # not deleted
        self.assertNotEqual(self.receipt_item_draft.order, 99)

    def test_receipt_item_create_with_price(self):
        response = self.client.post(
            self.url_list,
            data={"proof_id": self.proof.id, "price_id": self.price.id, "order": 1},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data["status"],
            proof_constants.ReceiptItemStatus.linked_to_price.value,
        )

    def test_receipt_item_create_with_price_of_another_proof(self):
        response = self.client.post(
            self.url_list,
            data={"proof_id": self.proof.id, "price_id": self.price_2.id, "order": 1},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"price": ["Should belong to the same proof."]})

    def test_receipt_item_set_price_id(self):
        response = self.client.patch(
            self.url_detail,
            data={"price_id": self.price.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["price_id"], self.price.id)
        self.assertEqual(
            response.data["status"],
            proof_constants.ReceiptItemStatus.linked_to_price.value,
        )

    def test_receipt_item_set_price_id_of_another_proof(self):
        response = self.client.patch(
            self.url_detail,
            data={"price_id": self.price_2.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"price": ["Should belong to the same proof."]})


class PriceTagDetailApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.price = PriceFactory(proof=cls.proof)
        cls.price_tag_1 = PriceTagFactory(proof=cls.proof)
        cls.price_tag_2 = PriceTagFactory(proof=cls.proof, price=cls.price)
        cls.url = reverse("api:price-tags-detail", args=[cls.price_tag_2.id])

    def test_price_tag_detail(self):
        # Check that we can retrieve a single price tags anonymously
        with self.assertNumQueries(2):
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.price_tag_2.id)
        self.assertEqual(response.data["proof"]["id"], self.proof.id)
        self.assertEqual(response.data["proof"]["type"], proof_constants.TYPE_PRICE_TAG)
        self.assertNotIn("price", response.data)  # not returned in "detail"
        self.assertEqual(response.data["price_id"], self.price.id)
        self.assertIn("image_path", response.data)  # but will return a 404

    def test_price_tag_detail_draft_proof_not_found(self):
        proof_draft = ProofFactory(type=proof_constants.TYPE_PRICE_TAG, draft=True)
        price_tag_draft = PriceTagFactory(proof=proof_draft)
        url = reverse("api:price-tags-detail", args=[price_tag_draft.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)


class PriceTagCreateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("api:price-tags-list")
        cls.user_session = SessionFactory()
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.price = PriceFactory(proof=cls.proof)
        cls.default_bounding_box = [0.1, 0.2, 0.3, 0.4]

    def test_price_tag_create_unauthenticated_not_allowed(self):
        response = self.client.post(
            self.url,
            data={"bounding_box": self.default_bounding_box, "proof_id": self.proof.id},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data, {"detail": "Authentication credentials were not provided."}
        )

    def test_price_tag_create_missing_proof_id(self):
        response = self.client.post(
            self.url,
            data={"bounding_box": self.default_bounding_box},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertDictEqual(response.data, {"proof_id": ["This field is required."]})

    def test_price_tag_create_proof_not_found(self):
        response = self.client.post(
            self.url,
            data={"bounding_box": self.default_bounding_box, "proof_id": 999},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertDictEqual(
            response.data, {"proof_id": ['Invalid pk "999" - object does not exist.']}
        )

    def test_price_tag_create_price_not_found(self):
        response = self.client.post(
            self.url,
            data={
                "bounding_box": self.default_bounding_box,
                "proof_id": self.proof.id,
                "price_id": 998,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertDictEqual(
            response.data, {"price_id": ['Invalid pk "998" - object does not exist.']}
        )

    def test_price_tag_create(self):
        response = self.client.post(
            self.url,
            data={"bounding_box": self.default_bounding_box, "proof_id": self.proof.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["created_by"], self.user_session.user.user_id)
        self.assertEqual(response.data["updated_by"], self.user_session.user.user_id)
        self.assertEqual(response.data["status"], None)
        self.assertEqual(response.data["bounding_box"], self.default_bounding_box)
        self.assertEqual(response.data["price_id"], None)

    def test_price_tag_create_with_price(self):
        response = self.client.post(
            self.url,
            data={
                "bounding_box": self.default_bounding_box,
                "proof_id": self.proof.id,
                "price_id": self.price.id,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["created_by"], self.user_session.user.user_id)
        self.assertEqual(response.data["updated_by"], self.user_session.user.user_id)
        self.assertEqual(response.data["price_id"], self.price.id)
        self.assertEqual(
            response.data["status"],
            proof_constants.PriceTagStatus.linked_to_price.value,
        )


class PriceTagUpdateApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.proof_2 = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.price = PriceFactory(proof=cls.proof)
        cls.price_2 = PriceFactory(proof=cls.proof_2)
        cls.price_tag = PriceTagFactory(proof=cls.proof)
        cls.url = reverse("api:price-tags-detail", args=[cls.price_tag.id])
        cls.new_bounding_box = [0.2, 0.3, 0.4, 0.5]

    def test_price_tag_update_unauthenticated_not_allowed(self):
        response = self.client.patch(
            self.url,
            data={"bounding_box": self.new_bounding_box},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data, {"detail": "Authentication credentials were not provided."}
        )

    def test_price_tag_update_draft_proof_not_found(self):
        proof_draft = ProofFactory(type=proof_constants.TYPE_PRICE_TAG, draft=True)
        price_tag_draft = PriceTagFactory(proof=proof_draft)
        url = reverse("api:price-tags-detail", args=[price_tag_draft.id])
        response = self.client.patch(
            url,
            data={"bounding_box": self.new_bounding_box},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        price_tag_draft.refresh_from_db()
        self.assertNotEqual(price_tag_draft.bounding_box, self.new_bounding_box)

    def test_price_tag_create_update_read_only_fields(self):
        self.assertNotEqual(self.price_tag.bounding_box, self.new_bounding_box)
        response = self.client.patch(
            self.url,
            data={
                "bounding_box": self.new_bounding_box,
                "proof_id": self.proof_2.id,
            },
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        # Proof ID didn't change
        self.assertEqual(response.data["proof"]["id"], self.proof.id)
        # New bounding box was set
        self.assertEqual(response.data["bounding_box"], self.new_bounding_box)

    def test_price_tag_set_price_id(self):
        self.assertEqual(self.price_tag.price_id, None)
        self.assertEqual(self.price_tag.status, None)
        response = self.client.patch(
            self.url,
            data={"price_id": self.price.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        # Price ID was set to the new value
        self.assertEqual(response.data["price_id"], self.price.id)
        # Status was automatically set to linked_to_price
        self.assertEqual(
            response.data["status"],
            proof_constants.PriceTagStatus.linked_to_price.value,
        )

    def test_price_tag_set_invalid_price_id(self):
        self.assertEqual(self.price_tag.price_id, None)
        response = self.client.patch(
            self.url,
            # Price associated with another proof
            data={"price_id": self.price_2.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"price": ["Should belong to the same proof."]})

    def test_price_tag_set_status(self):
        self.assertEqual(self.price_tag.status, None)
        response = self.client.patch(
            self.url,
            # Price associated with another proof
            data={"status": proof_constants.PriceTagStatus.not_readable.value},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["status"], proof_constants.PriceTagStatus.not_readable.value
        )

    def test_price_tag_invalid_status(self):
        self.assertEqual(self.price_tag.status, None)
        response = self.client.patch(
            self.url,
            # Invalid status value
            data={"status": 999},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"status": ['"999" is not a valid choice.']})

    def test_price_tag_set_new_bounding_box(self):
        self.assertNotEqual(self.price_tag.bounding_box, self.new_bounding_box)
        response = self.client.patch(
            self.url,
            data={"bounding_box": self.new_bounding_box},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["bounding_box"], self.new_bounding_box)

    def test_price_tag_set_new_bounding_box_runs_extraction(self):
        for enable_ml_predictions, bounding_box, task_count in [
            (True, [0.1, 0.1, 0.2, 0.2], 1),
            (False, [0.1, 0.1, 0.3, 0.3], 0),
        ]:
            with self.subTest(enable_ml_predictions=enable_ml_predictions):
                with (
                    override_settings(
                        TESTING=False, ENABLE_ML_PREDICTIONS=enable_ml_predictions
                    ),
                    patch("open_prices.api.proofs.views.async_task") as mock_task,
                ):
                    response = self.client.patch(
                        self.url,
                        data={"bounding_box": bounding_box},
                        headers={"Authorization": f"Bearer {self.user_session.token}"},
                        content_type="application/json",
                    )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(mock_task.call_count, task_count)

    @override_settings(TESTING=False, ENABLE_ML_PREDICTIONS=True)
    def test_price_tag_set_new_bounding_box_not_ready_for_llm_processing(self):
        proof = ProofFactory(
            type=proof_constants.TYPE_PRICE_TAG, ready_for_llm_processing=False
        )
        with patch("open_prices.proofs.models.async_task"):
            price_tag = PriceTagFactory(proof=proof)
        with patch("open_prices.api.proofs.views.async_task") as mock_task:
            response = self.client.patch(
                reverse("api:price-tags-detail", args=[price_tag.id]),
                data={"bounding_box": self.new_bounding_box},
                headers={"Authorization": f"Bearer {self.user_session.token}"},
                content_type="application/json",
            )
        self.assertEqual(response.status_code, 200)
        mock_task.assert_not_called()

    def test_price_tag_invalid_bounding_box(self):
        response = self.client.patch(
            self.url,
            data={"bounding_box": [0.1, 0.2, 0.3]},  # only 3 values
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"bounding_box": ["Should have 4 values."]})


class PriceTagCreatePriceApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.location = LocationFactory(**LOCATION_OSM_NODE_652825274)
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.proof_2 = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.data = {
            "product_code": "8001505005707",
            "price": 15,
            "currency": "EUR",
            "date": "2024-01-01",
            "location_osm_id": cls.location.osm_id,
            "location_osm_type": cls.location.osm_type,
            "proof_id": cls.proof.id,
        }
        cls.price_tag = PriceTagFactory(proof=cls.proof)
        cls.url = reverse("api:price-tags-create-price", args=[cls.price_tag.id])

    def test_price_tag_create_price_unauthenticated_not_allowed(self):
        response = self.client.post(
            self.url, data=self.data, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Price.objects.count(), 0)

    def test_price_tag_create_price_price_tag_not_found(self):
        response = self.client.post(
            reverse("api:price-tags-create-price", args=[999999]),
            data=self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Price.objects.count(), 0)

    def test_price_tag_create_price_invalid_data(self):
        data = self.data.copy()
        del data["price"]
        response = self.client.post(
            self.url,
            data=data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("price", response.data)
        self.assertEqual(Price.objects.count(), 0)
        self.price_tag.refresh_from_db()
        self.assertIsNone(self.price_tag.status)
        self.assertIsNone(self.price_tag.price_id)

    def test_price_tag_create_price_proof_mismatch(self):
        response = self.client.post(
            self.url,
            # proof of another price tag
            data={**self.data, "proof_id": self.proof_2.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"price": ["Should belong to the same proof."]})
        # the price creation was rolled back
        self.assertEqual(Price.objects.count(), 0)
        self.price_tag.refresh_from_db()
        self.assertIsNone(self.price_tag.status)
        self.assertIsNone(self.price_tag.price_id)

    def test_price_tag_create_price(self):
        response = self.client.post(
            self.url,
            data=self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Price.objects.count(), 1)
        price = Price.objects.get()
        self.assertEqual(response.data["id"], price.id)
        self.assertEqual(response.data["proof"]["id"], self.proof.id)
        self.assertEqual(price.type, price_constants.TYPE_PRODUCT)
        self.assertEqual(price.owner, self.user_session.user.user_id)
        # the price tag is linked to the new price
        self.price_tag.refresh_from_db()
        self.assertEqual(self.price_tag.price_id, price.id)
        self.assertEqual(
            self.price_tag.status, proof_constants.PriceTagStatus.linked_to_price
        )
        self.assertEqual(self.price_tag.updated_by, self.user_session.user.user_id)

    def test_price_tag_create_price_already_linked(self):
        response = self.client.post(
            self.url,
            data=self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        # validating the same price tag a second time: no duplicate price
        response = self.client.post(
            self.url,
            data=self.data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data, {"detail": "Price tag already handled."})
        self.assertEqual(Price.objects.count(), 1)

    def test_price_tag_create_price_status_already_set(self):
        for price_tag_status in [
            proof_constants.PriceTagStatus.deleted,
            proof_constants.PriceTagStatus.not_readable,
        ]:
            with self.subTest(status=price_tag_status):
                PriceTag.objects.filter(id=self.price_tag.id).update(
                    status=price_tag_status
                )
                response = self.client.post(
                    self.url,
                    data=self.data,
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 409)
                self.assertEqual(Price.objects.count(), 0)


class PriceTagDeleteApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user_session = SessionFactory()
        cls.proof = ProofFactory(type=proof_constants.TYPE_PRICE_TAG)
        cls.price = PriceFactory(proof=cls.proof)
        cls.price_tag = PriceTagFactory(proof=cls.proof)
        cls.price_tag_with_associated_price = PriceTagFactory(
            proof=cls.proof, price=cls.price
        )
        cls.url = reverse("api:price-tags-detail", args=[cls.price_tag.id])
        cls.url_with_associated_price = reverse(
            "api:price-tags-detail", args=[cls.price_tag_with_associated_price.id]
        )

    def test_price_tag_delete_unauthenticated_not_allowed(self):
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data, {"detail": "Authentication credentials were not provided."}
        )

    def test_price_tag_delete_with_associated_price(self):
        response = self.client.delete(
            self.url_with_associated_price,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data, {"detail": "Cannot delete price tag with associated prices."}
        )

    def test_price_tag_delete_draft_proof_not_found(self):
        proof_draft = ProofFactory(type=proof_constants.TYPE_PRICE_TAG, draft=True)
        price_tag_draft = PriceTagFactory(proof=proof_draft)
        url = reverse("api:price-tags-detail", args=[price_tag_draft.id])
        response = self.client.delete(
            url,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 404)
        price_tag_draft.refresh_from_db()
        self.assertIsNone(price_tag_draft.status)

    def test_price_tag_delete(self):
        response = self.client.delete(
            self.url,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.data, None)
        self.assertEqual(PriceTag.objects.filter(id=self.price_tag.id).count(), 1)
        self.assertEqual(
            PriceTag.objects.get(id=self.price_tag.id).status,
            proof_constants.PriceTagStatus.deleted,
        )
