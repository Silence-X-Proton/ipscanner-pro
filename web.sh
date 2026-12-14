#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
RUN="$HOME/.ipscanner-pro"
mkdir -p "$RUN"; chmod 700 "$RUN"
if [ ! -x "$DIR/.venv/bin/python" ]; then echo 'Run bash install.sh first.'; exit 1; fi
if [ -f "$RUN/dashboard.pid" ] && kill -0 "$(cat "$RUN/dashboard.pid")" 2>/dev/null && tr '\0' ' ' < "/proc/$(cat "$RUN/dashboard.pid")/cmdline" | grep -Fq "$DIR/web_server.py"; then
 echo 'Dashboard already running. Current link:'
 grep 'PRIVATE DASHBOARD LINK:' "$RUN/dashboard.log" | tail -1 || true
 echo 'If no link appears, see:' "$RUN/dashboard.log"
 exit 0
fi
umask 077
nohup "$DIR/.venv/bin/python" -u "$DIR/web_server.py" > "$RUN/dashboard.log" 2>&1 < /dev/null &
echo 'Starting dashboard and Cloudflare tunnel; this may take up to 45 seconds...'
for _ in $(seq 1 45); do
 if grep -q 'PRIVATE DASHBOARD LINK:' "$RUN/dashboard.log"; then grep 'PRIVATE DASHBOARD LINK:' "$RUN/dashboard.log" | tail -1; echo 'Keep this link private. Stop: bash ~/ipscanner-pro/stop.sh'; exit 0; fi
 if ! kill -0 "$!" 2>/dev/null; then cat "$RUN/dashboard.log"; exit 1; fi
 sleep 1
done
cat "$RUN/dashboard.log"; echo 'Tunnel did not start; check the log. Local dashboard may still be running.'
