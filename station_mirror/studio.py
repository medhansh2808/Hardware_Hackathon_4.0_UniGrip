"""Loopback UniGrip Studio. Serial and simulation are mutually exclusive processes."""

import argparse, http.server, json, math, queue, secrets, sys, threading, time
from pathlib import Path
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
        self.hw = None
        self.mirroring = False
        self.hw_sent = 0.0
        self.hw_msg = ""

    def hw_command(self, c, a, now):
        hw = self.hw
        if hw is None:
            raise ValueError("Start with --mirror --port /dev/ttyACM0")
        if c == "mirror_on":
            hw.command({"c": "begin"}, now)
            self.mirroring = True
            self.hw_msg = "Mirroring grasp to hardware"
            return
        if c == "mirror_off" or c in ("STOP", "DISARM", "RELEASE"):
            self.mirroring = False
            if c == "mirror_off":
                c = "STOP"
        hw.command(dict(a, c=c), now)

    def mirror_tick(self, now):
        """Stream the simulated grasp (and wrist if commissioned) to the ESP32 at 20 Hz.
        The firmware's own tactile limit, watchdog and range checks stay authoritative."""
        hw = self.hw
        hw.poll(now)
        if not self.mirroring:
            return
        if not hw.started:
            self.mirroring = False
            self.hw_msg = "Mirror stopped by device or link: " + hw.msg
            return
        if now - self.hw_sent < 0.05:
            return
        d = self.h.d
        g = int(round(max(0.0, min(1.0, d.ctrl[2] / FULL)) * hw.cfg["g_max"]))
        w = 500
        if hw.wrist:
            lo, hi = hw.cfg["w_lo"], hw.cfg["w_hi"]
            w = int(round(500 + max(-1, min(1, d.ctrl[1] / 0.5)) * min(500 - lo, hi - 500)))
        try:
            hw.command({"c": "move", "g": g, "w": w}, now)
            self.hw_sent = now
        except Exception as ex:
            self.mirroring = False
            hw.stop()
            self.hw_msg = "Mirror stopped: " + str(ex)

    def command(self, a, now):
        if self.bridge:
            return self.bridge.command(a, now)
        c = a["c"]
        if c.startswith("hw_"):
            return self.hw_command(c[3:], a, now)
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
        elif c == "STOP":
            self.running = self.auto = False
            self.expires = 0
            h.target[:] = h.d.ctrl
            h.rate[:] = 0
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
        if self.bridge:
            return self.bridge.poll(now)
        if self.expires and now > self.expires:
            self.command({"c": "STOP"}, now)
            self.lost = True
        if hasattr(self.h, "turn") and not self.auto and not self.running:
            return
        for _ in range(n * self.speed):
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
            hw=(
                dict(self.hw.status(time.monotonic()), mirroring=self.mirroring, note=self.hw_msg)
                if self.hw
                else None
            ),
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
                        if self.hw:
                            self.mirror_tick(now)
                except OSError:
                    if not self.bridge:
                        raise
                    with self.lock:
                        self.bridge.clear()
                        self.bridge.msg = "Transport lost. Restart Studio."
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
                        key=lab.key,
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
                    ".js": "text/javascript",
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
                    lab.command(a, time.monotonic())
                self.reply({"ok": True})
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
    p = argparse.ArgumentParser()
    p.add_argument("--port")
    p.add_argument("--commissioned-grasp", action="store_true")
    p.add_argument("--commissioned-wrist", action="store_true")
    p.add_argument("--mock", action="store_true")
    p.add_argument("--mirror", action="store_true", help="simulation drives the real gripper")
    a = p.parse_args()
    if a.mock and a.port:
        p.error("Choose one transport")
    if a.commissioned_wrist and not a.commissioned_grasp:
        p.error("Commission grasp first")
    if a.port or a.mock:
        try:
            link = (
                Link(sim=str(ROOT.parent / "tests/firmware/sim_device"))
                if a.mock
                else Link(port=a.port)
            )
        except OSError as exc:
            p.error("Disconnected. Verify port or use --mock. " + str(exc))
        b = Bridge(link, a.commissioned_grasp, a.commissioned_wrist)
        if a.mirror:
            lab = Lab()
            lab.hw = b
            serve(lab)
        else:
            serve(Lab(b))
    else:
        serve(Lab())
