"""Render the pages of a PDF into a single image (pages one below the other).

Run as a script, in its own process (see open_pdf_as_image in utils.py): PDFs
are uploaded by anyone, and a small one can use GBs of RAM (compressed content),
run for a long time, or crash PDFium. The memory of the process is limited, and
the caller sets a timeout.

It doesn't import Django nor the rest of the project, to start fast.

- input (stdin): the PDF
- output (stdout): the image, in PPM (uncompressed: fast to write & read)
- exit code: 0, or anything else if the PDF is refused or can't be rendered
"""

import argparse
import resource
import sys
from io import BytesIO

import pypdfium2 as pdfium
from PIL import Image


def render_pdf(
    content: bytes, max_page_count: int, dpi: int, max_width: int, max_height: int
) -> Image.Image:
    """Render the pages one below the other, on a white background.

    The resolution is lowered if needed, to fit the max width & height.

    :raises ValueError: if the PDF has no pages, or too many
    :raises pdfium.PdfiumError: if the PDF is invalid or password-protected
    """
    pdf = pdfium.PdfDocument(content)
    # to also render the content of the form fields (before loading the pages)
    pdf.init_forms()
    page_count = len(pdf)
    if not 1 <= page_count <= max_page_count:
        raise ValueError(f"PDF page count not allowed: {page_count}")
    # page sizes in points (1/72 inch), rotation included
    page_sizes = [pdf.get_page_size(index) for index in range(page_count)]
    max_page_width = max(width for width, _ in page_sizes)
    total_page_height = sum(height for _, height in page_sizes)
    if max_page_width <= 0 or total_page_height <= 0:
        raise ValueError("PDF page size not allowed")
    # the size of each rendered page is rounded up to the next pixel: keep a margin
    scale = min(
        dpi / 72,
        (max_width - 0.01) / max_page_width,
        (max_height - page_count) / total_page_height,
    )
    page_images = [
        pdf[index].render(scale=scale).to_pil() for index in range(page_count)
    ]
    img = Image.new(
        "RGB",
        (
            max(page_image.width for page_image in page_images),
            sum(page_image.height for page_image in page_images),
        ),
        "white",
    )
    y = 0
    for page_image in page_images:
        img.paste(page_image, (0, y))
        y += page_image.height
    return img


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-memory-mb", type=int, required=True)
    parser.add_argument("--max-page-count", type=int, required=True)
    parser.add_argument("--dpi", type=int, required=True)
    parser.add_argument("--max-width", type=int, required=True)
    parser.add_argument("--max-height", type=int, required=True)
    args = parser.parse_args()
    max_memory = args.max_memory_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (max_memory, max_memory))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))  # no core dump if it crashes
    img = render_pdf(
        sys.stdin.buffer.read(),
        max_page_count=args.max_page_count,
        dpi=args.dpi,
        max_width=args.max_width,
        max_height=args.max_height,
    )
    output = BytesIO()
    img.save(output, format="PPM")
    sys.stdout.buffer.write(output.getbuffer())


if __name__ == "__main__":
    main()
