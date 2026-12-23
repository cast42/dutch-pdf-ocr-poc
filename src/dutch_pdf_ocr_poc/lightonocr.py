"""Track B runner for LightOnOCR-3-0.8B via llama.cpp (llama-mtmd-cli), on CPU unless a GPU is requested."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from dutch_pdf_ocr_poc.evaluate import RunResult, current_rss_mb
from dutch_pdf_ocr_poc.pdf_loader import iter_pdf_pages

DEFAULT_PROMPT = (
    "Transcribe this Dutch document page accurately into clean GitHub-Flavored Markdown. "
    "Preserve Dutch diacritics, headings, bullet lists, currency symbols, decimal commas, "
    "and tables without summarizing or translating."
)


@dataclass(slots=True)
class LightOnOcrConfig:
    """Configuration for running LightOnOCR-3-0.8B with llama-mtmd-cli."""

    model_path: Path
    mmproj_path: Path
    cli_binary: str = "llama-mtmd-cli"
    scale: float = 2.5
    max_edge: int = 1540
    threads: int | None = None
    max_tokens: int = 2048
    prompt: str = DEFAULT_PROMPT
    use_gpu: bool = False
    extra_args: list[str] = field(default_factory=list)


def build_llama_mtmd_command(config: LightOnOcrConfig, image_path: Path) -> list[str]:
    """Build the llama-mtmd-cli command line for a single rendered page image."""
    threads = config.threads
    if threads is None:
        env_threads = os.environ.get("OMP_NUM_THREADS")
        if env_threads and env_threads.isdigit():
            threads = int(env_threads)

    cmd = [
        config.cli_binary,
        "-m",
        str(config.model_path),
        "--mmproj",
        str(config.mmproj_path),
        "--image",
        str(image_path),
        "-p",
        config.prompt,
        "-n",
        str(config.max_tokens),
        "--temp",
        "0.0",
    ]
    if not config.use_gpu:
        # llama.cpp offloads to a GPU by default, which would break the CPU-only comparison.
        cmd.extend(["--device", "none", "--no-mmproj-offload"])
    if threads is not None and threads > 0:
        cmd.extend(["-t", str(threads)])
    cmd.extend(config.extra_args)
    return cmd


def run_lightonocr_pdf(pdf_path: Path, config: LightOnOcrConfig) -> RunResult:
    """Convert a PDF to Markdown page-by-page using LightOnOCR-3-0.8B via llama-mtmd-cli."""
    if shutil.which(config.cli_binary) is None:
        raise RuntimeError(
            f"CLI binary '{config.cli_binary}' not found on PATH. "
            "Install llama.cpp (`brew install llama.cpp` or build llama-mtmd-cli) first."
        )
    if not config.model_path.exists():
        raise FileNotFoundError(f"GGUF model file not found: {config.model_path}")
    if not config.mmproj_path.exists():
        raise FileNotFoundError(f"Multimodal projector file not found: {config.mmproj_path}")

    total_start = time.perf_counter()
    peak_rss = current_rss_mb()
    page_outputs: list[str] = []
    page_latencies: list[float] = []

    with tempfile.TemporaryDirectory(prefix="lightonocr_") as temp_dir:
        temp_root = Path(temp_dir)
        for page in iter_pdf_pages(pdf_path, scale=config.scale, max_edge=config.max_edge):
            image_path = temp_root / f"page_{page.page_index:04d}.png"
            page.image.save(image_path, format="PNG")
            cmd = build_llama_mtmd_command(config=config, image_path=image_path)

            page_start = time.perf_counter()
            completed = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
            )
            page_latencies.append(time.perf_counter() - page_start)
            peak_rss = max(peak_rss, current_rss_mb())
            page_outputs.append(completed.stdout.strip())

    total_seconds = time.perf_counter() - total_start
    markdown = "\n\n---\n\n".join(page_outputs).strip()
    if markdown:
        markdown += "\n"

    return RunResult(
        pipeline="lightonocr",
        source_pdf=pdf_path,
        markdown=markdown,
        page_count=len(page_outputs),
        load_seconds=0.0,
        page_latencies_s=page_latencies,
        total_seconds=total_seconds,
        peak_rss_mb=peak_rss,
    )
