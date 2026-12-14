#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ ! -x "$DIR/.venv/bin/python" ]; then echo 'First run bash install.sh.'; exit 1; fi
if [ -n "${TMUX:-}" ]; then echo 'Already inside tmux. Run outside tmux or switch client to ipscanner-pro.'; exit 1; fi
if ! tmux has-session -t ipscanner-pro 2>/dev/null; then
 tmux new-session -d -s ipscanner-pro "cd '$DIR' && '$DIR/.venv/bin/python' '$DIR/ipscanner.py'; printf '\nSession finished. Press Enter to close.'; read -r"
fi
exec tmux attach-session -t ipscanner-pro
