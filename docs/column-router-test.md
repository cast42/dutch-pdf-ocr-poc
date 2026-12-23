# Router test on pages with columns

Third test of the [router](routed-pipeline-experiment.md). Question: how often does pdf-inspector miss columns, so that a complex page is wrongly kept as simple?

## Verdict

Written after the runs. **The router is not reliable for Dutch documents with columns.** On the Dutch factsheets it kept 5 of the 14 pages with columns or a table as simple. On the English documents it missed 1 of 25.

A missed page is not always unusable. On four of the six, text from different columns is mixed up. On one, a heading is separated from its text. One reads in the right order.

## Routes

| | Dutch | English |
| :--- | ---: | ---: |
| Pages with columns or a table | 14 | 25 |
| Of these, wrongly kept as simple | **5 (36%)** | **1 (4%)** |
| Columns flag set on pages with columns | 5 of 12 | 20 of 21 |
| Table flag set on pages with a table | 6 of 8 | 9 of 11 |
| Simple pages kept as simple | 2 of 2 | 6 of 6 |
| Borderline pages kept as simple | 2 of 5 | 4 of 6 |

Two Dutch pages with columns had no columns flag, but still went to Docling because of a table flag: page 1 of b3w-oc-gehalte and page 1 of b3w-stalmest.

### Missed pages

| PDF | Page | Label | Text from pdf-inspector |
| :--- | ---: | :--- | :--- |
| b3w-oc-gehalte | 2 | columns | Right order; list markers are lost |
| ilvo-diversipeul | 1 | columns | Columns mixed up |
| ilvo-voedselbos | 2 | columns | Columns mixed up |
| ilvo-voedselbos | 10 | columns, table | Columns mixed up, with table lines between sentences |
| ilvo-voedselbos | 11 | columns | Mostly right; the heading of the acknowledgements ends up in the source list |
| usgs-fs091 | 4 | columns | Columns mixed up |

On the four mixed-up pages, the first part of Docling's text (about 1,500 characters) is in a sensible order. The rest was not compared.

The two Dutch borderline pages that were kept as simple also have mixed-up text: page 1 of b3w-rijenbemesting and page 8 of ilvo-voedselbos, where chart labels run through the sentences. They do not count as missed under the definition below, so the 36% does not cover every damaged Dutch page.

### Flags per page

Pages listed under neither flag were kept as simple. No page was flagged as scanned.

| PDF | Pages | Columns flag | Table flag |
| :--- | ---: | :--- | :--- |
| b3w-oc-gehalte | 2 | none | 1 |
| b3w-rijenbemesting | 2 | 2 | none |
| b3w-stalmest | 2 | none | 1, 2 |
| b3w-stikstofstaal | 2 | 2 | 2 |
| ilvo-diversipeul | 2 | 2 | none |
| ilvo-voedselbos | 11 | 3 to 7 | 5, 6, 7, 9 |
| buletin-ieee | 2 | 1, 2 | 1, 2 |
| ctan-newspaper | 8 | 5 | 3 |
| eea-flyer | 2 | 2 | none |
| eprs-budget | 2 | 2 | 2 |
| eprs-us | 2 | none | none |
| escibench | 13 | 1 to 13 | 5, 7, 8, 9, 12, 13 |
| hofstra-trifold | 2 | 1, 2 | none |
| usgs-fs054 | 2 | 1, 2 | 1, 2 |
| usgs-fs091 | 4 | 1, 2, 3 | none |

## Time

Seconds for all PDFs in the group, including model loading.

| Group | Pipeline | Run 1 | Run 2 | Run 3 | Median |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Dutch, 21 pages | Docling alone | 42.6 | 23.9 | 27.6 | 27.6 |
| | Routed | 17.5 | 18.9 | 20.4 | 18.9 |
| English, 37 pages | Docling alone | 29.4 | 28.8 | 30.6 | 29.4 |
| | Routed | 25.2 | 25.2 | 29.1 | 25.2 |

The router was faster in every pair: by the medians, 31% on Dutch and 14% on English. The times vary a lot, and the first Dutch Docling run is an outlier. Part of the Dutch gain is not a real saving, because it comes from pages that should have gone to Docling.

## Limitations

