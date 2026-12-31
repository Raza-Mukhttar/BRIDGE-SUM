# configs/

| File | Purpose |
| --- | --- |
| `default.yaml` | Every setting of the evaluated Bridge-Sum (thresholds, edit cap, length limits, decoding). |
| `variants/` | One file per variant; each lists only the settings it changes. |
| `salience.json` | Weights of the salience ranker that orders the Add-Fact candidates (logistic regression over 12 features of a source fact, fitted on GovReport). |
| `models.yaml` | Every model with its revision and role. |
| `datasets.yaml` | Dataset sources, revisions, splits and sampling. |
