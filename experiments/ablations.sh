#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
VARIANTS="no_add_fact no_qualifier_operations no_corrections two_operations no_verifier random_defect_order"
for p in $HELDOUT; do
  for v in $VARIANTS; do
    shards python -m bridgesum.pipeline run $v $HOSTS_CSV $p
    python -m bridgesum.pipeline merge $v $HOSTS_CSV $p
    for h in $HOSTS; do score $p bridgesum-${v}_$h --reuse bridgesum_$h $h; done
  done
  for h in $HOSTS; do
    shards python -m evaluation.retention run $p $h bridgesum-no_add_fact_$h bridgesum-two_operations_$h bridgesum-no_verifier_$h \
      bridgesum-random_defect_order_$h
  done
done
