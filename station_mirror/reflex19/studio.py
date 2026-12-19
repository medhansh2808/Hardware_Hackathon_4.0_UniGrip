"""Loopback UniGrip Studio. Physical input is restricted to the disarmed sensor."""

import argparse, http.server, json, math, queue, secrets, sys, threading, time
from pathlib import Path
from reflex import Pad, Lease
from engine import Hand, FULL, ROOT

sys.path.insert(0, str(ROOT.parent))
from host.tri_cli import Link


class Bridge:
    def __init__(self, link, allow=False, wrist=False):
        self.link = link
        self.allow = allow
        self.wrist = wrist
        self.clear()
        self.link.send("HELLO")

    def clear(self):
        self.part = 0
        self.tel = {}
        self.cfg = {}
        self.last = -1e9
        self.msg = "Awaiting HELLO"
        self.ok = self.complete = self.started = self.armed = self.requested = False
        self.sent = -1e9

    def ingest(self, x, now):
        t = x.get("t")
        if t == "hello":
            self.clear()
            self.ok = [
                x.get(k)
                for k in (
                    "dev",
                    "proto",
                    "fw",
                    "touch_gpio",
                    "grasp_gpio",
                    "wrist_gpio",
                )
            ] == ["trisense", 1, "0.2.0", 13, 9, 10]
            self.msg = "Read configuration" if self.ok else "Identity mismatch"
            if self.ok:
                self.link.send("CFG_DUMP")
        elif self.ok:
            if t == "cfg":
                # Boot and explicit HELLO each produce an entire CFG_DUMP.
                if x.get("part") == 0:
                    self.part, self.complete, self.cfg = 0, False, {}
                if x.get("part") != self.part:
                    self.complete = False
                    self.part = -1
                    return
                self.part += 1
                self.cfg.update(x)
                self.complete = (
                    x.get("last") == 1
                    and self.part == 4
                    and all(
                        type(self.cfg.get(k)) is int
                        for k in ("g_max", "g_enable", "w_enable", "w_lo", "w_hi")
                    )
                )
            elif t == "tel" and all(
                type(x.get(k)) is int
                for k in (
                    "arm",
                    "act",
                    "sok",
                    "cal",
                    "prot",
                    "raw",
                    "flt",
                    "cm_g",
                    "cm_w",
                    "us",
                    "rq_g",
                    "lim",
                )
            ):
                if x["us"] <= self.tel.get("us", -1):
                    return
                if self.tel and now - self.last > 0.25:
                    self.started = self.armed = self.requested = False
                self.last = now
                self.tel = x
                if not x["arm"] or x.get("st") == "FAULT":
                    self.armed = self.started = False
                if x.get("stop") == "COMMS" or not (
                    x["cal"] and x["sok"] and x["prot"]
                ):
                    self.started = False
            elif t in ("ack", "err", "cal", "ev"):
                self.msg = str(x)[:240]
                if t == "ack" and x.get("c") == "ARM":
                    if not self.requested or self.requested != x.get("seq"):
                        return
                    self.armed = x.get("ok") == 1
                    self.requested = False

    def poll(self, now):
        while True:
            try:
                x = self.link.q.get_nowait()
            except queue.Empty:
                break
            self.ingest(x, now)
        if now - self.last > 0.25:
            self.started = self.armed = self.requested = False
        if now - self.sent > 0.19 and self.started:
            self.stop()

    def stop(self):
        self.started = self.requested = False
        self.link.send("STOP")

    def command(self, a, now):
        c = a["c"]
        s = self.tel
        if c == "RELEASE" and not (
            self.ok
            and self.allow
            and now - self.last <= 0.25
            and self.complete
            and s["arm"]
            and self.cfg["w_enable"] == int(self.wrist)
        ):
            raise ValueError("Release requires a commissioned live session")
        if c in ("STOP", "DISARM", "RELEASE"):
            self.started = self.requested = False
            if c == "DISARM":
                self.armed = False
            if self.ok:
                self.link.send(c)
            return
        if not self.ok or now - self.last > 0.25:
            raise ValueError("Stale or missing telemetry")
        if (
            c
            in (
                "CAL_START",
                "CAL_REST",
                "CAL_PRESS",
                "CAL_PRESS_END",
                "CAL_ACCEPT",
                "CAL_ABORT",
            )
            and not s["arm"]
        ):
            self.link.send(c, **({"n": 200} if c == "CAL_REST" else {}))
            return
        if (
            not self.allow
            or not self.complete
            or self.cfg.get("g_enable") != 1
            or self.cfg.get("w_enable") != int(self.wrist)
        ):
            raise ValueError("Commissioning lock or device config mismatch")
        if (
            c == "ARM"
            and s.get("st") == "DISARMED"
            and s["cal"]
            and s["sok"]
            and a.get("confirm") is True
            and not self.requested
        ):
            self.requested = self.link.send("ARM", mode="normal")
            return
        if not (
            self.armed
            and s["arm"]
            and s["sok"]
            and s["cal"]
            and s["prot"]
            and s.get("st") != "FAULT"
        ):
            raise ValueError("Normal arm and valid tactile data required")
        if c == "begin":
            self.link.send("SET", en=0, g=s["cm_g"], w=s["cm_w"])
            self.sent = now
            self.started = True
            return
        if c == "move" and self.started and now - self.sent <= 0.19:
            g = int(a["g"])
            w = int(a.get("w", 500))
            if (
                not 0 <= g <= self.cfg["g_max"]
                or not self.cfg["w_lo"] <= w <= self.cfg["w_hi"]
                or (not self.wrist and w != 500)
            ):
                raise ValueError("Outside permitted range")
            self.link.send("SET", en=1, g=g, w=w)
            self.sent = now
            return
        raise ValueError("Hold to run required")

    def status(self, now):
        return dict(
            mode=(
                ("mock" if getattr(self.link, "sim", None) else "hardware")
                if self.ok and now - self.last <= 0.25
                else "disconnected"
            ),
            tel=self.tel,
            cfg=self.cfg,
            msg=self.msg,
            allow=self.allow,
            wristOK=self.wrist,
            armed=self.armed,
        )


