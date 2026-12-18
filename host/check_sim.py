"""Computer-only protocol regression. No serial port can be selected here."""
from pathlib import Path
import time, json, queue
from tri_cli import Link
link=Link(sim=str(Path(__file__).resolve().parents[1]/"tests/firmware/sim_device"))
def wait(t,**match):
    until=time.monotonic()+5
    while time.monotonic()<until:
        try: m=link.q.get(timeout=.2)
        except queue.Empty:continue
        if m.get("t")==t and all(m.get(k)==v for k,v in match.items()):
            print(json.dumps(m),flush=True);return m
    raise RuntimeError((t,match))
def ack(c,**kw):
    seq=link.send(c,**kw)
    if not wait("ack",seq=seq)["ok"]: raise RuntimeError(c)
try:
    link.send("HELLO");wait("hello",st="DISARMED",grasp_gpio=9,wrist_gpio=10,touch_gpio=13)
    ack("CAL_START");ack("CAL_REST",n=200);wait("cal",ph="rest",ok=1)
    for _ in range(3):
        ack("CAL_PRESS");link.raw("#press 400");time.sleep(.65);link.raw("#press 0");time.sleep(.25);ack("CAL_PRESS_END")
    ack("CAL_ACCEPT");wait("cal",ph="accept",ok=1)
    ack("ARM",mode="normal")
    link.send("SET",g=0,w=500,en=0)
    for _ in range(34):
        link.send("SET",g=800,w=500,en=1);time.sleep(.05)
    hit=wait("ev",e="LIMIT")
    for _ in range(10): link.send("PING");time.sleep(.05)
    stopped=wait("tel",stop="COMMS",lim=1,act=0)
    if stopped["cm_g"]!=hit["g"]:raise RuntimeError("grip crept")
    ack("RELEASE");wait("tel",cm_g=0,lim=0)
    ack("DISARM");wait("tel",arm=0)
    print("PASS simulation only")
finally:
    link.sim.terminate();link.sim.wait()
