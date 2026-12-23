"""Track F runner: Pleias-OCR (28M parameters, ONNX Runtime) on CPU.

The inference code is Python published in the model repository, so the runner only loads a full
commit SHA. The default revision was read before use; review the code again before changing it.
"""

from __future__ import annotations

import importlib
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import numpy as np
from huggingface_hub import snapshot_download
from PIL import Image

from dutch_pdf_ocr_poc.evaluate import RunResult, current_rss_mb
from dutch_pdf_ocr_poc.pdf_loader import iter_pdf_pages

PLEIAS_REPO_ID = "PleIAs/Pleias-OCR"
PLEIAS_REVISION = "62cdc1b3e666d80e03c27183315808670ab22a9c"
COMMIT_SHA_PATTERN = re.compile(r"[0-9a-f]{40}")


class PleiasEngine(Protocol):
    """The part of the upstream ``PleiasOCR`` class that the runner uses."""

    def predict_image(self, img: np.ndarray, page_id: str = "page", include_furniture: bool = False) -> dict[str, Any]:
        """Run OCR on one BGR or grayscale uint8 image."""
        ...


@dataclass(slots=True)
class PleiasConfig:
    """Configuration options for the Pleias-OCR CPU pipeline."""

    revision: str = PLEIAS_REVISION
    threads: int | None = None
    max_edge: int = 2048
    scale: float = 2.5
    include_furniture: bool = False


def _resolve_threads(threads: int | None) -> int:
    """Resolve CPU thread count from explicit config, OMP_NUM_THREADS, or default 4."""
    if threads is not None and threads > 0:
        return threads
    env_threads = os.environ.get("OMP_NUM_THREADS")
    if env_threads and env_threads.isdigit() and int(env_threads) > 0:
        return int(env_threads)
    return 4


def ensure_pleias_model(revision: str = PLEIAS_REVISION) -> Path:
    """Download the pinned code and ONNX weights if needed, and return the local directory."""
    if not COMMIT_SHA_PATTERN.fullmatch(revision):
        raise ValueError(f"Pleias-OCR revision must be a full 40-character commit SHA, got: {revision!r}")
    return Path(
        snapshot_download(
            PLEIAS_REPO_ID,
            revision=revision,
            allow_patterns=["pleias_ocr/*", "pleias_ocr/**/*", "onnx/*"],
        )
    )


def import_pleias_package(model_dir: Path) -> Any:
    """Import the ``pleias_ocr`` package that ships with the downloaded weights."""
    if str(model_dir) not in sys.path:
        sys.path.insert(0, str(model_dir))
    return importlib.import_module("pleias_ocr")


def build_pleias_engine(package: Any, model_dir: Path, threads: int) -> PleiasEngine:
    """Load the ONNX sessions from a local directory on the CPU execution provider."""
    return package.PleiasOCR(model_dir / "onnx", threads=threads, device="cpu")


def _to_bgr_array(image: Image.Image) -> np.ndarray:
    """Convert a PIL page image to the BGR uint8 array the engine expects, without loss."""
    return np.ascontiguousarray(np.asarray(image.convert("RGB"))[:, :, ::-1])


def run_pleias_pdf(pdf_path: Path, config: PleiasConfig | None = None) -> RunResult:
    """Convert a PDF to Markdown page by page using Pleias-OCR on CPU."""
    cfg = config or PleiasConfig()
    # Downloading and importing are not timed; the other runners import their engines at module load too.
    model_dir = ensure_pleias_model(cfg.revision)
    package = import_pleias_package(model_dir)

    total_start = time.perf_counter()
    peak_rss = current_rss_mb()

    load_start = time.perf_counter()
    engine = build_pleias_engine(package, model_dir, threads=_resolve_threads(cfg.threads))
    load_seconds = time.perf_counter() - load_start
    peak_rss = max(peak_rss, current_rss_mb())

    page_texts: list[str] = []
    page_latencies: list[float] = []
    for page in iter_pdf_pages(pdf_path, scale=cfg.scale, max_edge=cfg.max_edge):
        page_start = time.perf_counter()
        prediction = engine.predict_image(
            _to_bgr_array(page.image),
            page_id=f"{pdf_path.stem}_p{page.page_index + 1}",
            include_furniture=cfg.include_furniture,
        )
        page_latencies.append(time.perf_counter() - page_start)
        peak_rss = max(peak_rss, current_rss_mb())
        page_texts.append(str(prediction["markdown"]).strip())

    total_seconds = time.perf_counter() - total_start
    markdown = "\n\n---\n\n".join(page_texts).strip()
    if markdown:
        markdown += "\n"

    return RunResult(
        pipeline="pleias",
        source_pdf=pdf_path,
        markdown=markdown,
        page_count=len(page_texts),
        load_seconds=load_seconds,
        page_latencies_s=page_latencies,
        total_seconds=total_seconds,
        peak_rss_mb=peak_rss,
    )
