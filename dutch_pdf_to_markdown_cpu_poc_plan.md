# Proof of Concept (PoC): Dutch PDF-to-Markdown on CPU

## 1. Objective
Validate and benchmark lightweight, open-source models capable of converting Dutch PDF documents (digital, scanned, multi-column, and tabular) into clean, structured Markdown on a standard **CPU-only server**—without requiring GPUs or external API calls.

### Success Criteria
* **Accuracy (Dutch Language & Structure):** Accurate recognition of Dutch characters/diacritics (`ë`, `ï`, `é`, `ĳ`), hyphenation, reading order, and tables.
* **Latency:** Acceptable throughput on server CPU (target: `< 1.5s/page` for classical OCR pipelines; `< 10s/page` for sub-1B VLMs).
* **Resource Footprint:** Fits comfortably within standard server RAM (`< 4 GB` peak RSS per worker) with zero GPU dependencies.
* **License:** Permissive open-source licensing (Apache 2.0 / MIT) suitable for production use.

---

## 2. Candidate Pipelines to Evaluate
Rather than testing a single model in isolation, this PoC compares **two architectural approaches** alongside a baseline:

| Track | Engine / Model | Architecture | Size / Format | Expected CPU Speed | Best Strength |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Baseline** | `Tesseract 5` (`nld` + `eng`) | Legacy LSTM | ~15 MB | ~0.3–0.6s / page | Baseline reference for raw text accuracy & speed |
| **Track A (Fast Pipeline)** | **Docling + RapidOCR** (`PP-OCRv5/v6` Latin ONNX) | Layout detector + TableFormer + ONNX Det/Rec | ~50–150 MB (ONNX) | ~0.5–1.5s / page | Hybrid digital/scan routing, fast CPU execution, structured tables |
| **Track B (End-to-End VLM)** | **`lightonai/LightOnOCR-3-0.8B`** (via `llama.cpp` Q4/Q8 GGUF or OpenVINO) | Sub-1B Vision-Language Model (Qwen3.5-VL) | ~550–850 MB (GGUF) | ~3–12s / page | Complex layouts, dense small print, direct Markdown & HTML tables |

*(Optional Track C: `HuggingFaceTB/SmolDocling-256M-preview` if RAM/latency constraints require an ultra-small VLM.)*

---

## 3. Test Dataset Preparation (Dutch Corpus)
Assemble a small, representative evaluation set of **15–20 Dutch PDF pages** covering real-world failure modes:
1. **Born-Digital PDFs (3–4 pages):** Government reports (*Rijksoverheid* / *Vlaamse overheid*), policies with headers/footers.
2. **Clean Scanned Documents (4–5 pages):** Invoices (*facturen*), contracts, or letters scanned at 200–300 DPI.
3. **Complex Tables & Multi-Column Layouts (4–5 pages):** Annual financial reports (*jaarverslagen*), payslips (*loonstroken*), product catalogs.
4. **Degraded / Skewed Scans (3–4 pages):** Slightly rotated, low-contrast, or stamped scans to test robustness.

> **Ground Truth:** For 5–10 representative pages, manually create or verify clean reference `.md` files to enable automated scoring.

---

## 4. Phased Implementation Plan

### Phase 1: Adapt Boilerplate & Core Setup (Day 1)
This repository already starts from `python-minimal-boilerplate` (`uv`, `uv_build`, `justfile`, `ruff`, `ty`, `pytest`, `pre-commit`, and `zensical`). Adapt the template in place (following `.agents/skills/minimal-python-boilerplate/SKILL.md` and `AGENTS.md`) rather than recreating the tooling from scratch:

