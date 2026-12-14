#!/usr/bin/env bash
# Fresh/upgrade installer. Does not remove results or local repository changes.
set -euo pipefail
DEST="${HOME}/ipscanner-pro"
RUN="${HOME}/.ipscanner-pro"
REPO="https://github.com/Silence-X-Proton/ipscanner-pro.git"
printf '\033[1;36m\n◈ IPScanner Pro · install & refresh\033[0m\n'
echo "Install location: $DEST"
if ! command -v apt-get >/dev/null; then echo 'Ubuntu/Debian apt-get is required.'; exit 1; fi
if [ "$(id -u)" -eq 0 ]; then APT=(apt-get); elif command -v sudo >/dev/null; then APT=(sudo apt-get); else echo 'Run as root or install sudo first.'; exit 1; fi
echo '📦 Installing required system packages...'
"${APT[@]}" update
"${APT[@]}" install -y git python3 python3-venv tmux curl ca-certificates
# Only terminate PIDs previously recorded by this app. Inspect command lines first.
echo '🛑 Stopping recorded app-managed processes...'
python3 - "$RUN" <<'PY'
import json,os,pathlib,signal,sys,time
r=pathlib.Path(sys.argv[1]); targets=[]
def readpid(path):
 try:return int(path.read_text().strip())
 except (OSError,ValueError):return None
def args(pid):
 try:return pathlib.Path(f'/proc/{pid}/cmdline').read_bytes().split(b'\0')
 except OSError:return []
pid=readpid(r/'dashboard.pid')
if pid and any(x.endswith(b'/ipscanner-pro/web_server.py') for x in args(pid)):
 try:os.kill(pid,signal.SIGTERM);targets.append(pid)
 except ProcessLookupError:pass
try: sessions=json.loads((r/'sessions.json').read_text())
except (OSError,ValueError):sessions=[]
for item in sessions:
 try:
  pid=int(item['pid'])
  if any(x.endswith(b'/ipscanner-pro/ipscanner.py') for x in args(pid)):
   os.killpg(pid,signal.SIGTERM);targets.append(pid)
 except (OSError,ValueError,KeyError,TypeError):pass
pid=readpid(r/'tunnel.pid');a=args(pid) if pid else []
if pid and any(b'cloudflared' in x for x in a) and b'tunnel' in a:
 try:os.killpg(pid,signal.SIGTERM);targets.append(pid)
 except OSError:pass
print('Stop requested for',len(targets),'recorded process(es).')
PY
if tmux has-session -t ipscanner-pro 2>/dev/null; then tmux kill-session -t ipscanner-pro; echo 'Stopped app tmux session.'; fi
if [ -d "$DEST/.git" ]; then
 echo '⬇️ Updating existing repository (non-destructive)...'
 git -C "$DEST" pull --ff-only
elif [ -e "$DEST" ]; then
 echo "ERROR: $DEST exists but is not a git repository. Move it aside and retry; no files were deleted."; exit 1
else
 echo '⬇️ Cloning latest repository...'
 git clone "$REPO" "$DEST"
fi
echo '🐍 Preparing Python environment...'
python3 -m venv "$DEST/.venv"
"$DEST/.venv/bin/python" -m pip install --upgrade pip
"$DEST/.venv/bin/python" -m pip install --upgrade -r "$DEST/requirements.txt"
case "$(uname -m)" in x86_64|amd64) arch=amd64 ;; aarch64|arm64) arch=arm64 ;; *) echo 'Unsupported CPU for automatic cloudflared download.'; exit 1 ;; esac
echo '☁️ Updating official Cloudflare client...'
if curl -fL --retry 2 "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$arch" -o "$DEST/cloudflared.tmp"; then chmod 755 "$DEST/cloudflared.tmp"; mv -f "$DEST/cloudflared.tmp" "$DEST/cloudflared"; else rm -f "$DEST/cloudflared.tmp"; echo 'Cloudflared download failed. Existing installation was preserved.'; exit 1; fi
printf '\n\033[1;32m✅ Installation complete. Existing results were preserved.\033[0m\n'
printf 'Dashboard: bash "%s/web.sh"\nStop:      bash "%s/stop.sh"\nUpdate:    bash "%s/update.sh"\n\n' "$DEST" "$DEST" "$DEST"
exec bash "$DEST/web.sh"
