"""Streaming PDF page rendering and native-text inspection using pypdfium2."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image


@dataclass(slots=True)
class PageRender:
    """Single rendered PDF page paired with its native text check."""

    page_index: int
    image: Image.Image
    native_text: str
    has_native_text: bool
    width: int
    height: int


@dataclass(slots=True)
class PageInspection:
    """Lightweight classification of a PDF page without rasterizing it."""

    page_index: int
    native_char_count: int
    has_native_text: bool
    width_pt: float
    height_pt: float


def has_sufficient_native_text(text: str, min_chars: int = 40) -> bool:
    """Return True when extracted native text looks like a born-digital page."""
    normalized = " ".join(text.split())
    return len(normalized) >= min_chars


def compute_render_scale(
    width_pt: float,
    height_pt: float,
    scale: float = 2.5,
    max_edge: int = 1540,
) -> float:
    """Compute a render scale capped so the longest rendered edge stays within max_edge."""
    longest_pt = max(width_pt, height_pt)
    if longest_pt <= 0:
        return scale
    capped_scale = max_edge / longest_pt
    return min(scale, capped_scale)


def inspect_pdf(pdf_path: Path, min_native_chars: int = 40) -> list[PageInspection]:
    """Inspect each page in a PDF to distinguish born-digital from scanned pages."""
    doc = pdfium.PdfDocument(str(pdf_path))
    inspections: list[PageInspection] = []
    try:
        for page_index in range(len(doc)):
            page = doc[page_index]
            try:
                width_pt, height_pt = page.get_size()
                textpage = page.get_textpage()
                try:
                    native_text = textpage.get_text_range() or ""
                finally:
                    textpage.close()
                cleaned = " ".join(native_text.split())
                inspections.append(
                    PageInspection(
                        page_index=page_index,
                        native_char_count=len(cleaned),
                        has_native_text=len(cleaned) >= min_native_chars,
                        width_pt=float(width_pt),
                        height_pt=float(height_pt),
                    )
                )
            finally:
                page.close()
    finally:
        doc.close()
    return inspections


def iter_pdf_pages(
    pdf_path: Path,
    scale: float = 2.5,
    max_edge: int = 1540,
    min_native_chars: int = 40,
) -> Iterator[PageRender]:
    """Stream rendered PIL images and native text one page at a time."""
    doc = pdfium.PdfDocument(str(pdf_path))
    try:
        for page_index in range(len(doc)):
            page = doc[page_index]
            try:
                width_pt, height_pt = page.get_size()
                textpage = page.get_textpage()
                try:
                    native_text = textpage.get_text_range() or ""
                finally:
                    textpage.close()

                effective_scale = compute_render_scale(
                    width_pt=float(width_pt),
                    height_pt=float(height_pt),
                    scale=scale,
                    max_edge=max_edge,
                )
                bitmap = page.render(scale=effective_scale)
                try:
                    image = bitmap.to_pil().copy()
                finally:
                    bitmap.close()

                yield PageRender(
                    page_index=page_index,
                    image=image,
                    native_text=native_text,
                    has_native_text=has_sufficient_native_text(native_text, min_chars=min_native_chars),
                    width=image.width,
                    height=image.height,
                )
            finally:
                page.close()
    finally:
        doc.close()
