#!/usr/bin/env bash
# Runs the backend test suite. Assumes you've already run:
#   pip install -r backend/requirements.txt --break-system-packages
set -e
cd "$(dirname "$0")/backend"
pytest -v
