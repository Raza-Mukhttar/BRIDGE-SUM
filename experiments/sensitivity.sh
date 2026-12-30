#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
for p in $HELDOUT; do
  for v in edit_cap_2 edit_cap_6; do
    shards python -m bridgesum.pipeline run $v $HOSTS_CSV $p
    python -m bridgesum.pipeline merge $v $HOSTS_CSV $p
    for h in $HOSTS; do score $p bridgesum-${v}_$h --reuse bridgesum_$h $h; done
  done
done
python -m analysis.make_tables --only table13
