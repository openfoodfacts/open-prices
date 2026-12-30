import argparse
import os
import warnings
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Case, IntegerField, Value, When
from PIL import Image, UnidentifiedImageError
from simple_history.utils import bulk_update_with_history

from open_prices.proofs import constants as proof_constants
from open_prices.proofs.models import Proof
from open_prices.proofs.utils import (
    generate_relative_path,
    generate_thumbnail,
    is_clean_webp,
    save_image_as_webp,
)

WEBP_EXTENSION, WEBP_MIMETYPE = proof_constants.IMAGE_FORMAT_EXTENSION_MIMETYPE["WEBP"]
# the formats of the stored images to convert (MPO: opened as JPEG first)
SOURCE_FORMAT_LIST = ["JPEG", "PNG", "WEBP"]
PROGRESS_EVERY = 100
CHANGE_REASON = "convert_proof_images_to_webp command"


class SkipProof(Exception):
    """The image of the proof can't be converted (the reason is the message)."""


def file_size(path: Path | None) -> int:
    return path.stat().st_size if path and path.is_file() else 0


def is_stored_webp(file_path: str) -> bool:
    return file_path.lower().endswith(WEBP_EXTENSION)


def needs_conversion(file_path: str) -> bool:
    """Stored WebP files are only converted if they contain something else
    than the image (metadata...), like new uploads."""
    full_path = settings.IMAGES_DIR / file_path
    if not is_stored_webp(file_path) or not full_path.is_file():
        return True
    with full_path.open("rb") as file:
        return not is_clean_webp(file, full_path.stat().st_size)


def convert_proof_image_to_webp(
    proof_id: int, file_path: str, image_thumb_path: str | None
) -> tuple[int, int]:
    """Convert the image of a proof to WebP, with the same code as new
    uploads (see store_image): same directory & file name, new extension.
    Example: 0001/dWQ5Hjm1H6.png -> 0001/dWQ5Hjm1H6.webp
    A stored WebP file is replaced.

    The new files are written first (with a temporary name), then the proof
    is updated, then the old files are deleted: if it stops in between, no
    proof is left without image.

    :return: the size (image + thumbnail, in bytes) before and after
    :raises SkipProof: if the image can't be converted (nothing is changed)
    """
    old_full_path = settings.IMAGES_DIR / file_path
    old_thumb_full_path = (
        settings.IMAGES_DIR / image_thumb_path if image_thumb_path else None
    )
    current_dir = old_full_path.parent
    file_stem = old_full_path.stem
    new_file_path = generate_relative_path(current_dir.name, file_stem, WEBP_EXTENSION)
    new_thumb_path = generate_relative_path(
        current_dir.name, f"{file_stem}.{settings.THUMBNAIL_SIZE}", WEBP_EXTENSION
    )
    new_full_path = settings.IMAGES_DIR / new_file_path
    new_thumb_full_path = settings.IMAGES_DIR / new_thumb_path
    # files left by a run that was stopped are overwritten
    tmp_file_stem = f"{file_stem}.tmp"
    tmp_full_path = current_dir / f"{tmp_file_stem}{WEBP_EXTENSION}"
    tmp_thumb_full_path: Path | None = None

    if not old_full_path.is_file():
        raise SkipProof("file not found")
    # don't overwrite the image of another proof
    if (
        new_file_path != file_path
        and Proof.all_objects.filter(file_path=new_file_path).exists()
    ):
        raise SkipProof(f"{new_file_path} is the image of another proof")
    size_before = file_size(old_full_path) + file_size(old_thumb_full_path)

    try:
        try:
            with warnings.catch_warnings():
                # older images can be bigger than what is allowed today
                warnings.simplefilter("ignore", Image.DecompressionBombWarning)
                img = Image.open(old_full_path, formats=SOURCE_FORMAT_LIST)
        except UnidentifiedImageError as e:
            raise SkipProof("not a JPEG, PNG or WebP image") from e
        with img:
            image = save_image_as_webp(img, tmp_full_path)
            tmp_thumb_full_path = settings.IMAGES_DIR / generate_thumbnail(
                image,
                current_dir,
                current_dir.name,
                tmp_file_stem,
                WEBP_EXTENSION,
                WEBP_MIMETYPE,
            )
        size_after = file_size(tmp_full_path) + file_size(tmp_thumb_full_path)
        # no signals (ML models...) & 'updated' unchanged, but a history
        # entry (the previous one holds the old path & mimetype).
        # Only if the image didn't change in the meantime (row locked)
        with transaction.atomic():
            proof = (
                Proof.all_objects.select_for_update()
                .filter(id=proof_id, file_path=file_path)
                .first()
            )
            if proof is None:
                raise SkipProof("proof changed or deleted during the conversion")
            os.replace(tmp_full_path, new_full_path)
            os.replace(tmp_thumb_full_path, new_thumb_full_path)
            proof.file_path = new_file_path
            proof.image_thumb_path = new_thumb_path
            proof.mimetype = WEBP_MIMETYPE
            bulk_update_with_history(
                [proof],
                Proof,
                ["file_path", "image_thumb_path", "mimetype"],
                default_change_reason=CHANGE_REASON,
                manager=Proof.all_objects,
            )
    except BaseException as e:
        # no orphan or partial files
        tmp_full_path.unlink(missing_ok=True)
        if tmp_thumb_full_path:
            tmp_thumb_full_path.unlink(missing_ok=True)
        if isinstance(e, SkipProof) or not isinstance(e, Exception):
            raise
        # broken or truncated image, image too big, disk error...
        raise SkipProof(f"{type(e).__name__}: {e}") from e

    for old_path in (old_full_path, old_thumb_full_path):
        if old_path and old_path not in (new_full_path, new_thumb_full_path):
            old_path.unlink(missing_ok=True)
    return size_before, size_after


