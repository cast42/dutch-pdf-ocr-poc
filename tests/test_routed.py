"""Unit tests for routing pages between pdf-inspector and Docling."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from dutch_pdf_ocr_poc import routed
from dutch_pdf_ocr_poc.docling import DoclingConfig


def _extraction(
    markdown: list[str],
    tables: list[int] | None = None,
    columns: list[int] | None = None,
    ocr: list[int] | None = None,
) -> Any:
    """Mimic a pdf-inspector result; page lists are 1-indexed, as in the library."""
    return SimpleNamespace(
        pages=[
            SimpleNamespace(page=index, markdown=text, needs_ocr=False, ocr_reason=None)
            for index, text in enumerate(markdown)
        ],
        pages_with_tables=tables or [],
        pages_with_columns=columns or [],
        pages_needing_ocr=ocr or [],
        ocr_reasons_by_page=[SimpleNamespace(page=number, reasons=["no_text"]) for number in ocr or []],
    )


def test_route_pages_follows_the_flags() -> None:
    """OCR flags win over layout flags, and unflagged pages with text stay simple."""
    routes = routed.route_pages(
        _extraction(["tekst", "tabel", "beide", "scan", " \n"], tables=[2, 3, 4], columns=[3], ocr=[4])
    )
    assert [(item.page_number, item.route, item.reasons) for item in routes] == [
        (1, "simple", []),
        (2, "complex", ["tables"]),
        (3, "complex", ["tables", "columns"]),
        (4, "scanned", ["no_text"]),
        (5, "scanned", ["empty_markdown"]),
    ]


def test_run_routed_pdf_keeps_page_order_and_groups_docling_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    """Docling should get each run of flagged pages once, with full-page OCR only for scanned pages."""
    calls: list[tuple[bool, tuple[int, int]]] = []

    class FakeConverter:
        """Record page ranges instead of converting."""

        def __init__(self, force_ocr: bool) -> None:
            self.force_ocr = force_ocr

        def initialize_pipeline(self, _format: object) -> None:
            """Load nothing."""

        def convert(self, _source: str, page_range: tuple[int, int]) -> object:
            """Return Markdown that names the page range."""
            calls.append((self.force_ocr, page_range))
            text = f"docling {page_range[0]}-{page_range[1]}"
            return SimpleNamespace(document=SimpleNamespace(export_to_markdown=lambda: text))

    built: list[bool] = []

    def fake_build(config: DoclingConfig) -> FakeConverter:
        built.append(config.force_full_page_ocr)
        return FakeConverter(config.force_full_page_ocr)

    extraction = _extraction(["een", "x", "x", "vier", "", "x"], tables=[2, 3, 6], ocr=[5])
    monkeypatch.setattr(routed.pdf_inspector, "extract_pages_markdown", lambda _path: extraction)
    monkeypatch.setattr(routed, "build_docling_converter", fake_build)

    result = routed.run_routed_pdf(Path("nota.pdf"))

    assert result.markdown == "een\n\ndocling 2-3\n\nvier\n\ndocling 5-5\n\ndocling 6-6\n"
    assert calls == [(False, (2, 3)), (True, (5, 5)), (False, (6, 6))]
    assert built == [False, True]
    assert len(result.page_latencies_s) == result.page_count == 6
    routes = cast(list[dict[str, object]], result.metrics_dict()["page_routes"])
    assert [item["route"] for item in routes] == ["simple", "complex", "complex", "simple", "scanned", "complex"]


def test_run_routed_pdf_skips_docling_for_simple_documents(monkeypatch: pytest.MonkeyPatch) -> None:
    """A document with only simple pages should never load Docling models."""

    def fail(_config: DoclingConfig) -> None:
        raise AssertionError("Docling should not be built")

    monkeypatch.setattr(routed.pdf_inspector, "extract_pages_markdown", lambda _path: _extraction(["een", "twee"]))
    monkeypatch.setattr(routed, "build_docling_converter", fail)

    result = routed.run_routed_pdf(Path("nota.pdf"))
    assert result.markdown == "een\n\ntwee\n"
    assert result.load_seconds == 0.0
