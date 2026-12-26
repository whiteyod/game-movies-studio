#!/bin/zsh
# © 2026 crypthoda. All rights reserved.
cd "${0:A:h}" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ -x .venv/bin/python ]]; then exec .venv/bin/python -B studio.py; fi
exec python3 -B studio.py
