"""Collect 10 repeatable C simulator runs. Cannot open a physical port."""
from pathlib import Path
import csv
import json
import queue
import statistics
import time

from tri_cli import Link

ROOT = Path(__file__).resolve().parents[1]


def trial(n):
    link = Link(sim=str(ROOT / 'tests/firmware/sim_device'))
    events = []

    def wait(t, **fields):
        end = time.monotonic()+5
        while time.monotonic()<end:
            try:
                x=link.q.get(timeout=.2)
            except queue.Empty:
                continue
            events.append(x)
            if x['t']==t and all(x.get(k)==v for k,v in fields.items()):
                return x
        raise RuntimeError((t,fields))

    def ack(c,**kw):
        a=wait('ack',seq=link.send(c,**kw))
        if a.get('ok')!=1:
            raise RuntimeError(a)

    try:
        wait('hello',idf='sim',st='DISARMED')
        ack('CAL_START')
        ack('CAL_REST',n=200)
        rest=wait('cal',ph='rest',ok=1)
        for _ in range(3):
            ack('CAL_PRESS')
            link.raw('#press 400')
            time.sleep(.58)
            link.raw('#press 0')
            time.sleep(.28)
            ack('CAL_PRESS_END')
        ack('CAL_ACCEPT')
        cal=wait('cal',ph='accept',ok=1)
        ack('ARM',mode='normal')
        link.send('SET',g=0,w=500,en=0)
        for _ in range(30):
            link.send('SET',g=800,w=500,en=1)
            time.sleep(.05)
        hit=wait('ev',e='LIMIT')
        for _ in range(10):
            link.send('PING')
            time.sleep(.05)
        hold=wait('tel',stop='COMMS',act=0,lim=1)
        if not (0<hit['g']==hold['cm_g']<hold['rq_g']==800 and hit['comp']>=cal['thr']):
            raise RuntimeError('Unexpected latch or command')
        ack('RELEASE')
        wait('tel',cm_g=0,lim=0)
        ack('DISARM')
        wait('tel',arm=0,st='DISARMED')
        rows=[x for x in events if x['t']=='tel']
        start=rows[0]['us']
        trace=[dict(ms=round((x['us']-start)/1000),state=x['st'],signal=x['flt']-cal['base'],
                    request=x['rq_g'],cmd=x['cm_g'],stop=x['stop'],lim=x['lim'],arm=x['arm']) for x in rows]
        stats=dict(run=n,source='C simulator',rest_dev_counts=rest['dev'],span_counts=cal['span'],
                   threshold_counts=cal['thr'],release_counts=cal['rel'],request=hold['rq_g'],
                   held_command=hit['g'],watchdog=hold['stop'],end=rows[-1]['st'])
        return stats,trace,events
    finally:
        link.sim.terminate()
        link.sim.wait()


if __name__=='__main__':
    out=ROOT/'evidence'
    out.mkdir(exist_ok=True)
    stats=[]
    for i in range(1,11):
        row,trace,events=trial(i)
        stats.append(row)
        print(row,flush=True)
        if i==1:
            (out/'cycle.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in events))
            (out/'controller.json').write_text(json.dumps(dict(meta=row,trace=trace)))
        with (out/'trials.csv').open('w') as f:
            writer=csv.DictWriter(f,fieldnames=row.keys())
            writer.writeheader()
            writer.writerows(stats)
    values=[r['held_command'] for r in stats]
    print('command min / mean / max / sample SD', min(values),statistics.mean(values),
          max(values),statistics.stdev(values))
