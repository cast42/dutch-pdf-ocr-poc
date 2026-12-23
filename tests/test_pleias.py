"""Unit tests for the Pleias-OCR runner, using a fake engine instead of the model."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from dutch_pdf_ocr_poc import cli, pleias


class FakeEngine:
    """Record the engine calls and return one predictable page of Markdown per image."""

    def __init__(self) -> None:
        """Start without recorded calls."""
        self.images: list[np.ndarray] = []
        self.furniture: list[bool] = []

    def predict_image(self, img: np.ndarray, page_id: str = "page", include_furniture: bool = False) -> dict[str, str]:
        """Return Markdown that names the page."""
        self.images.append(img)
        self.furniture.append(include_furniture)
        return {"markdown": f"# {page_id}\n"}


@pytest.fixture
def fake_engine(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SimpleNamespace:
    """Replace the download, the import and the ONNX sessions."""
    state = SimpleNamespace(engine=FakeEngine(), revision=None, kwargs=None)

    def fake_download(revision: str) -> Path:
        state.revision = revision
        return tmp_path / "model"

    def fake_class(bundle_dir: Path, **kwargs: object) -> FakeEngine:
        state.kwargs = {"bundle_dir": bundle_dir, **kwargs}
        return state.engine

    monkeypatch.setattr(pleias, "ensure_pleias_model", fake_download)
    monkeypatch.setattr(pleias, "import_pleias_package", lambda _: SimpleNamespace(PleiasOCR=fake_class))
    return state


@pytest.fixture
def two_page_pdf(tmp_path: Path) -> Path:
    """Create a two-page PDF whose pages are pure red."""
    path = tmp_path / "brief.pdf"
    page = Image.new("RGB", (300, 400), color=(255, 0, 0))
    page.save(path, "PDF", save_all=True, append_images=[page], quality=100)
    return path


def test_run_pleias_pdf_joins_pages_and_times_each(fake_engine: SimpleNamespace, two_page_pdf: Path) -> None:
    """The runner should join pages like Tesseract and report one real latency per page."""
    result = pleias.run_pleias_pdf(two_page_pdf, pleias.PleiasConfig(threads=3, max_edge=512, include_furniture=True))

    assert result.pipeline == "pleias"
    assert result.markdown == "# brief_p1\n\n---\n\n# brief_p2\n"
    assert result.page_count == 2
    assert len(result.page_latencies_s) == 2
    assert not result.latencies_averaged
    assert result.total_seconds >= result.load_seconds + sum(result.page_latencies_s)
    assert fake_engine.revision == pleias.PLEIAS_REVISION
    assert fake_engine.engine.furniture == [True, True]


def test_run_pleias_pdf_forces_cpu_and_passes_bgr(fake_engine: SimpleNamespace, two_page_pdf: Path) -> None:
    """The engine should run on CPU with the requested threads and receive BGR pixels."""
    pleias.run_pleias_pdf(two_page_pdf, pleias.PleiasConfig(threads=3, max_edge=512))

    assert fake_engine.kwargs["device"] == "cpu"
    assert fake_engine.kwargs["threads"] == 3
    image = fake_engine.engine.images[0]
    assert image.dtype == np.uint8
    assert max(image.shape[:2]) <= 513
    blue, _, red = image[10, 10]
    assert red > 200 and blue < 50


def test_resolve_threads(monkeypatch: pytest.MonkeyPatch) -> None:
    """Threads should come from the config, then OMP_NUM_THREADS, then default to 4."""
    monkeypatch.setenv("OMP_NUM_THREADS", "6")
    assert pleias._resolve_threads(2) == 2
    assert pleias._resolve_threads(None) == 6
    monkeypatch.delenv("OMP_NUM_THREADS")
    assert pleias._resolve_threads(None) == 4


def test_unpinned_revision_is_rejected() -> None:
    """Branch names and short hashes must not be used to load remote code."""
    for revision in ("main", pleias.PLEIAS_REVISION[:12]):
        with pytest.raises(ValueError, match="full 40-character commit SHA"):
            pleias.ensure_pleias_model(revision)


def test_cli_pleias_command(fake_engine: SimpleNamespace, two_page_pdf: Path, tmp_path: Path, capsys) -> None:
    """The pleias subcommand should write Markdown and metrics and pass its options on."""
    output_dir = tmp_path / "out"
    args = ["pleias", str(two_page_pdf), "--output-dir", str(output_dir), "--threads", "2", "--include-furniture"]

    assert cli.main(args) == 0
    assert "[pleias] brief.pdf" in capsys.readouterr().out
    assert (output_dir / "brief.md").read_text(encoding="utf-8").startswith("# brief_p1")
    metrics = json.loads((output_dir / "brief.metrics.json").read_text(encoding="utf-8"))
    assert metrics["pipeline"] == "pleias"
    assert len(metrics["page_latencies_s"]) == 2
    assert fake_engine.kwargs["threads"] == 2
    assert fake_engine.engine.furniture == [True, True]


def test_cli_pleias_default_output_dir() -> None:
    """The default output directory should match the other pipelines."""
    args = cli.build_parser().parse_args(["pleias", "data/input_pdfs"])
    assert args.output_dir == Path("outputs/pleias")
    assert args.revision == pleias.PLEIAS_REVISION
