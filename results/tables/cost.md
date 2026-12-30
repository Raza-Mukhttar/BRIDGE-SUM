| Dataset | DCR | ReFeed | Multi-Round CoT | Bridge-Sum, editing | Bridge-Sum, total | Bridge-Sum, shared | DCR + more calls | DCR + sentence edits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BillSum | 3.4 | 2.0 | 3.2 | 1.9 | 8.9 | 3.1 | 5.7 | 5.2 |
| ECTSum | 2.7 | 2.0 | 4.7 | 1.6 | 15.6 | 3.9 | 8.2 | 3.8 |
| Multi-LexSum | 5.5 | 2.4 | 3.0 | 2.8 | 46.1 | 10.0 | 21.0 | 9.2 |
| Mean | 3.9 | 2.1 | 3.7 | 2.1 | 23.5 | 5.7 | 11.7 | 6.0 |

LLM calls per summary. Bridge-Sum, editing: the realised Replace-Claim, Attach-Qualifier and Rebind-Relation edits; total: editing plus one extraction call per source window, charged in full to every summary; shared: the extraction calls divided among the six summaries of a document.

DCR + more calls, calls used of allowed: BillSum 5.7 of 9, ECTSum 8.2 of 16, Multi-LexSum 21.0 of 46
