#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
python -m controls.deletion_only $HELDOUT
python -m controls.extractive_append $HELDOUT
python -m controls.dcr_extractive_append dcr-append,dcr-append-two_operations,dcr-bundles-append,dcr-budget-append,bridgesum-no_add_fact-append $HELDOUT
python -m controls.identical_additions $HELDOUT
for p in $HELDOUT; do
  for h in $HOSTS; do
    score $p deletion_only_$h --reuse $h bridgesum_$h
    score $p host-append_$h --reuse $h
    score $p dcr-append_$h --reuse dcr_$h
    score $p dcr-append-two_operations_$h --reuse dcr-append_$h dcr_$h
    score $p dcr-bundles-append_$h --reuse dcr-bundles_$h
    score $p dcr-budget-append_$h --reuse dcr-budget_$h
    score $p bridgesum-no_add_fact-append_$h --reuse bridgesum-no_add_fact_$h
    for c in dcr-bundles-append dcr-budget-append; do
      score $p bridgesum-no_add_fact-${c}_$h --reuse bridgesum-no_add_fact_$h bridgesum-no_add_fact-append_$h
    done
    shards python -m evaluation.retention run $p $h deletion_only_$h dcr-append_$h dcr-append-two_operations_$h dcr-bundles-append_$h \
      dcr-budget-append_$h bridgesum-no_add_fact-append_$h bridgesum-no_add_fact-dcr-bundles-append_$h bridgesum-no_add_fact-dcr-budget-append_$h
  done
done
python -m evaluation.append_analysis --out results/tables/append_analysis.md
python -m analysis.make_tables --only table03 table07 table08 table09 table10 table11
python -m analysis.make_figures