class Command(BaseCommand):
    help = """
    Convert the images of the existing proofs (JPEG, PNG) to WebP, like the
    new uploads: smaller files, without their metadata (EXIF, XMP).
    The thumbnails are generated again. The old files are deleted (their
    path is kept in the history of the proof).
    Can be stopped & run again: only the remaining proofs are converted.
    """

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            help="Only show what would be converted.",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=None,
            help="Max number of proofs to convert.",
        )
        parser.add_argument(
            "--include-webp",
            action="store_true",
            default=False,
            help="Also convert the stored WebP files that contain something "
            "else than the image (metadata, animation...). All the WebP "
            "files are checked (after the other formats).",
        )

    def handle(self, *args, **options) -> str:  # type: ignore
        dry_run = options["dry_run"]
        limit = options["limit"]
        # drafts included. The content of the file decides (not its
        # extension or the mimetype field): other files are skipped
        proofs = (
            Proof.all_objects.exclude(file_path=None)
            .exclude(file_path="")
            .annotate(
                # PNG first (the biggest files), WebP last, then by ID
                format_order=Case(
                    When(file_path__iendswith=".png", then=Value(0)),
                    When(file_path__iendswith=WEBP_EXTENSION, then=Value(2)),
                    default=Value(1),
                    output_field=IntegerField(),
                )
            )
            .order_by("format_order", "id")
            .values_list("id", "file_path", "image_thumb_path")
        )
        if not options["include_webp"]:
            proofs = proofs.exclude(file_path__iendswith=WEBP_EXTENSION)
        proofs = list(proofs)
        self.stdout.write(f"{len(proofs)} proofs to check")

        converted_count = skipped_count = clean_count = 0
        size_before = size_after = 0
        for index, (proof_id, file_path, image_thumb_path) in enumerate(proofs, 1):
            if limit is not None and converted_count >= limit:
                break
            if not needs_conversion(file_path):
                clean_count += 1
            elif dry_run:
                converted_count += 1
                size_before += file_size(settings.IMAGES_DIR / file_path) + file_size(
                    settings.IMAGES_DIR / image_thumb_path if image_thumb_path else None
                )
            else:
                try:
                    before, after = convert_proof_image_to_webp(
                        proof_id, file_path, image_thumb_path
                    )
                except SkipProof as e:
                    skipped_count += 1
                    self.stdout.write(f"Skipped: proof {proof_id} ({file_path}): {e}")
                else:
                    converted_count += 1
                    size_before += before
                    size_after += after
            if index % PROGRESS_EVERY == 0 and not dry_run:
                self.stdout.write(
                    f"{index}/{len(proofs)}: {converted_count} converted, "
                    f"{skipped_count} skipped, {clean_count} WebP left as is, "
                    f"{size_before / 1e6:.1f} MB -> {size_after / 1e6:.1f} MB"
                )
        # returned: printed, and stored as the task result when run by Django Q
        if dry_run:
            return (
                f"Dry run: {converted_count} proofs to convert "
                f"({size_before / 1e6:.1f} MB), {clean_count} WebP left as is"
            )
        return (
            f"{converted_count} proofs converted "
            f"({size_before / 1e6:.1f} MB -> {size_after / 1e6:.1f} MB), "
            f"{skipped_count} skipped, {clean_count} WebP left as is"
        )
