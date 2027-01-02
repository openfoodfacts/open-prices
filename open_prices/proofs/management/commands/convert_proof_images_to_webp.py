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
    save_image_as_webp,
)

WEBP_EXTENSION = proof_constants.IMAGE_WEBP_EXTENSION
WEBP_MIMETYPE = proof_constants.IMAGE_WEBP_MIMETYPE
# the formats of the stored images to convert (MPO: opened as JPEG first)
SOURCE_FORMAT_LIST = ["JPEG", "PNG", "WEBP"]
# the extensions of the old files looked for next to the stored WebP files
LEFTOVER_EXTENSION_LIST = [".jpg", ".jpeg", ".png"]
PROGRESS_EVERY = 100
CHANGE_REASON = "convert_proof_images_to_webp command"


class SkipProof(Exception):
    """The image of the proof can't be converted (the reason is the message)."""


def file_size(path: Path | None) -> int:
    return path.stat().st_size if path and path.is_file() else 0


def is_stored_webp(file_path: str) -> bool:
    return file_path.lower().endswith(WEBP_EXTENSION)


def has_webp_metadata(full_path: Path) -> bool:
    """EXIF or XMP metadata (GPS position...), or an animation: only what
    Pillow sees (not unknown data, or data after the image)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", Image.DecompressionBombWarning)
        with Image.open(full_path, formats=["WEBP"]) as img:
            return bool(
                img.info.get("exif")
                or img.info.get("xmp")
                or getattr(img, "is_animated", False)
            )


def needs_conversion(file_path: str) -> bool:
    """Stored WebP files (already compressed) are only converted if they
    have metadata: the images converted by this command or at upload (which
    converts all the WebP files since then) don't have any."""
    full_path = settings.IMAGES_DIR / file_path
    if not is_stored_webp(file_path) or not full_path.is_file():
        return True
    try:
        return has_webp_metadata(full_path)
    except Exception as e:
        # file that can't be read, broken WebP, image too big...
        raise SkipProof(f"{type(e).__name__}: {e}") from e


def open_stored_image(full_path: Path) -> Image.Image:
    """Open the image (only its header is read, to be closed by the caller).

    :raises SkipProof: if the file is not a JPEG, PNG or WebP image
    """
    try:
        with warnings.catch_warnings():
            # older images can be bigger than what is allowed today
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            return Image.open(full_path, formats=SOURCE_FORMAT_LIST)
    except UnidentifiedImageError as e:
        raise SkipProof("not a JPEG, PNG or WebP image") from e


def check_convertible(file_path: str) -> None:
    """The checks done before converting an image (nothing is written).
    The image is not decoded (too slow for a dry run): a truncated image is
    only detected by the conversion.

    :raises SkipProof: if the image can't be converted
    """
    new_file_path, _ = get_webp_paths(file_path)
    if not (settings.IMAGES_DIR / file_path).is_file():
        raise SkipProof("file not found")
    # don't overwrite the image of another proof
    if (
        new_file_path != file_path
        and Proof.all_objects.filter(file_path=new_file_path).exists()
    ):
        raise SkipProof(f"{new_file_path} is the image of another proof")
    try:
        open_stored_image(settings.IMAGES_DIR / file_path).close()
    except SkipProof:
        raise
    except Exception as e:
        # broken image, image too big...
        raise SkipProof(f"{type(e).__name__}: {e}") from e


def get_leftover_paths(file_path: str) -> list[Path]:
    """The old files (image & thumbnail) of a converted image that are still
    there: the command was stopped between the update of the proof and their
    deletion. Only the files that are not the image of another proof."""
    path = Path(file_path)
    leftover_paths = []
    for extension in LEFTOVER_EXTENSION_LIST:
        old_file_path = generate_relative_path(path.parent.name, path.stem, extension)
        old_paths = [
            old_full_path
            for old_full_path in (
                settings.IMAGES_DIR / old_file_path,
                settings.IMAGES_DIR
                / generate_relative_path(
                    path.parent.name,
                    f"{path.stem}.{settings.THUMBNAIL_SIZE}",
                    extension,
                ),
            )
            if old_full_path.is_file()
        ]
        if old_paths and not Proof.all_objects.filter(file_path=old_file_path).exists():
            leftover_paths += old_paths
    return leftover_paths


