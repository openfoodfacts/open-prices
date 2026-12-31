import hashlib
import logging
import os
import random
import string
import subprocess
import sys
import warnings
from io import BytesIO
from pathlib import Path
from typing import BinaryIO, Literal

import cv2
import numpy as np
from django.conf import settings
from django.core.files.uploadedfile import InMemoryUploadedFile, TemporaryUploadedFile
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from open_prices.common import utils
from open_prices.prices import constants as price_constants
from open_prices.prices.models import Price
from open_prices.proofs import constants as proof_constants
from open_prices.proofs.models import PriceTag, Proof, ReceiptItem

logger = logging.getLogger(__name__)

# HEIC/HEIF support in Pillow (format "HEIF")
register_heif_opener()


class ImageTooLargeError(ValueError):
    """The image has more pixels than allowed (IMAGE_MAX_MEGAPIXELS)."""


def open_image(
    file: InMemoryUploadedFile | TemporaryUploadedFile,
) -> Image.Image:
    """Open and decode the uploaded image (to be closed by the caller).

    The content type sent by the client is ignored: the file must be an
    image in one of the allowed formats (decoded entirely, to also detect
    images truncated in their body), or a PDF (rendered into an image).
    The size of the image is checked before decoding it (RAM usage).

    :raises ImageTooLargeError: if the image has too many pixels
    :raises ValueError: if the file is not a valid image of an allowed format,
        or a valid PDF (the uploaded file can't be used anymore)
    """
    max_pixels = proof_constants.IMAGE_MAX_MEGAPIXELS * 1_000_000
    # raised by some decoders on malformed files: SyntaxError (ex: broken PNG),
    # RuntimeError (ex: broken AVIF), EOFError (truncated files),
    # ValueError (ex: broken HEIF)
    decoding_errors = (OSError, SyntaxError, RuntimeError, EOFError, ValueError)
    try:
        with warnings.catch_warnings():
            # Pillow warns above ~89 MP: the size is checked below
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            # open() only reads the header
            img = Image.open(file, formats=proof_constants.IMAGE_FORMAT_LIST)
    # raised by Pillow above ~179 MP
    except Image.DecompressionBombError as e:
        raise ImageTooLargeError("Image too large") from e
    # not an image: PDF, or invalid file
    except UnidentifiedImageError:
        file.seek(0)
        return open_pdf_as_image(file)
    except decoding_errors as e:
        raise ValueError("Not a valid image") from e
    # NOTE: closing the image also closes the uploaded file (no seek after)
    if img.width * img.height > max_pixels:
        img.close()
        raise ImageTooLargeError(f"Image too large: {img.width}x{img.height}")
    try:
        # load() decodes the image
        img.load()
    except Image.DecompressionBombError as e:
        img.close()
        raise ImageTooLargeError("Image too large") from e
    except decoding_errors as e:
        img.close()
        raise ValueError("Not a valid image") from e
    if not img.format or not (
        img.format in proof_constants.IMAGE_FORMAT_EXTENSION_MIMETYPE
        or img.format in proof_constants.IMAGE_FORMAT_CONVERT_TO_WEBP_LIST
    ):
        img.close()
        raise ValueError(f"Image format not allowed: {img.format}")
    file.seek(0)
    return img


