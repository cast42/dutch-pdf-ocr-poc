"""Evaluation metrics, resource profiling helpers, and Markdown comparison reports."""

from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import median

import jiwer
import psutil

DUTCH_DIACRITICS: tuple[str, ...] = (
    "ë",
    "ï",
    "é",
    "è",
    "ê",
    "ü",
    "ö",
    "ä",
    "ĳ",
    "Ë",
    "Ï",
    "É",
    "È",
    "Ê",
    "Ü",
    "Ö",
    "Ä",
    "Ĳ",
)
DUTCH_DECIMAL_PATTERN = re.compile(r"\b\d{1,3}(?:\.\d{3})*,\d{2}\b|\b\d+,\d+\b")
HEADING_PATTERN = re.compile(r"(?m)^\s{0,3}#{1,6}\s+\S")
LIST_ITEM_PATTERN = re.compile(r"(?m)^\s*(?:[-*+]|\d+\.)\s+\S")
MD_TABLE_SEPARATOR_PATTERN = re.compile(r"(?m)^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")
HTML_TABLE_PATTERN = re.compile(r"<table\b", re.IGNORECASE)


@dataclass(slots=True)
class RunResult:
    """Output and runtime telemetry produced by a single PDF-to-Markdown run."""

    pipeline: str
    source_pdf: Path
    markdown: str
    page_count: int
    load_seconds: float
    page_latencies_s: list[float]
    total_seconds: float
    peak_rss_mb: float

    def metrics_dict(self) -> dict[str, object]:
        """Serialize runtime metrics to a JSON-compatible dictionary."""
        return {
            "pipeline": self.pipeline,
            "source_pdf": str(self.source_pdf),
            "page_count": self.page_count,
            "load_seconds": round(self.load_seconds, 4),
            "page_latencies_s": [round(value, 4) for value in self.page_latencies_s],
            "total_seconds": round(self.total_seconds, 4),
            "peak_rss_mb": round(self.peak_rss_mb, 2),
        }


@dataclass(slots=True)
class EvaluationResult:
    """Accuracy, structural fidelity, and performance metrics for one document."""

    pipeline: str
    document: str
    cer: float
    wer: float
    diacritic_recall: float
    euro_preserved: bool
    dutch_decimal_recall: float
    heading_count: int
    list_item_count: int
    table_block_count: int
    load_seconds: float
    median_latency_s: float
    p95_latency_s: float
    peak_rss_mb: float

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable dictionary of all evaluation metrics."""
        return asdict(self)


def current_rss_mb() -> float:
    """Return the current process resident set size (RSS) in MiB."""
    process = psutil.Process()
    return process.memory_info().rss / (1024 * 1024)


def normalize_whitespace(text: str) -> str:
    """Collapse runs of whitespace into single spaces for fair CER/WER comparison."""
    return " ".join(text.split())


def compute_cer_wer(reference: str, hypothesis: str) -> tuple[float, float]:
    """Compute whitespace-normalized Character Error Rate and Word Error Rate."""
    ref_norm = normalize_whitespace(reference)
    hyp_norm = normalize_whitespace(hypothesis)
    if not ref_norm:
        return (0.0, 0.0) if not hyp_norm else (1.0, 1.0)
    if not hyp_norm:
        return (1.0, 1.0)
    return float(jiwer.cer(ref_norm, hyp_norm)), float(jiwer.wer(ref_norm, hyp_norm))


def compute_dutch_checks(reference: str, hypothesis: str) -> tuple[float, bool, float]:
    """Evaluate Dutch diacritic recall, euro preservation, and decimal-comma recall."""
    ref_diacritics = sum(reference.count(ch) for ch in DUTCH_DIACRITICS)
    if ref_diacritics == 0:
        diacritic_recall = 1.0
    else:
        matched_diacritics = sum(min(reference.count(ch), hypothesis.count(ch)) for ch in DUTCH_DIACRITICS)
        diacritic_recall = matched_diacritics / ref_diacritics

    ref_euros = reference.count("€")
    euro_preserved = True if ref_euros == 0 else hypothesis.count("€") >= ref_euros

    ref_decimals = DUTCH_DECIMAL_PATTERN.findall(reference)
    if not ref_decimals:
        dutch_decimal_recall = 1.0
    else:
        hyp_decimals = DUTCH_DECIMAL_PATTERN.findall(hypothesis)
        remaining = list(hyp_decimals)
        matched = 0
        for value in ref_decimals:
            if value in remaining:
                remaining.remove(value)
                matched += 1
        dutch_decimal_recall = matched / len(ref_decimals)

    return diacritic_recall, euro_preserved, dutch_decimal_recall


def compute_structure_counts(markdown: str) -> tuple[int, int, int]:
    """Count Markdown headings, list items, and Markdown/HTML table blocks."""
    heading_count = len(HEADING_PATTERN.findall(markdown))
    list_item_count = len(LIST_ITEM_PATTERN.findall(markdown))
    table_block_count = len(MD_TABLE_SEPARATOR_PATTERN.findall(markdown)) + len(HTML_TABLE_PATTERN.findall(markdown))
    return heading_count, list_item_count, table_block_count


def percentile(values: list[float], pct: float) -> float:
    """Compute a linear-interpolated percentile (0-100) for a non-empty list."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (pct / 100.0) * (len(ordered) - 1)
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return ordered[lower]
    fraction = rank - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def evaluate_markdown(
    pipeline: str,
    document: str,
    reference_md: str,
    hypothesis_md: str,
    metrics: dict[str, object] | None = None,
) -> EvaluationResult:
    """Score a generated Markdown document against a reference Markdown file."""
    cer, wer = compute_cer_wer(reference_md, hypothesis_md)
    diacritic_recall, euro_preserved, dutch_decimal_recall = compute_dutch_checks(reference_md, hypothesis_md)
    heading_count, list_item_count, table_block_count = compute_structure_counts(hypothesis_md)

    load_seconds = 0.0
    peak_rss_mb = 0.0
    page_latencies: list[float] = []
    if metrics:
        raw_load = metrics.get("load_seconds", 0.0)
        raw_rss = metrics.get("peak_rss_mb", 0.0)
        raw_latencies = metrics.get("page_latencies_s", [])
        if isinstance(raw_load, (int, float)):
            load_seconds = float(raw_load)
        if isinstance(raw_rss, (int, float)):
            peak_rss_mb = float(raw_rss)
        if isinstance(raw_latencies, list):
            page_latencies = [float(item) for item in raw_latencies if isinstance(item, (int, float))]

    median_latency_s = float(median(page_latencies)) if page_latencies else 0.0
    p95_latency_s = percentile(page_latencies, 95.0)

    return EvaluationResult(
        pipeline=pipeline,
        document=document,
        cer=cer,
        wer=wer,
        diacritic_recall=diacritic_recall,
        euro_preserved=euro_preserved,
        dutch_decimal_recall=dutch_decimal_recall,
        heading_count=heading_count,
        list_item_count=list_item_count,
        table_block_count=table_block_count,
        load_seconds=load_seconds,
        median_latency_s=median_latency_s,
        p95_latency_s=p95_latency_s,
        peak_rss_mb=peak_rss_mb,
    )