class Lab:
    def __init__(self, bridge=None):
        self.lock = threading.RLock()
        self.bridge = bridge
        self.mirror = None
        self.running = False
        self.key = secrets.token_hex(16)
        self.speed = 1
        self.h = None if bridge else Hand()
        self.auto = self.limit = self.rotate = False
        self.expires = 0
        self.lost = False
        self.tactile = True
        self.lease = Lease()
        self.pad = None
        self.slow = False
        self.reason = "Idle"
        self.frozen = False

    def interrupt(self, why):
        self.lease.reset()
        self.mirror = None
        self.expires = 0
        self.slow = self.auto = self.running = False
        self.frozen = True
        self.reason = why
        if self.h:
            self.h.target[:] = self.h.d.ctrl
            self.h.rate[:] = 0
        if self.pad:
            self.pad.stop()
        if self.bridge:
            self.bridge.stop()

    def supervise(self, now):
        if self.lease.expired(now):
            self.interrupt('Browser heartbeat expired')
            self.lost = True
        if self.pad:
            old = self.pad.generation
            self.pad.poll(now)
            if old != self.pad.generation and self.lease.owner:
                self.interrupt('Pad interrupted')
                self.lost = True

    def dispatch(self, a, now):
        c = a['c']
        if c in ('STOP','hw_STOP','hw_mirror_off','DISARM','hw_DISARM'):
            self.interrupt('Stop')
            if c.endswith('DISARM'):
                if self.pad:
                    self.pad.clear('Disarmed · calibrate again')
                    if self.pad.identity:
                        self.pad.tx('DISARM')
                if self.bridge:
                    self.bridge.command(dict(c='DISARM'),now)
            return
        self.supervise(now)
        if c=='heartbeat' and a.get('epoch')!=self.lease.epoch:
            return  # a late heartbeat cannot acquire or renew control
        self.lease.check(a,now)
        if c=='heartbeat':
            return
        if self.bridge:
            return self.command(a,now)
        if c in ('cylinder','egg','cup','glass','bottle','resistant','reset'):
            self.interrupt('Scene reset')
            self.command(a,now)
            if self.pad and self.pad.latch is not None:
                self.pad.latch=0.0
            self.h.external=None
            return
        if c=='calibrate' and self.pad:
            self.frozen=True
            self.mirror=None
            self.expires=0
            self.running=self.slow=self.auto=False
            self.h.reset()
            self.h.external=None
            self.pad.start(now)
            return
        if self.pad and c in ('press_pad','free_pad') and not self.pad.cal:
            raise ValueError('Wait for calibration')
        if self.pad and c in ('press_pad','free_pad'):
            self.pad.press(c=='press_pad')
            return
        if self.pad and (not self.pad.fresh(now) or not self.pad.cal):
            raise ValueError('Calibrate first · no motion')
        if self.pad and c=='tactile_off':
            raise ValueError('Live protection cannot be disabled')
        if c in ('tactile_on','tactile_off'):
            self.interrupt('Protection changed · run a fresh trial')
            self.command(a,now)
            self.command({'c':'reset'},now)
            return
        if c in ('demo','spin','fast','twist','limited','slow') and self.pad and self.pad.latch is not None:
            raise ValueError('Release the pad and open first')
        if c=='slow':
            if hasattr(self.h,'turn'):
                raise ValueError('Choose cylinder')
            self.command({'c':'reset'},now)
            self.h.external=None
            self.slow=True
            self.limit=True
        else:
            self.command(a,now)
            self.slow=False
        self.frozen=False
        self.reason='Active'

    def command(self, a, now):
        if self.bridge:
            return self.bridge.command(a, now)
        c = a["c"]
        if c in ('STOP','hw_STOP'):
            return self.interrupt('Stop')
        if c != "manual" or not a.get("cam"):
            self.mirror = None
        if c in ("tactile_on", "tactile_off"):
            self.tactile = c == "tactile_on"
            if self.h is not None and hasattr(self.h, "trip"):
                self.h.trip = 0.05 if self.h.kind != "cylinder" else 0.2
            return
        if c in ("egg", "cup", "glass"):
            self.h = Hand(kind=c)
            self.h.trip = 0.05
            self.running = False
            self.speed = 1
            self.auto = self.limit = self.rotate = self.lost = False
            self.expires = 0
            return
        if c in ("bottle", "resistant", "cylinder"):
            from cap import Cap

            self.h = (
                Hand() if c == "cylinder" else Cap(0.006 if c == "bottle" else 0.04)
            )
            self.running = False
            self.speed = 1
            self.auto = self.limit = self.rotate = self.lost = False
            self.expires = 0
            return
        h = self.h
        if hasattr(h, "turn"):
            if c in ("twist", "fast", "reset"):
                self.expires = 0
                self.running = self.lost = False
                h.reset()
                self.speed = 2 if c == "fast" else 1
                self.auto = self.limit = self.rotate = c != "reset"
                return
            if c == "follow":
                token = a.get("token")
                if self.auto or not isinstance(token, str) or len(token) != 36:
                    raise ValueError("Stop Auto before following")
                self.mirror = token
                self.lost = False
                self.expires = now + 0.25
                return
            if c == "manual" and a.get("cam"):
                if (
                    not self.mirror
                    or self.mirror != a.get("token")
                    or now > self.expires
                ):
                    raise ValueError("Reacquire and press Follow")
            if c not in ("manual", "STOP"):
                raise ValueError("Wrong scene")
        if c in ("demo", "reset", "spin", "limited"):
            h.reset()
            self.auto = c != "reset"
            fragile = getattr(h, "kind", "cylinder") != "cylinder"
            self.limit = c == "limited" or (fragile and self.tactile)
            self.rotate = c == "spin"
            self.expires = 0
            self.lost = False
        elif c == "manual":
            if self.lost and a.get("cam"):
                raise ValueError("Tracking lost. Restart follow.")
            self.auto = False
            self.lost = False
            self.rotate = a.get("rotate") is True

            def val(k, lo, hi):
                v = float(a[k])
                if not lo <= v <= hi:
                    raise ValueError(k)
                return v

            h.target[:] = [
                -0.12 * val("z", 0, 1),
                val("w", -0.5, 0.5) if self.rotate else 0,
                FULL * val("g", 0, 1),
            ]
            if hasattr(h, "turn"):
                self.speed = 1
                self.running = True
                if a.get("assist") and not h.free and h.target[0] <= -0.106:
                    h.target[0] = -0.12 + 0.003 * max(0, min(1, h.turn / math.tau))
            fragile = getattr(h, "kind", "cylinder") != "cylinder"
            self.limit = hasattr(h, "turn") or (self.tactile if fragile else bool(a["limit"]))
            self.expires = now + 0.25 if a.get("cam") else 0
        else:
            raise ValueError("Wrong mode")

    def advance(self, now, n):
        self.supervise(now)
        if self.bridge:
            return self.bridge.poll(now)
        if self.expires and now > self.expires:
            self.command({"c": "STOP"}, now)
            self.lost = True
        if self.frozen or (self.pad and not self.pad.cal):
            return
        if hasattr(self.h, "turn") and not self.auto and not self.running:
            return
        for _ in range(n * self.speed):
            if self.slow:
                self.h.target[:]=[-.12,0,FULL*min(1,max(0,(self.h.d.time-1)/5))]
            if self.pad:
                self.h.external = self.pad.guard(now,float(self.h.d.ctrl[2]),self.h.target[2])
            self.h.step(self.auto, self.limit, self.rotate)

    def status(self):
        if self.bridge:
            return self.bridge.status(time.monotonic())
        return dict(
            mode="simulation",
            running=self.running,
            speed=self.speed,
            auto=self.auto,
            lost=self.lost,
            limit=self.limit,
            tactile=self.tactile,
            rotate=self.rotate,
            descent=float(-1000 * self.h.d.ctrl[0]),
            source_pad=self.pad.status(time.monotonic()) if self.pad else None,
            reason=self.reason, paused=self.frozen, slow=self.slow,
            epoch=self.lease.epoch, owner=bool(self.lease.owner),
            **self.h.status()
        )

    def loop(self):
        last = time.monotonic()
        while True:
            now = time.monotonic()
            n = min(40, int((now - last) * 1000))
            if n:
                try:
                    with self.lock:
                        self.advance(now, n)
                except (OSError, ValueError) as exc:
                    with self.lock:
                        if self.pad:
                            self.pad.clear('Transport lost · restart Studio')
                            self.pad.identity=False
                        if self.bridge:
                            self.bridge.clear()
                        self.lease.reset()
                        self.frozen=self.lost=True
                        self.running=self.slow=self.auto=False
                        self.mirror=None
                        self.reason=str(exc)
                last = max(last + n * 0.001, now - 0.04)
            time.sleep(0.002)


