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
"${APT[@]}" install -y git python3 python3-venv tmux curl ca-certificates
DEST="${HOME}/ipscanner-pro"
if [ ! -d "$DEST/.git" ]; then
 if [ -e "$DEST" ]; then echo "$DEST exists; move it or choose another path."; exit 1; fi
 git clone https://github.com/Silence-X-Proton/ipscanner-pro.git "$DEST"
else
 echo 'Existing repository found; leaving local changes untouched.'
fi
python3 -m venv "$DEST/.venv"
"$DEST/.venv/bin/python" -m pip install -r "$DEST/requirements.txt"
if ! command -v cloudflared >/dev/null && [ ! -x "$DEST/cloudflared" ]; then
 case "$(uname -m)" in
  x86_64|amd64) arch=amd64 ;;
  aarch64|arm64) arch=arm64 ;;
  *) echo '⚠️ Unsupported architecture for automatic cloudflared download; install it manually.'; arch='' ;;
 esac
 if [ -n "$arch" ]; then
  echo '🌐 Downloading official Cloudflare tunnel client...'
  if curl -fsSL "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$arch" -o "$DEST/cloudflared.tmp"; then
   chmod 755 "$DEST/cloudflared.tmp"; mv "$DEST/cloudflared.tmp" "$DEST/cloudflared"
  else
   rm -f "$DEST/cloudflared.tmp"; echo '⚠️ Cloudflare download failed; install cloudflared manually and retry.'
  fi
 fi
fi
printf '\n✅ Installed. Start web dashboard:\n\033[1;32mbash ~/ipscanner-pro/web.sh\033[0m\n'
read -r -p 'Start web dashboard now? [y/N] ' answer
if [[ "$answer" =~ ^[Yy]$ ]]; then exec bash "$DEST/web.sh"; fi
