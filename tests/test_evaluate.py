"""Unit tests for Dutch OCR evaluation metrics and comparison reports."""

from __future__ import annotations

import json
from pathlib import Path

from dutch_pdf_ocr_poc.evaluate import (
    compute_cer_wer,
    compute_dutch_checks,
    compute_structure_counts,
    evaluate_directory,
    evaluate_markdown,
    format_comparison_table,
)


def test_compute_cer_wer_normalizes_whitespace() -> None:
    """Whitespace differences should not penalize CER or WER."""
    cer, wer = compute_cer_wer("Factuur  nummer 123\nTotaal: € 1.250,00", "Factuur nummer 123 Totaal: € 1.250,00")
    assert cer == 0.0
    assert wer == 0.0


def test_dutch_checks_diacritics_currency_and_decimals() -> None:
    """Dutch checks should verify diacritics, euro sign, and decimal commas."""
    reference = "Financiële overzichten: € 1.250,00 en € 42,50 voor cliënten."
    hypothesis = "Financiële overzichten: € 1.250,00 en € 42,50 voor clienten."
    diacritic_recall, euro_preserved, decimal_recall = compute_dutch_checks(reference, hypothesis)

    assert diacritic_recall == 0.5
    assert euro_preserved is True
    assert decimal_recall == 1.0


def test_structure_counts() -> None:
    """Structure counter should detect headings, list items, and Markdown/HTML tables."""
    markdown = (
        "# Jaarverslag\n\n"
        "## Samenvatting\n\n"
        "- Post A\n"
        "- Post B\n\n"
        "| Omschrijving | Bedrag |\n"
        "| --- | ---: |\n"
        "| Omzet | € 1.250,00 |\n"
    )
    headings, lists, tables = compute_structure_counts(markdown)
    assert (headings, lists, tables) == (2, 2, 1)


def test_evaluate_directory_and_format_table(tmp_path: Path) -> None:
    """Directory evaluation should pair pipeline outputs with ground truth and metrics JSON."""
    gt_dir = tmp_path / "ground_truth_md"
    out_dir = tmp_path / "outputs" / "docling"
    gt_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)

    sample_md = "# Factuur\n\nTotaal: € 1.250,00\n"
    (gt_dir / "factuur.md").write_text(sample_md, encoding="utf-8")
    (out_dir / "factuur.md").write_text(sample_md, encoding="utf-8")
    (out_dir / "factuur.metrics.json").write_text(
        json.dumps({"load_seconds": 1.2, "page_latencies_s": [0.8, 1.0], "peak_rss_mb": 420.5}),
        encoding="utf-8",
    )

    results = evaluate_directory(ground_truth_dir=gt_dir, outputs_dir=tmp_path / "outputs")
    assert len(results) == 1
    assert results[0].pipeline == "docling"
    assert results[0].cer == 0.0
    assert results[0].peak_rss_mb == 420.5

    table = format_comparison_table(results)
    assert "| docling | factuur | 0.000 | 0.000 |" in table


def test_evaluate_markdown_without_metrics() -> None:
    """Evaluation should default runtime fields to zero when metrics JSON is omitted."""
    result = evaluate_markdown("tesseract", "brief", "Geachte heer", "Geachte heer")
    assert result.cer == 0.0
    assert result.load_seconds == 0.0
    assert result.median_latency_s == 0.0