def serve(lab):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, x, mime="application/json", status=200):
            data = (
                x if isinstance(x, bytes) else json.dumps(x, allow_nan=False).encode()
            )
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(data)

        def local(self):
            return self.headers.get("Host") in ("127.0.0.1:8765", "localhost:8765")

        def do_GET(self):
            if not self.local():
                return self.send_error(403)
            if self.path == "/state":
                with lab.lock:
                    r = lab.status()
                return self.reply(r)
            if self.path == "/init":
                return self.reply(
                    dict(
                        key=lab.key, epoch=lab.lease.epoch, sensor=bool(lab.pad),
                        drag=getattr(lab.h, "drag", None),
                        kind=getattr(lab.h, "kind", None),
                        tactile=getattr(lab, "tactile", True),
                        geoms=lab.h.geometry() if lab.h else [],
                    )
                )
            if self.path == "/mesh" and lab.h:
                m = lab.h.m
                return self.reply(
                    [
                        dict(
                            v=m.mesh_vert[i : i + j].ravel().tolist(),
                            f=m.mesh_face[k : k + l].ravel().tolist(),
                        )
                        for i, j, k, l in zip(
                            m.mesh_vertadr,
                            m.mesh_vertnum,
                            m.mesh_faceadr,
                            m.mesh_facenum,
                        )
                    ]
                )
            name = "studio.html" if self.path == "/" else self.path[1:]
            if name not in (
                "reflex.js", "reflex.css", "reflex.html", "controller.json",
                "studio.html",
                "studio.js",
                "mirror.js",
                "twist.mjs",
                "camera-worker.js",
                "bottle-worker.js",
                "vision/bottle.tflite",
                "three.js",
                "vision/hand.task",
                "vision/vision_bundle.mjs",
            ) and not (
                name.startswith("vision/vision_wasm_")
                and ".." not in name
                and name.count("/") == 1
            ):
                return self.send_error(404)
            path = ROOT / name
            if ".." in name or not path.is_file():
                return self.send_error(404)
            self.reply(
                path.read_bytes(),
                {
                    ".html": "text/html; charset=utf-8",
                    ".css": "text/css", ".json": "application/json", ".js": "text/javascript",
                    ".mjs": "text/javascript",
                    ".wasm": "application/wasm",
                }.get(path.suffix, "application/octet-stream"),
            )

        def do_POST(self):
            if (
                not self.local()
                or self.path != "/control"
                or self.headers.get("X-Lab") != lab.key
                or self.headers.get("Origin") != "http://" + self.headers["Host"]
            ):
                return self.send_error(403)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n < 1024:
                    raise ValueError("Size")
                a = json.loads(self.rfile.read(n))
                with lab.lock:
                    try:
                        lab.dispatch(a,time.monotonic())
                    except Exception:
                        if a.get("c")!="heartbeat" and lab.lease.owner and lab.lease.owner==a.get("client") and a.get("epoch")==lab.lease.epoch:
                            lab.interrupt("Command refused")
                        raise
                    result=dict(ok=True,epoch=lab.lease.epoch,active=lab.lease.owner is not None and lab.lease.owner==a.get("client"))
                self.reply(result)
            except Exception as ex:
                self.reply({"error": str(ex)}, status=400)

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    threading.Thread(target=lab.loop, daemon=True).start()
    print("Studio ready at http://127.0.0.1:8765", flush=True)
    try:
        httpd.serve_forever()
    finally:
        if lab.bridge:
            lab.bridge.stop()


if __name__ == "__main__":
    p = argparse.ArgumentParser(allow_abbrev=False)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--sensor",metavar="PORT",help="USB pad only, no motion output")
    modes.add_argument("--sensor-demo",action="store_true",help="Synthetic pad with the C simulator")
    modes.add_argument("--mock",action="store_true",help="Legacy C simulator diagnostics only")
    a = p.parse_args()
    if a.mock:
        serve(Lab(Bridge(Link(sim=str(ROOT.parent / "tests/firmware/sim_device")))))
    else:
        lab=Lab()
        if a.sensor or a.sensor_demo:
            link=Link(port=a.sensor) if a.sensor else Link(sim=str(ROOT.parent / "tests/firmware/sim_device"))
            link.stamp_rx=True
            lab.pad=Pad(link,a.sensor_demo)
        try:
            serve(lab)
        finally:
            if lab.pad and link.sim:
                link.sim.terminate()
                link.sim.wait()
            if lab.pad and link.ser:
                link.ser.close()
