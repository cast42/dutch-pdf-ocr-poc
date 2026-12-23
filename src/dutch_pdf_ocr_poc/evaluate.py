"""Evaluation metrics, resource profiling helpers, and Markdown comparison reports."""

from __future__ import annotations

import html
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

HTML_COMMENT_PATTERN = re.compile(r"<!--.*?-->", re.DOTALL)
HTML_TAG_PATTERN = re.compile(r"</?[a-z][^<>]*>", re.IGNORECASE)
HTML_BREAKING_TAG_PATTERN = re.compile(
    r"</?(?:table|thead|tbody|tfoot|tr|td|th|br|p|div|li|ul|ol|h[1-6])\b[^<>]*>", re.IGNORECASE
)
MD_IMAGE_PATTERN = re.compile(r"!\[[^\]]*\]\([^)]*\)")
MD_LINK_PATTERN = re.compile(r"\[([^\]]*)\]\([^)\s]*\)")
MD_RULE_PATTERN = re.compile(r"(?m)^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
MD_FENCE_PATTERN = re.compile(r"(?m)^\s*```.*$")
MD_TABLE_DELIMITER_PATTERN = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")
MD_QUOTE_PATTERN = re.compile(r"(?m)^[ \t]*(?:>(?:[ \t]+|$))+")
MD_BULLET_PATTERN = re.compile(r"(?m)^[ \t]*[-*+•●○◦▪■‣][ \t]+")
MD_HEADING_MARKER_PATTERN = re.compile(r"(?m)^[ \t]*#{1,6}[ \t]+")
MD_EMPHASIS_PATTERN = re.compile(r"(?<![\w\\])(\*{1,3}|_{1,3}|~~|`)(?=\S)(.+?)(?<=[^\s\\])\1(?!\w)")
MD_ESCAPE_PATTERN = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|<>~$])")
UNESCAPED_PIPE_PATTERN = re.compile(r"(?<!\\)\|")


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
    latencies_averaged: bool = False
    page_routes: list[dict[str, object]] | None = None

    def metrics_dict(self) -> dict[str, object]:
        """Serialize runtime metrics to a JSON-compatible dictionary."""
        metrics: dict[str, object] = {
            "pipeline": self.pipeline,
            "source_pdf": str(self.source_pdf),
            "page_count": self.page_count,
            "load_seconds": round(self.load_seconds, 4),
            "page_latencies_s": [round(value, 4) for value in self.page_latencies_s],
            "total_seconds": round(self.total_seconds, 4),
            "peak_rss_mb": round(self.peak_rss_mb, 2),
            "latencies_averaged": self.latencies_averaged,
        }
        if self.page_routes is not None:
            metrics["page_routes"] = self.page_routes
        return metrics


@dataclass(slots=True)
class EvaluationResult:
    """Accuracy, structural fidelity, and performance metrics for one document."""

    pipeline: str
    document: str
    cer: float
    wer: float
    text_cer: float
    text_wer: float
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
    latencies_averaged: bool = False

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


def _flatten_pipe_tables(text: str) -> str:
    """Replace Markdown pipe tables with their cell text, one row per line."""
    lines = text.split("\n")
    in_table = [False] * len(lines)
    for index, line in enumerate(lines):
        if "|" not in line or not MD_TABLE_DELIMITER_PATTERN.match(line):
            continue
        in_table[index] = True
        if index > 0 and "|" in lines[index - 1]:
            in_table[index - 1] = True
        for row_index in range(index + 1, len(lines)):
            if "|" not in lines[row_index]:
                break
            in_table[row_index] = True

    flattened: list[str] = []
    for line, is_table_line in zip(lines, in_table, strict=True):
        if not is_table_line:
            flattened.append(line)
        elif not MD_TABLE_DELIMITER_PATTERN.match(line):
            flattened.append(" ".join(cell.strip() for cell in UNESCAPED_PIPE_PATTERN.split(line)).strip())
    return "\n".join(flattened)


def normalize_plain_text(markdown: str) -> str:
    """Reduce Markdown to its visible text for layout-independent CER/WER.

    Removes Markdown markers, page separators and image placeholders, and reduces HTML and pipe
    tables to their cell text in reading order. Case, punctuation, diacritics and numbers
    (including the numbers of ordered lists) are kept.
    """
    text = HTML_COMMENT_PATTERN.sub(" ", markdown)
    text = MD_IMAGE_PATTERN.sub(" ", text)
    text = MD_FENCE_PATTERN.sub("", text)
    text = _flatten_pipe_tables(text)
    text = MD_RULE_PATTERN.sub("", text)
    text = HTML_BREAKING_TAG_PATTERN.sub(" ", text)
    text = HTML_TAG_PATTERN.sub("", text)
    text = MD_LINK_PATTERN.sub(r"\1", text)
    text = MD_QUOTE_PATTERN.sub("", text)
    text = MD_BULLET_PATTERN.sub("", text)
    text = MD_HEADING_MARKER_PATTERN.sub("", text)
    previous = None
    while previous != text:
        previous = text
        text = MD_EMPHASIS_PATTERN.sub(r"\2", text)
    text = MD_ESCAPE_PATTERN.sub(r"\1", text)
    return normalize_whitespace(html.unescape(text))


def compute_text_cer_wer(reference: str, hypothesis: str) -> tuple[float, float]:
    """Compute CER and WER on visible text, ignoring Markdown and table syntax."""
    return compute_cer_wer(normalize_plain_text(reference), normalize_plain_text(hypothesis))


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
    text_cer, text_wer = compute_text_cer_wer(reference_md, hypothesis_md)
    diacritic_recall, euro_preserved, dutch_decimal_recall = compute_dutch_checks(reference_md, hypothesis_md)
    heading_count, list_item_count, table_block_count = compute_structure_counts(hypothesis_md)

    load_seconds = 0.0
    peak_rss_mb = 0.0
    page_latencies: list[float] = []
    latencies_averaged = False
    if metrics:
        latencies_averaged = metrics.get("latencies_averaged") is True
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
        text_cer=text_cer,
        text_wer=text_wer,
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
        latencies_averaged=latencies_averaged,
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
    """Format evaluation results as a GitHub-Flavored Markdown comparison table.

    P95 is shown as ``n/a`` for pipelines that only report one averaged latency per document.
    """
    header = (
        "| Pipeline | Document | CER | WER | Text CER | Text WER | Diacritics | € | Decimals | "
        "Headings | Lists | Tables | Load (s) | Med (s/p) | P95 (s/p) | Peak RSS (MB) |"
    )
    divider = "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    rows = [header, divider]
    for item in results:
        euro_flag = "yes" if item.euro_preserved else "no"
        p95 = "n/a" if item.latencies_averaged else f"{item.p95_latency_s:.2f}"
        rows.append(
            f"| {item.pipeline} | {item.document} | {item.cer:.3f} | {item.wer:.3f} | "
            f"{item.text_cer:.3f} | {item.text_wer:.3f} | "
            f"{item.diacritic_recall:.1%} | {euro_flag} | {item.dutch_decimal_recall:.1%} | "
            f"{item.heading_count} | {item.list_item_count} | {item.table_block_count} | "
            f"{item.load_seconds:.2f} | {item.median_latency_s:.2f} | {p95} | "
            f"{item.peak_rss_mb:.1f} |"
        )
    return "\n".join(rows) + "\n"
