"""Unit tests for the streaming PDF loader."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from dutch_pdf_ocr_poc.pdf_loader import (
    compute_render_scale,
    has_sufficient_native_text,
    inspect_pdf,
    iter_pdf_pages,
)


def _create_sample_pdf(path: Path) -> Path:
    """Create a small two-page image-based PDF for loader tests."""
    page1 = Image.new("RGB", (600, 800), color="white")
    page2 = Image.new("RGB", (1200, 1600), color="white")
    page1.save(path, "PDF", save_all=True, append_images=[page2])
    return path


def test_has_sufficient_native_text() -> None:
    """Native text check should collapse whitespace before counting characters."""
    assert not has_sufficient_native_text("   kort   tekstje  ", min_chars=40)
    assert has_sufficient_native_text("Rijksoverheid jaarverslag met voldoende Nederlandse tekst.", min_chars=40)


def test_compute_render_scale_caps_longest_edge() -> None:
    """Render scale should be capped so the longest edge stays within max_edge."""
    assert compute_render_scale(595.0, 842.0, scale=3.0, max_edge=1540) == 1540 / 842.0
    assert compute_render_scale(200.0, 300.0, scale=2.0, max_edge=1540) == 2.0


def test_inspect_and_iter_pdf_pages(tmp_path: Path) -> None:
    """Streaming loader should yield bounded-size images for each page."""
    pdf_path = _create_sample_pdf(tmp_path / "sample.pdf")

    inspections = inspect_pdf(pdf_path)
    assert len(inspections) == 2
    assert all(not item.has_native_text for item in inspections)

    renders = list(iter_pdf_pages(pdf_path, scale=3.0, max_edge=512))
    assert len(renders) == 2
    assert [render.page_index for render in renders] == [0, 1]
    assert all(max(render.width, render.height) <= 513 for render in renders)
