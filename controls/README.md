# controls/

The two controls and the append variants. They make no model call and run on CPU. Outputs:
`outputs/<p>/<control>_<host>.jsonl`.

| File | Purpose |
| --- | --- |
| `deletion_only.py` | Deletion-only. |
| `extractive_append.py` | Host + append. |
| `dcr_extractive_append.py` | The same append on DCR, its strengthened versions and Bridge-Sum without added facts. |
| `identical_additions.py` | Bridge-Sum without added facts plus exactly the sentences appended to DCR + evidence or DCR + more calls. |

| Output | Construction |
| --- | --- |
| `deletion_only_<host>` | the host with only Bridge-Sum's accepted deletions (empty Replace-Claim rewrites) removed |
| `host-append_<host>` | Bridge-Sum's Add-Fact candidates (uncovered units shown to the planner, fitted salience, top 10) appended word for word to the host while each brings the added length closer to words(Bridge-Sum) - words(host) |
| `dcr-append_<host>` / `dcr-append-two_operations_<host>` | the same append on `dcr_<host>`, target words(Bridge-Sum) or words(Bridge-Sum with two edit types) - words(DCR) |
| `dcr-bundles-append_<host>` / `dcr-budget-append_<host>` | the same append on `dcr-bundles_<host>` / `dcr-budget_<host>`, target words(Bridge-Sum) - words(configuration) |
| `bridgesum-no_add_fact-append_<host>` | the same append on Bridge-Sum without added facts, target words(Bridge-Sum) |
| `bridgesum-no_add_fact-dcr-bundles-append_<host>` / `...-dcr-budget-append_<host>` | Bridge-Sum without added facts plus exactly the sentences appended to `dcr-bundles_<host>` / `dcr-budget_<host>` (identical facts) |

## Run

Needs the outputs of Bridge-Sum, its variants `no_add_fact` and `two_operations`, DCR, DCR + evidence and DCR + more calls
on the same datasets, with their alignments. Without dataset arguments the controls are built for the three held-out
datasets.

```
python -m controls.deletion_only [<p> ...]
python -m controls.extractive_append [<p> ...]
python -m controls.dcr_extractive_append [<control>,<control>,...] [<p> ...]
python -m controls.identical_additions [<p> ...]
```

`identical_additions` runs after `dcr_extractive_append`. The control names of `dcr_extractive_append` are `dcr-append`,
`dcr-append-two_operations`, `dcr-bundles-append`, `dcr-budget-append` and `bridgesum-no_add_fact-append` (default: all).
