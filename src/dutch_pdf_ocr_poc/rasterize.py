"""Create image-only copies of PDFs so every pipeline has to read pixels."""

from __future__ import annotations

from pathlib import Path

import pypdfium2 as pdfium

POINTS_PER_INCH = 72


def count_native_chars(pdf_path: Path) -> list[int]:
    """Return the number of native text characters on each page."""
    doc = pdfium.PdfDocument(str(pdf_path))
    counts: list[int] = []
    try:
        for page_index in range(len(doc)):
            page = doc[page_index]
            textpage = page.get_textpage()
            counts.append(int(textpage.count_chars()))
            textpage.close()
            page.close()
    finally:
        doc.close()
    return counts


def rasterize_pdf(pdf_path: Path, output_path: Path, dpi: int = 200) -> int:
    """Write a copy of a PDF whose pages each hold one lossless image, and return the page count.

    Page sizes in points are preserved. The result is a clean render, not a real scan: it has no
    skew, noise, or compression artifacts.
    """
    if output_path.resolve() == pdf_path.resolve():
        raise ValueError(f"Refusing to overwrite the source PDF: {pdf_path}")

    source = pdfium.PdfDocument(str(pdf_path))
    target = pdfium.PdfDocument.new()
    try:
        page_count = len(source)
        for page_index in range(page_count):
            page = source[page_index]
            width_pt, height_pt = page.get_size()
            bitmap = page.render(scale=dpi / POINTS_PER_INCH)
            image = pdfium.PdfImage.new(target)
            image.set_bitmap(bitmap)
            image.set_matrix(pdfium.PdfMatrix().scale(width_pt, height_pt))
            new_page = target.new_page(width_pt, height_pt)
            new_page.insert_obj(image)
            new_page.gen_content()
            new_page.close()
            bitmap.close()
            page.close()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        target.save(str(output_path))
    finally:
        target.close()
        source.close()

    native_counts = count_native_chars(output_path)
    if len(native_counts) != page_count or any(native_counts):
        raise RuntimeError(f"Rasterized PDF is not image-only: {output_path} (characters per page: {native_counts})")
    return page_count
