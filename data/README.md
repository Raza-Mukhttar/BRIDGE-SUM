# data/

No document text is distributed. `download.py` downloads the five datasets at pinned revisions and draws the 300-document
samples:

```
python -m data.download all
```

| Command | Does |
| --- | --- |
| `fetch` | Downloads the datasets to `data/raw/` (Hugging Face Hub; ECTSum from its GitHub repository at a fixed commit). |
| `sample` | Draws the samples with fixed seeds (`configs/datasets.yaml`) and writes `data/splits/<p>.jsonl` and `data/splits/manifest.json`. |
| `check` | Compares the sample sizes and the numbers of eligible documents with `configs/datasets.yaml`. |
| `all` | All three. |

The GovReport sample excludes the documents of three earlier GovReport samples (1,000 train, 500 validation, 300 test
documents), which are drawn first with the same seed; the train and validation samples were used to fit the salience
weights in `configs/salience.json`. Later stages write their files to `data/processed/`, `data/evidence_bundles/`,
`data/alignments/` and `data/planted/`. Set `BRIDGESUM_DATA` to use another location.

| Partition | Dataset | Role | Source (revision) | Licence |
| --- | --- | --- | --- | --- |
| `govreport` | GovReport | development | `ccdv/govreport-summarization` (`4e21184e01ae8017e2c036e180fe5e541fef60a0`) | U.S. government reports |
| `pubmed` | PubMed | development | `ccdv/pubmed-summarization` (`6b30a2cae59b11ed77cb19959bffccbbd18e1106`) | see the dataset card |
| `billsum` | BillSum | held-out | `FiscalNote/billsum` (`3d8510441c06a3d9dfb32eb0d7f80151730bcc4f`) | CC0-1.0 |
| `ectsum` | ECTSum | held-out | GitHub `rajdeep345/ECTSum` (`6909f1fc543104c1c60cf9de63e799f6620d1b0a`) | GPL-3.0 |
| `multilexsum` | Multi-LexSum | held-out | `allenai/multi_lexsum` `v20230518` (`055f5fa5300a5fdefb5b691c4d6c1e58f485b379`) | ODC-By |

`planted_errors/` builds the test with removed qualifiers from the held-out datasets.
