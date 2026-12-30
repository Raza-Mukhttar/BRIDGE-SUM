# configs/variants/

Select a variant by file name: `python -m bridgesum.pipeline run <variant> <hosts> <p>`. `name` is the system name in the
output files. Paper names (Table 13) in parentheses.

| File | Purpose |
| --- | --- |
| `no_add_fact.yaml` | Add-Fact removed (No added facts). |
| `no_corrections.yaml` | Replace-Claim, Rebind-Relation and Resolve-Reference removed (No error edits). |
| `no_qualifier_operations.yaml` | Attach-Qualifier and Rebind-Relation removed (No qualifier edits). |
| `two_operations.yaml` | Only Replace-Claim and Add-Fact (Two edit types). |
| `no_verifier.yaml` | Every applicable edit accepted (No checks). |
| `random_defect_order.yaml` | Problems shuffled before the edit cap (Random priority). |
| `edit_cap_2.yaml`, `edit_cap_6.yaml` | Edit cap 2 or 6 instead of 4 (Up to two / six edits). |