def save_image_as_webp(img: Image.Image, file_full_path: Path) -> Image.Image:
    """Convert the image to WebP, and save it at the given path.

    The image is rotated according to its EXIF orientation, and its
    metadata (EXIF, XMP: GPS position...) is not kept (only the ICC profile).

    :return: the converted image
    """
    # TODO: the EXIF data is lost after this conversion (the original file
    # is not kept). To use it later (ex: suggest a location from the GPS
    # position, or the date), extract it before (img.getexif()) and store it
    # in a private field: never in the stored image, which is public.
    image = ImageOps.exif_transpose(img)
    # the color profile describes the pixels of the original mode: not kept
    # if the mode changes (ex: grayscale or CMYK profile on RGB pixels)
    icc_profile = img.info.get("icc_profile") if image.mode in ("RGB", "RGBA") else None
    if image.mode.startswith("I"):
        # 16-bit grayscale (ex: PNG): scaled to 8 bits (values above 255 are
        # clipped by convert(): the image would be almost white)
        image = image.point(lambda value: value * (1 / 257)).convert("L")
    # RGBA: also for RGB images with a transparent color (ex: PNG)
    mode = "RGBA" if image.has_transparency_data else "RGB"
    if image.mode != mode:
        image = image.convert(mode)
    # only resized if bigger than the max size of a WebP image
    image.thumbnail(
        (proof_constants.IMAGE_WEBP_MAX_SIZE, proof_constants.IMAGE_WEBP_MAX_SIZE),
        Image.Resampling.LANCZOS,
    )
    save_kwargs = {"icc_profile": icc_profile} if icc_profile else {}
    if (
        image.width * image.height
        > proof_constants.IMAGE_WEBP_FAST_METHOD_MIN_MEGAPIXELS * 1_000_000
    ):
        save_kwargs["method"] = proof_constants.IMAGE_WEBP_FAST_METHOD
    image.save(
        file_full_path,
        format="WEBP",
        quality=proof_constants.IMAGE_WEBP_QUALITY,
        **save_kwargs,
    )
    # the converted image (ex: to generate the thumbnail)
    return image


def is_clean_webp(file: BinaryIO, file_size: int) -> bool:
    """Check that the file is a WebP image that can be stored as is: only
    made of image data (and a color profile). So without metadata (EXIF, XMP:
    GPS position...), animation, unknown data, or data after the image.

    Only the headers of the chunks are read: data hidden inside the image
    chunk itself is not detected (the image would have to be decoded). See the WebP container format:
    https://developers.google.com/speed/webp/docs/riff_container
    """
    file.seek(0)
    header = file.read(12)
    if len(header) < 12 or header[:4] != b"RIFF" or header[8:] != b"WEBP":
        return False
    # the size in the header doesn't include its first 8 bytes
    end = 8 + int.from_bytes(header[4:8], "little")
    if end != file_size:
        return False
    max_chunk_count = max(map(len, proof_constants.IMAGE_WEBP_CLEAN_LAYOUT_LIST))
    chunk_types = []
    position = 12
    while position < end:
        file.seek(position)
        chunk_header = file.read(8)
        if len(chunk_header) < 8 or len(chunk_types) == max_chunk_count:
            return False
        chunk_types.append(chunk_header[:4])
        chunk_size = int.from_bytes(chunk_header[4:], "little")
        # chunks are padded to an even size
        position += 8 + chunk_size + chunk_size % 2
    return (
        position == end
        and tuple(chunk_types) in proof_constants.IMAGE_WEBP_CLEAN_LAYOUT_LIST
    )


