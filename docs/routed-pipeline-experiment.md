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

Everything below was written after the runs.

## Verdict

**Routing meets all three rules on the native PDFs, but the gain is small and the router is not reliable enough yet.** It saves about 10% of the time, with the same number of correct table cells and a slightly lower text WER. However, pdf-inspector called three of the ten pages simple, and two of those have two columns. On those two pages the text of both columns is mixed together.

On the raster PDFs every page goes to Docling. The output is identical to Docling alone and there is no time gain.

| Rule | Native | Met | Raster | Met |
| :--- | :--- | :---: | :--- | :---: |
| Text WER at most 0.02 above Docling | B3W 0.291 vs. 0.357, SportKompas 0.127 vs. 0.134 | yes | identical | yes |
| No fewer correct table cells | 244 vs. 244 of 245 | yes | 244 vs. 244 of 245 | yes |
| Lower total time, both PDFs | 8.12 s vs. 9.05 s | yes | 16.56 s vs. 16.41 s | no |

## Results

Total is the time per document, including model loading.

| Condition | Pipeline | PDF | Text WER | Text CER | WER | CER | Diacritics | Total (s) | Total (s/page) |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | pdf-inspector | B3W | 0.538 | 0.445 | 0.573 | 0.460 | 100% | 0.01 | 0.01 |
| Native | pdf-inspector | SportKompas | 0.161 | 0.169 | 0.466 | 0.250 | 80% | 0.14 | 0.02 |
| Native | docling | B3W | 0.357 | 0.283 | 0.382 | 0.297 | 100% | 3.98 | 1.99 |
| Native | docling | SportKompas | 0.134 | 0.155 | 0.186 | 0.217 | 80% | 5.07 | 0.63 |
| Native | routed | B3W | 0.291 | 0.246 | 0.329 | 0.262 | 100% | 3.62 | 1.81 |
| Native | routed | SportKompas | 0.127 | 0.145 | 0.179 | 0.206 | 80% | 4.49 | 0.56 |
| Raster | docling | B3W | 0.319 | 0.278 | 0.342 | 0.293 | 100% | 6.32 | 3.16 |
| Raster | docling | SportKompas | 0.134 | 0.135 | 0.184 | 0.185 | 80% | 10.22 | 1.28 |
| Raster | routed | B3W | 0.319 | 0.278 | 0.342 | 0.293 | 100% | 6.29 | 3.14 |
| Raster | routed | SportKompas | 0.134 | 0.135 | 0.184 | 0.185 | 80% | 10.28 | 1.28 |

Correct SportKompas table cells on the native PDF: pdf-inspector alone 105 of 245, Docling alone 244, routed 244. pdf-inspector gets Table 1 right (71 of 71) but only 17 of 87 in Tables 2 and 3, which is what the shared year headers alone give.

## Which page took which route

Native PDFs. The text WER columns compare both tools on each page separately, with Docling converting one page at a time. They were calculated after the routes were fixed.

| Page | Flags from pdf-inspector | Route | pdf-inspector | Docling | Flags correct? |
| :--- | :--- | :--- | ---: | ---: | :--- |
| B3W 1 | tables, columns | complex | 0.558 | 0.063 | not checked |
| B3W 2 | none | **simple** | 0.540 | 0.677 | no: two columns and a flowchart |
| SportKompas 1 | columns | complex | 0.017 | 0.017 | not checked |
| SportKompas 2 | tables, columns | complex | 0.452 | 0.115 | not checked |
| SportKompas 3 | tables, columns | complex | 0.253 | 0.262 | not checked |
| SportKompas 4 | tables | complex | 0.049 | 0.164 | not checked |
| SportKompas 5 | tables | complex | 0.200 | 0.000 | not checked |
| SportKompas 6 | columns | complex | 0.025 | 0.000 | not checked |
| SportKompas 7 | none | **simple** | 0.015 | 0.000 | yes: running text |
| SportKompas 8 | none | **simple** | 0.400 | 0.725 | no: the colophon has two columns |

On the raster PDFs, pdf-inspector flagged all ten pages as `scanned`.

### The better text WER is misleading

The router's lower text WER comes from B3W 2 and SportKompas 8, the two pages that should have gone to Docling. pdf-inspector scores better there, but its text is harder to use:

- **B3W 2, pdf-inspector:** `Ruimtelijke concentratie van de bandensporen Weinig invloed op ondergrondverdichting (dieper hogere grasopbrengst dan 20 cm)`. This mixes two sentences from different columns. Two headings are also joined: `5. Gebruik vaste rijpaden 6. Beweid minder intensief`.
- **B3W 2, Docling:** the sentences and lists are intact. It reads the full left column before the right one, while the ground truth goes section by section, and it leaves out the flowchart. Both cost a lot of text WER.
- **SportKompas 8, pdf-inspector:** the editors and the publisher are merged into one line.

On SportKompas 7, the one page that is really simple, pdf-inspector is nearly perfect. It only inserts the words of the vertical `KENNISPLATFORM SPORT VLAANDEREN` label between the lines, as three headings.

## Where the time goes

The router loads the Docling models as soon as one page needs them. On B3W, the first document in the process, that took about 2.7 of the 3.6 seconds. Skipping one page therefore saves only 0.4 seconds there. On SportKompas, skipping two of the eight pages saves 0.6 seconds.

The large gain only comes when a whole document is simple, because Docling is then never loaded. pdf-inspector needs about 0.02 seconds per page. Neither test PDF is such a document, so this experiment does not measure that gain.

## Setup

Same machine, package versions, thread settings and text normalization as the [Pleias-OCR experiment](pleias-ocr-experiment.md#setup). Docling and pdf-inspector alone were run again in the same session, and their Markdown scores match the earlier report.

- Each pipeline had one warm-up run and three measured runs, one pipeline at a time, each in a new process that handled both PDFs. All runs of a pipeline gave identical Markdown.
- Docling's native time varied too much in those three runs (9.2 to 12.1 seconds for both PDFs). The native Docling and routed times above therefore come from six extra pairs in alternating order. The router was faster in all six, by 0.7 to 1.1 seconds. The original three runs also favour the router: 8.2 against 11.1 seconds.
- The router reports model loading as load time, while the Docling runner counts most of it as conversion. Compare only the totals.
- Both runners load the Docling models again for each document. A service that keeps them in memory would be faster in both cases.

## Limitations

- Ten pages from two layout-heavy PDFs, with only one truly simple page. That says little about ordinary letters or reports.
- The flags were checked against the page image only for the three pages routed as simple.
- The raster PDFs are clean renders, not real scans.
- Pleias-OCR for scanned prose was left out of the route.

## Next step

The router was then tested on [20 PDFs from the Flemish Parliament](parliament-router-test.md), which have many simple pages but no columns. A [test on 15 difficult PDFs with columns](column-router-test.md) then showed that it misses many of them in Dutch factsheets. An extra column check could be added, but it should be designed and tested on other pages than these ten.
