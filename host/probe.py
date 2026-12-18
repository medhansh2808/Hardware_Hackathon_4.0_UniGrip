"""Non-arming USB check. Do this with servo power disconnected."""
from tri_cli import Link
import argparse,csv,time,queue,sys
p=argparse.ArgumentParser()
g=p.add_mutually_exclusive_group(required=True)
g.add_argument('--port');g.add_argument('--sim')
p.add_argument('--csv',default='probe.csv')
a=p.parse_args()
l=Link(a.port,a.sim)
try:
    l.send('HELLO')
    h=l.wait(lambda m:m.get('t')=='hello')
    if not h or h.get('fw')!='0.2.0' or h.get('st')!='DISARMED' or [h.get(k) for k in ['grasp_gpio','wrist_gpio','touch_gpio']]!=[9,10,13]:
        sys.exit('Wrong firmware, unsafe state or no HELLO. Check USB and board.')
    l.send('NOISE',n=300)
    until=time.monotonic()+10
    samples=[]
    with open(a.csv,'w',newline='') as f:
        writer=csv.writer(f);keys='us st raw flt sok cm_g cm_w arm endstop'.split();writer.writerow(keys)
        while time.monotonic()<until:
            try:m=l.q.get(timeout=.2)
            except queue.Empty:continue
            if m.get('t')=='tel':
                if m['arm']:sys.exit('Unexpected armed state')
                writer.writerow([m[k] for k in keys]);samples.append(m)
            elif m.get('t')=='noise':
                print(m);break
        else:sys.exit('Missing noise report. Check touch driver and data link.')
    if not samples or not all(m['sok'] for m in samples):sys.exit('Missing or invalid touch telemetry')
    if any(m['endstop'] for m in samples):sys.exit('NC contact open or disconnected')
    print('Simulation' if l.sim else 'Physical port',len(samples),'telemetry rows in',a.csv)
    print('Link and sample availability only. Electrode response still requires a press test.')
finally:
    if l.sim:l.sim.terminate();l.sim.wait()
    else:l.ser.close()