def evaluate_directory(ground_truth_dir: Path, outputs_dir: Path) -> list[EvaluationResult]:
    """Evaluate all pipeline output Markdown files against matching ground truth files."""
    reference_files = {path.stem: path for path in sorted(ground_truth_dir.glob("*.md"))}
    results: list[EvaluationResult] = []
    if not outputs_dir.exists():
        return results

    for pipeline_dir in sorted(path for path in outputs_dir.iterdir() if path.is_dir()):
        pipeline = pipeline_dir.name
        for md_path in sorted(pipeline_dir.glob("*.md")):
            ref_path = reference_files.get(md_path.stem)
            if ref_path is None:
                continue
            metrics_path = md_path.with_suffix(".metrics.json")
            metrics: dict[str, object] | None = None
            if metrics_path.exists():
                loaded = json.loads(metrics_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    metrics = loaded
            results.append(
                evaluate_markdown(
                    pipeline=pipeline,
                    document=md_path.stem,
                    reference_md=ref_path.read_text(encoding="utf-8"),
                    hypothesis_md=md_path.read_text(encoding="utf-8"),
                    metrics=metrics,
                )
            )
    return results


def format_comparison_table(results: list[EvaluationResult]) -> str:
    """Format evaluation results as a GitHub-Flavored Markdown comparison table."""
    header = (
        "| Pipeline | Document | CER | WER | Diacritics | € | Decimals | "
        "Headings | Lists | Tables | Load (s) | Med (s/p) | P95 (s/p) | Peak RSS (MB) |"
    )
    divider = "| :--- | :--- | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    rows = [header, divider]
    for item in results:
        euro_flag = "yes" if item.euro_preserved else "no"
        rows.append(
            f"| {item.pipeline} | {item.document} | {item.cer:.3f} | {item.wer:.3f} | "
            f"{item.diacritic_recall:.1%} | {euro_flag} | {item.dutch_decimal_recall:.1%} | "
            f"{item.heading_count} | {item.list_item_count} | {item.table_block_count} | "
            f"{item.load_seconds:.2f} | {item.median_latency_s:.2f} | {item.p95_latency_s:.2f} | "
            f"{item.peak_rss_mb:.1f} |"
        )
    return "\n".join(rows) + "\n"
