"""Exercise the Station adapter against the portable controller, with artificial presses only."""

from studio import Bridge, Link, ROOT
import time

l = Link(sim=str(ROOT.parent / "tests/firmware/sim_device"))
b = Bridge(l, True, False)


def wait(t):
    end = time.monotonic() + t
    while time.monotonic() < end:
        b.poll(time.monotonic())
        time.sleep(0.005)


def cmd(c, **kw):
    b.command(dict(c=c, **kw), time.monotonic())


def log():
    s = b.tel
    print(s["st"], s["stop"], s["rq_g"], s["cm_g"], s["lim"], s["cm_w"], flush=True)


try:
    wait(0.32)
    assert b.complete and not b.cfg["w_enable"]
    log()
    cmd("CAL_START")
    wait(0.1)
    cmd("CAL_REST")
    wait(2.4)
    for i in range(3):
        cmd("CAL_PRESS")
        l.raw("#press 400")
        wait(1.2)
        l.raw("#press 0")
        wait(0.35)
        cmd("CAL_PRESS_END")
        wait(0.15)
    cmd("CAL_ACCEPT")
    wait(0.24)
    log()
    assert b.tel["cal"]
    cmd("ARM", confirm=True)
    wait(0.17)
    log()
    assert b.armed
    cmd("begin")
    for i in range(38):
        wait(0.05)
        cmd("move", g=800, w=500)
    log()
    assert b.tel["lim"] and b.tel["cm_g"] < 800
    prev = b.tel["cm_g"]
    wait(0.55)
    log()
    assert not b.started and b.tel["cm_g"] == prev
    cmd("RELEASE")
    wait(1.3)
    log()
    assert b.tel["cm_g"] == 0
    cmd("DISARM")
    wait(0.19)
    log()
    assert b.tel["arm"] == 0
    print("Adapter cycle PASS")
finally:
    l.sim.terminate()
    l.sim.wait()
