"""Deterministic 30 Hz synthetic landmarks through Studio JS and MuJoCo, no webcam."""

import json, subprocess, time, csv
from studio import Lab, ROOT

lab = Lab()
js = (ROOT / "test_mapping.cjs").read_text().split("let v=")[0]
js += """
let v=[0,0],rows=[]
for(let i=0;i<270;i++){
 const t=i/30
 const ramp=(t0,dt)=>Math.max(0,Math.min(1,(t-t0)/dt))
 const y=.35+.291*(ramp(.2,.66)-ramp(2.1,.66))+.001*Math.sin(i*1.9)
 const span=.27-.23*(ramp(1.2,.19)-ramp(8,.24))+.0014*Math.cos(i*2.5)
 v=mapped(palm(y,span),v)
 v=[Math.round(120*v[0])/120,Math.round(1000*v[1])/1000]
 rows.push(v)
}
console.log(JSON.stringify(rows))
"""
rows = json.loads(subprocess.check_output(["node", "-e", js], cwd=ROOT, text=True))
start = time.perf_counter()
hold = []
with (ROOT.parent / "evidence/gesture.csv").open("w", newline="") as fp:
    out = csv.writer(fp)
    out.writerow(
        [
            "time_s",
            "lower_fraction",
            "grasp_fraction",
            "command",
            "pad_mm",
            "rise_mm",
            "table",
        ]
    )
    for i, (z, g) in enumerate(rows):
        now = i / 30
        lab.command(dict(c="manual", cam=True, g=g, z=z, limit=True), now)
        lab.advance(now, round((i + 1) * 1000 / 30) - round(i * 1000 / 30))
        s = lab.status()
        out.writerow([s["time"], z, g, s["cmd"], s["pad"], s["rise"], s["table"]])
        if 2.94 < now < 7.95:
            hold.append(s["rise"])
print(
    "Duration",
    round(s["time"], 3),
    "s. Synthetic input rate 30 Hz. Minimum hold rise",
    min(hold),
    "mm. Returned",
    s["table"],
    "RTF",
    9 / (time.perf_counter() - start),
)
assert min(hold) > 100 and s["table"] and not s["limited"] and rows[-1] == [0, 0]
