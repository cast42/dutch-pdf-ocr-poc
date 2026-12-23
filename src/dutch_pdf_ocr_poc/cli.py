"""Command-line interface for the Dutch PDF-to-Markdown CPU PoC."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from dutch_pdf_ocr_poc.docling import DoclingConfig, run_docling_pdf
from dutch_pdf_ocr_poc.evaluate import RunResult, evaluate_directory, format_comparison_table
from dutch_pdf_ocr_poc.kreuzberg import KreuzbergRunnerConfig, run_kreuzberg_pdf
from dutch_pdf_ocr_poc.lightonocr import LightOnOcrConfig, run_lightonocr_pdf
from dutch_pdf_ocr_poc.liteparse import LiteParseRunnerConfig, run_liteparse_pdf
from dutch_pdf_ocr_poc.pdf_inspector_runner import PdfInspectorRunnerConfig, run_pdf_inspector_pdf
from dutch_pdf_ocr_poc.pdf_loader import inspect_pdf
from dutch_pdf_ocr_poc.pleias import PLEIAS_REVISION, PleiasConfig, run_pleias_pdf
from dutch_pdf_ocr_poc.rasterize import rasterize_pdf
from dutch_pdf_ocr_poc.routed import RoutedConfig, run_routed_pdf
from dutch_pdf_ocr_poc.tesseract import TesseractConfig, run_tesseract_pdf


def _collect_pdfs(input_path: Path) -> list[Path]:
    """Collect one PDF file or all PDFs inside a directory."""
    if input_path.is_file():
        return [input_path]
    if input_path.is_dir():
        pdfs = sorted(input_path.glob("*.pdf"))
        if not pdfs:
            raise FileNotFoundError(f"No .pdf files found in directory: {input_path}")
        return pdfs
    raise FileNotFoundError(f"Input path does not exist: {input_path}")


def _write_run_outputs(result: RunResult, output_dir: Path) -> tuple[Path, Path]:
    """Write generated Markdown and runtime metrics JSON for a single PDF run."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = result.source_pdf.stem
    md_path = output_dir / f"{stem}.md"
    metrics_path = output_dir / f"{stem}.metrics.json"
    md_path.write_text(result.markdown, encoding="utf-8")
    metrics_path.write_text(json.dumps(result.metrics_dict(), indent=2) + "\n", encoding="utf-8")
    return md_path, metrics_path


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="dutch-pdf-ocr-poc",
        description="CPU-only Dutch PDF-to-Markdown benchmark & conversion CLI.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect", help="Classify PDF pages as born-digital or scanned.")
    inspect_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    inspect_parser.add_argument(
        "--min-native-chars",
        type=int,
        default=40,
        help="Minimum extracted native characters to treat a page as born-digital.",
    )

    tess_parser = subparsers.add_parser("tesseract", help="Run baseline Tesseract 5 OCR (nld+eng).")
    tess_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    tess_parser.add_argument("--output-dir", type=Path, default=Path("outputs/tesseract"))
    tess_parser.add_argument("--lang", default="nld+eng", help="Tesseract language specification.")
    tess_parser.add_argument("--max-edge", type=int, default=2048, help="Max rendered edge in pixels.")
    tess_parser.add_argument(
        "--prefer-native-text",
        action="store_true",
        help="Use native PDF text directly on born-digital pages.",
    )

    docling_parser = subparsers.add_parser("docling", help="Run Track A: Docling + RapidOCR (ONNX).")
    docling_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    docling_parser.add_argument("--output-dir", type=Path, default=Path("outputs/docling"))
    docling_parser.add_argument(
        "--table-mode",
        choices=("fast", "accurate"),
        default="fast",
        help="TableFormer CPU mode.",
    )
    docling_parser.add_argument(
        "--force-ocr",
        action="store_true",
        help="Force full-page OCR even when native PDF text exists.",
    )
    docling_parser.add_argument(
        "--threads",
        type=int,
        default=None,
        help="Override CPU thread count (defaults to OMP_NUM_THREADS or 4).",
    )

    vlm_parser = subparsers.add_parser("lightonocr", help="Run Track B: LightOnOCR-3-0.8B via llama-mtmd-cli.")
    vlm_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    vlm_parser.add_argument("--model", type=Path, required=True, help="Path to LightOnOCR GGUF model file.")
    vlm_parser.add_argument("--mmproj", type=Path, required=True, help="Path to multimodal projector GGUF file.")
    vlm_parser.add_argument("--output-dir", type=Path, default=Path("outputs/lightonocr"))
    vlm_parser.add_argument("--cli-binary", default="llama-mtmd-cli", help="llama.cpp multimodal CLI binary.")
    vlm_parser.add_argument("--max-edge", type=int, default=1540, help="Max rendered edge in pixels.")
    vlm_parser.add_argument("--threads", type=int, default=None, help="CPU thread count for llama-mtmd-cli.")
    vlm_parser.add_argument(
        "--gpu",
        action="store_true",
        help="Let llama.cpp offload to the GPU; do not compare these timings with CPU runs.",
    )

    lp_parser = subparsers.add_parser("liteparse", help="Run Track C: LiteParse + OCRia-nano on CPU.")
    lp_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    lp_parser.add_argument("--output-dir", type=Path, default=Path("outputs/liteparse"))
    lp_parser.add_argument(
        "--ocr-backend",
        default="ocria-nano",
        help="LiteParse OCR backend (default: ocria-nano).",
    )
    lp_parser.add_argument("--dpi", type=float, default=None, help="Optional render DPI for scanned pages.")
    lp_parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Override concurrent CPU workers (defaults to OMP_NUM_THREADS).",
    )
    lp_parser.add_argument(
        "--no-pull",
        action="store_true",
        help="Do not automatically download the ocria-nano model package if missing.",
    )

    kb_parser = subparsers.add_parser("kreuzberg", help="Run Track D: Kreuzberg (Rust) PDF-to-Markdown on CPU.")
    kb_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    kb_parser.add_argument("--output-dir", type=Path, default=Path("outputs/kreuzberg"))
    kb_parser.add_argument(
        "--ocr-backend",
        choices=("tesseract", "paddle-ocr"),
        default="tesseract",
        help="Kreuzberg OCR backend for scanned pages (default: tesseract).",
    )
    kb_parser.add_argument("--lang", default="nld+eng", help="OCR language specification.")
    kb_parser.add_argument(
        "--force-ocr",
        action="store_true",
        help="Force OCR even when native PDF text exists.",
    )

    pi_parser = subparsers.add_parser(
        "pdf-inspector",
        help="Run Track E: Firecrawl pdf-inspector (Rust) PDF-to-Markdown on CPU.",
    )
    pi_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    pi_parser.add_argument("--output-dir", type=Path, default=Path("outputs/pdf-inspector"))
    pi_parser.add_argument(
        "--compact",
        action="store_true",
        help="Trim trailing whitespace per line in the generated Markdown.",
    )

    pleias_parser = subparsers.add_parser("pleias", help="Run Track F: Pleias-OCR (28M ONNX) on CPU.")
    pleias_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    pleias_parser.add_argument("--output-dir", type=Path, default=Path("outputs/pleias"))
    pleias_parser.add_argument("--revision", default=PLEIAS_REVISION, help="Full Hugging Face commit SHA to load.")
    pleias_parser.add_argument("--max-edge", type=int, default=2048, help="Max rendered edge in pixels.")
    pleias_parser.add_argument("--scale", type=float, default=2.5, help="Render scale before the max-edge cap.")
    pleias_parser.add_argument(
        "--threads",
        type=int,
        default=None,
        help="Override CPU thread count (defaults to OMP_NUM_THREADS or 4).",
    )
    pleias_parser.add_argument(
        "--include-furniture",
        action="store_true",
        help="Keep running headers, footers, and page numbers in the Markdown.",
    )

    routed_parser = subparsers.add_parser(
        "routed",
        help="Run pdf-inspector on every page and Docling only on complex or scanned pages.",
    )
    routed_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    routed_parser.add_argument("--output-dir", type=Path, default=Path("outputs/routed"))
    routed_parser.add_argument(
        "--table-mode",
        choices=("fast", "accurate"),
        default="fast",
        help="TableFormer CPU mode for pages that go to Docling.",
    )
    routed_parser.add_argument(
        "--threads",
        type=int,
        default=None,
        help="Override CPU thread count (defaults to OMP_NUM_THREADS or 4).",
    )

    raster_parser = subparsers.add_parser("rasterize", help="Write image-only copies of PDFs without a text layer.")
    raster_parser.add_argument("input_path", type=Path, help="Path to a PDF file or directory of PDFs.")
    raster_parser.add_argument("--output-dir", type=Path, default=Path("data/input_pdfs_raster"))
    raster_parser.add_argument("--dpi", type=int, default=200, help="Render resolution (default: 200).")

    eval_parser = subparsers.add_parser("evaluate", help="Compare generated Markdown against ground truth.")
    eval_parser.add_argument("--ground-truth", type=Path, default=Path("data/ground_truth_md"))
    eval_parser.add_argument("--outputs", type=Path, default=Path("outputs"))
    eval_parser.add_argument("--report", type=Path, default=None, help="Optional path to save Markdown report.")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute the dutch-pdf-ocr-poc command-line interface."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "inspect":
        for pdf_path in _collect_pdfs(args.input_path):
            pages = inspect_pdf(pdf_path, min_native_chars=args.min_native_chars)
            digital = sum(1 for page in pages if page.has_native_text)
            scanned = len(pages) - digital
            print(f"{pdf_path.name}: {len(pages)} pages ({digital} digital, {scanned} scanned)")
        return 0

    if args.command == "tesseract":
        cfg = TesseractConfig(
            lang=args.lang,
            max_edge=args.max_edge,
            prefer_native_text=args.prefer_native_text,
        )
        for pdf_path in _collect_pdfs(args.input_path):
            result = run_tesseract_pdf(pdf_path, config=cfg)
            md_path, _ = _write_run_outputs(result, args.output_dir)
            print(
                f"[tesseract] {pdf_path.name} -> {md_path} ({result.total_seconds:.2f}s, {result.peak_rss_mb:.1f} MB)"
            )
        return 0

    if args.command == "docling":
        cfg = DoclingConfig(
            table_mode=args.table_mode,
            force_full_page_ocr=args.force_ocr,
            num_threads=args.threads,
        )
        for pdf_path in _collect_pdfs(args.input_path):
            result = run_docling_pdf(pdf_path, config=cfg)
            md_path, _ = _write_run_outputs(result, args.output_dir)
            print(f"[docling] {pdf_path.name} -> {md_path} ({result.total_seconds:.2f}s, {result.peak_rss_mb:.1f} MB)")
        return 0

    if args.command == "lightonocr":
        cfg = LightOnOcrConfig(
            model_path=args.model,
            mmproj_path=args.mmproj,
            cli_binary=args.cli_binary,
            max_edge=args.max_edge,
            threads=args.threads,
            use_gpu=args.gpu,
        )
        for pdf_path in _collect_pdfs(args.input_path):
            result = run_lightonocr_pdf(pdf_path, config=cfg)
            md_path, _ = _write_run_outputs(result, args.output_dir)
            print(
                f"[lightonocr] {pdf_path.name} -> {md_path} ({result.total_seconds:.2f}s, {result.peak_rss_mb:.1f} MB)"
            )
        return 0

    if args.command == "liteparse":
        cfg = LiteParseRunnerConfig(
            ocr_backend=args.ocr_backend,
            dpi=args.dpi,
            num_workers=args.workers,
            auto_pull_model=not args.no_pull,
        )
        for pdf_path in _collect_pdfs(args.input_path):
            result = run_liteparse_pdf(pdf_path, config=cfg)
            md_path, _ = _write_run_outputs(result, args.output_dir)
            print(
                f"[liteparse] {pdf_path.name} -> {md_path} ({result.total_seconds:.2f}s, {result.peak_rss_mb:.1f} MB)"
            )
        return 0

    if args.command == "kreuzberg":
        cfg = KreuzbergRunnerConfig(
            ocr_backend=args.ocr_backend,
            language=args.lang,
            force_ocr=args.force_ocr,
        )
        for pdf_path in _collect_pdfs(args.input_path):
            result = run_kreuzberg_pdf(pdf_path, config=cfg)
            md_path, _ = _write_run_outputs(result, args.output_dir)
            print(
                f"[kreuzberg] {pdf_path.name} -> {md_path} ({result.total_seconds:.2f}s, {result.peak_rss_mb:.1f} MB)"
            )
        return 0

    if args.command == "pdf-inspector":
        cfg = PdfInspectorRunnerConfig(compact=args.compact)
        for pdf_path in _collect_pdfs(args.input_path):
            result = run_pdf_inspector_pdf(pdf_path, config=cfg)
            md_path, _ = _write_run_outputs(result, args.output_dir)
            print(
                f"[pdf-inspector] {pdf_path.name} -> {md_path} "
                f"({result.total_seconds:.2f}s, {result.peak_rss_mb:.1f} MB)"
            )
        return 0

    if args.command == "pleias":
        cfg = PleiasConfig(
            revision=args.revision,
            threads=args.threads,
            max_edge=args.max_edge,
            scale=args.scale,
            include_furniture=args.include_furniture,
        )
        for pdf_path in _collect_pdfs(args.input_path):
            result = run_pleias_pdf(pdf_path, config=cfg)
            md_path, _ = _write_run_outputs(result, args.output_dir)
            print(f"[pleias] {pdf_path.name} -> {md_path} ({result.total_seconds:.2f}s, {result.peak_rss_mb:.1f} MB)")
        return 0

    if args.command == "routed":
        cfg = RoutedConfig(table_mode=args.table_mode, num_threads=args.threads)
        for pdf_path in _collect_pdfs(args.input_path):
            result = run_routed_pdf(pdf_path, config=cfg)
            md_path, _ = _write_run_outputs(result, args.output_dir)
            print(f"[routed] {pdf_path.name} -> {md_path} ({result.total_seconds:.2f}s, {result.peak_rss_mb:.1f} MB)")
            for page in result.page_routes or []:
                print(f"  page {page['page']}: {page['route']} {page['reasons'] or ''}".rstrip())
        return 0

    if args.command == "rasterize":
        for pdf_path in _collect_pdfs(args.input_path):
            output_path = args.output_dir / pdf_path.name
            page_count = rasterize_pdf(pdf_path, output_path, dpi=args.dpi)
            print(f"[rasterize] {pdf_path.name} -> {output_path} ({page_count} image-only pages at {args.dpi} DPI)")
        return 0

    if args.command == "evaluate":
        results = evaluate_directory(ground_truth_dir=args.ground_truth, outputs_dir=args.outputs)
        if not results:
            print("No matching output and ground truth Markdown files found.")
            return 0
        table = format_comparison_table(results)
        print(table, end="")
        if args.report is not None:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(table, encoding="utf-8")
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 2
