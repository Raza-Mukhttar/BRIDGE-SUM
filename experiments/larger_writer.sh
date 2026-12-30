#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
H70="selfplan_llama3.3-70b,cams_llama3.3-70b"
PAIRS=${PAIRS:-"1,2 3,4"}
for p in $HELDOUT; do
  python -m hosts.common llama3.3-70b $p selfplan,cams
  shards python -m bridgesum.alignment align $H70 $p
  python -m bridgesum.alignment merge $H70 $p
  shards python -m bridgesum.pipeline run default $H70 $p
  python -m bridgesum.pipeline merge default $H70 $p
  shards python -m baselines.dcr default $H70 $p
  python -m baselines.dcr merge default $H70 $p
  shards python -m baselines.direct_refiner qwen2.5-7b $H70 $p
  python -m baselines.direct_refiner merge qwen2.5-7b $H70 $p
  pids=()
  k=0
  for pair in $PAIRS; do
    CL_SHARD=$k/2 CUDA_VISIBLE_DEVICES=$pair python -m baselines.direct_refiner llama3.3-70b $H70 $p &
    pids+=($!)
    k=$((k + 1))
  done
  for x in "${pids[@]}"; do wait "$x"; done
  python -m baselines.direct_refiner merge llama3.3-70b $H70 $p
  for h in ${H70//,/ }; do
    score $p $h
    for s in bridgesum dcr direct direct-70b; do score $p ${s}_$h --reuse $h; done
    shards python -m evaluation.retention run $p $h bridgesum_$h dcr_$h direct_$h direct-70b_$h
  done
done
python -m analysis.make_tables --only table16
