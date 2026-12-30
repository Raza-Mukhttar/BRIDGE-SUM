#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
python -m data.download all && python -m data.download check
for p in $DEV $HELDOUT; do
  python -m bridgesum.extraction prepare $p
  shards python -m bridgesum.extraction extract $p
  shards python -m bridgesum.extraction build $p
  python -m bridgesum.extraction merge $p
  for w in $WRITERS; do
    shards python -m hosts.common $w $p
    python -m hosts.common merge $w $p
  done
  shards python -m bridgesum.alignment align $HOSTS_CSV $p
  python -m bridgesum.alignment merge $HOSTS_CSV $p
  shards python -m bridgesum.pipeline run default $HOSTS_CSV $p
  python -m bridgesum.pipeline merge default $HOSTS_CSV $p
  shards python -m baselines.dcr default $HOSTS_CSV $p
  python -m baselines.dcr merge default $HOSTS_CSV $p
  shards python -m baselines.multi_round_cot run $HOSTS_CSV $p
  python -m baselines.multi_round_cot merge $HOSTS_CSV $p
  shards python -m baselines.refeed run $HOSTS_CSV $p
  python -m baselines.refeed merge-initial $HOSTS_CSV $p
  shards python -m baselines.refeed resample $HOSTS_CSV $p
  python -m baselines.refeed merge $HOSTS_CSV $p
  for h in $HOSTS; do
    score $p $h
    for s in bridgesum dcr cot refeed; do score $p ${s}_$h --reuse $h; done
    shards python -m evaluation.retention run $p $h bridgesum_$h dcr_$h cot_$h refeed_$h
  done
done
python -m evaluation.operation_stats
python -m evaluation.detector_agreement
python -m analysis.make_tables --only table02 table04 table06 table14
