import json,os,pathlib,re,shutil,signal,subprocess,sys,tempfile,time,unittest,urllib.error,urllib.request

class DashboardTest(unittest.TestCase):
 def test_auth_start_and_stop(self):
  root=pathlib.Path(__file__).resolve().parents[1]
  with tempfile.TemporaryDirectory() as temp:
   p=pathlib.Path(temp);shutil.copy(root/'web_server.py',p);shutil.copytree(root/'web',p/'web')
   (p/'cloudflared').write_text('#!/bin/sh\necho https://fake-test.trycloudflare.com\nsleep 60\n');os.chmod(p/'cloudflared',0o755)
   (p/'ipscanner.py').write_text("import time\nfor _ in range(6): input()\nprint('fake session running',flush=True)\ntime.sleep(60)\n")
   env=os.environ.copy();env['HOME']=temp
   server=subprocess.Popen([sys.executable,'-u',str(p/'web_server.py')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env,start_new_session=True)
   try:
    line=server.stdout.readline().strip();match=re.search(r'http://127\.0\.0\.1:(\d+)/#(.+)$',line);self.assertIsNotNone(match,line);base='http://127.0.0.1:'+match.group(1);token=match.group(2)
    self.assertIn('PRIVATE DASHBOARD LINK: https://fake-test.trycloudflare.com/#',server.stdout.readline())
    def req(path,body=None,auth=True):
     headers={'Authorization':'Bearer '+token} if auth else {}
     if body is not None:headers['Content-Type']='application/json'
     request=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
     try:
      with urllib.request.urlopen(request,timeout=5) as r:return r.status,json.load(r)
     except urllib.error.HTTPError as e:return e.code,json.load(e)
    self.assertEqual(req('/api/status',auth=False)[0],401)
    status,info=req('/api/status');self.assertEqual(status,200);self.assertGreater(info['memory']['total_bytes'],0);self.assertGreater(info['memory']['app_rss_bytes'],0)
    self.assertEqual(req('/api/start',{'profile':4,'workers':1,'minutes':1,'authorized':False})[0],400)
    status,data=req('/api/start',{'profile':4,'workers':1,'minutes':1,'authorized':True});self.assertEqual(status,200);id=data['id']
    deadline=time.time()+3
    while time.time()<deadline:
     _,detail=req('/api/session?id='+id)
     if 'fake session running' in detail['log']:break
     time.sleep(.05)
    self.assertIn('fake session running',detail['log'])
    self.assertEqual(req('/api/stop',{'id':id})[0],200)
    deadline=time.time()+3
    while time.time()<deadline:
     _,state=req('/api/status')
     if not state['sessions'][0]['running']:break
     time.sleep(.05)
    self.assertFalse(state['sessions'][0]['running'])
   finally:
    os.killpg(server.pid,signal.SIGTERM)
    try:server.wait(timeout=5)
    except subprocess.TimeoutExpired:os.killpg(server.pid,signal.SIGKILL);server.wait()
    server.stdout.close();server.stderr.close()

if __name__=='__main__':unittest.main()
