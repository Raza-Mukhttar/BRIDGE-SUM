# data/

No document text is distributed. `download.py` fetches the datasets at pinned revisions and redraws the 300-document samples.
Pipeline stages write their intermediate files here (`splits/`, `processed/`, `evidence_bundles/`, `alignments/`, `planted/`);
set `BRIDGESUM_DATA` to use another location.

| File | Purpose |
| --- | --- |
| `download.py` | `fetch`, `sample`, `check` (against `document_ids/`), or `all`. |
| `document_ids/` | The sampled document IDs of the five datasets, in sample order. |
| `planted_errors/` | Items and build script of the test with removed qualifiers. |

| Partition | Dataset | Role | Source (revision) | Licence |
| --- | --- | --- | --- | --- |
| `govreport` | GovReport | development | `ccdv/govreport-summarization` (`4e21184e01ae8017e2c036e180fe5e541fef60a0`) | U.S. government reports |
| `pubmed` | PubMed | development | `ccdv/pubmed-summarization` (`6b30a2cae59b11ed77cb19959bffccbbd18e1106`) | see the dataset card |
| `billsum` | BillSum | held-out | `FiscalNote/billsum` (`3d8510441c06a3d9dfb32eb0d7f80151730bcc4f`) | CC0-1.0 |
| `ectsum` | ECTSum | held-out | GitHub `rajdeep345/ECTSum` (`6909f1fc543104c1c60cf9de63e799f6620d1b0a`) | GPL-3.0 |
| `multilexsum` | Multi-LexSum | held-out | `allenai/multi_lexsum` `v20230518` (`055f5fa5300a5fdefb5b691c4d6c1e58f485b379`) | ODC-By |