def get_webp_paths(file_path: str) -> tuple[str, str]:
    """The paths of the WebP image & thumbnail: same directory & file name.
    Example: 0001/dWQ5Hjm1H6.png -> 0001/dWQ5Hjm1H6.webp"""
    path = Path(file_path)
    return (
        generate_relative_path(path.parent.name, path.stem, WEBP_EXTENSION),
        generate_relative_path(
            path.parent.name, f"{path.stem}.{settings.THUMBNAIL_SIZE}", WEBP_EXTENSION
        ),
    )


def set_proof_webp_paths(proof: Proof, file_path: str, image_thumb_path: str) -> None:
    """No signals (ML models...) & 'updated' unchanged, but a history entry
    (the previous one holds the old path & mimetype)."""
    proof.file_path = file_path
    proof.image_thumb_path = image_thumb_path
    proof.mimetype = WEBP_MIMETYPE
    bulk_update_with_history(
        [proof],
        Proof,
        ["file_path", "image_thumb_path", "mimetype"],
        default_change_reason=CHANGE_REASON,
        manager=Proof.all_objects,
    )


def needs_repair(file_path: str) -> bool:
    """The image was already converted, but the proof has its old paths
    again: they were saved back by an update of the proof that started before
    the conversion (the old files are deleted, the WebP ones exist)."""
    new_file_path, new_thumb_path = get_webp_paths(file_path)
    return (
        new_file_path != file_path
        and not (settings.IMAGES_DIR / file_path).is_file()
        and (settings.IMAGES_DIR / new_file_path).is_file()
        and (settings.IMAGES_DIR / new_thumb_path).is_file()
        and not Proof.all_objects.filter(file_path=new_file_path).exists()
    )


def repair_proof_paths(proof_id: int, file_path: str) -> None:
    """Set the paths of the WebP files again (see needs_repair).

    :raises SkipProof: if the proof changed in the meantime
    """
    with transaction.atomic():
        proof = (
            Proof.objects.select_for_update()
            .filter(id=proof_id, file_path=file_path)
            .first()
        )
        if proof is None:
            raise SkipProof("proof changed or deleted during the repair")
        set_proof_webp_paths(proof, *get_webp_paths(file_path))


def convert_proof_image_to_webp(
    proof_id: int, file_path: str, image_thumb_path: str | None
) -> tuple[int, int, list[str]]:
    """Convert the image of a proof to WebP, with the same code as new
    uploads (see store_image): same directory & file name, new extension.
    Example: 0001/dWQ5Hjm1H6.png -> 0001/dWQ5Hjm1H6.webp
    A stored WebP file is replaced.

    The new files are written first (with a temporary name), then the proof
    is updated, then the old files are deleted: if it stops in between, no
    proof is left without image.

    :return: the size (image + thumbnail, in bytes) before and after, and
        the old files that couldn't be deleted (with the error)
    :raises SkipProof: if the image can't be converted (nothing is changed)
    """
    old_full_path = settings.IMAGES_DIR / file_path
    old_thumb_full_path = (
        settings.IMAGES_DIR / image_thumb_path if image_thumb_path else None
    )
    current_dir = old_full_path.parent
    file_stem = old_full_path.stem
    new_file_path, new_thumb_path = get_webp_paths(file_path)
    new_full_path = settings.IMAGES_DIR / new_file_path
    new_thumb_full_path = settings.IMAGES_DIR / new_thumb_path
    # files left by a run that was stopped are overwritten
    tmp_file_stem = f"{file_stem}.tmp"
    tmp_full_path = current_dir / f"{tmp_file_stem}{WEBP_EXTENSION}"
    tmp_thumb_full_path: Path | None = None

    check_convertible(file_path)
    size_before = file_size(old_full_path) + file_size(old_thumb_full_path)

    try:
        with open_stored_image(old_full_path) as img:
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
        # only if the image didn't change in the meantime (row locked)
        with transaction.atomic():
            proof = (
                Proof.objects.select_for_update()
                .filter(id=proof_id, file_path=file_path)
                .first()
            )
            if proof is None:
                raise SkipProof("proof changed or deleted during the conversion")
            # the thumbnail first: if replacing a stored WebP stops in
            # between, its image is unchanged and is converted by the next run
            os.replace(tmp_thumb_full_path, new_thumb_full_path)
            os.replace(tmp_full_path, new_full_path)
            set_proof_webp_paths(proof, new_file_path, new_thumb_path)
    except BaseException as e:
        # no orphan or partial files
        tmp_full_path.unlink(missing_ok=True)
        if tmp_thumb_full_path:
            tmp_thumb_full_path.unlink(missing_ok=True)
        if isinstance(e, SkipProof) or not isinstance(e, Exception):
            raise
        # broken or truncated image, image too big, disk error...
        raise SkipProof(f"{type(e).__name__}: {e}") from e

    # the proof is converted, even if an old file can't be deleted
    not_deleted = []
    for old_path in (old_full_path, old_thumb_full_path):
        if old_path and old_path not in (new_full_path, new_thumb_full_path):
            try:
                old_path.unlink(missing_ok=True)
            except OSError as e:
                not_deleted.append(f"{old_path}: {type(e).__name__}: {e}")
    return size_before, size_after, not_deleted


