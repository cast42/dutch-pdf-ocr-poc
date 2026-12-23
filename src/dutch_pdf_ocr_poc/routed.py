"""Routed runner: pdf-inspector for simple pages, Docling for complex and scanned pages."""

from __future__ import annotations

import time
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from typing import Literal

import pdf_inspector
from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter

from dutch_pdf_ocr_poc.docling import DoclingConfig, build_docling_converter
from dutch_pdf_ocr_poc.evaluate import RunResult, current_rss_mb

type Route = Literal["simple", "complex", "scanned"]


@dataclass(slots=True)
class RoutedConfig:
    """Docling options for the pages that pdf-inspector does not handle."""

    table_mode: Literal["fast", "accurate"] = "fast"
    num_threads: int | None = None


@dataclass(slots=True)
class PageRoute:
    """The route chosen for one page and what pdf-inspector reported to cause it."""

    page_number: int
    route: Route
    reasons: list[str]
    markdown: str


def route_pages(extraction: pdf_inspector.PagesExtractionResult) -> list[PageRoute]:
    """Choose a route for every page from the pdf-inspector flags alone.

    A page without a usable text layer is scanned. A page with tables or columns is complex. Any
    other page is simple. There are no thresholds here, so there is nothing to tune.
    """
    ocr_reasons = {item.page: list(item.reasons) for item in extraction.ocr_reasons_by_page}
    routes: list[PageRoute] = []
    for page in extraction.pages:
        number = page.page + 1  # PageMarkdown is 0-indexed, the document-wide page lists are 1-indexed.
        route: Route = "simple"
        reasons: list[str] = []
        if page.needs_ocr or number in extraction.pages_needing_ocr:
            route = "scanned"
            reasons = ocr_reasons.get(number) or [page.ocr_reason or "needs_ocr"]
        elif not page.markdown.strip():
            route, reasons = "scanned", ["empty_markdown"]
        else:
            if number in extraction.pages_with_tables:
                reasons.append("tables")
            if number in extraction.pages_with_columns:
                reasons.append("columns")
            if reasons:
                route = "complex"
        routes.append(PageRoute(page_number=number, route=route, reasons=reasons, markdown=page.markdown))
    return routes


def run_routed_pdf(pdf_path: Path, config: RoutedConfig | None = None) -> RunResult:
    """Convert a PDF to Markdown, using Docling only for pages that pdf-inspector flags.

    Consecutive pages with the same Docling route go to Docling in one call. Docling models are
    loaded only when a page needs them, and that time is reported as load time.
    """
    cfg = config or RoutedConfig()
    total_start = time.perf_counter()
    peak_rss = current_rss_mb()

    routes = route_pages(pdf_inspector.extract_pages_markdown(str(pdf_path)))
    inspect_latency = (time.perf_counter() - total_start) / max(len(routes), 1)

    load_seconds = 0.0
    converters: dict[Route, DocumentConverter] = {}
    parts: list[str] = []
    page_latencies: list[float] = []
    for route, group in groupby(routes, key=lambda item: item.route):
        pages = list(group)
        if route == "simple":
            parts.extend(page.markdown.strip() for page in pages)
            page_latencies.extend([inspect_latency] * len(pages))
            continue

        if route not in converters:
            load_start = time.perf_counter()
            converters[route] = build_docling_converter(
                DoclingConfig(
                    table_mode=cfg.table_mode,
                    force_full_page_ocr=route == "scanned",
                    num_threads=cfg.num_threads,
                )
            )
            converters[route].initialize_pipeline(InputFormat.PDF)
            load_seconds += time.perf_counter() - load_start

        convert_start = time.perf_counter()
        conversion = converters[route].convert(str(pdf_path), page_range=(pages[0].page_number, pages[-1].page_number))
        parts.append(conversion.document.export_to_markdown().strip())
        convert_latency = (time.perf_counter() - convert_start) / len(pages)
        page_latencies.extend([inspect_latency + convert_latency] * len(pages))
        peak_rss = max(peak_rss, current_rss_mb())

    markdown = "\n\n".join(part for part in parts if part)
    peak_rss = max(peak_rss, current_rss_mb())

    return RunResult(
        pipeline="routed",
        source_pdf=pdf_path,
        markdown=f"{markdown}\n" if markdown else "",
        page_count=max(len(routes), 1),
        load_seconds=load_seconds,
        page_latencies_s=page_latencies,
        total_seconds=time.perf_counter() - total_start,
        peak_rss_mb=peak_rss,
        latencies_averaged=True,
        page_routes=[{"page": item.page_number, "route": item.route, "reasons": item.reasons} for item in routes],
    )
