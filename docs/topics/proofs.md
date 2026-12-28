# Proofs: upload & image files

A `Proof` is the source evidence of prices (see [Core](core.md)). Most proofs are images, uploaded by the web app, the mobile app or API clients.

## Upload

- `POST /api/v1/proofs/upload` (and `POST /api/v1/proofs/drafts/upload` for draft receipts)
- anonymous uploads are allowed (except drafts)
- max request size: 50 MB

## Accepted formats

The format is detected from the file content: the file name and the content type sent by the client are ignored. Anything else returns a `400`.

| Format | Stored as |
| --- | --- |
| JPEG (incl. MPO) | as is (`.jpg`) |
| PNG | as is (`.png`) |
| WebP | as is (`.webp`) |
| HEIC/HEIF | converted to WebP |
| AVIF | converted to WebP |

HEIC/HEIF and AVIF images are not displayed by all browsers, so they are converted to WebP:

- the image is rotated according to its EXIF orientation
- its metadata (EXIF, XMP: GPS position, date...) is not kept, only the color profile

## Storage

- files are stored with a random name (not guessable), in directories of 1000 files, and served from `/img` (ex: `/img/0042/dWQ5Hjm1H6.webp`)
- a 400px thumbnail is generated (without EXIF data)

## Duplicates

The MD5 hash of the uploaded file is stored in `image_md5_hash`. If the same user uploads the same file again, with the same type, location and date, the existing proof is returned (with `"detail": "duplicate"`) instead of creating a new one.
