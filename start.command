#!/bin/zsh
# © 2026 crypthoda. All rights reserved.
cd "${0:A:h}" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export GTA_STUDIO_PORT="${GTA_STUDIO_PORT:-62077}"
if [[ -x .venv/bin/python ]]; then exec .venv/bin/python -B gui.py; fi
exec python3 -B gui.py
