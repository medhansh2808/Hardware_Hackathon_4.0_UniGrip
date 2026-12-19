"""Generate a standalone HTML report from a fresh controller simulation.

Run from repository root on Linux with Python 3.9+ and a C compiler:
    make -B -C tests/firmware sim_device
    python3 host/reflex_report.py
No serial or webcam input. Only host/check_sim.py supplies the evidence.
"""
import html
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def validate(log):
    lines = log.strip().splitlines()
    if not lines or lines[-1] != "PASS simulation only":
        raise ValueError("Incomplete simulation")
    events = iter(json.loads(line) for line in lines[:-1])

    def take(**fields):
        for event in events:
            if all(event.get(k) == v for k, v in fields.items()):
                return event
        raise ValueError(f"Missing ordered event {fields}")

    take(t="hello", idf="sim", st="DISARMED")
    take(t="cal", ph="accept", ok=1)
    take(t="ack", c="ARM", ok=1, st="READY")
    hit = take(t="ev", e="LIMIT")
    hold = take(t="tel", st="TACTILE_LIMIT", lim=1, act=0, stop="COMMS", prot=1)
    if not (0 < hit["thr"] <= hit["comp"] and
            0 < hit["g"] == hold["cm_g"] < hold["rq_g"] <= 1000):
        raise ValueError("Threshold, latch or requested command mismatch")
    take(t="ack", c="RELEASE", ok=1)
    take(t="tel", lim=0, cm_g=0, st="READY")
    take(t="ack", c="DISARM", ok=1)
    take(t="tel", arm=0, st="DISARMED")
    return int(hold["rq_g"]), int(hit["g"]), int(hit["comp"]), int(hit["thr"])


def page(log):
    request, held, signal, threshold = validate(log)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>UniGrip | Tactile stop</title>
<style>
body{{background:#0c1721;color:#f0f6ff;font:18px/1.55 system-ui;margin:7vh auto;padding:0 5%;max-width:850px}}
header,strong,summary{{color:#62efcb}}header{{font:600 14px monospace;letter-spacing:2px}}
h1{{font-size:clamp(32px,5vw,54px);line-height:1.07}}
section{{padding:5%;border-radius:18px;background:#192b39}}
b{{float:right}}i{{display:block;background:#354753;border-radius:8px;margin:8px 0 20px}}
span{{display:block;height:18px;border-radius:8px;background:#63ebcf}}pre{{overflow:auto}}
summary{{cursor:pointer}}small{{color:#b4c8da}}
</style><header>UNIGRIP / TEAM 35 · CONTROLLER SIMULATION</header>
<h1>Contact stopped further closure.</h1>
<section>Requested grip <b>{request} / 1000</b>
<i><span style="width:{request/10}%;background:#ffbd63"></span></i>
Command held at contact <b>{held} / 1000</b><i><span style="width:{held/10}%"></span></i>
<small>These are command units. No physical force or position was measured.</small></section>
<p><strong>01 · Contact</strong> The simulated signal reached {signal} counts against a threshold of {threshold}.</p>
<p><strong>02 · Watchdog</strong> Motion requests stopped while pings continued. The controller reported COMMS with the same latched command.</p>
<p><strong>03 · Release</strong> The command returned to zero and the controller disarmed.</p>
<details><summary>Inspect the simulation log</summary><pre>{html.escape(log)}</pre></details></html>"""


if __name__ == "__main__":
    run = subprocess.run([sys.executable, str(Path(__file__).with_name("check_sim.py"))],
                         check=True, stdout=subprocess.PIPE, text=True, timeout=30)
    report = page(run.stdout)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix="UniGrip_",
                                     suffix=".html", delete=False) as output:
        output.write(report)
        print("Simulation passed. Open", Path(output.name).as_uri())
