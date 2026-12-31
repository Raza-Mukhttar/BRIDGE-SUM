#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
T=results/tables
F=results/figures
Q=${BRIDGESUM_OUTPUTS:-outputs}/planted/removed_qualifier/qv
mkdir -p $T $F

tables() {
  python -m analysis.make_tables --out $T
}

reports() {
  python -m analysis.refeed_subset
  python -m evaluation.operation_stats
  python -m evaluation.detector_agreement > $T/detector_agreement.md
  python -m evaluation.retention report "bridgesum_{host}" "dcr_{host}" "refeed_{host}" "cot_{host}" > $T/retention.md
  python -m evaluation.retention by-op "bridgesum_{host}" > $T/retention_by_op.md
  python -m evaluation.locality > $T/locality.md
  python -m evaluation.unsupported "{host}" "bridgesum_{host}" "dcr-bundles_{host}" "dcr-budget_{host}" "dcr-sentence_edits_{host}" \
    "direct_{host}" "cot_{host}" "refeed_{host}" "deletion_only_{host}" > $T/unsupported.md
  python -m evaluation.cost > $T/cost.md
  python -m evaluation.append_analysis --out $T/append_analysis.md
  python -m evaluation.planted_errors --items ${BRIDGESUM_DATA:-data}/planted/removed_qualifier/items.jsonl "DCR=$Q/dcr_removed_qualifier.jsonl" \
    "ReFeed=$Q/refeed_removed_qualifier.jsonl" "Multi-Round CoT=$Q/cot_removed_qualifier.jsonl" \
    "Bridge-Sum=$Q/bridgesum_removed_qualifier.jsonl" > $T/planted_errors.md
}

figures() {
  python -m analysis.make_figures --out $F
}

for step in ${@:-tables reports figures}; do $step; done
