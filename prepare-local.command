#!/bin/zsh
# © 2026 crypthoda. All rights reserved.
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
mkdir -p recordings
if [[ ! -x recordings/record ]]; then
    swiftc -parse-as-library -O record.swift -o recordings/record
fi
PYTHON=python3
if [[ -x .venv/bin/python ]]; then PYTHON=.venv/bin/python; fi
if [[ ! -f world-map.png ]]; then
    # Initializes the existing FX host verification through the status operation.
    "$PYTHON" -B -c 'import studio; studio.remote("status")'
    "$PYTHON" -B worldmap.py
fi
echo "Local Game Movies Studio resources ready. Open start.command."
