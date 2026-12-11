"""Baseline Tesseract 5 OCR runner (Dutch + English) for PDF documents."""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from pathlib import Path

import pytesseract

from dutch_pdf_ocr_poc.evaluate import RunResult, current_rss_mb
from dutch_pdf_ocr_poc.pdf_loader import iter_pdf_pages


@dataclass(slots=True)
class TesseractConfig:
    """Configuration options for the Tesseract baseline pipeline."""

    lang: str = "nld+eng"
    scale: float = 2.5
    max_edge: int = 2048
    psm: int = 3
    prefer_native_text: bool = False


def run_tesseract_pdf(pdf_path: Path, config: TesseractConfig | None = None) -> RunResult:
    """Convert a PDF to Markdown using pytesseract with Dutch + English language packs."""
    cfg = config or TesseractConfig()
    if shutil.which("tesseract") is None:
        raise RuntimeError(
            "Tesseract binary not found on PATH. Install it with "
            "`brew install tesseract tesseract-lang` (macOS) or "
            "`sudo apt install tesseract-ocr tesseract-ocr-nld` (Debian/Ubuntu)."
        )

    total_start = time.perf_counter()
    peak_rss = current_rss_mb()
    page_texts: list[str] = []
    page_latencies: list[float] = []

    for page in iter_pdf_pages(pdf_path, scale=cfg.scale, max_edge=cfg.max_edge):
        page_start = time.perf_counter()
        if cfg.prefer_native_text and page.has_native_text:
            text = page.native_text.strip()
        else:
            raw_text = pytesseract.image_to_string(
                page.image,
                lang=cfg.lang,
                config=f"--psm {cfg.psm}",
            )
            text = str(raw_text).strip()
        page_latencies.append(time.perf_counter() - page_start)
        peak_rss = max(peak_rss, current_rss_mb())
        page_texts.append(text)

    total_seconds = time.perf_counter() - total_start
    markdown = "\n\n---\n\n".join(page_texts).strip()
    if markdown:
        markdown += "\n"

    return RunResult(
        pipeline="tesseract",
        source_pdf=pdf_path,
        markdown=markdown,
        page_count=len(page_texts),
        load_seconds=0.0,
        page_latencies_s=page_latencies,
        total_seconds=total_seconds,
        peak_rss_mb=peak_rss,
    )
