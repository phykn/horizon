#!/usr/bin/env bash
# CI entry point. The hash seed is printed so a failing run can be replayed.
set -euo pipefail
export PYTHONHASHSEED="${PYTHONHASHSEED:-$RANDOM}"
echo "PYTHONHASHSEED=${PYTHONHASHSEED}"
python3 -m unittest discover -s tests -v
