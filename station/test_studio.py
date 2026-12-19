"""Offline only. Run from repo root after make -C tests/firmware sim_device."""

import unittest, queue, time
from studio import Bridge, Lab, Link, ROOT, FULL
import numpy as np


class Wire:
    def __init__(self):
        self.q = queue.Queue()
        self.tx = []

    def send(self, c, **kw):
        self.tx.append((c, kw))
        return len(self.tx)


hello = dict(
    t="hello",
    dev="trisense",
    proto=1,
    fw="0.2.0",
    touch_gpio=13,
    grasp_gpio=9,
    wrist_gpio=10,
)
tel = dict(
    t="tel",
    st="DISARMED",
    arm=0,
    act=0,
    sok=1,
    cal=1,
    prot=0,
    raw=100,
    flt=100,
    us=100,
    rq_g=0,
    cm_g=0,
    cm_w=500,
    lim=0,
)
arm = {"c": "ARM", "confirm": True}
move = dict(c="move", g=100, w=500)


class Safety(unittest.TestCase):
    def setUp(self):
        self.w = Wire()
        self.b = Bridge(self.w, True)
        self.b.ingest(hello, 0)
        for i in range(4):
            self.b.ingest(
                dict(
                    t="cfg",
                    part=i,
                    g_enable=1,
                    w_enable=0,
                    g_max=700,
                    w_lo=400,
                    w_hi=600,
                    last=int(i == 3),
                ),
                0,
            )
        self.b.ingest(tel, 0)

    def ready(self):
        b = self.b
        b.command(arm, 0)
        b.ingest(dict(t="ack", c="ARM", seq=len(self.w.tx), ok=1), 0.01)
        b.ingest(dict(tel, us=150, arm=1, prot=1, st="READY"), 0.02)
        b.command(dict(c="begin"), 0.02)
        b.command(move, 0.08)
        self.assertEqual([x[1]["en"] for x in self.w.tx[-2:]], [0, 1])

    def denied(self, a, t=0.1):
        with self.assertRaises(ValueError):
            self.b.command(a, t)

    def test_monitor(self):
        self.b.allow = False
        for cmd in (arm, move, dict(c="RELEASE"), dict(c="CFG")):
            self.denied(cmd)

    def test_mode(self):
        lab = Lab(self.b)
        self.assertIsNone(lab.h)
        with self.assertRaises(ValueError):
            lab.command(dict(c="demo"), 0.1)

    def test_invalid(self):
        self.b.ingest(dict(hello, wrist_gpio=9), 0)
        self.denied(arm)
        self.assertFalse(self.b.ok)

    def test_config(self):
        self.b.ingest(dict(t="cfg", part=6, last=1), 0)
        self.denied(arm)

    def test_arm_seq(self):
        self.b.command(arm, 0)
        self.b.ingest(dict(t="ack", c="ARM", seq=999, ok=1), 0)
        self.assertFalse(self.b.armed)

    def test_wrist_and_limits(self):
        self.ready()
        self.denied(dict(move, w=501))
        self.denied(dict(move, g=701))

    def test_wrist_gates(self):
        self.b.cfg["w_enable"] = 1
        self.denied(arm)
        self.b.wrist = True
        self.ready()
        self.b.command(dict(move, w=555), 0.1)
        self.denied(dict(move, w=601))

    def test_reconnect(self):
        self.ready()
        self.b.poll(0.4)
        self.denied(move, 0.4)
        self.assertEqual(self.b.status(0.4)["mode"], "disconnected")
        self.b.ingest(dict(tel, us=360, arm=1, prot=1, st="READY"), 0.42)
        self.denied(dict(c="begin"), 0.43)
        self.b.ingest(hello, 0.44)
        self.assertFalse(self.b.armed)

    def test_duplicate(self):
        self.b.ingest(tel, 0.22)
        self.denied(arm, 0.26)

    def test_host_watchdog(self):
        self.ready()
        self.b.ingest(dict(tel, us=320, arm=1, prot=1, st="READY"), 0.24)
        self.b.poll(0.28)
        self.assertEqual(self.w.tx[-1][0], "STOP")
        self.denied(move, 0.29)

    def test_fault(self):
        self.ready()
        self.b.ingest(dict(tel, us=170, arm=1, prot=1, st="FAULT"), 0.09)
        self.denied(move)

    def test_mock_live_protocol(self):
        l = Link(sim=str(ROOT.parent / "tests/firmware/sim_device"))
        try:
            b = Bridge(l)
            for _ in range(100):
                time.sleep(0.02)
                b.poll(time.monotonic())
                if b.complete and b.tel:
                    break
            self.assertTrue(b.complete)
            self.assertEqual(b.status(time.monotonic())["mode"], "mock")
            self.assertEqual(b.cfg["w_enable"], 0)
            self.assertEqual(b.tel["arm"], 0)
            b.command(dict(c="CAL_START"), time.monotonic())
            time.sleep(0.16)
            b.poll(time.monotonic())
            self.assertEqual(b.tel["st"], "CALIBRATING")
            b.command(dict(c="CAL_ABORT"), time.monotonic())
        finally:
            l.sim.terminate()
            l.sim.wait()
            l.sim.stdin.close()
            l.sim.stdout.close()


@unittest.skipUnless((ROOT / "V2/hand.xml").exists(), "requires private V2 model")
class Physics(unittest.TestCase):
    def test_loss(self):
        lab = Lab()
        self.assertFalse(lab.rotate)
        with self.assertRaises(ValueError):
            lab.command(arm, 0)
        a = dict(c="manual", g=1, z=0.5, w=0.3, limit=False, cam=True)
        lab.command(a, 0)
        lab.advance(0.2, 200)
        self.assertEqual(lab.h.d.ctrl[1], 0)
        v = lab.h.d.ctrl.copy()
        lab.advance(0.251, 100)
        self.assertTrue(lab.lost)
        np.testing.assert_array_equal(v, lab.h.d.ctrl)
        with self.assertRaises(ValueError):
            lab.command(a, 0.4)

    def test_response(self):
        lab = Lab()
        lab.command(dict(c="manual", g=1, z=0, limit=False), 0)
        start = time.perf_counter()
        samples = []
        for i in range(1000):
            lab.advance(i / 1000, 1)
            samples.append(lab.h.d.ctrl[2] / FULL)
        ms = next(i + 1 for i, x in enumerate(samples) if x >= 0.9)
        print(
            "step to 90 percent in simulated ms",
            ms,
            "CPU step/s",
            round(1000 / (time.perf_counter() - start)),
        )
        self.assertTrue(330 < ms < 550)

    def test_limit_manual(self):
        lab = Lab()
        lab.command(dict(c="manual", g=0, z=1, limit=True), 0)
        lab.advance(0.95, 950)
        lab.command(dict(c="manual", g=1, z=1, limit=True), 1)
        lab.advance(1.8, 800)
        self.assertIsNotNone(lab.h.cap)
        self.assertLessEqual(lab.h.d.ctrl[2], lab.h.cap)


if __name__ == "__main__":
    unittest.main(verbosity=2)
