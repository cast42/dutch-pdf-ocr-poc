# Routing between pdf-inspector and Docling

Experiment of 23 December 2026. Question: does it pay off to start with pdf-inspector on every page, keep its text for simple pages, and send all other pages to Docling?

## Rules fixed in advance

This section was committed before the router was run on the test pages. The scores of pdf-inspector alone and Docling alone on whole documents were already known from the [Pleias-OCR experiment](pleias-ocr-experiment.md). pdf-inspector's per-page flags had not been looked at.

### Route per page

The checks run in this order, on what `pdf_inspector.extract_pages_markdown` reports. There are no thresholds of our own.

| Order | Condition | Route |
| ---: | :--- | :--- |
| 1 | The page is flagged as needing OCR, or its Markdown is empty | `scanned`: Docling with full-page OCR |
| 2 | The page is in `pages_with_tables` or `pages_with_columns` | `complex`: Docling with default settings |
| 3 | Anything else | `simple`: keep the pdf-inspector Markdown |

Consecutive pages with the same Docling route are converted in one call, so Docling keeps its context across pages. If every page goes to Docling, the output should therefore equal Docling alone.

### When routing is worth it

Routing is compared with Docling alone, on both PDFs and separately for the native and raster versions. All three must hold:

1. Text WER is at most 0.02 higher than Docling alone on each PDF.
2. No fewer correct SportKompas table cells than Docling alone.
3. Lower total time over both PDFs, including model loading and the pdf-inspector pass.

The rule for a simple page is not changed after scoring, whatever the outcome.
