"""Compare identical MuJoCo requests, with and without simulated pad limiting."""
import csv
import json
from engine import ROOT, Hand


def compare():
    out=ROOT.parent/'evidence'
    out.mkdir(exist_ok=True)
    data=[]
    for protect in (True,False):
        h=Hand(kind='egg')
        h.trip=.05
        rows=[]
        failed=None
        for i in range(8000):
            h.step(True,protect)
            if h.broken and failed is None:
                failed=i+1
            if i%20==0:
                st=h.status()
                rows.append([i,st['request'],st['cmd'],h.load,h.peak,int(h.broken)])
        data.append(dict(protected=protect,peak_N=h.peak,assumed_N=h.threshold,
                         failure_ms=failed,trace=rows))
    assert [r[1] for r in data[0]['trace']]==[r[1] for r in data[1]['trace']]
    with (out/'egg_pair.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow(['protected','ms','requested_fraction','cmd_fraction','load_N','peak_N','failure'])
        for r in data:
            writer.writerows([[int(r['protected'])]+x for x in r['trace']])
            print({k:v for k,v in r.items() if k!='trace'})
    (out/'egg_summary.json').write_text(json.dumps(data))
    return data


if __name__=='__main__':
    compare()
