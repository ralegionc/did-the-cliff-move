#!/usr/bin/env bash
# Main runs in sequence (each uses 6-7 cores). Logs go to data/*.log; results are resumable.
cd "$(dirname "$0")"
python src/experiment.py gridA 200 > data/gridA.log 2>&1
python src/experiment.py gridB 300 > data/gridB.log 2>&1
python src/experiment.py industrial > data/industrial.log 2>&1
