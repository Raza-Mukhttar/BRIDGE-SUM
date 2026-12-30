# controls/

The two controls and the append variants (CPU). Outputs: `OUTPUTS/<p>/<control>_<host>.jsonl`.

| File | Purpose |
| --- | --- |
| `deletion_only.py` | Deletion-only: the host summary with only Bridge-Sum's accepted deletions. |
| `extractive_append.py` | Host + append: Bridge-Sum's Add-Fact candidates appended to the host summary, up to Bridge-Sum's length. |
| `dcr_extractive_append.py` | The same append on DCR (`dcr-append`, up to Bridge-Sum's length; `dcr-append-two_operations`, up to the length of Bridge-Sum with two edit types), on DCR + evidence, DCR + more calls and Bridge-Sum without added facts. |
| `identical_additions.py` | Bridge-Sum without added facts plus exactly the sentences appended to DCR + evidence or DCR + more calls. |
