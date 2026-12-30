#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"
python -m analysis.refeed_subset
python -m analysis.make_tables --only table17
