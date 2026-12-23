"""Track D runner: Kreuzberg (Rust document extraction engine) on CPU."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
from kreuzberg import ExtractionConfig, OcrConfig, extract_file_sync

from dutch_pdf_ocr_poc.evaluate import RunResult, current_rss_mb


@dataclass(slots=True)
class KreuzbergRunnerConfig:
    """Configuration options for the Kreuzberg Rust PDF-to-Markdown pipeline."""

    ocr_backend: str = "tesseract"
    language: str = "nld+eng"
    force_ocr: bool = False
    use_cache: bool = False


def build_kreuzberg_config(config: KreuzbergRunnerConfig | None = None) -> ExtractionConfig:
    """Build a Kreuzberg ExtractionConfig targeting Markdown output."""
    cfg = config or KreuzbergRunnerConfig()
    return ExtractionConfig(
        use_cache=cfg.use_cache,
        force_ocr=cfg.force_ocr,
        output_format="markdown",
        ocr=OcrConfig(
            backend=cfg.ocr_backend,
            language=cfg.language,
        ),
    )


def _count_pdf_pages(pdf_path: Path) -> int:
    """Count pages in the PDF itself, because Kreuzberg reports one page for image-only PDFs."""
    doc = pdfium.PdfDocument(str(pdf_path))
    try:
        return max(len(doc), 1)
    finally:
        doc.close()


def run_kreuzberg_pdf(pdf_path: Path, config: KreuzbergRunnerConfig | None = None) -> RunResult:
    """Convert a PDF to Markdown using Kreuzberg on CPU."""
    total_start = time.perf_counter()
    peak_rss = current_rss_mb()

    load_start = time.perf_counter()
    extraction_config = build_kreuzberg_config(config)
    load_seconds = time.perf_counter() - load_start

    extract_start = time.perf_counter()
    extracted = extract_file_sync(pdf_path, config=extraction_config)
    markdown = extracted.content
    extract_seconds = time.perf_counter() - extract_start
    peak_rss = max(peak_rss, current_rss_mb())

    page_count = _count_pdf_pages(pdf_path)
    per_page_latency = extract_seconds / page_count
    page_latencies = [per_page_latency] * page_count
    total_seconds = time.perf_counter() - total_start

    if markdown and not markdown.endswith("\n"):
        markdown += "\n"

    return RunResult(
        pipeline="kreuzberg",
        source_pdf=pdf_path,
        markdown=markdown,
        page_count=page_count,
        load_seconds=load_seconds,
        page_latencies_s=page_latencies,
        total_seconds=total_seconds,
        peak_rss_mb=peak_rss,
        latencies_averaged=True,
    )
