"""Optional smoke test: local CONNECT proxy forwards to public test endpoints."""
import importlib.util, pathlib, select, socket, socketserver, threading, time
p=pathlib.Path(__file__).resolve().parents[1]/'ipscanner.py'
s=importlib.util.spec_from_file_location('scanner',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Handler(socketserver.StreamRequestHandler):
 def handle(self):
  try:
   line=self.rfile.readline(4096).decode('ascii').strip();parts=line.split()
   while self.rfile.readline(8192) not in (b'\r\n',b'\n',b''):pass
   if len(parts)!=3 or parts[0]!='CONNECT':return
   host,port=parts[1].rsplit(':',1)
   if host not in {'api.ipify.org','httpbin.org','speed.cloudflare.com'}:return
   with socket.create_connection((host,int(port)),timeout=8) as upstream:
    self.wfile.write(b'HTTP/1.1 200 Connection established\r\n\r\n');self.wfile.flush()
    self.connection.settimeout(None);upstream.settimeout(None)
    while True:
     ready,_,_=select.select([self.connection,upstream],[],[],10)
     if not ready:return
     for src in ready:
      data=src.recv(65536)
      if not data:return
      (upstream if src is self.connection else self.connection).sendall(data)
  except (OSError,ValueError):return
class Server(socketserver.ThreadingTCPServer):allow_reuse_address=True;daemon_threads=True
with Server(('127.0.0.1',0),Handler) as server:
 threading.Thread(target=server.serve_forever,daemon=True).start()
 row=m.test_proxy('127.0.0.1',server.server_address[1],'HTTP',time.monotonic()+60)
 assert row is not None,'Local proxy smoke test failed; one external test endpoint may be blocked.'
 print('Local HTTP CONNECT end-to-end: PASS');print('speed_mbps:',row['speed_mbps'],'same_exit:',row['same_exit'])
 server.shutdown()
