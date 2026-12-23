# Router test on Flemish Parliament questions

Follow-up to the [routed pipeline experiment](routed-pipeline-experiment.md), on ordinary Dutch documents: public PDFs of parliamentary questions to the Flemish minister of mobility, published by the [Flemish Parliament](https://www.vlaamsparlement.be/).

## Verdict

Written after the runs. **On these documents routing clearly pays off.** The router took about 25 seconds for the 20 PDFs, against about 67 seconds for Docling alone, which is 63% less. It sent all eight table pages of the sample to Docling.

Two points limit this result:

- None of the 320 sampled pages has two text columns. The weakness from the first experiment, missed columns, is therefore **not tested here**, but in a [later test](column-router-test.md).
- In the pilot, one of the two table pages was missed.

## Routes in the sample

| Label by eye | Pages | Kept from pdf-inspector | Sent to Docling |
| :--- | ---: | ---: | ---: |
| Table | 8 | 0 | 8 |
| Contents page | 12 | 0 | 12 |
| Other simple page | 300 | 265 | 35 |
| **Total** | **320** | **265 (83%)** | **55 (17%)** |

The 35 other simple pages went to Docling without need: 34 were flagged as having columns and one as having a table. That costs time, not quality. Twenty-two of them are in one report, 2380102.

In the pilot, 2076099 page 4 was missed. A table continues there from the previous page, with one row left. pdf-inspector kept its text as two list items, so the words are right but the table structure is lost. The other seven pilot pages were routed as labelled.

## Time

Totals include model loading. Written questions are medians of three pairs in alternating order. The spoken reports ran once, because the difference is large, so their times are less certain.

| Documents | PDFs | Pages | Docling alone (s) | Routed (s) |
| :--- | ---: | ---: | ---: | ---: |
| Written questions | 15 | 44 | 22.2 | 11.8 |
| Reports of spoken questions | 5 | 276 | 45.0 | 13.1 |

**Entirely simple documents:** 8 of the 15 written questions. The router needs 0.002 to 0.006 seconds for each, because it never loads Docling. Docling alone needs 0.9 to 1.2 seconds for each, apart from the first document in the process, which takes 3.9 seconds.

**Documents with at least one flagged page:** the other seven written questions show no gain as measured, 11.8 seconds against 11.4 for Docling alone. That comparison is unfair to the router. The first use of Docling in a process costs about 3 seconds extra, and that falls on this group for the router, but on a simple document for Docling alone. The totals in the table do not have this problem.

All five spoken reports have at least one flagged page, if only the contents page. They still gain a lot, because most of their pages stay with pdf-inspector.

## Is the text of simple pages usable?

There is no ground truth, so this only shows how far the two tools agree. On the eight entirely simple documents, 97.6% to 99.8% of the words from Docling also appear in the pdf-inspector text, in the same order. Most differences are quotation marks and spaces around dashes: pdf-inspector turns `Averbode - Heraanleg` into `Averbode-Heraanleg`. In the spoken reports it also keeps the page header and footer in the text.

## Limitations

- The sample has two document layouts from one publisher. It says nothing about scans or pages with columns.
- Claude labelled the pages from small page images. Nobody has checked the labels.
- The sample has more spoken reports than the collection as a whole, and they account for 276 of the 320 pages. The overall 63% depends on that mix.
- Machine, versions and thread settings are those of the [first experiment](routed-pipeline-experiment.md#setup).

## Fixed in advance

Written before any PDF of the sample went through pdf-inspector or the router.

- The routing rule is unchanged.
- **Pilot:** three PDFs (2076061, 2076099 and 2076339, eight pages). They are not a random sample and are reported separately.
- **Sample:** 20 PDFs, of which 15 are written questions and 5 are reports of spoken questions. They are the first 15 and the first 5 of a random draw with seed 20261223 from 4,538 PDFs of written questions and 139 of spoken questions. The draw was first 30 and 10, and was shortened before any file was downloaded.
- **Page labels:** each page image is labelled by eye as simple, table or columns before its route is looked at. A missed page is one labelled table or columns that the router calls simple.
- **Time:** the router against Docling alone, in alternating order, reported separately for documents that are entirely simple.
- There is no verified ground truth for these PDFs, so no WER is reported.

Pilot labels: 2076061 pages 1 and 2 simple; 2076099 pages 1 and 2 simple, pages 3 and 4 table; 2076339 pages 1 and 2 simple.

Sample labels (320 pages, seen as small page images):

- **Table (8 pages):** 2137340 pages 3, 4 and 5; 2147617 page 2; 2372983 pages 2 and 3; 2395825 pages 4 and 5.
- **Columns:** none.
- **Simple (312 pages):** all other pages. This includes 12 contents pages with page numbers on the right (2075661 page 2; 2115934 page 2; 2135344 pages 2 to 4; 2380102 pages 2 to 6; 2386561 pages 2 and 3), which are reported separately because the choice is debatable.

## Sample list

| Type | PDF |
| :--- | :--- |
| written | [2392664](https://docs.vlaamsparlement.be/files/pfile?id=2392664) |
| written | [2372983](https://docs.vlaamsparlement.be/files/pfile?id=2372983) |
| written | [2137340](https://docs.vlaamsparlement.be/files/pfile?id=2137340) |
| written | [2152086](https://docs.vlaamsparlement.be/files/pfile?id=2152086) |
| written | [2147617](https://docs.vlaamsparlement.be/files/pfile?id=2147617) |
| written | [2173177](https://docs.vlaamsparlement.be/files/pfile?id=2173177) |
| written | [2197349](https://docs.vlaamsparlement.be/files/pfile?id=2197349) |
| written | [2395825](https://docs.vlaamsparlement.be/files/pfile?id=2395825) |
| written | [2247135](https://docs.vlaamsparlement.be/files/pfile?id=2247135) |
| written | [2373138](https://docs.vlaamsparlement.be/files/pfile?id=2373138) |
| written | [2105938](https://docs.vlaamsparlement.be/files/pfile?id=2105938) |
| written | [2290972](https://docs.vlaamsparlement.be/files/pfile?id=2290972) |
| written | [2121251](https://docs.vlaamsparlement.be/files/pfile?id=2121251) |
| written | [2269911](https://docs.vlaamsparlement.be/files/pfile?id=2269911) |
| written | [2372987](https://docs.vlaamsparlement.be/files/pfile?id=2372987) |
| spoken | [2075661](https://docs.vlaamsparlement.be/files/pfile?id=2075661) |
| spoken | [2135344](https://docs.vlaamsparlement.be/files/pfile?id=2135344) |
| spoken | [2386561](https://docs.vlaamsparlement.be/files/pfile?id=2386561) |
| spoken | [2115934](https://docs.vlaamsparlement.be/files/pfile?id=2115934) |
| spoken | [2380102](https://docs.vlaamsparlement.be/files/pfile?id=2380102) |
