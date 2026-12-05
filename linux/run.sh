#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
venv="${XDG_CACHE_HOME:-$HOME/.cache}/CtrlWheel/venv"
if [[ ! -x "$venv/bin/python" ]]; then
  python3 -m venv --system-site-packages "$venv"
fi
if [[ "${1:-}" == "--reinstall" ]] || ! "$venv/bin/python" -c "import Xlib, gi" >/dev/null 2>&1; then
  "$venv/bin/python" -m pip install --disable-pip-version-check -r linux/requirements.txt
fi
exec "$venv/bin/python" linux/CtrlWheel.py
