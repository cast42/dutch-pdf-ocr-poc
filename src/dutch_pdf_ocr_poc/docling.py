"""Track A runner: Docling with RapidOCR (ONNX Runtime) and TableFormer on CPU."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import (
    AcceleratorDevice,
    AcceleratorOptions,
    OcrMode,
    PdfPipelineOptions,
    RapidOcrOptions,
    TableFormerMode,
    TableStructureOptions,
)
from docling.document_converter import DocumentConverter, PdfFormatOption

from dutch_pdf_ocr_poc.evaluate import RunResult, current_rss_mb


@dataclass(slots=True)
class DoclingConfig:
    """Configuration options for the CPU Docling + RapidOCR pipeline."""

    table_mode: Literal["fast", "accurate"] = "fast"
    force_full_page_ocr: bool = False
    lang: list[str] = field(default_factory=lambda: ["nl", "en"])
    do_table_structure: bool = True
    num_threads: int | None = None


def _resolve_threads(num_threads: int | None) -> int:
    """Resolve CPU thread count from explicit config, OMP_NUM_THREADS, or default 4."""
    if num_threads is not None and num_threads > 0:
        return num_threads
    env_threads = os.environ.get("OMP_NUM_THREADS")
    if env_threads and env_threads.isdigit() and int(env_threads) > 0:
        return int(env_threads)
    return 4


def build_docling_converter(config: DoclingConfig | None = None) -> DocumentConverter:
    """Build a CPU-only Docling DocumentConverter configured with RapidOCR ONNX."""
    cfg = config or DoclingConfig()
    threads = _resolve_threads(cfg.num_threads)

    ocr_options = RapidOcrOptions(
        backend="onnxruntime",
        lang=cfg.lang,
        mode=OcrMode.FULL_PAGE if cfg.force_full_page_ocr else OcrMode.DEFAULT,
    )
    table_structure_options = TableStructureOptions(
        mode=TableFormerMode.ACCURATE if cfg.table_mode == "accurate" else TableFormerMode.FAST,
    )
    pipeline_options = PdfPipelineOptions(
        do_ocr=True,
        do_table_structure=cfg.do_table_structure,
        ocr_options=ocr_options,
        table_structure_options=table_structure_options,
        accelerator_options=AcceleratorOptions(
            device=AcceleratorDevice.CPU,
            num_threads=threads,
        ),
    )

    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
        }
    )


def run_docling_pdf(pdf_path: Path, config: DoclingConfig | None = None) -> RunResult:
    """Convert a PDF to Markdown using Docling + RapidOCR (ONNX Runtime) on CPU."""
    total_start = time.perf_counter()
    peak_rss = current_rss_mb()

    load_start = time.perf_counter()
    converter = build_docling_converter(config)
    load_seconds = time.perf_counter() - load_start
    peak_rss = max(peak_rss, current_rss_mb())

    convert_start = time.perf_counter()
    conversion = converter.convert(str(pdf_path))
    markdown = conversion.document.export_to_markdown()
    convert_seconds = time.perf_counter() - convert_start
    peak_rss = max(peak_rss, current_rss_mb())

    page_count = max(len(conversion.pages), 1)
    per_page_latency = convert_seconds / page_count
    page_latencies = [per_page_latency] * page_count
    total_seconds = time.perf_counter() - total_start

    if markdown and not markdown.endswith("\n"):
        markdown += "\n"

    return RunResult(
        pipeline="docling",
        source_pdf=pdf_path,
        markdown=markdown,
        page_count=page_count,
        load_seconds=load_seconds,
        page_latencies_s=page_latencies,
        total_seconds=total_seconds,
        peak_rss_mb=peak_rss,
        latencies_averaged=True,
    )
