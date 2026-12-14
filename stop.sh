#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"; RUN="$HOME/.ipscanner-pro"
if [ -f "$RUN/dashboard.pid" ]; then
 pid=$(cat "$RUN/dashboard.pid")
 if [[ "$pid" =~ ^[0-9]+$ ]] && [ -r "/proc/$pid/cmdline" ] && tr '\0' ' ' < "/proc/$pid/cmdline" | grep -Fq "$DIR/web_server.py"; then
  kill -TERM "$pid"; echo '✅ Dashboard, its sessions, and tunnel stop requested.'
 else echo 'Dashboard is not running.'; fi
else echo 'Dashboard is not running.'; fi
if [ -x "$DIR/.venv/bin/python" ]; then "$DIR/.venv/bin/python" "$DIR/stop_managed.py"; fi
if command -v tmux >/dev/null && tmux has-session -t ipscanner-pro 2>/dev/null; then tmux kill-session -t ipscanner-pro; echo '✅ CLI scanner session stopped.'; fi
