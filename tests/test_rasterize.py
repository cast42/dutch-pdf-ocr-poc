"""Unit tests for writing image-only PDF copies."""

from __future__ import annotations

import ctypes
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
import pytest

from dutch_pdf_ocr_poc import cli
from dutch_pdf_ocr_poc.pdf_loader import inspect_pdf, iter_pdf_pages
from dutch_pdf_ocr_poc.rasterize import count_native_chars, rasterize_pdf

PAGE_SIZES = [(595.28, 841.89), (300.5, 200.25)]


@pytest.fixture
def text_pdf(tmp_path: Path) -> Path:
    """Create a PDF with native text on two pages of different sizes."""
    path = tmp_path / "source" / "nota.pdf"
    path.parent.mkdir()
    doc = pdfium.PdfDocument.new()
    for width, height in PAGE_SIZES:
        page = doc.new_page(width, height)
        text = pdfium_c.FPDFPageObj_NewTextObj(doc.raw, b"Helvetica", 24.0)
        encoded = "Bodemverdichting".encode("utf-16-le") + b"\x00\x00"
        buffer = ctypes.create_string_buffer(encoded, len(encoded))
        pdfium_c.FPDFText_SetText(text, ctypes.cast(buffer, pdfium_c.FPDF_WIDESTRING))
        pdfium_c.FPDFPageObj_Transform(text, 1, 0, 0, 1, 20, 100)
        pdfium_c.FPDFPage_InsertObject(page.raw, text)
        page.gen_content()
    doc.save(str(path))
    doc.close()
    return path


def test_rasterize_removes_text_and_keeps_page_sizes(text_pdf: Path, tmp_path: Path) -> None:
    """Copies should have no native characters, equal page sizes, and visible content."""
    assert all(count > 0 for count in count_native_chars(text_pdf))
    output_path = tmp_path / "raster" / "nota.pdf"

    assert rasterize_pdf(text_pdf, output_path, dpi=200) == 2
    assert count_native_chars(output_path) == [0, 0]
    for page, (width, height) in zip(inspect_pdf(output_path), PAGE_SIZES, strict=True):
        assert page.width_pt == pytest.approx(width, abs=0.01)
        assert page.height_pt == pytest.approx(height, abs=0.01)

    for original, copy in zip(iter_pdf_pages(text_pdf), iter_pdf_pages(output_path), strict=True):
        original_box = original.image.convert("L").point(lambda value: 255 if value < 128 else 0).getbbox()
        copy_box = copy.image.convert("L").point(lambda value: 255 if value < 128 else 0).getbbox()
        assert original_box is not None and copy_box is not None
        assert copy_box == pytest.approx(original_box, abs=3)


def test_rasterize_refuses_to_overwrite_source(text_pdf: Path) -> None:
    """Writing onto the source PDF should fail before anything is changed."""
    before = text_pdf.read_bytes()
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        rasterize_pdf(text_pdf, text_pdf)
    assert text_pdf.read_bytes() == before


def test_cli_rasterize_command(text_pdf: Path, tmp_path: Path, capsys) -> None:
    """The rasterize subcommand should keep the file name and report the page count."""
    output_dir = tmp_path / "raster"
    assert cli.main(["rasterize", str(text_pdf.parent), "--output-dir", str(output_dir)]) == 0
    assert "2 image-only pages at 200 DPI" in capsys.readouterr().out
    assert count_native_chars(output_dir / "nota.pdf") == [0, 0]
