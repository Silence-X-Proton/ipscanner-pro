#!/usr/bin/env python3
"""Authenticated loopback dashboard and Cloudflare Quick Tunnel."""
import csv,hmac,http.server,json,os,pathlib,re,secrets,shutil,signal,socket,subprocess,sys,threading,time,urllib.parse

ROOT=pathlib.Path(__file__).resolve().parent
RUNTIME=pathlib.Path.home()/'.ipscanner-pro'
RUNTIME.mkdir(mode=0o700,parents=True,exist_ok=True)
os.chmod(RUNTIME,0o700)
STATE=RUNTIME/'sessions.json'; TOKEN=RUNTIME/'dashboard.token'; PID=RUNTIME/'dashboard.pid'; PORT=RUNTIME/'dashboard.port'; TUNNELPID=RUNTIME/'tunnel.pid'
token=secrets.token_urlsafe(32)
TOKEN.write_text(token);os.chmod(TOKEN,0o600)
PID.write_text(str(os.getpid()));os.chmod(PID,0o600)
profiles=['India — all networks','All foreign networks','All profiles','India — Jio','India — Airtel','India — Vodafone Idea','United States','Germany','South Korea','United Kingdom','Japan']
lock=threading.RLock();processes={}; tunnel=None

def load():
 try:
  data=json.loads(STATE.read_text())
  return data if isinstance(data,list) else []
 except (OSError,ValueError):return []
sessions=load()
def persist():
 tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps(sessions));os.chmod(tmp,0o600);os.replace(tmp,STATE)
def running(s):
 p=processes.get(s['id'])
 if p is not None:return p.poll() is None
 # On dashboard restart, check PID and executable path to reduce PID reuse risk.
 try:
  cmd=pathlib.Path(f"/proc/{s['pid']}/cmdline").read_bytes()
  return str(ROOT/'ipscanner.py').encode() in cmd
 except (OSError,KeyError):return False

def memory_stats():
 """Linux memory snapshot; values in bytes. RSS is a sum, not unique RAM."""
 try:
  info={}
  for line in pathlib.Path('/proc/meminfo').read_text().splitlines():
   key,_,rest=line.partition(':');parts=rest.split()
   if parts and parts[0].isdigit():info[key]=int(parts[0])*1024
  total=info['MemTotal'];used=total-info.get('MemAvailable',info.get('MemFree',0));scope='host'
  # cgroup v2 container limit, when it is stricter than host memory.
  try:
   maximum=pathlib.Path('/sys/fs/cgroup/memory.max').read_text().strip()
   current=int(pathlib.Path('/sys/fs/cgroup/memory.current').read_text().strip())
   if maximum.isdigit() and 0<int(maximum)<total:
    total=int(maximum);used=current;scope='container'
  except (OSError,ValueError):pass
  pids={os.getpid()}
  for item in sessions:
   if running(item):pids.add(int(item['pid']))
  if tunnel and tunnel.poll() is None:pids.add(tunnel.pid)
  rss=0
  for pid in pids:
   try:
    for line in pathlib.Path(f'/proc/{pid}/status').read_text().splitlines():
     if line.startswith('VmRSS:'):
      rss+=int(line.split()[1])*1024;break
   except (OSError,ValueError,IndexError):pass
  return {'used_bytes':used,'total_bytes':total,'app_rss_bytes':rss,'scope':scope,'updated_at':time.time()}
 except (OSError,KeyError,ValueError):return None

def end(s):
 if running(s):
  try:os.killpg(s['pid'],signal.SIGTERM)
  except ProcessLookupError:pass
 return True

def shutdown(*args):
 global tunnel
 with lock:
  for s in sessions:end(s)
 if tunnel and tunnel.poll() is None:
  try:os.killpg(tunnel.pid,signal.SIGTERM)
  except ProcessLookupError:pass
 for f in [PID,PORT,TOKEN,TUNNELPID]:
  try:f.unlink()
  except OSError:pass
 os._exit(0)