- These are 15 difficult PDFs chosen by hand. The six Dutch ones come from two publishers, and four of the five Dutch misses are in two ILVO factsheets. The percentages are not estimates for other documents.
- Claude labelled the pages and judged the text. Nobody has checked either.
- Machine, versions and thread settings are those of the [first experiment](routed-pipeline-experiment.md#setup).

## Next step

For Dutch documents that may have columns, use Docling alone until an extra column check exists. Such a check should be designed and tested on other pages than these.

Two ready-made test suites could measure reading order on more pages: [OmniDocBench](https://github.com/opendatalab/OmniDocBench) has a reading-order label per text block, and [opendataloader-bench](https://github.com/opendataloader-project/opendataloader-bench) scores reading order directly. Their READMEs do not mention Dutch, and the misses here are mostly Dutch, so they would add to Dutch test pages but not replace them. [pdf-to-markdown-benchmark](https://github.com/pdfmarkdownapp/pdf-to-markdown-benchmark) has only five documents, too few for this question.

## Fixed in advance

Written before any of these PDFs went through pdf-inspector or the router.

- The routing rule is unchanged.
- **Documents:** 15 public PDFs from a list of multi-column examples chosen by hand. They are difficult on purpose, so the results are not an estimate for ordinary documents. Dutch and English are reported separately.
- **Left out:** the B3W and SportKompas PDFs on the list are the ones already used in this benchmark (identical files). The CDC report could not be downloaded (HTTP 403).
- **Labels:** Claude labelled every page from an image about 600 to 700 pixels wide, before looking at any flag.
    - *Columns:* two or more blocks of running text, a list or a text box next to each other on at least part of the page.
    - *Table:* rows and columns of values, with or without lines.
    - *Borderline:* only short pieces side by side, such as labels in a drawing, margin notes, captions, or text next to a picture. These are reported separately and not counted as missed.
    - *Simple:* anything else.
- **Missed page:** labelled columns or table, but routed as simple. Whether pdf-inspector sets the right flag is counted separately, because a page with only a table flag still goes to Docling.
- **Time:** the router against Docling alone, three pairs in alternating order.
- There is no ground truth, so no WER is reported.

## Documents and labels

**Dutch**

| PDF | Label per page |
| :--- | :--- |
| [b3w-oc-gehalte](<https://www.b3w.vlaanderen.be/files/Kennispunt/Bodemkwaliteit/Organische-stof/Infofiche_Hoe-verhoog-ik-het-OC-gehalte-in-de-bodem.pdf>) | 1 columns; 2 columns |
| [b3w-rijenbemesting](<https://www.b3w.vlaanderen.be/files/Kennispunt/Beredeneerd-bemesten/In-aardappelen/Infofiche-Rijenbemesting-in-aardappelen.pdf>) | 1 borderline; 2 borderline |
| [b3w-stalmest](<https://www.b3w.vlaanderen.be/kennispunt/stalmest-op-grasland/infofiche-stalmest-op-grasland>) | 1 columns, table; 2 borderline |
| [b3w-stikstofstaal](<https://www.b3w.vlaanderen.be/files/Kennispunt/Beredeneerd-bemesten/Effici%C3%ABntie-bemesting/Infofiche-staalnametijdstip_v2.pdf>) | 1 simple; 2 table |
| [ilvo-diversipeul](<https://ilvo.vlaanderen.be/uploads/documents/LLPlant/Factsheet-Diversipeul-printversie.pdf>) | 1 columns; 2 columns |
| [ilvo-voedselbos](<https://ilvo.vlaanderen.be/uploads/documents/Agroforestry/Factsheet-kosten-baten-analyse-voedselbos.pdf>) | 1 simple; 2 columns; 3 columns, table; 4 borderline; 5 columns, table; 6 columns, table; 7 columns, table; 8 borderline; 9 table; 10 columns, table; 11 columns |

Total: 6 columns, 6 columns and table, 2 table, 5 borderline, 2 simple (21 pages).

**English**

| PDF | Label per page |
| :--- | :--- |
| [buletin-ieee](<https://arhiva.upt.ro/img/files/buletin_stiintific/ciim/Instructions_for_Authors-buletin_CH.pdf>) | 1 columns, table; 2 columns |
| [ctan-newspaper](<https://mirrors.mit.edu/CTAN/macros/latex/contrib/newspaper/newspaper.pdf>) | 1 simple; 2 simple; 3 table; 4 simple; 5 columns; 6 borderline; 7 borderline; 8 borderline |
| [eea-flyer](<https://www.eea.europa.eu/en/newsroom/events/eu-clean-air-forum-2025/flyer-eu-clean-air-forum-1-2-december-2025.pdf/@@download/file>) | 1 simple; 2 borderline |
| [eprs-budget](<https://www.europarl.europa.eu/RegData/etudes/ATAG/2025/772908/EPRS_ATA(2025)772908_EN.pdf>) | 1 borderline; 2 table |
| [eprs-us](<https://www.europarl.europa.eu/RegData/etudes/ATAG/2026/785687/EPRS_ATA(2026)785687_EN.pdf>) | 1 simple; 2 simple |
| [escibench](<https://aclanthology.org/2026.lrec-1.600.pdf>) | 1 columns; 2 columns; 3 columns; 4 columns, table; 5 columns, table; 6 columns; 7 columns, table; 8 columns, table; 9 columns, table; 10 columns; 11 columns; 12 table; 13 table |
| [hofstra-trifold](<https://www.hofstra.edu/pdf/home/news/ur/pubs/pubs_trifold_sample3.pdf>) | 1 columns; 2 columns, table |
| [usgs-fs054](<https://pubs.usgs.gov/fs/fs054-01/fs054-01.pdf>) | 1 columns; 2 columns |
| [usgs-fs091](<https://pubs.usgs.gov/fs/fs091-01/fs091-01.pdf>) | 1 columns; 2 columns; 3 borderline; 4 columns |

Total: 14 columns, 7 columns and table, 4 table, 6 borderline, 6 simple (37 pages).
