#!/usr/bin/env python3
"""IPScanner Pro: proxy testing for authorized networks only."""
import csv, ipaddress, os, random, resource, socket, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import requests

PROFILES = {
 'India — Jio': [55836], 'India — Airtel': [24560,45609], 'India — Vodafone Idea': [55410],
 'United States': [7922], 'Germany': [3320], 'South Korea': [4766],
 'United Kingdom': [2856], 'Japan': [4713],
}
COMMON = [1080,1081,3128,8080,8081,8888,8000,8001,8008,8118,8123,8443,9050,9150,4145,4153,5678,80,443]
FIELDS = ['checked_utc','network_label','proxy','protocol','exit_ip','second_exit_ip','same_exit','asn','isp','latency_ms','speed_mbps','ip_type','ip_type_source']
OUT=os.environ.get('IPSCANNER_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results.csv'))
T=threading.local(); lock=threading.Lock(); stop=threading.Event()

def session():
 if not hasattr(T,'s'): T.s=requests.Session(); T.s.trust_env=False
 return T.s

def memory_limit():
 # Use the lower of physical RAM and cgroup limit, when present.
 pages=os.sysconf('SC_PHYS_PAGES'); size=os.sysconf('SC_PAGE_SIZE'); total=pages*size
 for path in ['/sys/fs/cgroup/memory.max','/sys/fs/cgroup/memory/memory.limit_in_bytes']:
  try:
   v=open(path).read().strip()
   if v.isdigit() and 0<int(v)<total: total=int(v)
  except OSError: pass
 print(f'🧠 Available RAM ceiling: {total/1024**3:.2f} GiB')
 ans=input('Set process virtual-memory limit to 85%? [y/N]: ').strip().lower()
 if ans=='y':
  ratio=.85
  if input('Use up to 90% instead? [y/N]: ').strip().lower()=='y': ratio=.90
  ceiling=int(total*ratio)
  try:
   _,hard=resource.getrlimit(resource.RLIMIT_AS)
   if hard != resource.RLIM_INFINITY: ceiling=min(ceiling,hard)
   resource.setrlimit(resource.RLIMIT_AS,(ceiling,hard))
   print(f'🛡️ Process virtual-memory cap: {ceiling/1024**3:.2f} GiB; RAM is not reserved.')
  except (ValueError,OSError) as e: print('⚠️ Memory cap unavailable:',e)

def get_prefixes(asn):
 r=requests.get('https://stat.ripe.net/data/announced-prefixes/data.json',params={'resource':f'AS{asn}'},timeout=25);r.raise_for_status(); result=[]
 for x in r.json().get('data',{}).get('prefixes',[]):
  try:
   n=ipaddress.ip_network(x['prefix'],strict=False)
   if n.version==4 and n.is_global and n.num_addresses>=4: result.append(n)
  except (KeyError,ValueError): pass
 return result

def pick_ip(nets):
 n=random.choices(nets,weights=[x.num_addresses for x in nets],k=1)[0]
 return str(n.network_address+random.randint(1,n.num_addresses-2))

def pick_port():
 # Three quarters of attempts target commonly used ports; the rest use any TCP port.
 if random.randrange(4) != 0:
  return random.choice(COMMON)
 return random.randint(1,65535)

def lookup_type(ip):
 try:
  r=session().get('https://proxycheck.io/v2/'+ip,params={'vpn':1,'asn':1},timeout=8);r.raise_for_status();j=r.json();d=j.get(ip,{})
  # When proxy=yes, type is generally proxy protocol, not residential type.
  return (d.get('type','unknown') if d.get('proxy')=='no' else 'unknown'), 'proxycheck.io'
 except Exception:return 'unknown','unavailable'