class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def response(self,code,obj):
  b=json.dumps(obj).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def auth(self):
  value=self.headers.get('Authorization','');return hmac.compare_digest(value,'Bearer '+token)
 def jsonbody(self):
  n=int(self.headers.get('Content-Length','0'))
  if n<1 or n>8192:raise ValueError('Invalid request size')
  obj=json.loads(self.rfile.read(n))
  if not isinstance(obj,dict):raise ValueError('Invalid request')
  return obj
 def get_session(self):
  id=urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('id',[''])[0]
  return next((s for s in sessions if s['id']==id),None)
 def do_GET(self):
  path=urllib.parse.urlsplit(self.path).path
  if path=='/':
   b=(ROOT/'web/index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'");self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  if not self.auth():self.response(401,{'error':'Unauthorized: use the full private dashboard link.'});return
  if path=='/api/status':
   with lock:self.response(200,{'hostname':socket.gethostname(),'memory':memory_stats(),'sessions':[{'id':s['id'],'profile':s['profile'],'running':running(s)} for s in reversed(sessions)]})
  elif path in ('/api/session','/api/csv'):
   with lock:s=self.get_session()
   if not s:self.response(404,{'error':'Session not found'});return
   csvpath=RUNTIME/(s['id']+'.csv');logpath=RUNTIME/(s['id']+'.log')
   if path=='/api/csv':
    if not csvpath.exists():self.response(404,{'error':'No results saved yet'});return
    b=csvpath.read_bytes();self.send_response(200);self.send_header('Content-Type','text/csv; charset=utf-8');self.send_header('Content-Disposition','attachment; filename="results.csv"');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
   try:
    with logpath.open('rb') as f:f.seek(0,2);f.seek(max(0,f.tell()-12000));log=f.read().decode('utf-8','replace')
   except OSError:log=''
   try:
    with csvpath.open(newline='',encoding='utf-8') as f:rows=list(csv.DictReader(f))[-100:][::-1]
   except OSError:rows=[]
   counts={}
   try:
    with csvpath.open(newline='',encoding='utf-8') as f:
     for row in csv.DictReader(f):
      label=row.get('network_label','Unknown');counts[label]=counts.get(label,0)+1
   except OSError:pass
   self.response(200,{'log':re.sub(r'\x1b\[[0-9;]*m','',log),'results':rows,'counts':counts})
  else:self.response(404,{'error':'Not found'})
 def do_POST(self):
  if not self.auth():self.response(401,{'error':'Unauthorized'});return
  try:
   d=self.jsonbody();path=urllib.parse.urlsplit(self.path).path
   if path=='/api/start':
    if d.get('authorized') is not True:raise ValueError('Confirm network authorization first')
    profile=d.get('profiles', [d.get('profile')]);workers=d.get('workers');minutes=d.get('minutes')
    if not isinstance(profile,list) or not 1<=len(profile)<=2 or any(type(x) is not int or not 1<=x<=11 for x in profile) or len(set(profile))!=len(profile) or type(workers) is not int or not 1<=workers<=100 or type(minutes) is not int or not 1<=minutes<=10080:raise ValueError('Invalid session settings')
    id=secrets.token_hex(16);logpath=RUNTIME/(id+'.log');env=os.environ.copy();env['IPSCANNER_OUT']=str(RUNTIME/(id+'.csv'))
    with lock:
     # 4 concurrent sessions: protect host from accidental resource exhaustion.
     if sum(running(x) for x in sessions)>=4:raise ValueError('Maximum 4 concurrent sessions')
     with logpath.open('wb') as log:
      os.chmod(logpath,0o600)
      p=subprocess.Popen([sys.executable,'-u',str(ROOT/'ipscanner.py')],stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
     processes[id]=p;s={'id':id,'pid':p.pid,'profile':' + '.join(profiles[x-1] for x in profile),'created':time.time()};sessions.append(s);persist()
     p.stdin.write(f"y\ny\n{','.join(map(str,profile))}\n{workers}\n{minutes}\nn\n".encode());p.stdin.close()
    self.response(200,{'id':id})
   elif path=='/api/stop':
    with lock:
     s=next((s for s in sessions if s['id']==d.get('id')),None)
     if not s:self.response(404,{'error':'Session not found'});return
     end(s)
    self.response(200,{'ok':True})
   else:self.response(404,{'error':'Not found'})
  except (ValueError,KeyError,json.JSONDecodeError) as e:self.response(400,{'error':str(e)})
  except Exception as e:self.response(500,{'error':'Session operation failed: '+type(e).__name__})

class Server(http.server.ThreadingHTTPServer):daemon_threads=True;allow_reuse_address=True
server=Server(('127.0.0.1',0),Handler);PORT.write_text(str(server.server_port));os.chmod(PORT,0o600)
for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,shutdown)
print('Local dashboard: http://127.0.0.1:'+str(server.server_port)+'/#'+token,flush=True)
cf=str(ROOT/'cloudflared') if os.access(ROOT/'cloudflared',os.X_OK) else shutil.which('cloudflared') or str(ROOT/'cloudflared')
if os.path.isfile(cf) and os.access(cf,os.X_OK):
 try:
  tunnel=subprocess.Popen([cf,'tunnel','--no-autoupdate','--url',f'http://127.0.0.1:{server.server_port}'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
  TUNNELPID.write_text(str(tunnel.pid));os.chmod(TUNNELPID,0o600)
  def read_tunnel():
   for line in tunnel.stdout:
    match=re.search(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com',line)
    if match:print('PRIVATE DASHBOARD LINK: '+match.group(0)+'/#'+token,flush=True)
   print('Cloudflare tunnel stopped; local dashboard remains available.',flush=True)
  threading.Thread(target=read_tunnel,daemon=True).start()
 except OSError as e:print('Cloudflare could not start:',e,flush=True)
else:print('cloudflared not installed. Run bash install.sh, or use the local dashboard over SSH.',flush=True)
server.serve_forever()
