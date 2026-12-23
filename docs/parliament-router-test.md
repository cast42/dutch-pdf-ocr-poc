# Router test on Flemish Parliament questions

Follow-up to the [routed pipeline experiment](routed-pipeline-experiment.md), on ordinary Dutch documents: public PDFs of parliamentary questions to the Flemish minister of mobility, published by the [Flemish Parliament](https://www.vlaamsparlement.be/).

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
