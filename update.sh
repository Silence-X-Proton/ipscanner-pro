#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
echo 'Updating repository; running sessions are not restarted.'
git -C "$DIR" pull --ff-only
if [ -x "$DIR/.venv/bin/python" ]; then "$DIR/.venv/bin/python" -m pip install -r "$DIR/requirements.txt"; fi
if ! command -v cloudflared >/dev/null && [ ! -x "$DIR/cloudflared" ]; then
 case "$(uname -m)" in x86_64|amd64) arch=amd64 ;; aarch64|arm64) arch=arm64 ;; *) arch='' ;; esac
 if [ -n "$arch" ] && command -v curl >/dev/null; then
  echo '🌐 Downloading official Cloudflare client...'
  if curl -fsSL "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$arch" -o "$DIR/cloudflared.tmp"; then chmod 755 "$DIR/cloudflared.tmp"; mv "$DIR/cloudflared.tmp" "$DIR/cloudflared"; else rm -f "$DIR/cloudflared.tmp"; echo 'Cloudflare download failed; install it manually.'; fi
 fi
fi
echo '✅ Updated. To load dashboard changes: bash ~/ipscanner-pro/stop.sh && bash ~/ipscanner-pro/web.sh'
