# dutch-pdf-ocr-poc

CPU-only proof of concept for benchmarking open-source Dutch PDF-to-Markdown pipelines without GPUs or external API calls.

## Scope

This project implements the pipelines and evaluation harness described in [dutch_pdf_to_markdown_cpu_poc_plan.md](./dutch_pdf_to_markdown_cpu_poc_plan.md):

- **Shared PDF Loader (`pdf_loader.py`):** Streaming `pypdfium2` page renderer with longest-edge capping and born-digital vs. scanned classification.
- **Baseline (`tesseract.py`):** Tesseract 5 (`nld+eng`) via `pytesseract`.
- **Track A (`docling.py`):** Docling + RapidOCR (`onnxruntime`, Latin recognition) with CPU `TableFormer` (`fast` / `accurate`).
- **Track B (`lightonocr.py`):** `lightonai/LightOnOCR-3-0.8B` via `llama-mtmd-cli` (`llama.cpp` GGUF), on CPU by default or on the GPU with `--gpu`. At about 57 s/page on CPU it is not a CPU candidate.
- **Track C (`liteparse.py`):** LlamaIndex `LiteParse` + `OCRia-nano` (32M ONNX local CPU parser; note custom Open RAIL-M model license).
- **Track D (`kreuzberg.py`):** Kreuzberg (Rust document extraction engine with Markdown output and modular Tesseract / PaddleOCR backends).
- **Track E (`pdf_inspector_runner.py`):** Firecrawl `pdf-inspector` (MIT-licensed Rust layout-aware PDF classifier and native-text-to-Markdown extractor with dual-mode table detection).
- **Track F (`pleias.py`):** [Pleias-OCR](https://huggingface.co/PleIAs/Pleias-OCR) (MIT, 28.3M parameters, ONNX Runtime on CPU). The runner executes Python code from the model repository, so it only accepts a full commit SHA; the default revision was reviewed before use.
- **Routed pipeline (`routed.py`):** Runs pdf-inspector on every page, keeps its text for simple pages, and sends pages with tables or columns and scanned pages to Docling.
- **Raster condition (`rasterize.py`):** Writes image-only copies of PDFs, so pipelines that can read a text layer are compared on pixels alone.
- **Evaluation (`evaluate.py`):** Whitespace-normalized CER/WER (`jiwer`), text CER/WER that ignore Markdown and table syntax, Dutch diacritics, euro (`€`) and decimal-comma checks, Markdown structure counts, latency percentiles, and peak RSS (`psutil`).

## Prerequisites

- [uv](https://docs.astral.sh/uv/) and [`just`](https://github.com/casey/just)
- **Python 3.14** (`.python-version` is pinned to `3.14` because `onnxruntime` currently publishes prebuilt wheels up to `cp314`; upgrade to `3.15` once `onnxruntime` ships `cp315` wheels)
- Optional external binaries for specific tracks:
  - Baseline: `tesseract` with Dutch language data (`brew install tesseract tesseract-lang` on macOS, or `sudo apt install tesseract-ocr tesseract-ocr-nld` on Debian/Ubuntu)
  - Track B: `llama-mtmd-cli` (`brew install llama.cpp`) and GGUF + `mmproj` weights for `lightonai/LightOnOCR-3-0.8B`

## Installation & Configuration

```sh
cp .env.example .env
just install
```

Adjust `OMP_NUM_THREADS` and `OPENBLAS_NUM_THREADS` in `.env` to match your physical CPU cores. `justfile` enables `set dotenv-load`, so `.env` is loaded automatically when running `just` recipes.

## Usage

Place test Dutch PDFs in `data/input_pdfs/` and reference Markdown files in `data/ground_truth_md/`, then run pipelines via `just run`:

```sh
# Inspect PDF pages (born-digital vs. scanned)
just run inspect data/input_pdfs

# Baseline: Tesseract 5 (nld+eng)
just run tesseract data/input_pdfs --output-dir outputs/tesseract

# Track A: Docling + RapidOCR ONNX on CPU
just run docling data/input_pdfs --table-mode fast --output-dir outputs/docling

# Track B: LightOnOCR-3-0.8B via llama-mtmd-cli
just run lightonocr data/input_pdfs \
  --model models/LightOnOCR-3-0.8B-Q4_K_M.gguf \
  --mmproj models/mmproj-LightOnOCR-3-0.8B.gguf \
  --max-edge 1540 \
  --output-dir outputs/lightonocr

# Track C: LiteParse + OCRia-nano on CPU (auto-pulls ocria-nano weights on first run)
just run liteparse data/input_pdfs --output-dir outputs/liteparse

# Track D: Kreuzberg (Rust) on CPU
just run kreuzberg data/input_pdfs --output-dir outputs/kreuzberg

# Track E: Firecrawl pdf-inspector (Rust) on CPU
just run pdf-inspector data/input_pdfs --output-dir outputs/pdf-inspector

# Track F: Pleias-OCR on CPU (downloads the pinned revision on first run)
just run pleias data/input_pdfs --output-dir outputs/pleias

# Routed: pdf-inspector for simple pages, Docling for complex and scanned pages
just run routed data/input_pdfs --output-dir outputs/routed

# Raster condition: image-only copies at 200 DPI, then run any OCR pipeline on them
just run rasterize data/input_pdfs --output-dir data/input_pdfs_raster
just run pleias data/input_pdfs_raster --output-dir outputs-raster/pleias
just run docling data/input_pdfs_raster --force-ocr --output-dir outputs-raster/docling

# Evaluate all outputs against ground truth
just run evaluate --report outputs/comparison.md
just run evaluate --outputs outputs-raster --report outputs-raster/comparison.md
```

## Results

See the [Pleias-OCR experiment](docs/pleias-ocr-experiment.md) for native and raster results on the two test PDFs. Pleias-OCR did not meet the preset rules for replacing LiteParse or challenging Docling.

See the [routed pipeline experiment](docs/routed-pipeline-experiment.md) for pdf-inspector combined with Docling. Routing saved about 10% of the time on the native PDFs, but pdf-inspector missed the columns on two of the three pages it called simple. On [20 PDFs from the Flemish Parliament](docs/parliament-router-test.md), which have no pages with columns, it saved about 63%. On [15 difficult PDFs with columns](docs/column-router-test.md), it wrongly kept 5 of 14 complex Dutch pages and 1 of 25 complex English pages as simple.

## Development Commands

```sh
just install     # Sync .venv, regenerate pylock.toml, and install pre-commit hooks
just lint        # Run Ruff lint/autofix
just typing      # Run Ty type checks
just check       # Run all pre-commit hooks (ruff, ty, uv audit, file hygiene)
just test        # Run pytest suite
just docs        # Build Zensical documentation in strict mode
just docs-serve  # Preview documentation at http://localhost:8000
```