def test_proxy(host,port,protocol,deadline):
 if stop.is_set() or time.monotonic()>=deadline:return None
 scheme={'HTTP':'http','SOCKS4':'socks4a','SOCKS5':'socks5h'}[protocol]
 url=f'{scheme}://{host}:{port}';p={'http':url,'https':url}
 try:
  s=session();t=time.monotonic();r=s.get('https://api.ipify.org?format=json',proxies=p,timeout=7,allow_redirects=False);r.raise_for_status();exitip=str(ipaddress.ip_address(r.json()['ip']));lat=round((time.monotonic()-t)*1000)
  if stop.is_set() or time.monotonic()>=deadline:return None
  r=s.get('https://httpbin.org/ip',proxies=p,timeout=7,allow_redirects=False);r.raise_for_status();exit2=str(ipaddress.ip_address(r.json()['origin'].split(',')[0].strip()))
  if stop.is_set() or time.monotonic()>=deadline:return None
  info=s.get('https://ipwho.is/'+exitip,timeout=8);info.raise_for_status();data=info.json()
  if not data.get('success'):return None
  conn=data.get('connection') or {}; t=time.monotonic()
  r=s.get('https://speed.cloudflare.com/__down?bytes=262144',proxies=p,timeout=10,allow_redirects=False,headers={'Accept-Encoding':'identity'});r.raise_for_status();n=len(r.content);elapsed=time.monotonic()-t
  if n!=262144 or elapsed<=0:return None
  typ,source=lookup_type(exitip)
  return {'checked_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'network_label':'','proxy':url,'protocol':protocol,'exit_ip':exitip,'second_exit_ip':exit2,'same_exit':exitip==exit2,'asn':conn.get('asn'),'isp':conn.get('isp'),'latency_ms':lat,'speed_mbps':round(n*8/elapsed/1e6,2),'ip_type':typ,'ip_type_source':source}
 except (requests.RequestException,ValueError,KeyError,TypeError):return None

def check(host,port,label,deadline):
 if stop.is_set() or time.monotonic()>=deadline:return []
 try:
  with socket.create_connection((host,port),timeout=1.2):pass
 except OSError:return []
 found=[]
 for proto in ['HTTP','SOCKS4','SOCKS5']:
  if stop.is_set() or time.monotonic()>=deadline:break
  row=test_proxy(host,port,proto,deadline)
  if row:row['network_label']=label;found.append(row)
 return found

def save(row):
 with lock:
  exists=os.path.isfile(OUT) and os.path.getsize(OUT)>0
  with open(OUT,'a',newline='',encoding='utf-8') as f:
   w=csv.DictWriter(f,fieldnames=FIELDS)
   if not exists:w.writeheader()
   w.writerow(row);f.flush()
 print(f"\033[92m✅ {row['proxy']} | exit {row['exit_ip']} | {row['isp']} | {row['speed_mbps']} Mbps | {row['ip_type']}\033[0m",flush=True)

def ask_int(prompt,lo,hi):
 while True:
  try:
   n=int(input(prompt));
   if lo<=n<=hi:return n
  except ValueError:pass
  print(f'Enter a number between {lo} and {hi}.')

def main():
 print('\033[96m\n🌐 IPSCANNER PRO  |  Authorized testing only\033[0m')
 print('Use only on ranges and ports you have permission to test. Publicly announced != authorized.')
 if input('Do you have permission for ALL selected networks? [y/N]: ').strip().lower()!='y':return
 if input('Start scanner? [y/N]: ').strip().lower()!='y':return
 keys=list(PROFILES)
 print('\n🇮🇳 1 India — all networks\n🌍 2 All foreign networks\n🌐 3 All profiles')
 for i,k in enumerate(keys,4):print(f'{i} {k}')
 while True:
  try:
   choices=[int(x.strip()) for x in input('Choose up to two profiles (comma separated): ').split(',')]
   if 1<=len(choices)<=2 and len(set(choices))==len(choices) and all(1<=c<=len(keys)+3 for c in choices):break
  except ValueError:pass
  print('Enter one or two different profile numbers.')
 chosen=[]
 for choice in choices:
  for key in (keys[:3] if choice==1 else keys[3:] if choice==2 else keys if choice==3 else [keys[choice-4]]):
   if key not in chosen:chosen.append(key)
 workers=ask_int('Parallel workers (1–100): ',1,100)
 minutes=ask_int('Duration in minutes: ',1,10080)
 memory_limit()
 groups=[]
 for name in chosen:
  for asn in PROFILES[name]:
   try:
    nets=get_prefixes(asn);print(f'🔎 {name} AS{asn}: {len(nets)} IPv4 prefixes')
    if nets:groups.append((name,asn,nets))
   except Exception as e:print(f'⚠️ {name} AS{asn}: {type(e).__name__}')
 if not groups:print('No prefixes available.');return
 deadline=time.monotonic()+minutes*60;roundno=0
 print(f'📄 Live results: {OUT}\nResidential classification is an estimate, not proof. Ctrl+C stops.',flush=True)
 try:
  pool=ThreadPoolExecutor(max_workers=workers)
  try:
   pending=set();count=0;seen=set()
   print(f'🎲 Random IP + random port per attempt | {len(COMMON)} common ports (75%) | random TCP ports (25%)',flush=True)
   def submit():
    nonlocal roundno
    if stop.is_set() or time.monotonic()>=deadline:return False
    name,asn,nets=groups[roundno%len(groups)];roundno+=1
    # Exact target deduplication for this process/session, across all profiles.
    for _ in range(1000):
     host=pick_ip(nets);port=pick_port();target=(host,port)
     if target not in seen:
      seen.add(target);break
    else:
     print('⚠️ Could not find a new target; stopping.',flush=True);return False
    pending.add(pool.submit(check,host,port,name,deadline));return True
   for _ in range(workers*2):
    if not submit():break
   while pending and time.monotonic()<deadline:
    done,pending=wait(pending,timeout=1,return_when=FIRST_COMPLETED)
    for f in done:
     count+=1
     try:
      for row in f.result():save(row)
     except Exception as e:print('⚠️ Check error:',type(e).__name__)
     submit()
    if done and count%2000<len(done):print(f'📊 {count:,} random IP:port attempts completed',flush=True)
   for f in pending:f.cancel()
  finally:
   stop.set()
   pool.shutdown(wait=True, cancel_futures=True)
 except KeyboardInterrupt:stop.set();print('\n🛑 Stopped; saved results retained.')
 finally:stop.set()
 print('🏁 Scan finished. Results:',OUT)

if __name__=='__main__':main()
