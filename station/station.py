import subprocess,json,time,threading,http.server,urllib.parse as url,queue
lock=threading.RLock()
state={}
proc=None
seq=0
def send(cmd,**kw):
 global seq
 seq+=1
 line=cmd if cmd.startswith('#') else json.dumps(dict(c=cmd,seq=seq,**kw),separators=(',',':'))
 proc.stdin.write(line+'\n');proc.stdin.flush()
def reader(p):
 for line in p.stdout:
  m=json.loads(line)
  with lock:
   if p!=proc or p.poll()!=None:return
   if m['t']=='tel':state.update(m)
   if m['t']=='ack' and not m['ok']:state.update(error=str(m))
def calibrate(p):
 def action(cmd,delay,**kw):
  with lock:
   if p!=proc or p.poll()!=None:raise InterruptedError
   send(cmd,**kw)
  time.sleep(delay)
 try:
  action('CAL_START',.1);action('CAL_REST',2.35,n=200)
  for i in range(3):
   action('CAL_PRESS',.06);action('#press 400',.6);action('#press 0',.22);action('CAL_PRESS_END',.06)
  action('CAL_ACCEPT',.18);action('ARM',.1,mode='normal');action('SET',.1,en=0,g=0,w=500)
  with lock:
   if proc==p and p.poll()==None:state.update(ready=bool(state.get('arm')))
 except InterruptedError:pass
def reset(contact,thr):
 global proc
 if proc:proc.terminate();proc.wait()
 state.clear();state.update(ready=False)
 proc=subprocess.Popen(['tests/firmware/sim_device','--contact',str(contact)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 threading.Thread(target=reader,args=(proc,),daemon=True).start()
 send('HELLO');send('CFG',k='thr_pm',v=thr)
 threading.Thread(target=calibrate,args=(proc,),daemon=True).start()
class H(http.server.SimpleHTTPRequestHandler):
 extensions_map={'.mjs':'application/javascript','.wasm':'application/wasm'}
 def log_message(self,*a):pass
 def do_POST(self):
  if self.path!='/sim' or self.headers.get('X-Lab')!='1':return self.send_error(403)
  a=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  with lock:
   c=a['c']
   if c=='reset':reset(max(100,min(900,int(a['contact']))),max(300,min(750,int(a['thr']))))
   elif c=='halt' and proc.poll()==None:
    state.update(ready=False,st='DISARMED',arm=0);send('DISARM')
    proc.terminate();proc.wait();state.update(ready=False,st='DISARMED',arm=0)
   elif state['ready']:
    if c=='release':send('RELEASE')
    if c=='hold':send('STOP')
    if c=='start':send('SET',en=0,g=0,w=500)
    if c=='move':send('SET',en=1,g=max(0,min(1000,int(a['g']))),w=500)
   b=json.dumps(state).encode()
  self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b)
if __name__=='__main__':
 server=http.server.ThreadingHTTPServer(('127.0.0.1',8765),H)
 print('Open http://127.0.0.1:8765 in Brave. Ctrl+C to stop.')
 with lock:reset(620,500)
 try:server.serve_forever()
 finally:proc.terminate()
