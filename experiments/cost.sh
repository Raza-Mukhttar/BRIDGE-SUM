#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
python -m evaluation.cost
python -m analysis.make_tables --only table18