def open_pdf_as_image(
    file: InMemoryUploadedFile | TemporaryUploadedFile,
) -> Image.Image:
    """Render the pages of the uploaded PDF into a single image (pages one
    below the other, on a white background).

    Done in another process, with limited memory & time: a malicious PDF
    can't take down the API worker (see pdf_renderer.py).

    :raises ValueError: if the file is not a valid PDF, has too many pages,
        or needs too much memory or time to be rendered
    """
    command = [
        sys.executable,
        "-P",  # don't import the modules of this directory
        str(Path(__file__).parent / "pdf_renderer.py"),
        f"--max-memory-mb={proof_constants.PDF_RENDER_MAX_MEMORY_MB}",
        f"--max-page-count={proof_constants.PDF_MAX_PAGE_COUNT}",
        f"--dpi={proof_constants.PDF_RENDER_DPI}",
        f"--max-width={proof_constants.PDF_IMAGE_MAX_WIDTH}",
        f"--max-height={proof_constants.IMAGE_WEBP_MAX_SIZE}",
    ]
    try:
        result = subprocess.run(
            command,
            input=file.read(),
            capture_output=True,
            check=True,
            timeout=proof_constants.PDF_RENDER_TIMEOUT_SECONDS,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        logger.info("PDF not rendered: %s", (e.stderr or b"")[-500:])
        raise ValueError("PDF not rendered") from e
    finally:
        file.seek(0)
    img = Image.open(BytesIO(result.stdout), formats=["PPM"])
    img.load()
    return img


def generate_full_path(current_dir: Path, file_stem: str, extension: str) -> Path:
    """
    Generate the full path of the file.
    Example: /path/to/img/0001/dWQ5Hjm1H6.png
    """
    return current_dir / f"{file_stem}{extension}"


def generate_relative_path(
    current_dir_id_str: str, file_stem: str, extension: str
) -> str:
    """
    Generate the relative path of the file.
    Example: 0001/dWQ5Hjm1H6.png
    """
    return f"{current_dir_id_str}/{file_stem}{extension}"


def crop_image(
    image_file_path_full: str | Path, bounding_box: tuple[float, float, float, float]
) -> np.ndarray:
    """Crop the image at the given path using the bounding box.

    :param image_file_path_full: the full path to the image file
    :param bounding_box: the bounding box to crop, in the format
        (y_min, x_min, y_max, x_max) with values between 0 and 1
    :return: the cropped image as a numpy array (uint8, BGR format)
    """
    y_min, x_min, y_max, x_max = bounding_box
    image = cv2.imread(str(image_file_path_full), cv2.IMREAD_COLOR)
    (left, right, top, bottom) = (
        x_min * image.shape[1],
        x_max * image.shape[1],
        y_min * image.shape[0],
        y_max * image.shape[0],
    )
    return image[int(top) : int(bottom), int(left) : int(right)]


def generate_thumbnail(
    img: Image.Image,
    current_dir: Path,
    current_dir_id_str: str,
    file_stem: str,
    extension: str,
    mimetype: str,
    thumbnail_size: int = settings.THUMBNAIL_SIZE,
) -> str:
    """Generate a thumbnail of the (already decoded) image, and save it next
    to the image file.

    :return: the relative path of the thumbnail
    """
    # set any rotation info (returns a copy: the image is not modified)
    img_thumb = ImageOps.exif_transpose(img)
    # transform into a thumbnail
    img_thumb.thumbnail((thumbnail_size, thumbnail_size), Image.Resampling.LANCZOS)
    image_thumb_full_path = generate_full_path(
        current_dir, f"{file_stem}.{thumbnail_size}", extension
    )
    # avoid 'cannot write mode RGBA/LA/P as JPEG' error
    if mimetype in ("image/jpeg",) and img_thumb.mode in ("RGBA", "LA", "P"):
        img_thumb = img_thumb.convert("RGB")
    # save (exif will be stripped)
    img_thumb.save(image_thumb_full_path)
    return generate_relative_path(
        current_dir_id_str,
        f"{file_stem}.{thumbnail_size}",
        extension,
    )


def store_image(
    img: Image.Image,
    file: InMemoryUploadedFile | TemporaryUploadedFile,
) -> tuple[str, str, str]:
    """
    Create a file in the images directory with a random name and the
    correct extension (detected from the image content), and its thumbnail.
    All the images are stored in WebP, without metadata: the other formats
    (JPEG, PNG, HEIC, AVIF), rendered PDFs and the WebP files with something
    else than the image (see is_clean_webp) are converted (see
    save_image_as_webp).

    :param img: the uploaded image, already decoded (see open_image)
    :param file: the uploaded file (stored as is if not converted)
    :return: the file path, the mimetype and the thumbnail path
    """
    # Generate a random name for the file
    # This name will be used to display the image to the client, so it shouldn't be discoverable  # noqa
    file_stem = "".join(random.choices(string.ascii_letters + string.digits, k=10))
    # rendered PDFs (PPM) are also converted
    convert_to_webp = (
        img.format not in proof_constants.IMAGE_FORMAT_EXTENSION_MIMETYPE
        or not is_clean_webp(file, file.size)
    )
    extension, mimetype = proof_constants.IMAGE_FORMAT_EXTENSION_MIMETYPE[
        "WEBP" if convert_to_webp else str(img.format)
    ]
    # We store the images in directories containing up to 1000 images
    # Once we reach 1000 images, we create a new directory by increasing the directory ID  # noqa
    # This is used to prevent the base image directory from containing too many files  # noqa
    current_dir = select_proof_image_dir(settings.IMAGES_DIR)
    current_dir.mkdir(exist_ok=True, parents=True)
    file_full_path = generate_full_path(current_dir, file_stem, extension)
    try:
        if convert_to_webp:
            img = save_image_as_webp(img, file_full_path)
        else:
            # write the content of the file to the new file
            # (from its start: it may have already been read, ex: to compute its hash)
            file.seek(0)
            with file_full_path.open("wb") as f:
                f.write(file.read())
        # create a thumbnail
        image_thumb_path = generate_thumbnail(
            img, current_dir, current_dir.name, file_stem, extension, mimetype
        )
    except Exception:
        # no orphan or partial files (image & thumbnail)
        for path in current_dir.glob(f"{file_stem}.*"):
            path.unlink(missing_ok=True)
        raise
    # Build file_path
    file_path = generate_relative_path(current_dir.name, file_stem, extension)
    return (file_path, mimetype, image_thumb_path)


def delete_stored_image(file_path: str, image_thumb_path: str | None) -> None:
    """Remove the image file & its thumbnail (relative paths)."""
    (settings.IMAGES_DIR / file_path).unlink(missing_ok=True)
    if image_thumb_path:
        (settings.IMAGES_DIR / image_thumb_path).unlink(missing_ok=True)


def save_anonymized_receipt(
    image_path: Path,
    image_thumb_path: Path,
    bounding_boxes: list[list[float]],
    root_dir: Path | None = None,
) -> tuple[Path, Path]:
    """Redact areas of the proof image containing personal information with black
    boxes, and save the new image and thumbnail to the filesystem.

    :param image_path: the path to the image file (original-size image)
    :param image_thumb_path: the path to the thumbnail file
    :param bounding_boxes: a list of bounding boxes to redact, in the format
        [x_min, y_min, x_max, y_max]
    :param root_dir: the root directory that the image paths are relative to, defaults to
        settings.IMAGES_DIR
    :return: the relative paths to the new image and thumbnail files
    """
    if not bounding_boxes:
        raise ValueError("bounding_boxes must not be empty")
    if root_dir is None:
        root_dir = settings.IMAGES_DIR

    image_full_path = root_dir / image_path
    image_thumb_full_path = root_dir / image_thumb_path
    image = open_image_cv2(image_full_path)
    for bounding_box in bounding_boxes:
        x_min, y_min, x_max, y_max = bounding_box
        height = image.shape[0]
        width = image.shape[1]
        y_min_px = int(y_min * height)
        x_min_px = int(x_min * width)
        y_max_px = int(y_max * height)
        x_max_px = int(x_max * width)
        # Draw a black box over the bounding box area
        image = cv2.rectangle(
            image,
            (x_min_px, y_min_px),
            (x_max_px, y_max_px),
            # black color
            (0, 0, 0),
            thickness=cv2.FILLED,
        )
    image_to_remove_paths = []
    if image_path.suffix != ".webp":
        # The original image is not necessarily a webp, force webp format here
        image_to_remove_paths.append(image_full_path)
        image_full_path = Path(image_full_path).with_suffix(".webp")
    if image_thumb_path.suffix != ".webp":
        image_to_remove_paths.append(image_thumb_full_path)
        image_thumb_full_path = image_thumb_full_path.with_suffix(".webp")

    cv2.imwrite(str(image_full_path), image)
    thumb_image = generate_image_thumbnail_cv2(image)
    cv2.imwrite(str(image_thumb_full_path), thumb_image)

    for path in image_to_remove_paths:
        # Remove the original image if it was converted to webp
        path.unlink()

    image_path = image_full_path.relative_to(root_dir)
    thumb_path = image_thumb_full_path.relative_to(root_dir)
    return image_path, thumb_path


def compute_file_md5(file: InMemoryUploadedFile | TemporaryUploadedFile) -> str:
    """Compute the MD5 hash of the Django uploaded file.

    :param file: the file to compute the MD5 hash for
    :return: the MD5 hash of the file as a hexadecimal string
    """

    md5_hash = hashlib.md5()
    # Read the file in chunks to avoid using too much memory
    for chunk in file.chunks():
        md5_hash.update(chunk)
    return md5_hash.hexdigest()


def compute_file_md5_from_path(file_path: Path) -> str:
    """Compute the MD5 hash of a file.

    This is the same as `compute_file_md5`, but it takes a file path instead of
    a Django uploaded file as input.

    :param file_path: the path to the file
    :return: the MD5 hash of the file as a hexadecimal string
    """

    md5_hash = hashlib.md5()
    # Read the file in chunks to avoid using too much memory
    with file_path.open("rb") as file:
        while True:
            chunk = file.read(64 * 2**10)  # 64KB, just as Django's default chunk size
            if not chunk:
                break
            md5_hash.update(chunk)

    return md5_hash.hexdigest()


def select_proof_image_dir(images_dir: Path, max_images_per_dir: int = 1_000) -> Path:
    """Select the directory where to store the image.

    We create a new directory when the current one contains more than 1000
    images. The directories are named with a 4-digit number, starting at 0001.

    :param images_dir: the directory where the images are stored
    :param max_images_per_dir: the maximum number of images per directory
    :return: the selected directory
    """
    current_dir_id = max(
        (int(p.name) for p in images_dir.iterdir() if p.is_dir() and p.name.isdigit()),
        default=1,
    )
    current_dir_id_str = f"{current_dir_id:04d}"
    current_dir = images_dir / current_dir_id_str
    if current_dir.exists() and len(list(current_dir.iterdir())) >= max_images_per_dir:
        # if the current directory contains 1000 images, we create a new one
        current_dir_id += 1
        current_dir_id_str = f"{current_dir_id:04d}"
        current_dir = images_dir / current_dir_id_str
    return current_dir


def cleanup_price_tag_prediction_barcode(barcode: str | None) -> str | None:
    # Carrefour price_tag barcodes: 214626/5410769800530/051
    if barcode and barcode.count("/") == 2:
        return barcode.split("/")[1]
    return barcode


def match_product_price_tag_with_product_price(
    price_tag: PriceTag, price: Price
) -> bool:
    """
    Match on product_code and price.
    """
    price_tag_prediction_barcode = price_tag.get_predicted_barcode()
    price_tag_prediction_barcode = cleanup_price_tag_prediction_barcode(
        price_tag_prediction_barcode
    )
    price_tag_prediction_price = price_tag.get_predicted_price()
    return (
        price.type == price_constants.TYPE_PRODUCT
        and (price.product_code == price_tag_prediction_barcode)
        and utils.match_decimal_with_float(price.price, price_tag_prediction_price)
    )


def match_category_price_tag_with_category_price(
    price_tag: PriceTag, price: Price
) -> bool:
    """
    Match on category_tag and price.
    """
    price_tag_prediction_category = price_tag.get_predicted_category()
    price_tag_prediction_price = price_tag.get_predicted_price()
    return (
        price.type == price_constants.TYPE_CATEGORY
        and (price.category_tag == price_tag_prediction_category)
        and utils.match_decimal_with_float(price.price, price_tag_prediction_price)
    )


PRICE_TAG_MATCH_TYPE_PRODUCT = "product"  # barcode + price
PRICE_TAG_MATCH_TYPE_CATEGORY = "category"  # category_tag + price
PRICE_TAG_MATCH_TYPE_PRICE_ONLY = "price_only"


def match_proof_price_tags_with_prices(
    proof: Proof, dry_run: bool = False
) -> list[tuple[PriceTag, Price, str]]:
    """
    Match the proof's open price tags with its prices not linked to a price tag.
    - open price tags: no status (not handled yet) and no price
    - 1st pass: match on barcode + price, or category + price
    - 2nd pass: match only on price, if it is unique among the proof's prices
    and among the proof's price tag predictions (to avoid errors)
    Everything is loaded once, then matched in memory.
    Returns the list of matches: (price_tag, price, match_type).
    """
    prices = list(proof.prices.order_by("id"))
    price_tags = list(proof.price_tags.prefetch_related("predictions").order_by("id"))
    linked_price_ids = {pt.price_id for pt in price_tags if pt.price_id}
    open_prices = [p for p in prices if p.id not in linked_price_ids]
    open_price_tags = [
        pt for pt in price_tags if pt.status is None and pt.price_id is None
    ]
    proof_prices = [p.price for p in prices]
    proof_price_tag_prices = [pt.get_predicted_price() for pt in price_tags]

    matches: list[tuple[PriceTag, Price, str]] = []

    def add_match(price_tag: PriceTag, price: Price, match_type: str) -> None:
        open_price_tags.remove(price_tag)
        open_prices.remove(price)
        matches.append((price_tag, price, match_type))

    # 1st pass: barcode + price, or category + price
    for price_tag in list(open_price_tags):
        for price in open_prices:
            if match_product_price_tag_with_product_price(price_tag, price):
                add_match(price_tag, price, PRICE_TAG_MATCH_TYPE_PRODUCT)
                break
            if match_category_price_tag_with_category_price(price_tag, price):
                add_match(price_tag, price, PRICE_TAG_MATCH_TYPE_CATEGORY)
                break

    # 2nd pass: price only (must be unique on both sides)
    for price_tag in list(open_price_tags):
        price_tag_prediction_price = price_tag.get_predicted_price()
        if (
            price_tag_prediction_price is None
            or proof_price_tag_prices.count(price_tag_prediction_price) != 1
        ):
            continue
        for price in open_prices:
            if (
                utils.match_decimal_with_float(price.price, price_tag_prediction_price)
                and proof_prices.count(price.price) == 1
            ):
                add_match(price_tag, price, PRICE_TAG_MATCH_TYPE_PRICE_ONLY)
                break

    if not dry_run:
        for price_tag, price, _ in matches:
            price_tag.price = price
            price_tag.status = proof_constants.PriceTagStatus.linked_to_price
            price_tag.save(update_fields=["price", "status", "updated"])

    return matches


def match_proof_receipt_items_with_prices(
    proof: Proof, dry_run: bool = False
) -> list[tuple[ReceiptItem, Price]]:
    """
    Match the proof's open receipt items with its prices not linked to a receipt item.
    - open receipt items: no status (not handled yet) and no price
    - match only on price, if it is unique among the proof's prices
    and among the proof's receipt item predictions (to avoid errors)
    Everything is loaded once, then matched in memory.
    Returns the list of matches: (receipt_item, price).
    """
    prices = list(proof.prices.order_by("id"))
    receipt_items = list(proof.receipt_items.order_by("id"))
    # prices not linked to a receipt item (of any proof)
    open_prices = list(proof.prices.filter(receipt_items__isnull=True).order_by("id"))
    open_receipt_items = [
        ri for ri in receipt_items if ri.status is None and ri.price_id is None
    ]
    proof_prices = [p.price for p in prices]
    proof_receipt_item_prices = [
        (ri.predicted_data or {}).get("price") for ri in receipt_items
    ]

    matches: list[tuple[ReceiptItem, Price]] = []
    for receipt_item in open_receipt_items:
        receipt_item_prediction_price = (receipt_item.predicted_data or {}).get("price")
        if (
            receipt_item_prediction_price is None
            or proof_receipt_item_prices.count(receipt_item_prediction_price) != 1
        ):
            continue
        for price in open_prices:
            if (
                utils.match_decimal_with_float(
                    price.price, receipt_item_prediction_price
                )
                and proof_prices.count(price.price) == 1
            ):
                open_prices.remove(price)
                matches.append((receipt_item, price))
                break

    if not dry_run:
        for receipt_item, price in matches:
            receipt_item.price = price
            receipt_item.status = (
                proof_constants.ReceiptItemStatus.linked_to_price.value
            )
            receipt_item.save(update_fields=["price", "status", "updated"])

    return matches


def get_price_tag_image_path(price_tag_id: int) -> str:
    """Generate the relative path for the price tag image based on its ID.

    The path is structured to avoid too many files in a single directory.
    The ID is zero-padded to 9 digits and split into three parts of three
    digits each. The image extension is .webp.

    Example: for price_tag_id = 200000, the path will be:
    price-tags/000/200/000200000.webp

    :param price_tag_id: The ID of the price tag.
    :return: The relative path to the price tag image.
    """
    id_str = str(price_tag_id).zfill(9)
    part1 = id_str[0:3]
    part2 = id_str[3:6]

    filename = f"{id_str}.webp"
    return f"price-tags/{part1}/{part2}/{filename}"


def generate_price_tag_image(price_tag: PriceTag) -> None:
    """Crop the price tag from the proof image and save it to disk.

    The cropped image is saved in WebP format, using the price tag's ID to
    determine the file path.

    The structure of the path is as follows:
    /img/price-tags/000/200/000200000.webp (for price_tag_id = 200000)

    :param price_tag: The price tag object containing the proof and bounding
        box.
    """
    if not price_tag.proof.file_path:
        return

    if not os.path.exists(price_tag.proof.file_path_full):
        return

    try:
        cropped_img = crop_image(price_tag.proof.file_path_full, price_tag.bounding_box)
        output_path = price_tag.image_path_full

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Save as WebP
        # quality=80 is the default on Pillow for WebP, we keep the same value here
        # imwrite expects image in BGR format, which is what crop_image returns
        cv2.imwrite(output_path, cropped_img, [cv2.IMWRITE_WEBP_QUALITY, 80])
    except Exception as e:
        logger.error(f"Error generating price tag image for {price_tag.id}: {e}")


def open_image_cv2(image_path: str | Path, rgb: bool = False) -> np.ndarray:
    """Open an image using OpenCV.

    :param image_path: the path to the image file
    :param rgb: whether to convert the image to RGB format
    :return: the image as a numpy array in RGB format if rgb=True (default is False),
        otherwise in BGR format
    """
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)  # type: ignore
    if rgb:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)  # type: ignore
    return image  # type: ignore


