# Proofs: upload & image files

A `Proof` is the source evidence of prices (see [Core](core.md)). Most proofs are images, uploaded by the web app, the mobile app or API clients.

!!! info "Coming soon"

    - conversion of every uploaded image to WebP in the backend: [#577](https://github.com/openfoodfacts/open-prices/issues/577)

## Upload

- `POST /api/v1/proofs/upload` (and `POST /api/v1/proofs/drafts/upload` for draft receipts)
- anonymous uploads are allowed (except drafts)
- limits:
  - max request size: 50 MB
  - max image size: 120 megapixels (ex: 12000 × 10000 pixels), checked before decoding the image (a small file can decode into a huge image)

## What the clients send

- Web app: images are compressed & converted to WebP in the browser before the upload (quality 0.8, full resolution, EXIF data not kept). HEIC images can't be converted outside Safari: see [open-prices-frontend#1346](https://github.com/openfoodfacts/open-prices-frontend/issues/1346)
- Mobile app: images are cropped/rotated in the app, then re-encoded to JPEG
- Other API clients: the file is stored as sent (if in an accepted format)

## Accepted formats

The format is detected from the file content: the file name and the content type sent by the client are ignored. Anything else returns a `400`.

| Format | Stored as |
| --- | --- |
| JPEG (incl. MPO) | as is (`.jpg`) |
| PNG | as is (`.png`) |
| WebP | as is (`.webp`) |
| HEIC/HEIF | converted to WebP |
| AVIF | converted to WebP |
| PDF (max 10 pages) | converted to WebP |

HEIC/HEIF and AVIF images are not displayed by all browsers, so they are converted to WebP:

- the image is rotated according to its EXIF orientation
- its metadata (EXIF, XMP: GPS position, date...) is not kept, only the color profile

PDFs (ex: receipts received by email) are accepted for all proof types, and rendered into a single WebP image:

- the pages are rendered at 200 DPI, one below the other
- the resolution is lowered if needed, to fit a max width of 2000 pixels (and the max height of a WebP image: 16383 pixels, reached above 7 A4 pages)
- the PDF itself is not kept
- PDFs needing more than 1 GB of RAM or 15 seconds to be rendered are refused (rendered in a separate process)

## Storage

- the file is only stored once the proof is valid (fields, authentication, not a duplicate)
- files are stored with a random name (not guessable), in directories of 1000 files, and served from `/img` (ex: `/img/0042/dWQ5Hjm1H6.webp`)
- a 400px thumbnail is generated (without EXIF data)

## Duplicates

The MD5 hash of the uploaded file is stored in `image_md5_hash`. If the same user uploads the same file again, with the same type, location and date, the existing proof is returned (with `"detail": "duplicate"`) instead of creating a new one.
