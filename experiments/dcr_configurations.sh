#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
for p in $HELDOUT; do
  for mode in bundles budget source sentence_edits; do
    shards python -m baselines.dcr $mode $HOSTS_CSV $p
    python -m baselines.dcr merge $mode $HOSTS_CSV $p
  done
  shards python -m baselines.direct_refiner qwen2.5-7b $HOSTS_CSV $p
  python -m baselines.direct_refiner merge qwen2.5-7b $HOSTS_CSV $p
  for h in $HOSTS; do
    for s in dcr-bundles dcr-budget dcr-source dcr-rerun dcr-sentence_edits; do score $p ${s}_$h --reuse dcr_$h $h; done
    score $p direct_$h --reuse $h
    shards python -m evaluation.retention run $p $h dcr-bundles_$h dcr-budget_$h dcr-source_$h dcr-rerun_$h dcr-sentence_edits_$h direct_$h
  done
done
python -m evaluation.unsupported "{host}" "bridgesum_{host}" "dcr_{host}" "dcr-bundles_{host}" "dcr-budget_{host}" "dcr-source_{host}" \
  "dcr-sentence_edits_{host}" "direct_{host}" "cot_{host}" "refeed_{host}"
python -m analysis.make_tables --only table03 table10 table11 table12
python -m analysis.make_figures