PROOF_IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")


def open_proof_image_cv2(proof: Proof) -> np.ndarray | None:
    """Open the image of a proof using OpenCV, to run the ML models on it.

    :param proof: the Proof instance
    :return: the image as a numpy array (uint8, in BGR format), or None if the
        file is missing or not a supported image type
    """
    file_path_full = proof.file_path_full
    if file_path_full is None or not Path(file_path_full).exists():
        logger.error("Proof file not found: %s", file_path_full)
        return None
    if Path(file_path_full).suffix not in PROOF_IMAGE_SUFFIXES:
        logger.debug("Skipping %s, not a supported image type", file_path_full)
        return None
    return open_image_cv2(file_path_full)


def generate_image_thumbnail_cv2(
    image: np.ndarray, max_size: int = settings.THUMBNAIL_SIZE
) -> np.ndarray:
    """Generate a thumbnail for the given image using OpenCV.

    :param image: the image to generate a thumbnail for, as a numpy array
    :param max_size: the maximum size of the thumbnail (both width and height)
    :return: the generated thumbnail as a numpy array
    """
    height, width = image.shape[:2]
    if width > max_size or height > max_size:
        scaling_factor = max_size / max(width, height)
        new_width = int(width * scaling_factor)
        new_height = int(height * scaling_factor)
        image = cv2.resize(
            image, (new_width, new_height), interpolation=cv2.INTER_LANCZOS4
        )
    return image


def convert_image(
    image: np.ndarray,
    format: Literal["jpeg", "webp"] = "jpeg",
    quality: int = 100,
    lossless: bool = False,
) -> bytes:
    """Convert an OpenCV image (NumPy array, BGR) to either JPEG or WebP format.

    :param image: the image to convert, as a numpy array in BGR format
    :param format: the format to convert to, either "jpeg" or "webp"
    :param quality: the quality of the JPEG or WebP image (0-100)
    :param lossless: keep the pixels as is (WebP only, quality is ignored)
    :return: the image in JPEG or WebP format as bytes
    """
    if lossless and format != "webp":
        raise ValueError("Lossless conversion is only available for WebP")
    if format == "jpeg":
        params = [cv2.IMWRITE_JPEG_QUALITY, quality]
    elif lossless:
        # OpenCV: a WebP quality above 100 means lossless
        params = [cv2.IMWRITE_WEBP_QUALITY, 101]
    else:
        params = [cv2.IMWRITE_WEBP_QUALITY, quality]
    success, buffer = cv2.imencode(f".{format}", image, params)
    if not success:
        raise ValueError(f"Could not encode image to {format} format")
    return buffer.tobytes()
