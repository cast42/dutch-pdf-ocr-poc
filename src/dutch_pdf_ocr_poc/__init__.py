"""Dutch PDF-to-Markdown CPU proof of concept."""

from dutch_pdf_ocr_poc.evaluate import EvaluationResult, RunResult, evaluate_directory, evaluate_markdown
from dutch_pdf_ocr_poc.pdf_loader import PageInspection, PageRender, inspect_pdf, iter_pdf_pages

__all__ = [
    "EvaluationResult",
    "PageInspection",
    "PageRender",
    "RunResult",
    "evaluate_directory",
    "evaluate_markdown",
    "inspect_pdf",
    "iter_pdf_pages",
]
