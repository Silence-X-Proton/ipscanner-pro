#!/usr/bin/env bash
set -euo pipefail
printf '\033[1;36m\n🌐  IPScanner Pro — Ubuntu setup\033[0m\n'
for x in '⏳ Checking tools' '📦 Installing dependencies' '🛡️ Preparing environment'; do printf '\033[1;35m%s\033[0m\n' "$x"; done
if ! command -v apt-get >/dev/null; then echo 'Ubuntu/Debian apt-get is required.'; exit 1; fi
if [ "$(id -u)" -eq 0 ]; then
 APT=(apt-get)
elif command -v sudo >/dev/null; then
 APT=(sudo apt-get)
else
 echo 'Run as root or install sudo first.'; exit 1
fi
"${APT[@]}" update
"${APT[@]}" install -y git python3 python3-venv tmux
DEST="${HOME}/ipscanner-pro"
if [ ! -d "$DEST/.git" ]; then
 if [ -e "$DEST" ]; then echo "$DEST exists; move it or choose another path."; exit 1; fi
 git clone https://github.com/Silence-X-Proton/ipscanner-pro.git "$DEST"
else
 echo 'Existing repository found; leaving local changes untouched.'
fi
python3 -m venv "$DEST/.venv"
"$DEST/.venv/bin/python" -m pip install -r "$DEST/requirements.txt"
printf '\n✅ Installed. Resume / start session with:\n\033[1;32mbash ~/ipscanner-pro/start.sh\033[0m\n'
read -r -p 'Start now? [y/N] ' answer
if [[ "$answer" =~ ^[Yy]$ ]]; then exec bash "$DEST/start.sh"; fi