class Command(BaseCommand):
    help = """
    Convert the images of the existing proofs (JPEG, PNG) to WebP, like the
    new uploads: smaller files, without their metadata (EXIF, XMP).
    The thumbnails are generated again. The old files are deleted (their
    path is kept in the history of the proof).
    Can be stopped & run again: only the remaining proofs are converted.
    Draft proofs are not converted.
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
            help="Also convert the stored WebP files that have metadata "
            "(EXIF, XMP) or an animation. All the WebP files are checked "
            "(after the other formats).",
        )

    def handle(self, *args, **options) -> str:  # type: ignore
        dry_run = options["dry_run"]
        limit = options["limit"]
        # The content of the file decides (not its extension or the mimetype
        # field): other files are skipped.
        # Drafts are not converted: their image can be replaced at any time
        # (receipt anonymization), and they don't stay drafts for long
        # (finalized, or deleted after 1 hour)
        proofs = (
            Proof.objects.exclude(file_path=None)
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

        converted_count = repaired_count = skipped_count = clean_count = 0
        leftover_count = 0
        size_before = size_after = 0
        for index, (proof_id, file_path, image_thumb_path) in enumerate(proofs, 1):
            if limit is not None and converted_count >= limit:
                break
            try:
                if is_stored_webp(file_path):
                    # old files left by a run stopped before deleting them
                    for leftover_path in get_leftover_paths(file_path):
                        if not dry_run:
                            leftover_path.unlink(missing_ok=True)
                        leftover_count += 1
                        self.stdout.write(
                            f"Old file {'to delete' if dry_run else 'deleted'}: "
                            f"proof {proof_id}: {leftover_path}"
                        )
                if needs_repair(file_path):
                    if not dry_run:
                        repair_proof_paths(proof_id, file_path)
                    repaired_count += 1
                elif not needs_conversion(file_path):
                    clean_count += 1
                elif dry_run:
                    check_convertible(file_path)
                    converted_count += 1
                    size_before += file_size(
                        settings.IMAGES_DIR / file_path
                    ) + file_size(
                        settings.IMAGES_DIR / image_thumb_path
                        if image_thumb_path
                        else None
                    )
                else:
                    before, after, not_deleted = convert_proof_image_to_webp(
                        proof_id, file_path, image_thumb_path
                    )
                    converted_count += 1
                    size_before += before
                    size_after += after
                    for message in not_deleted:
                        self.stdout.write(
                            f"Old file not deleted: proof {proof_id}: {message}"
                        )
            # OSError: the file can't be read (ex: deleted in the meantime)
            except (SkipProof, OSError) as e:
                skipped_count += 1
                reason = e if isinstance(e, SkipProof) else f"{type(e).__name__}: {e}"
                self.stdout.write(f"Skipped: proof {proof_id} ({file_path}): {reason}")
            if index % PROGRESS_EVERY == 0 and not dry_run:
                self.stdout.write(
                    f"{index}/{len(proofs)}: {converted_count} converted, "
                    f"{repaired_count} repaired, {skipped_count} skipped, "
                    f"{clean_count} WebP left as is, "
                    f"{size_before / 1e6:.1f} MB -> {size_after / 1e6:.1f} MB"
                )
        # returned: printed, and stored as the task result when run by Django Q
        if dry_run:
            return (
                f"Dry run: {converted_count} proofs to convert "
                f"({size_before / 1e6:.1f} MB), {repaired_count} to repair, "
                f"{skipped_count} skipped, {clean_count} WebP left as is, "
                f"{leftover_count} old files to delete"
            )
        return (
            f"{converted_count} proofs converted "
            f"({size_before / 1e6:.1f} MB -> {size_after / 1e6:.1f} MB), "
            f"{repaired_count} repaired, {skipped_count} skipped, "
            f"{clean_count} WebP left as is, "
            f"{leftover_count} old files deleted"
        )
