# Dutch PDF-to-Markdown CPU PoC

Documentation for `dutch-pdf-ocr-poc`, a CPU-only benchmark harness for converting Dutch PDF documents into structured Markdown.

## Overview

The package in `src/dutch_pdf_ocr_poc/` provides:

- **Streaming PDF loading** ([`pdf_loader`][dutch_pdf_ocr_poc.pdf_loader]): renders pages on demand with `pypdfium2` and classifies born-digital vs. scanned pages.
- **Baseline OCR** ([`tesseract`][dutch_pdf_ocr_poc.tesseract]): `pytesseract` runner configured for `nld+eng`.
- **Track A** ([`docling`][dutch_pdf_ocr_poc.docling]): CPU Docling + RapidOCR (`onnxruntime`) with `TableFormer` fast/accurate modes.
- **Track B** ([`lightonocr`][dutch_pdf_ocr_poc.lightonocr]): `llama-mtmd-cli` runner for quantized `lightonai/LightOnOCR-3-0.8B` GGUF weights.
- **Track C** ([`liteparse`][dutch_pdf_ocr_poc.liteparse]): local CPU `LiteParse` + `OCRia-nano` runner.
- **Track D** ([`kreuzberg`][dutch_pdf_ocr_poc.kreuzberg]): Rust-backed `Kreuzberg` PDF-to-Markdown runner.
- **Track E** ([`pdf_inspector_runner`][dutch_pdf_ocr_poc.pdf_inspector_runner]): Rust-backed native-text extraction with `pdf-inspector`.
- **Track F** ([`pleias`][dutch_pdf_ocr_poc.pleias]): Pleias-OCR (28M ONNX) on CPU, loaded from a pinned and reviewed commit.
- **Routed pipeline** ([`routed`][dutch_pdf_ocr_poc.routed]): pdf-inspector on every page, Docling only for complex and scanned pages.
- **Raster condition** ([`rasterize`][dutch_pdf_ocr_poc.rasterize]): image-only PDF copies for comparing OCR without a text layer.
- **Evaluation** ([`evaluate`][dutch_pdf_ocr_poc.evaluate]): CER/WER, text CER/WER without Markdown and table syntax, Dutch diacritic/currency/decimal checks, Markdown structure counts, latency percentiles, and peak RSS.
- **CLI** ([`cli.main`][dutch_pdf_ocr_poc.cli.main]): unified `dutch-pdf-ocr-poc` command invocable via `just run`.

## Experiments

- [Pleias-OCR on CPU](pleias-ocr-experiment.md): native and raster comparison with all other pipelines.
- [Routing between pdf-inspector and Docling](routed-pipeline-experiment.md): pdf-inspector for simple pages, Docling for the rest.
- [Router test on Flemish Parliament questions](parliament-router-test.md): the same router on 20 ordinary Dutch PDFs.
- [Router test on pages with columns](column-router-test.md): how often columns are missed in 15 difficult Dutch and English PDFs.

## Common Commands

```sh
just install   # sync dependencies, update pylock.toml, install pre-commit hooks
just check     # run pre-commit hooks (ruff, ty, uv audit)
just test      # run pytest
just docs      # build static docs with Zensical (--strict)
just run --help
```
