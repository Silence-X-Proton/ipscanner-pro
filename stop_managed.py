#!/usr/bin/env python3
"""Stop only recorded app-managed scanner process groups and tunnel."""
import json,os,pathlib,signal
root=pathlib.Path(__file__).resolve().parent;run=pathlib.Path.home()/'.ipscanner-pro'
try:sessions=json.loads((run/'sessions.json').read_text())
except (OSError,ValueError):sessions=[]
count=0
for s in sessions:
 try:
  pid=int(s['pid']);cmd=pathlib.Path(f'/proc/{pid}/cmdline').read_bytes()
  if str(root/'ipscanner.py').encode() in cmd:
   os.killpg(pid,signal.SIGTERM);count+=1
 except (OSError,ValueError,KeyError,TypeError):pass
try:
 pid=int((run/'tunnel.pid').read_text());cmd=pathlib.Path(f'/proc/{pid}/cmdline').read_bytes()
 if b'cloudflared' in cmd and b'tunnel' in cmd:os.killpg(pid,signal.SIGTERM)
except (OSError,ValueError):pass
print(f'✅ Stop requested for {count} remaining managed scanner process(es).')
