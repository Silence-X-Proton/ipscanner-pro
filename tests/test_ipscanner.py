import csv, importlib.util, io, os, tempfile, time, unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('ipscanner',os.path.join(os.path.dirname(__file__),'..','ipscanner.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class Response:
 def __init__(self,data=None,content=b''):self.data=data;self.content=content
 def raise_for_status(self):pass
 def json(self):return self.data

class FakeSession:
 def __init__(self,fail=False):self.fail=fail
 def get(self,url,**kwargs):
  if 'api.ipify' in url:return Response({'ip':'8.8.8.8'})
  if 'httpbin' in url:return Response({'origin':'8.8.8.8'})
  if 'ipwho' in url:return Response({'success':True,'connection':{'asn':15169,'isp':'Test'}})
  if 'speed.cloudflare' in url:return Response(content=b'x'*(100 if self.fail else 262144))
  if 'proxycheck' in url:return Response({'8.8.8.8':{'proxy':'no','type':'Residential'}})
  raise AssertionError(url)

class Tests(unittest.TestCase):
 def setUp(self):m.stop.clear()
 def test_random_port_selection(self):
  self.assertEqual(len(m.COMMON),19)
  with patch.object(m.random,'randrange',return_value=1),patch.object(m.random,'choice',return_value=1080):
   self.assertEqual(m.pick_port(),1080)
  with patch.object(m.random,'randrange',return_value=0),patch.object(m.random,'randint',return_value=54321):
   self.assertEqual(m.pick_port(),54321)
 def test_complete_proxy_pipeline(self):
  with patch.object(m,'session',return_value=FakeSession()):
   row=m.test_proxy('127.0.0.1',1234,'SOCKS5',time.monotonic()+30)
  self.assertEqual(row['exit_ip'],'8.8.8.8');self.assertEqual(row['ip_type'],'Residential');self.assertEqual(row['proxy'],'socks5h://127.0.0.1:1234');self.assertGreater(row['speed_mbps'],0)
 def test_incomplete_speed_is_rejected(self):
  with patch.object(m,'session',return_value=FakeSession(True)):
   self.assertIsNone(m.test_proxy('127.0.0.1',1234,'HTTP',time.monotonic()+30))
 def test_deadline_does_not_connect(self):
  with patch.object(m.socket,'create_connection') as sock:
   self.assertEqual(m.check('127.0.0.1',1234,'test',time.monotonic()-1),[]);sock.assert_not_called()
 def test_csv_append(self):
  with tempfile.TemporaryDirectory() as d, patch.object(m,'OUT',os.path.join(d,'results.csv')):
   row=dict.fromkeys(m.FIELDS,'');row.update(proxy='http://127.0.0.1:8',exit_ip='8.8.8.8',isp='Test',speed_mbps=1,ip_type='unknown')
   with patch('builtins.print'):m.save(row);m.save(row)
   with open(m.OUT,newline='') as f:items=list(csv.DictReader(f))
   self.assertEqual(len(items),2);self.assertEqual(items[0]['proxy'],row['proxy'])
 def test_permission_refusal(self):
  with patch('builtins.input',return_value='n'),patch('builtins.print'),patch.object(m,'get_prefixes') as get:
   m.main();get.assert_not_called()

if __name__=='__main__':unittest.main()
