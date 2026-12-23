# Pleias-OCR on CPU

Experiment of 23 December 2026, run again the same day after corrections to the ground truth. Question: should [Pleias-OCR](https://huggingface.co/PleIAs/Pleias-OCR) (base model, 28.3M parameters, MIT) replace LiteParse for OCR, or challenge Docling, on Dutch PDFs without a GPU?

## Verdict

**The current recommendation stands.** Pleias meets neither rule on the raster PDFs. It is fast and has the lowest text WER of all CPU pipelines on B3W, but on SportKompas it loses two of the three tables, drops section headings and mixes up columns. The corrected ground truth moves every text WER by less than 0.01 and does not change the outcome of any rule.

The rules were fixed before any Pleias output was scored:

| Rule | Requirement | B3W | SportKompas | Met |
| :--- | :--- | :--- | :--- | :---: |
| Replace LiteParse | Text WER lower than LiteParse on both PDFs | 0.135 vs. 0.309 | 0.281 vs. 0.095 | no |
| | Diacritic recall at least 99% | 100% | 80% | no |
| | Median time at most 0.5 s/page | 0.33 | 0.26 | yes |
| Challenge Docling | Text WER within 0.02 of Docling, or better, on both PDFs | 0.135 vs. 0.319 | 0.281 vs. 0.134 | no |
| | SportKompas table cells correct on manual inspection | not applicable | 94 of 245 cells | no |

Ten pages from two PDFs can't support a general claim about these tools. They only show how the tools behave on these two documents.

## Raster results

Every page is an image, so all pipelines read pixels. These are clean 200 DPI renders of the original PDFs, not real scans: they have no skew, noise or compression artifacts.

| Pipeline | PDF | Text WER | Text CER | WER | CER | Diacritics | Load (s) | Median (s/page) | P95 (s/page) | Total (s/page) | Peak RSS (MB) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| docling | B3W | 0.319 | 0.278 | 0.342 | 0.293 | 100% | 0.09 | 3.34 (avg) | n/a | 3.38 | 2471 |
| docling | SportKompas | 0.134 | 0.135 | 0.184 | 0.185 | 80% | 0.09 | 1.23 (avg) | n/a | 1.24 | 2771 |
| kreuzberg | B3W | 0.531 | 0.455 | 0.554 | 0.466 | 50% | 0.00 | 0.74 (avg) | n/a | 0.74 | 1360 |
| kreuzberg | SportKompas | 0.353 | 0.272 | 0.469 | 0.330 | 40% | 0.00 | 0.25 (avg) | n/a | 0.25 | 1358 |
| liteparse | B3W | 0.309 | 0.211 | 0.368 | 0.229 | 100% | 0.00 | 0.54 (avg) | n/a | 0.54 | 1407 |
| liteparse | SportKompas | 0.095 | 0.084 | 0.247 | 0.198 | 100% | 0.00 | 0.18 (avg) | n/a | 0.18 | 2007 |
| pleias | B3W | 0.135 | 0.103 | 0.213 | 0.132 | 100% | 0.09 | 0.33 | 0.35 | 0.39 | 1220 |
| pleias | SportKompas | 0.281 | 0.236 | 0.510 | 0.439 | 80% | 0.09 | 0.26 | 0.47 | 0.31 | 1374 |
| pleias-furniture | B3W | 0.135 | 0.103 | 0.213 | 0.132 | 100% | 0.09 | 0.33 | 0.35 | 0.39 | 1224 |
| pleias-furniture | SportKompas | 0.295 | 0.242 | 0.515 | 0.455 | 80% | 0.09 | 0.26 | 0.47 | 0.31 | 1373 |
| tesseract | B3W | 0.316 | 0.230 | 0.348 | 0.240 | 100% | 0.00 | 0.75 | 0.82 | 0.77 | 448 |
| tesseract | SportKompas | 0.331 | 0.287 | 0.491 | 0.354 | 80% | 0.00 | 0.53 | 0.76 | 0.56 | 478 |

pdf-inspector is skipped here because it only extracts native text.

## Native results

These are the original PDFs, which have a text layer. Docling, LiteParse, Kreuzberg and pdf-inspector can use it. Tesseract and Pleias only see pixels, so this table does not compare OCR quality.

| Pipeline | PDF | Text WER | Text CER | WER | CER | Diacritics | Load (s) | Median (s/page) | P95 (s/page) | Total (s/page) | Peak RSS (MB) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| docling | B3W | 0.357 | 0.283 | 0.382 | 0.297 | 100% | 0.09 | 1.89 (avg) | n/a | 1.94 | 1595 |
| docling | SportKompas | 0.134 | 0.155 | 0.186 | 0.217 | 80% | 0.09 | 0.63 (avg) | n/a | 0.64 | 3449 |
| kreuzberg | B3W | 0.507 | 0.396 | 0.537 | 0.413 | 100% | 0.00 | 0.03 (avg) | n/a | 0.03 | 395 |
| kreuzberg | SportKompas | 0.510 | 0.406 | 0.612 | 0.469 | 80% | 0.00 | 0.01 (avg) | n/a | 0.01 | 407 |
| liteparse | B3W | 0.278 | 0.231 | 0.367 | 0.298 | 100% | 0.00 | 0.18 (avg) | n/a | 0.18 | 630 |
| liteparse | SportKompas | 0.077 | 0.085 | 0.256 | 0.283 | 100% | 0.00 | 0.21 (avg) | n/a | 0.21 | 2685 |
| pdf-inspector | B3W | 0.538 | 0.445 | 0.573 | 0.460 | 100% | 0.00 | 0.01 (avg) | n/a | 0.01 | 394 |
| pdf-inspector | SportKompas | 0.161 | 0.169 | 0.466 | 0.250 | 80% | 0.00 | 0.02 (avg) | n/a | 0.02 | 402 |
| pleias | B3W | 0.446 | 0.348 | 0.469 | 0.385 | 100% | 0.09 | 0.33 | 0.35 | 0.40 | 1202 |
| pleias | SportKompas | 0.334 | 0.253 | 0.508 | 0.502 | 80% | 0.09 | 0.25 | 0.45 | 0.29 | 1339 |
| pleias-furniture | B3W | 0.446 | 0.355 | 0.465 | 0.395 | 100% | 0.09 | 0.33 | 0.35 | 0.40 | 1208 |
| pleias-furniture | SportKompas | 0.343 | 0.256 | 0.515 | 0.510 | 80% | 0.09 | 0.25 | 0.44 | 0.29 | 1337 |
| tesseract | B3W | 0.316 | 0.229 | 0.348 | 0.240 | 100% | 0.00 | 0.71 | 0.77 | 0.73 | 463 |
| tesseract | SportKompas | 0.324 | 0.280 | 0.484 | 0.349 | 80% | 0.00 | 0.49 | 0.67 | 0.49 | 469 |

How to read both tables:

- Text WER and text CER compare visible text only. WER and CER are the original metrics and also count Markdown and table syntax.
- `(avg)` marks pipelines that report one duration per document. Their value is a mean, and they have no real P95.
- Total includes model loading and page rendering, so it is the fairest speed comparison between pipelines.
- `pleias-furniture` keeps running headers, footers and page numbers.

## Pleias against Tesseract

**Added after the results were known.** The rules fixed in advance compare Pleias only with LiteParse and Docling. This comparison was not planned, so it does not change the verdict.

| Condition | PDF | Text WER Pleias | Text WER Tesseract | Total Pleias (s/page) | Total Tesseract (s/page) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Raster | B3W | 0.135 | 0.316 | 0.39 | 0.77 |
| Raster | SportKompas | 0.281 | 0.331 | 0.31 | 0.56 |
| Native | B3W | 0.446 | 0.316 | 0.40 | 0.73 |
| Native | SportKompas | 0.334 | 0.324 | 0.29 | 0.49 |

Pleias is about 1.7 to 2 times as fast in all four cases. On the raster PDFs it also has the lower text WER on both documents. That is not enough to recommend replacing Tesseract with it:

- **Pleias is less stable.** Both tools only read pixels, so native and raster should score nearly the same. Tesseract does: its text WER changes by less than 0.01. Pleias changes by 0.311 on B3W and 0.052 on SportKompas, and on the native PDFs it is behind Tesseract on both.
- **The original metrics are mixed.** On raster SportKompas, Pleias has a higher WER (0.510 against 0.491) and CER (0.439 against 0.354) than Tesseract. These metrics also count table and Markdown syntax.
- **LiteParse is the safer replacement.** It has a lower text WER than Tesseract and is faster on both PDFs in both conditions. On raster B3W the text WER margin is very small: 0.309 against 0.316. On the native PDFs, LiteParse can also use the text layer.

Pleias remains a promising alternative to Tesseract. A test on real scans, with more documents, would be needed to decide.

## LightOnOCR: GPU only

LightOnOCR is excluded as a candidate to replace Tesseract on CPU. Forced to CPU with 4 threads, it took 54 to 62 seconds per page, against 0.5 to 0.8 seconds for Tesseract. That comes from the first benchmark: the warm-up and one measured run over all ten native pages (576 and 588 seconds in total). The remaining CPU runs were stopped, so this is an indication and not a three-run median. LightOnOCR on CPU was not run again for the corrected ground truth.

The times below were measured on the M4 Pro GPU. **Do not compare them with the CPU tables.**

Native:

| Pipeline | PDF | Text WER | Text CER | WER | CER | Diacritics | Load (s) | Median (s/page) | P95 (s/page) | Total (s/page) | Peak RSS (MB) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| lightonocr-gpu | B3W | 0.123 | 0.118 | 0.155 | 0.195 | 100% | 0.00 | 6.44 | 7.24 | 6.49 | 414 |
| lightonocr-gpu | SportKompas | 0.407 | 0.383 | 0.601 | 0.674 | 80% | 0.00 | 4.25 | 12.50 | 6.03 | 410 |

Raster:

| Pipeline | PDF | Text WER | Text CER | WER | CER | Diacritics | Load (s) | Median (s/page) | P95 (s/page) | Total (s/page) | Peak RSS (MB) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| lightonocr-gpu | B3W | 0.125 | 0.118 | 0.157 | 0.195 | 100% | 0.00 | 6.34 | 7.10 | 6.36 | 414 |
| lightonocr-gpu | SportKompas | 0.406 | 0.383 | 0.600 | 0.480 | 80% | 0.00 | 4.03 | 7.85 | 4.37 | 383 |

Earlier LightOnOCR timings in this project also used the GPU, because `llama-mtmd-cli` offloads by default. The runner now forces CPU unless `--gpu` is passed.

## SportKompas tables

Non-empty cells that match the ground truth in the right row and column, on the raster PDFs:

| Pipeline | Table 1 | Table 2 | Table 3 | Total |
| :--- | ---: | ---: | ---: | ---: |
| docling | 71/71 | 86/87 | 87/87 | 244/245 |
| liteparse | 70/71 | 76/87 | 21/87 | 167/245 |
| pleias | 66/71 | 14/87 | 14/87 | 94/245 |

A comparison with the page images confirmed the Pleias result: Table 1 is nearly right, and Tables 2 and 3 are unusable. The three tables share their year headers, so even a comparison with the wrong table scores up to 17 of 87. The 14 matches are therefore no sign of correct content. The counts are also strict: one shifted column makes every cell in it count as wrong. That affects Table 3, where Pleias drops the first column.

## Ten informative Pleias errors

All from the raster run with default settings.

| # | Page | Type | Expected | Actual |
| ---: | :--- | :--- | :--- | :--- |
| 1 | SportKompas 2 | Diacritics | `Brussel en Wallonië` `490` (map label) | missing; the map becomes `9.6 35 12.9` |
| 2 | SportKompas 2 | Number | West-Vlaanderen 2018: `<5` | `45` |
| 3 | SportKompas 2 | Table cells | Limburg: `2540`, `1811` | `2540_`, `1811_` |
| 4 | SportKompas 3 | Table cells | Table 2 row labels `Antwerpen`, `Brussels Hoofdstedelijk gewest`, `Limburg` | one merged cell: `1EE11` |
| 5 | SportKompas 3 | Table cells | Table 3 has a `Provincie` column | the column is missing, so rows have no names |
| 6 | SportKompas 3 | Reading order | `Dat 2024 een topjaar betekende` | `Dat 2024 een Nemen we het aantal deelnemende scholen` |
| 7 | SportKompas 1 | Reading order | `I LIKE: Een digitale vragenlijst die peilt naar` | `vragenlijst die peilt naar … I LIKE: Een digitale` |
| 8 | SportKompas 2 and 3 | Missing heading | `2. Deelname aan SportKompas-sessies (2017-2024)` | dropped as a running header; kept with `include_furniture` |
| 9 | B3W 1 | Underlined text | `Verhoog`, `Lagedrukbanden`, `Terranimo-tool` | `Yerh0g`, `eukbanden`, `Ierrm_l` |
| 10 | B3W 2 | Flowchart | `> 70% ingezaaide plantensoorten of productieve grassoorten?` | `Pr bode dichtin planter luctiev-` |

The diacritics score needs context. SportKompas has only five diacritics in the ground truth, so a single miss gives 80%. Pleias, Docling and Tesseract all miss the same one, in the small map label. In running text, Pleias got every diacritic right. The first rule fails on text WER alone, so this does not decide the verdict.

Pleias is also sensitive to small pixel differences. On B3W its text WER is 0.446 on native renders and 0.135 on raster renders of the same pages, mainly because it orders the two columns differently.

Keeping page furniture does not help overall: raster SportKompas text WER rises from 0.281 to 0.295, although the lost headings come back.

## Ground-truth corrections

The first version of this report listed suspected errors in the ground truth. Lode corrected these by hand:

- SportKompas pages 4 and 5: the numbers `1.` to `7.` are gone from the two top-7 lists, because the pages show no numbers.
- SportKompas page 1: the dash in the title `Factsheet — SportKompas` is gone.
- B3W page 1: the dash in `B3W — Begeleidingsdienst` is gone.
- B3W page 2: the dash before `Rekening houden` is gone.

The full benchmark was run again after the first corrections, and SportKompas once more after the title was corrected. Every pipeline produced exactly the same Markdown each time, so the score changes below come only from the ground truth. The title alone changes text WER on SportKompas by less than 0.001. Text WER with the original and the current ground truth:

| Condition | Pipeline | B3W before | B3W after | Change | SportKompas before | SportKompas after | Change |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Raster | pleias | 0.138 | 0.135 | -0.0028 | 0.284 | 0.281 | -0.0026 |
| Raster | liteparse | 0.311 | 0.309 | -0.0023 | 0.104 | 0.095 | -0.0087 |
| Raster | docling | 0.321 | 0.319 | -0.0022 | 0.143 | 0.134 | -0.0090 |
| Raster | tesseract | 0.318 | 0.316 | -0.0022 | 0.333 | 0.331 | -0.0021 |
| Raster | kreuzberg | 0.533 | 0.531 | -0.0015 | 0.353 | 0.353 | -0.0005 |
| Raster | lightonocr-gpu | 0.128 | 0.125 | -0.0029 | 0.413 | 0.406 | -0.0062 |
| Native | pleias | 0.446 | 0.446 | -0.0002 | 0.333 | 0.334 | +0.0007 |
| Native | liteparse | 0.280 | 0.278 | -0.0024 | 0.083 | 0.077 | -0.0061 |
| Native | docling | 0.357 | 0.357 | -0.0005 | 0.143 | 0.134 | -0.0090 |
| Native | tesseract | 0.318 | 0.316 | -0.0022 | 0.328 | 0.324 | -0.0036 |
| Native | kreuzberg | 0.508 | 0.507 | -0.0016 | 0.513 | 0.510 | -0.0030 |
| Native | pdf-inspector | 0.539 | 0.538 | -0.0015 | 0.170 | 0.161 | -0.0087 |
| Native | lightonocr-gpu | 0.126 | 0.123 | -0.0029 | 0.413 | 0.407 | -0.0061 |

Almost every score improves slightly. Pleias on native SportKompas gets slightly worse. Diacritic recall and the table cell counts do not change.

One point was not changed and affects all pipelines alike: on B3W page 2, the flowchart is still written as a nested list, in an order that is an interpretation of the drawing.

## Setup

| Item | Value |
| :--- | :--- |
| Machine | Apple M4 Pro, 14 cores (10 performance), 24 GB RAM, on AC power |
| OS and Python | macOS 27.3 (26C62), Python 3.14.10 |
| Threads | 4, through runner options and `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `RAYON_NUM_THREADS` |
| Pleias-OCR | commit `62cdc1b3e666d80e03c27183315808670ab22a9c`, package version 2.1.1 |
| LightOnOCR | GGUF Q8_0 from commit `5901dcc106d24a337ec0762a072cd58b2c330fa6`, llama.cpp build 12977 |
| OCR engines | Tesseract 5.5.5 (`nld+eng`), RapidOCR 3.10.0, OCRia-nano 1.5.2 |
| Packages | docling 2.156.0, liteparse 2.26.0, kreuzberg 4.10.4, pdf-inspector 1.27.2, onnxruntime 1.32.0, pypdfium2 5.15.2, opencv-python-headless 5.1.0.95, numpy 2.5.5, pillow 13.0.0, torch 2.15.0, jiwer 4.0.0 |

The B3W results come from the second benchmark and the SportKompas results from the third, except the LightOnOCR CPU times, which come from the first. Docling, LiteParse, Kreuzberg and pdf-inspector processed both PDFs in one process in the third benchmark too, because they can load models with the first document and that would otherwise count towards SportKompas. Each pipeline had one warm-up run and three measured runs, one pipeline at a time. Timings are medians of the three runs, per page where real page latencies exist. Each run was a new process, and measured runs could not contact Hugging Face. All three runs gave identical Markdown for every pipeline.

Docling ran with `--force-ocr` on the raster PDFs. All other settings are the runners' defaults, and nothing was tuned on these pages.

The Pleias inference code comes from the model repository. It was read before use, and its first run was done with network access and new processes blocked. The package contains download helpers and calls to external tools, but none on the path used here.

## Text normalization

Text WER and CER apply the same steps to the ground truth and the output:

- Remove heading, list, quote, emphasis, link and code-fence markers, page separators, image placeholders and HTML tags.
- Treat a bullet character such as `•` at the start of a line as a list marker.
- Reduce HTML and pipe tables to their cell text, row by row.
- Keep case, punctuation, diacritics and numbers, including the numbers of ordered lists.

Text WER still depends on reading order, so a correct text in a different column order scores badly.

## Limitations

- Two born-digital PDFs with ten pages in total, and clean renders instead of scans.
- Thread counts are a request. Kreuzberg and pdf-inspector have no thread option in their runners.
- Median page times are not measured in the same way. Pleias and Tesseract exclude page rendering, while the averaged pipelines include it. Docling also loads its models during conversion, so its load time looks too low and its page time too high, mostly on the two-page B3W.
- Peak RSS only covers the Python process. It misses the memory of Tesseract and llama.cpp, which run as separate processes.
- The Mac was in normal use, with a load average between about 2 and 8 during the B3W measurements and between about 4 and 24 during the SportKompas measurements.
