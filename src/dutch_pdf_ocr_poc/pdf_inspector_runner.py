"""Track E runner: Firecrawl pdf-inspector (Rust layout-aware extractor) on CPU."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import pdf_inspector

from dutch_pdf_ocr_poc.evaluate import RunResult, current_rss_mb


@dataclass(slots=True)
class PdfInspectorRunnerConfig:
    """Configuration options for the Firecrawl pdf-inspector pipeline."""

    compact: bool = False
    include_page_breaks: bool = False


def run_pdf_inspector_pdf(pdf_path: Path, config: PdfInspectorRunnerConfig | None = None) -> RunResult:
    """Convert a PDF to Markdown using Firecrawl pdf-inspector on CPU."""
    cfg = config or PdfInspectorRunnerConfig()
    total_start = time.perf_counter()
    peak_rss = current_rss_mb()

    load_seconds = 0.0

    extract_start = time.perf_counter()
    result = pdf_inspector.process_pdf(str(pdf_path))
    markdown = result.markdown or ""
    if cfg.compact:
        markdown = "\n".join(line.rstrip() for line in markdown.splitlines())
    extract_seconds = time.perf_counter() - extract_start
    peak_rss = max(peak_rss, current_rss_mb())

    page_count = max(int(result.page_count), 1)
    per_page_latency = extract_seconds / page_count
    page_latencies = [per_page_latency] * page_count
    total_seconds = time.perf_counter() - total_start

    if markdown and not markdown.endswith("\n"):
        markdown += "\n"

    return RunResult(
        pipeline="pdf-inspector",
        source_pdf=pdf_path,
        markdown=markdown,
        page_count=page_count,
        load_seconds=load_seconds,
        page_latencies_s=page_latencies,
        total_seconds=total_seconds,
        peak_rss_mb=peak_rss,
        latencies_averaged=True,
    )
