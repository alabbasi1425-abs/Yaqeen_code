#!/usr/bin/env bash
# Runs every automated test of the YAQEEN project (Python 3.10+).
set -e
cd "$(dirname "$0")"
python3 -m pip install -q -r requirements.txt pytest || echo "pip install failed (offline?); continuing with installed packages"
python3 -m pytest -v --no-header tests grid_sim/tests scada/tests_scada.py "$@"
