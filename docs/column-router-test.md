# Router test on pages with columns

Third test of the [router](routed-pipeline-experiment.md). Question: how often does pdf-inspector miss columns, so that a complex page is wrongly kept as simple?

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
