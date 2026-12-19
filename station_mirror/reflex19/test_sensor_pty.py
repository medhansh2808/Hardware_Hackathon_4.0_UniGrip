"""Linux only. Exercise pyserial and the actual C simulator via a local PTY."""
import os
from pathlib import Path
import pty
import json
import subprocess
import threading
import time
import tty
import sys
from host.tri_cli import Link

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'station'))
from reflex import Pad

master,slave=pty.openpty()
tty.setraw(slave)
link=Link(port=os.ttyname(slave))
link.stamp_rx=True
sim=subprocess.Popen([str(root/'tests/firmware/sim_device')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
wire=[]
running=True
def board():
    for line in sim.stdout:
        if not running:
            return
        os.write(master,line)
def host():
    with os.fdopen(os.dup(master),'rb') as stream:
        while running:
            line=stream.readline()
            if not line or not running:
                return
            wire.append(json.loads(line)['c'])
            sim.stdin.write(line)
            sim.stdin.flush()
def apply(n):
    sim.stdin.write(('#press %d\n'%n).encode())
    sim.stdin.flush()
def until(predicate,max_s=2):
    end=time.monotonic()+max_s
    while time.monotonic()<end:
        now=time.monotonic()
        p.poll(now)
        if predicate():
            return
        time.sleep(.01)
    raise RuntimeError((p.phase,p.prompt,wire))
try:
    for fn in (board,host):
        threading.Thread(target=fn,daemon=True).start()
    p=Pad(link,False)
    until(lambda:p.phase=='idle')
    time.sleep(.25)
    p.poll(time.monotonic())
    until(lambda:p.fresh(time.monotonic()))
    p.start(time.monotonic())
    for i in range(3):
        until(lambda:p.phase=='press',6)
        apply(400)
        until(lambda:p.phase=='release')
        apply(0)
    until(lambda:p.phase=='ready')
    print('Simulated serial calibration',p.cal,p.tel['st'])
    apply(400)
    until(lambda:p.tel['flt']-p.cal['base']>p.cal['thr'])
    assert p.guard(time.monotonic(),.07,.15)==.07
    assert p.guard(time.monotonic(),.12,.15)==.07
    apply(0)
    until(lambda:p.tel['flt']-p.cal['base']<p.cal['rel'])
    assert p.guard(time.monotonic(),0,0) is None
    assert p.tel['arm']==0 and p.tel['st']=='DISARMED'
    assert set(wire)<=set('HELLO DISARM CAL_ABORT CAL_START CAL_REST CAL_PRESS CAL_PRESS_END CAL_ACCEPT'.split())
    print('Captured writes',wire)
    print('PASS · simulated USB transport, disarmed virtual stop and release')
finally:
    running=False
    sim.terminate()
    sim.wait()