1. **Rename & Clean Up Template Placeholders:**
   * Update `pyproject.toml`: set `[project].name = "dutch-pdf-ocr-poc"`, description, and `[project.scripts]` to `dutch-pdf-ocr-poc = "dutch_pdf_ocr_poc.cli:main"`.
   * Rename `src/python_minimal_boilerplate/` to `src/dutch_pdf_ocr_poc/`, replacing the example `main.py` / `greeting()` code and `tests/test_main.py`.
   * Remove `logfire` (optional boilerplate dependency) via `uv remove logfire` unless telemetry is wanted; update `.env.example` accordingly.
   * Update `justfile` (`just run` to invoke `uv run dutch-pdf-ocr-poc {{args}}`), `zensical.toml` (`site_name`, `modules = ["src/dutch_pdf_ocr_poc"]`), `README.md`, and `docs/index.md`.
   * Update `.gitignore` to ignore `outputs/` and local model weights (e.g., `models/`, `*.gguf`).
2. **Align Python Version (Target 3.15) & CPU-Only Dependencies:**
   * The boilerplate currently targets Python `3.14` (`.python-version`, `requires-python = ">=3.14"`, `[tool.ruff].target-version = "py314"`). Upgrade to **Python `3.15`** first by updating `.python-version`, `requires-python = ">=3.15"`, and `[tool.ruff].target-version = "py315"` together.
   * Verify prebuilt CPU wheel availability on Python `3.15` for `pypdfium2`, `onnxruntime`, `docling`, `rapidocr`, and `llama-cpp-python` / `openvino`; if any lack `3.15` wheels, step down `.python-version`, `requires-python`, and `[tool.ruff].target-version` together to the highest supported Python version (e.g., `3.14`, `3.13`, or `3.12`).
   * Add dependencies with `uv add <package>` (configuring CPU-only indexes where needed so no CUDA/GPU wheels are installed) and run `just install` after every dependency change to sync `.venv`, regenerate `pylock.toml`, and install `pre-commit` hooks.
3. **Configure CPU Threading via `.env`:**
   * Because `justfile` enables `set dotenv-load`, define `OMP_NUM_THREADS` and `OPENBLAS_NUM_THREADS` (matched to physical server vCPUs) in `.env.example` and `.env`.
4. **Build the Shared Streaming PDF Renderer:**
   * Implement `src/dutch_pdf_ocr_poc/pdf_loader.py` using `pypdfium2` so pages are rendered on the fly (`scale=2` to `3`, capped at `1540px–2048px` longest edge) without loading entire PDFs into RAM, alongside a native-text check.
   * Add initial `pytest` unit tests in `tests/` and verify the scaffold with `just check` and `just test`.

