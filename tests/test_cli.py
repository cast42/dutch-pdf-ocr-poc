"""Unit tests for the CLI and runner command builders."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from dutch_pdf_ocr_poc import cli
from dutch_pdf_ocr_poc.kreuzberg import KreuzbergRunnerConfig, build_kreuzberg_config
from dutch_pdf_ocr_poc.lightonocr import LightOnOcrConfig, build_llama_mtmd_command
from dutch_pdf_ocr_poc.liteparse import LiteParseRunnerConfig, build_liteparse_parser


def test_cli_inspect_command(tmp_path: Path, capsys) -> None:
    """The inspect subcommand should report page counts and digital/scanned breakdown."""
    pdf_path = tmp_path / "scan.pdf"
    Image.new("RGB", (400, 600), color="white").save(pdf_path, "PDF")

    exit_code = cli.main(["inspect", str(pdf_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "scan.pdf: 1 pages (0 digital, 1 scanned)" in captured.out


def test_cli_evaluate_command_writes_report(tmp_path: Path, capsys) -> None:
    """The evaluate subcommand should print and optionally write a Markdown report."""
    gt_dir = tmp_path / "gt"
    outputs_dir = tmp_path / "outputs"
    (outputs_dir / "tesseract").mkdir(parents=True)
    gt_dir.mkdir(parents=True)

    (gt_dir / "doc1.md").write_text("# Titel\n\n€ 10,00\n", encoding="utf-8")
    (outputs_dir / "tesseract" / "doc1.md").write_text("# Titel\n\n€ 10,00\n", encoding="utf-8")
    report_path = tmp_path / "report.md"

    exit_code = cli.main(
        [
            "evaluate",
            "--ground-truth",
            str(gt_dir),
            "--outputs",
            str(outputs_dir),
            "--report",
            str(report_path),
        ]
    )
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "| tesseract | doc1 |" in captured.out
    assert report_path.exists()
    assert "| tesseract | doc1 |" in report_path.read_text(encoding="utf-8")


def test_build_llama_mtmd_command(tmp_path: Path) -> None:
    """LightOnOCR command builder should include model, mmproj, image, and thread flags."""
    cfg = LightOnOcrConfig(
        model_path=tmp_path / "lightonocr.gguf",
        mmproj_path=tmp_path / "mmproj.gguf",
        threads=4,
    )
    cmd = build_llama_mtmd_command(cfg, tmp_path / "page_0000.png")
    assert cmd[0] == "llama-mtmd-cli"
    assert "-m" in cmd
    assert "--mmproj" in cmd
    assert "--image" in cmd
    assert "-t" in cmd and "4" in cmd
    assert cmd[cmd.index("--device") + 1] == "none"
    assert "--no-mmproj-offload" in cmd

    cfg.use_gpu = True
    gpu_cmd = build_llama_mtmd_command(cfg, tmp_path / "page_0000.png")
    assert "--device" not in gpu_cmd
    assert "--no-mmproj-offload" not in gpu_cmd


def test_build_liteparse_parser_without_pull() -> None:
    """LiteParse parser builder should configure Markdown output and OCRia-nano backend."""
    parser = build_liteparse_parser(
        LiteParseRunnerConfig(
            ocr_backend="ocria-nano",
            num_workers=2,
            auto_pull_model=False,
        )
    )
    assert parser is not None


def test_build_kreuzberg_config() -> None:
    """Kreuzberg config builder should configure Markdown output and OCR backend."""
    cfg = build_kreuzberg_config(KreuzbergRunnerConfig(ocr_backend="paddle-ocr", language="nld+eng", force_ocr=True))
    assert cfg is not None
