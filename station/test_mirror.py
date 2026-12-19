"""Synthetic landmarks to JS, Lab manual interface and real cap solver."""

import csv, json, subprocess
from studio import Lab, ROOT
import numpy as np

js = """
import fs from 'node:fs'
import {Twist} from './twist.mjs'
const read=f=>fs.readFileSync(f,'utf8'),ui=read('studio.js'),scene=read('mirror.js')
const bits=ui.slice(ui.indexOf('function metrics('),ui.indexOf("$('enable').onclick"))+
 scene.slice(scene.indexOf('function gestureInput'),scene.indexOf('async function beginMirror'))+
 scene.slice(scene.indexOf('function exampleHand'),scene.indexOf('async function runExample'))
const run=new Function('clamp01','Twist',bits+`
const met=p=>metrics(p.map(k=>[k.x*480/330,k.y]))
const anchor=met(exampleHand(0)), fist=met(exampleHand(2.2)),twist=new Twist()
let old=[0,0], rows=[]
for(let i=0;i<1250;i++){
 const p=exampleHand(i/25),w=twist.sample(p,i*40,480/330)
 if(w===null)throw Error('tracking failed')
 old=gestureInput(met(p),old,anchor,fist,null)
 rows.push([Math.round(old[0]*120)/120,Math.round(w*1000)/1000,Math.round(old[1]*1000)/1000])
}
return rows`)
console.log(JSON.stringify(run(x=>Math.min(1,Math.max(0,x)),Twist)))
"""
rows = json.loads(
    subprocess.check_output(
        ["node", "--input-type=module", "-e", js], text=True, cwd=ROOT
    )
)
token = "m" * 36


def setup():
    lab = Lab()
    lab.command(dict(c="bottle"), 0)
    lab.command(dict(c="follow", token=token), 0)
    return lab


def motion(z, w, g):
    return dict(
        c="manual", cam=True, token=token, rotate=True, w=w, g=g, z=z, assist=True
    )


lab = setup()
lab.command(motion(1, 0, 0), 0)
lab.advance(0.1, 100)
lab.advance(0.26, 160)
assert lab.lost and not lab.running
for x in [motion(0, 0, 1), dict(c="demo")]:
    try:
        lab.command(x, 0.27)
    except ValueError:
        pass
    else:
        raise AssertionError("stale or incorrect command accepted")
lab = setup()
for i, (z, w, g) in enumerate(rows[:160]):
    lab.command(motion(z, w, 0), i * 0.04)
    lab.advance(i * 0.04, 40)
assert not lab.h.free and abs(lab.status()["turn"]) < 2
print("Timeout, stale input, wrong scene and open fingers passed")
lab = setup()
lift = None
held = []
with open(ROOT.parent / "evidence/mirror.csv", "w") as f:
    writer = csv.writer(f)
    writer.writerow(
        [
            "time_s",
            "z",
            "w",
            "grip",
            "turn_deg",
            "rise_mm",
            "pad_N",
            "A_N",
            "B_N",
            "free",
        ]
    )
    for i, (z, w, g) in enumerate(rows):
        if lift is not None:
            z, w, g = max(0.08, 1 - (i - lift) / 30), endw, 1
        lab.command(motion(z, w, g), i * 0.04)
        lab.advance(i * 0.04, 40)
        s = lab.status()
        assert not s["auto"] and s["limit"]
        writer.writerow(
            [s["time"], z, w, g, s["turn"], s["rise"], *s["forces"], s["free"]]
        )
        if s["free"] and lift is None:
            lift = i
            endw = w
            print("Unthreaded at", s["time"], "seconds, angle", s["turn"])
        if lift is not None and i - lift >= 40:
            held.append(s["rise"])
            assert not s["table"] and min(s["forces"]) > 0.01
            if len(held) >= 51:
                break
assert len(held) == 51 and min(held) > 90
print("2 s minimum rise mm", min(held))
lab.command({"c": "STOP"}, 60)
before = lab.h.d.qpos.copy()
lab.advance(61, 100)
np.testing.assert_equal(lab.h.d.qpos, before)
try:
    lab.command(motion(1, 0, 1), 61)
except ValueError:
    print("Stop revoked camera session")
else:
    raise AssertionError("late packet")
