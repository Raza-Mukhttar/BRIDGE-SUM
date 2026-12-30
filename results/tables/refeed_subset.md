# ReFeed and long sources (Table 17, Appendix F)

## Usable ReFeed revisions

| Dataset | Summaries | Usable % | Unusable | Empty <answer> | No <answer> tag | Token limit | Other |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GovReport | 1800 | 93.2 | 122 | 83 | 14 | 18 | 7 |
| PubMed | 1800 | 99.5 | 9 | 4 | 0 | 3 | 2 |
| BillSum | 1800 | 99.6 | 8 | 3 | 1 | 1 | 3 |
| ECTSum | 1800 | 99.9 | 2 | 2 | 0 | 0 | 0 |
| Multi-LexSum | 1800 | 66.1 | 611 | 600 | 4 | 2 | 5 |

## AlignScore on the summaries that ReFeed revised (mean over the six settings)

| Dataset | Revised | Host | ReFeed | Bridge-Sum |
| --- | --- | --- | --- | --- |
| GovReport | 1627 | 87.6 | 88.3 | 89.0 |
| PubMed | 1746 | 75.7 | 77.6 | 79.2 |
| BillSum | 1772 | 68.6 | 70.9 | 72.9 |
| ECTSum | 1747 | 88.6 | 87.6 | 90.9 |
| Multi-LexSum | 1145 | 75.0 | 72.6 | 77.7 |

Bridge-Sum minus ReFeed on the revised summaries of the held-out datasets: AlignScore +3.5\* [+3.0, +3.9], SummaC +4.9\* [+4.5, +5.4].

## Documents whose source is cut (union over the six hosts)

| System | BillSum | ECTSum | Multi-LexSum |
| --- | --- | --- | --- |
| ReFeed | 0 of 300 | 0 of 300 | 57 of 300 |
| Multi-Round CoT | 0 of 300 | 0 of 300 | 46 of 300 |
| Direct refiner | 0 of 300 | 0 of 300 | 46 of 300 |
| DCR + source | 0 of 300 | 0 of 300 | 55 of 300 |

Documents whose source fits completely for DCR + source: 845 of 900 (BillSum 300, ECTSum 300, Multi-LexSum 245).

| Bridge-Sum minus DCR + source | All documents | Full-source documents | Change |
| --- | --- | --- | --- |
| AlignScore | +0.65 | +0.69 | +0.04 |
| SummaC | +2.69 | +2.75 | +0.06 |
| Retention | +4.75 | +4.22 | -0.53 |
