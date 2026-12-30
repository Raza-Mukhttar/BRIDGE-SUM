#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
D=$(realpath ${BRIDGESUM_DATA:-data})
O=$(realpath -m ${BRIDGESUM_OUTPUTS:-outputs})
for p in $HELDOUT; do shards python -m data.planted_errors.build_removed_qualifier extract $p; done
python -m data.planted_errors.build_removed_qualifier assemble
(
  set=removed_qualifier p=qv
  export BRIDGESUM_DATA=$D/planted/$set BRIDGESUM_OUTPUTS=$O/planted/$set
  mkdir -p $BRIDGESUM_DATA/alignments $BRIDGESUM_OUTPUTS/$p
  cp $D/alignments/salience.json $BRIDGESUM_DATA/alignments/
  cp $BRIDGESUM_DATA/host_summaries/${set}_$p.jsonl $BRIDGESUM_OUTPUTS/$p/$set.jsonl
  shards python -m bridgesum.alignment align $set $p
  python -m bridgesum.alignment merge $set $p
  shards python -m bridgesum.pipeline run default $set $p
  python -m bridgesum.pipeline merge default $set $p
  shards python -m baselines.dcr default $set $p
  python -m baselines.dcr merge default $set $p
  shards python -m baselines.multi_round_cot run $set $p
  python -m baselines.multi_round_cot merge $set $p
  shards python -m baselines.refeed run $set $p
  python -m baselines.refeed merge-initial $set $p
  shards python -m baselines.refeed resample $set $p
  python -m baselines.refeed merge $set $p
)
python -m analysis.make_tables --only table15
