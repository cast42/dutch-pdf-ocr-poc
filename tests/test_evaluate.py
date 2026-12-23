"""Unit tests for Dutch OCR evaluation metrics and comparison reports."""

from __future__ import annotations

import json
from pathlib import Path

from dutch_pdf_ocr_poc.evaluate import (
    compute_cer_wer,
    compute_dutch_checks,
    compute_structure_counts,
    compute_text_cer_wer,
    evaluate_directory,
    evaluate_markdown,
    format_comparison_table,
    normalize_plain_text,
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


def test_text_metrics_treat_html_and_pipe_tables_as_equal() -> None:
    """An HTML table and an equivalent pipe table should score zero, but keep differing in raw CER."""
    pipe = (
        "| Provincie | 2017 | Totaal |\n"
        "| :--- | ---: | ---: |\n"
        "| Antwerpen | | 9.859 |\n"
        "| **West-Vlaanderen** | <5 | 9435 |\n"
    )
    html_table = (
        "<table><thead><tr><th>Provincie</th><th>2017</th><th>Totaal</th></tr></thead>"
        "<tbody><tr><td>Antwerpen</td><td></td><td>9.859</td></tr>"
        '<tr><td rowspan="1">West-Vlaanderen</td><td>&lt;5</td><td>9435</td></tr></tbody></table>'
    )
    assert compute_text_cer_wer(pipe, html_table) == (0.0, 0.0)
    assert compute_cer_wer(pipe, html_table)[0] > 0.0


def test_text_metrics_ignore_markdown_markers() -> None:
    """Headings, lists, quotes, emphasis, links, images and page rules should not be scored."""
    marked = (
        "# Titel\n\n> **Let op:** zie [de site](https://example.org)\n\n<!-- image -->\n\n---\n\n"
        "- *eerste* punt\n  - tweede\n\n![](img.png)\n\n1. Rope skipping\n"
    )
    assert normalize_plain_text(marked) == "Titel Let op: zie de site eerste punt tweede 1. Rope skipping"


def test_text_metrics_keep_case_punctuation_diacritics_and_numbers() -> None:
    """Visible differences should still count as errors."""
    text = "Coördinatie: € 1.250,50 (>10 cm), 10-30% en <5 à 7."
    assert normalize_plain_text(text) == text
    for changed in ("coördinatie", "Coordinatie"):
        assert compute_text_cer_wer(text, text.replace("Coördinatie", changed))[0] > 0.0
    assert compute_text_cer_wer(text, text.replace("1.250,50", "1.250.50"))[0] > 0.0


def test_comparison_table_hides_p95_for_averaged_latencies() -> None:
    """Pipelines without real page latencies should not show a P95."""
    metrics: dict[str, object] = {"page_latencies_s": [0.5, 0.5], "latencies_averaged": True}
    averaged = evaluate_markdown("docling", "brief", "Tekst", "Tekst", metrics)
    measured = evaluate_markdown("tesseract", "brief", "Tekst", "Tekst", {"page_latencies_s": [0.5, 0.5]})

    table = format_comparison_table([averaged, measured])
    assert "| 0.50 | n/a |" in table
    assert "| 0.50 | 0.50 |" in table
    assert "Text CER | Text WER" in table
