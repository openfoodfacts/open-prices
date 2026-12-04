import os
import shutil
import struct
import tempfile
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import reverse
from freezegun import freeze_time
from PIL import Image

from open_prices.locations import constants as location_constants
from open_prices.locations.factories import LocationFactory
from open_prices.locations.models import Location
from open_prices.moderation.models import FlagReason, FlagStatus
from open_prices.prices import constants as price_constants
from open_prices.prices.factories import PriceFactory
from open_prices.prices.models import Price
from open_prices.proofs import constants as proof_constants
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
            "file": create_fake_image(color="black"),  # open("filename.webp", "rb"),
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
        data = self.data.copy()
        del data["currency"]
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
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["location"], None)

    def test_proof_upload_invalid_image_content_rejected(self):
        # Non-image content sent with an image content type
        invalid_file = SimpleUploadedFile(
            "notimage.jpg", b"this is not an image", content_type="image/jpeg"
        )
        data = {**self.data, "file": invalid_file}
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"file": ["Invalid or corrupted image file."]})

    def test_proof_upload_corrupted_image_content_rejected(self):
        # Truncated JPEG and multi-frame GIF cases:
        # - JPEG incomplete header / cut after SOS header
        # - GIF with valid frame 0 and truncated frame 1 (passes verify() & frame 0 load())
        fp = BytesIO()
        Image.new("RGB", (100, 100), color="red").save(fp, format="JPEG")
        raw_jpeg = fp.getvalue()
        sos_index = raw_jpeg.find(b"\xff\xda")
        self.assertNotEqual(sos_index, -1)
        sos_length = int.from_bytes(raw_jpeg[sos_index + 2 : sos_index + 4], "big")
        truncated_after_sos = raw_jpeg[: sos_index + 2 + sos_length + 10]

        gif_fp = BytesIO()
        frame_1 = Image.new("RGB", (64, 64), color="red")
        frame_2 = Image.new("RGB", (64, 64), color="blue")
        frame_1.save(
            gif_fp,
            format="GIF",
            save_all=True,
            append_images=[frame_2],
            duration=100,
            loop=0,
        )
        raw_gif = gif_fp.getvalue()
        first_sep = raw_gif.find(b"\x2c")
        second_sep = raw_gif.find(b"\x2c", first_sep + 1)
        self.assertNotEqual(second_sep, -1)

        for label, payload, filename, content_type in [
            ("truncated_header", raw_jpeg[:200], "corrupted.jpg", "image/jpeg"),
            ("truncated_after_sos", truncated_after_sos, "corrupted_sos.jpg", "image/jpeg"),
            (
                "truncated_gif_frame2",
                raw_gif[: second_sep + 25],
                "corrupted.gif",
                "image/gif",
            ),
            (
                "truncated_gif_frame2_header",
                raw_gif[: second_sep + 11],
                "corrupted_hdr.gif",
                "image/gif",
            ),
        ]:
            with self.subTest(case=label):
                corrupted_file = SimpleUploadedFile(
                    filename, payload, content_type=content_type
                )
                data = {**self.data, "file": corrupted_file}
                response = self.client.post(
                    self.url,
                    data,
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.data, {"file": ["Invalid or corrupted image file."]}
                )

    def test_proof_upload_multiframe_pixel_limit_rejected_before_decode(self):
        frames_4 = [
            Image.new("RGB", (32, 32), color=(i * 40, 255 - i * 40, i * 20))
            for i in range(4)
        ]
        gif_within_limit = BytesIO()
        frames_4[0].save(
            gif_within_limit,
            format="GIF",
            save_all=True,
            append_images=frames_4[1:],
            duration=100,
            loop=0,
        )

        frames_5 = [
            Image.new("RGB", (32, 32), color=(i * 40, 255 - i * 40, i * 20))
            for i in range(5)
        ]
        gif_over_limit = BytesIO()
        frames_5[0].save(
            gif_over_limit,
            format="GIF",
            save_all=True,
            append_images=frames_5[1:],
            duration=100,
            loop=0,
        )

        with patch("open_prices.proofs.utils.MAX_TOTAL_IMAGE_PIXELS", 4096):
            ok_file = SimpleUploadedFile(
                "within_limit.gif",
                gif_within_limit.getvalue(),
                content_type="image/gif",
            )
            ok_response = self.client.post(
                self.url,
                {**self.data, "file": ok_file},
                headers={"Authorization": f"Bearer {self.user_session.token}"},
            )
            self.assertEqual(ok_response.status_code, 201)

            with patch(
                "open_prices.proofs.utils.ImageSequence.Iterator"
            ) as mock_iter:
                over_file = SimpleUploadedFile(
                    "over_limit.gif",
                    gif_over_limit.getvalue(),
                    content_type="image/gif",
                )
                over_response = self.client.post(
                    self.url,
                    {**self.data, "file": over_file},
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )
                self.assertEqual(over_response.status_code, 400)
                self.assertEqual(
                    over_response.data,
                    {"file": ["Invalid or corrupted image file."]},
                )
                mock_iter.assert_not_called()

    def test_proof_upload_variable_size_tiff_and_malformed_page_tiff(self):
        # Valid 2-page TIFF with variable page sizes: 64x64 + 16x16 = 4352 <= 5000
        # (would falsely fail naive width * height * n_frames = 64 * 64 * 2 = 8192).
        tiff_buf = BytesIO()
        page_1 = Image.new("RGB", (64, 64), color="red")
        page_2 = Image.new("RGB", (16, 16), color="blue")
        page_1.save(tiff_buf, format="TIFF", save_all=True, append_images=[page_2])

        with patch("open_prices.proofs.utils.MAX_TOTAL_IMAGE_PIXELS", 5000):
            ok_tiff = SimpleUploadedFile(
                "variable_pages.tiff",
                tiff_buf.getvalue(),
                content_type="image/tiff",
            )
            ok_response = self.client.post(
                self.url,
                {**self.data, "file": ok_tiff},
                headers={"Authorization": f"Bearer {self.user_session.token}"},
            )
            self.assertEqual(ok_response.status_code, 201)

        # Malformed 2-page TIFF where page 2 lacks ImageWidth (tag 256):
        # Pillow raises TypeError("Missing dimensions") during n_frames access.
        # Build minimal little-endian 2-IFD TIFF: IFD1 valid, IFD2 omits ImageWidth.
        single_buf = BytesIO()
        Image.new("L", (4, 4), color=128).save(single_buf, format="TIFF")
        raw = bytearray(single_buf.getvalue())
        first_ifd = int.from_bytes(raw[4:8], "little")
        num_entries = int.from_bytes(raw[first_ifd : first_ifd + 2], "little")
        next_ifd_ptr_pos = first_ifd + 2 + num_entries * 12
        ifd2_offset = len(raw)
        raw[next_ifd_ptr_pos : next_ifd_ptr_pos + 4] = ifd2_offset.to_bytes(
            4, "little"
        )
        # IFD2 with 1 entry: ImageLength (257), SHORT (3), count=1, value=4; no ImageWidth (256)
        raw.extend((1).to_bytes(2, "little"))
        raw.extend(struct.pack("<HHII", 257, 3, 1, 4))
        raw.extend((0).to_bytes(4, "little"))

        malformed_tiff = SimpleUploadedFile(
            "missing_width_page2.tiff",
            bytes(raw),
            content_type="image/tiff",
        )
        bad_response = self.client.post(
            self.url,
            {**self.data, "file": malformed_tiff},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(bad_response.status_code, 400)
        self.assertEqual(
            bad_response.data,
            {"file": ["Invalid or corrupted image file."]},
        )

    def test_proof_upload_storage_oserror_propagates(self):
        with patch(
            "open_prices.api.proofs.views.store_file",
            side_effect=OSError("No space left on device"),
        ):
            with self.assertRaises(OSError):
                self.client.post(
                    self.url,
                    {**self.data, "file": create_fake_image(color="green")},
                    headers={"Authorization": f"Bearer {self.user_session.token}"},
                )

    def test_proof_create_anonymous(self):
        response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["file_path"] is not None)
        self.assertTrue(response.data["image_thumb_path"] is None)  # .bin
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
        self.assertTrue(response.data["file_path"] is not None)
        self.assertTrue(response.data["image_thumb_path"] is None)  # .bin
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
        response = self.client.post(
            self.url,
            {**data, "location_id": location_osm.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        # with just location_id (ONLINE): OK
        data = self.data.copy()
        del data["location_osm_id"]
        del data["location_osm_type"]
        response = self.client.post(
            self.url,
            {**data, "location_id": location_online.id},
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["location"]["id"], location_online.id)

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

    def test_proof_draft_upload_invalid_image_content_rejected(self):
        invalid_file = SimpleUploadedFile(
            "notimage.jpg", b"this is not an image", content_type="image/jpeg"
        )
        data = {**self.data, "file": invalid_file}
        response = self.client.post(
            self.url,
            data,
            headers={"Authorization": f"Bearer {self.user_session.token}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data, {"file": ["Invalid or corrupted image file."]})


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
