"""Track C runner: LlamaIndex LiteParse with OCRia-nano on CPU."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

from liteparse import LiteParse
from liteparse import models as liteparse_models

from dutch_pdf_ocr_poc.evaluate import RunResult, current_rss_mb


@dataclass(slots=True)
class LiteParseRunnerConfig:
    """Configuration options for the local LiteParse + OCRia-nano CPU pipeline."""

    ocr_backend: str = "ocria-nano"
    ocr_language: str | None = None
    dpi: float | None = None
    num_workers: int | None = None
    auto_pull_model: bool = True


def _resolve_workers(num_workers: int | None) -> int | None:
    """Resolve worker count from explicit config or OMP_NUM_THREADS."""
    if num_workers is not None and num_workers > 0:
        return num_workers
    env_threads = os.environ.get("OMP_NUM_THREADS")
    if env_threads and env_threads.isdigit() and int(env_threads) > 0:
        return int(env_threads)
    return None


def ensure_liteparse_model(model_spec: str = "ocria-nano") -> str | None:
    """Ensure the requested LiteParse model package is downloaded locally."""
    base_name = model_spec.split("@", maxsplit=1)[0]
    for installed in liteparse_models.list():
        if installed.name == base_name and installed.complete:
            return installed.path
    return liteparse_models.pull(model_spec)


def build_liteparse_parser(config: LiteParseRunnerConfig | None = None) -> LiteParse:
    """Build a local LiteParse instance configured for Markdown output on CPU."""
    cfg = config or LiteParseRunnerConfig()
    if cfg.auto_pull_model and cfg.ocr_backend.startswith("ocria-nano"):
        ensure_liteparse_model(cfg.ocr_backend)

    return LiteParse(
        ocr_enabled=True,
        ocr_backend=cfg.ocr_backend,
        ocr_language=cfg.ocr_language,
        dpi=cfg.dpi,
        output_format="markdown",
        num_workers=_resolve_workers(cfg.num_workers),
    )


def run_liteparse_pdf(pdf_path: Path, config: LiteParseRunnerConfig | None = None) -> RunResult:
    """Convert a PDF to Markdown using LiteParse + OCRia-nano on CPU."""
    total_start = time.perf_counter()
    peak_rss = current_rss_mb()

    load_start = time.perf_counter()
    parser = build_liteparse_parser(config)
    load_seconds = time.perf_counter() - load_start
    peak_rss = max(peak_rss, current_rss_mb())

    parse_start = time.perf_counter()
    parsed = parser.parse(pdf_path)
    markdown = parsed.text
    parse_seconds = time.perf_counter() - parse_start
    peak_rss = max(peak_rss, current_rss_mb())

    page_count = max(parsed.num_pages, parsed.total_pages, 1)
    per_page_latency = parse_seconds / page_count
    page_latencies = [per_page_latency] * page_count
    total_seconds = time.perf_counter() - total_start

    if markdown and not markdown.endswith("\n"):
        markdown += "\n"

    return RunResult(
        pipeline="liteparse",
        source_pdf=pdf_path,
        markdown=markdown,
        page_count=page_count,
        load_seconds=load_seconds,
        page_latencies_s=page_latencies,
        total_seconds=total_seconds,
        peak_rss_mb=peak_rss,
        latencies_averaged=True,
    )