**Target Repository Structure (adapted from boilerplate):**
```text
dutch-pdf-ocr-poc/
├── pyproject.toml                          # Renamed to dutch-pdf-ocr-poc; managed via `uv add`
├── uv.lock / pylock.toml                   # Lockfiles (regenerated via `uv` / `just install`)
├── justfile                                # Task interface (`install`, `run`, `check`, `test`, `docs`)
├── zensical.toml                           # Docs site pointing to `src/dutch_pdf_ocr_poc`
├── .python-version                         # Target 3.15 (step down only if CPU wheels require)
├── .env.example                            # CPU threading env vars (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`)
├── .pre-commit-config.yaml                 # ruff, ty, uv audit, and file hygiene hooks
├── AGENTS.md / README.md
├── docs/
│   └── index.md                            # Project overview & benchmark notes
├── data/
│   ├── input_pdfs/                         # Test Dutch PDFs
│   └── ground_truth_md/                    # Reference Markdown files
├── src/
│   └── dutch_pdf_ocr_poc/
│       ├── __init__.py                     # Minimal public API exports
│       ├── cli.py                          # Typed `main()` CLI (`dutch-pdf-ocr-poc`) dispatching runners & eval
│       ├── pdf_loader.py                   # pypdfium2 streaming page renderer + native text check
│       ├── tesseract.py                    # Baseline runner (`pytesseract`)
│       ├── docling.py                      # Track A: Docling + RapidOCR (Latin/Dutch)
│       ├── lightonocr.py                   # Track B: LightOnOCR-3-0.8B (llama.cpp / OpenVINO)
│       └── evaluate.py                     # CER, WER, table structure, and latency/RAM profiler
├── tests/                                  # pytest suite for loader, runners, CLI, and metrics
├── outputs/                                # Generated Markdown & reports per model (gitignored)
└── dutch_pdf_to_markdown_cpu_poc_plan.md
```

### Phase 2: Baseline & Track A — Hybrid Layout + ONNX OCR (Day 2)
Add dependencies with `uv add` + `just install`, implement each pipeline as a typed, documented module in `src/dutch_pdf_ocr_poc/`, and expose it as a subcommand in `cli.py` (invocable via `just run <subcommand>`):
1. **Baseline (`src/dutch_pdf_ocr_poc/tesseract.py`):** Run `pytesseract` with `-l nld+eng` to establish baseline speed and error rates.
2. **Docling + RapidOCR (`src/dutch_pdf_ocr_poc/docling.py`):**
   * Configure Docling to extract native text directly for born-digital pages and invoke **RapidOCR** (`onnxruntime`) only on scanned pages/bitmap regions.
   * Ensure the **Latin recognition model** is active so Dutch diacritics (`ë`, `ï`, `é`, `ü`) are preserved accurately.
   * Test table structure extraction (`TableFormer` fast vs. accurate mode on CPU).

### Phase 3: Track B — Sub-1B VLM on CPU (Day 3)
Implement `src/dutch_pdf_ocr_poc/lightonocr.py` and wire it into `cli.py` (`just run lightonocr ...`):
1. **Quantized Inference Setup:**
   * Run `lightonai/LightOnOCR-3-0.8B` using `llama.cpp` (`llama-mtmd-cli` / Python bindings) with **Q4_K_M** and **Q8_0** GGUF weights (or Intel **OpenVINO** if running on Xeon/x86 CPUs).
2. **Resolution & Token Tuning:**
   * Benchmark page image scaling at **1280 px**, **1540 px**, and **2048 px** longest edge to find the optimal trade-off between Dutch text legibility and CPU prefill/decode time.
   * Test Multi-Token Prediction (MTP) heads if supported by the runtime to accelerate CPU token generation.

### Phase 4: Evaluation, Verification & Comparison (Day 4)
Run the evaluation subcommand (`just run evaluate` / `uv run dutch-pdf-ocr-poc evaluate`, backed by `src/dutch_pdf_ocr_poc/evaluate.py`) across all test documents and log metrics into a comparison matrix:

* **Text Accuracy:**
  * Character Error Rate (**CER**) and Word Error Rate (**WER**) via `jiwer` (normalized for whitespace).
  * Specific check on Dutch diacritics, compound words, currency (`€`), and decimal commas (`1.250,00` vs `1,250.00`).
* **Structural Fidelity:**
  * Heading hierarchy (`#`, `##`), bullet lists, reading order across columns, and Markdown/HTML table validity.
* **System Performance:**
  * Cold-start model load time (seconds).
  * Median & P95 latency per page (seconds/page).
  * Peak RAM usage (`tracemalloc` / `psutil` RSS in MB).
* **Repo Quality Gates:**
  * Keep all Python modules fully typed (`ty`) with PEP 257 docstrings (`ruff`), add unit tests for loader/metrics in `tests/`, and verify with `just check`, `just test`, and `just docs`.

---

## 5. Decision Matrix & Next Steps
At the end of Day 4, select the production architecture based on workload profile:

* **Choose Track A (Docling + RapidOCR ONNX)** if:
  * High throughput (`< 1–2s/page`) is mandatory.
  * Input PDFs are a mix of born-digital and scanned documents.
  * Server RAM is constrained (`< 2 GB` per worker).
* **Choose Track B (`LightOnOCR-3-0.8B` quantized)** if:
  * Documents contain complex nested tables, dense small print, or irregular layouts where rule-based layout parsers break.
  * Latency of `3–10s/page` is acceptable (or batch/async queue processing is used).
* **Hybrid Routing (Recommended Production Pattern):**
  * Inspect each PDF page first: use native PDF extraction for digital pages, **Docling + RapidOCR** for standard scanned pages, and route only low-confidence or table-heavy pages to **LightOnOCR-3-0.8B**.
