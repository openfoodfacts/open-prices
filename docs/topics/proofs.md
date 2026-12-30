# Proofs: upload & image files

A `Proof` is the source evidence of prices (see [Core](core.md)). Most proofs are images, uploaded by the web app, the mobile app or API clients.

## Upload

- `POST /api/v1/proofs/upload` (and `POST /api/v1/proofs/drafts/upload` for draft receipts)
- anonymous uploads are allowed (except drafts)
- limits:
  - max request size: 50 MB
  - max image size: 120 megapixels (ex: 12000 × 10000 pixels), checked before decoding the image (a small file can decode into a huge image)

## What the clients send

- Web app: images are compressed & converted to WebP in the browser before the upload (quality 0.8, full resolution, EXIF data not kept). HEIC images can't be converted outside Safari: see [open-prices-frontend#1346](https://github.com/openfoodfacts/open-prices-frontend/issues/1346)
- Mobile app: images are cropped/rotated in the app, then re-encoded to JPEG
- Other API clients: any accepted format

The backend then converts everything again (see below): nothing is stored as received.

## From the upload to the stored file

```mermaid
flowchart TD
    upload([Uploaded file]) --> hash[MD5 of the received bytes<br>image_md5_hash: duplicate detection]
    hash --> open{Image or PDF?<br>max 120 megapixels}
    open -- no --> refused([Refused: 400])
    open -- PDF --> render[Rendered into one image<br>max 10 pages]
    open -- "image: JPEG, PNG, WebP,<br>HEIC, AVIF" --> convert
    render --> convert[Converted to WebP<br>rotation applied, quality 80,<br>full resolution, no metadata]
    convert --> thumb[Thumbnail generated<br>400 px, WebP]
    thumb --> stored([Stored: /img/0042/dWQ5Hjm1H6.webp<br>mimetype: image/webp])
```

## Accepted formats

The format is detected from the file content: the file name and the content type sent by the client are ignored. Anything else returns a `400`.

| Format | Stored as |
| --- | --- |
| WebP | converted to WebP (compressed again, without metadata) |
| JPEG (incl. MPO) | converted to WebP |
| PNG | converted to WebP |
| HEIC/HEIF | converted to WebP |
| AVIF | converted to WebP |
| PDF (max 10 pages) | converted to WebP |

All the images are stored in WebP: lighter files, displayed by all browsers, and without the metadata of the original photo (the files are public: no GPS position, date, device...). The conversion (see [#577](https://github.com/openfoodfacts/open-prices/issues/577)):

- uses quality 80, and keeps the full resolution (up to the max size of a WebP image: 16383 pixels per side, bigger images are resized)
- rotates the image according to its EXIF orientation
- doesn't keep its metadata (EXIF, XMP: GPS position, date...), only the color profile
- doesn't keep the original file

WebP files are converted too, so that no file is stored as received: whatever a file contains besides the image (EXIF or XMP metadata, animation, unknown data, data after the image) is not kept (animations: only the first image is kept). The images sent by the web app are then compressed twice (in the browser, then here): the measured loss is small (PSNR around 45 dB on 12 megapixel photos).

The images stored before these conversions existed (JPEG, PNG, WebP with metadata) are converted with the `convert_proof_images_to_webp` management command (see [Data quality](data-quality.md)).

The images are not compressed again when sent to the ML models (see [AI](ai/README.md)).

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
