"""Embed only validated recorded simulator data in a standalone report."""
import csv
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
ev=root/'evidence'
def check(ok):
    if not ok:
        raise ValueError('Required simulation evidence missing or inconsistent')
a=json.loads((ev/'controller.json').read_text())
m=a['meta']
trace=a['trace']
trials=list(csv.DictReader((ev/'trials.csv').open()))
check(len(trials)==10 and all(r['source']=='C simulator' and r['watchdog']=='COMMS' and
      r['end']=='DISARMED' and 0<int(r['held_command'])<int(r['request']) for r in trials))
check(trace[-1]['state']=='DISARMED' and trace[-1]['cmd']==0)
check(any(x['lim'] and x['stop']=='COMMS' and x['cmd']==m['held_command']<x['request'] for x in trace))
check([int(x['run']) for x in trials]==list(range(1,11)))
check(all(str(v)==trials[0][k] for k,v in m.items()))
raw=[json.loads(x) for x in (ev/'cycle.jsonl').read_text().splitlines()]
rows=[x for x in raw if x['t']=='tel']
cal=next(x for x in raw if x.get('ph')=='accept' and x.get('ok')==1)
hit=next(x for x in raw if x.get('e')=='LIMIT')
check(raw[0].get('idf')=='sim' and raw[0]['st']=='DISARMED' and
      hit['g']==m['held_command'] and hit['comp']>=hit['thr']==cal['thr']==m['threshold_counts'])
check(trace==[dict(ms=round((x['us']-rows[0]['us'])/1000),state=x['st'],signal=x['flt']-cal['base'],
   request=x['rq_g'],cmd=x['cm_g'],stop=x['stop'],lim=x['lim'],arm=x['arm']) for x in rows])
check(trace[-1]['arm']==0 and any(x['stop']=='RELEASED' and x['cmd']==0 for x in trace))
pair=json.loads((ev/'egg_summary.json').read_text())
check([x['protected'] for x in pair]==[True,False])
check([s[1] for s in pair[0]['trace']]==[s[1] for s in pair[1]['trace']])
for item in pair:
    check(item['assumed_N']==3.2 and (item['peak_N']>item['assumed_N'])==(item['failure_ms'] is not None))
data=dict(controller=a,pair=pair,trials=[int(r['held_command']) for r in trials])
folder=root/'station'
template=(folder/'reflex_template.html').read_text()
(folder/'reflex.html').write_text(template.replace('__TRIAL_DATA__',json.dumps(data,allow_nan=False).replace('<','\\u003c')))
