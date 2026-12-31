#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
GPUS=${GPUS:-"0 1 2 3 4"}
HELDOUT=${HELDOUT:-"billsum ectsum multilexsum"}
DEV=${DEV:-"govreport pubmed"}
WRITERS="qwen2.5-7b llama3.1-8b"
HOSTS=""
for m in selfplan cahm cams; do for w in $WRITERS; do HOSTS="$HOSTS ${m}_${w}"; done; done
HOSTS_CSV=$(echo $HOSTS | tr ' ' ',')

shards() {
  local g=($GPUS) pids=()
  for k in 0 1 2 3 4; do
    CL_SHARD=$k/5 CUDA_VISIBLE_DEVICES=${g[$((k % ${#g[@]}))]} "$@" &
    pids+=($!)
  done
  for p in "${pids[@]}"; do wait "$p"; done
}

score() {
  local p=$1 s=$2; shift 2
  for m in minicheck summac alignscore; do
    shards python -m evaluation.$m "$p" "$s" "$@"
    python -m evaluation.$m "$p" "$s" --merge
  done
}
