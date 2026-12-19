#!/usr/bin/env python3
"""TriSense bench CLI: talk JSONL to the firmware (real serial port or the
simulated device). For bring-up, noise measurement and guided calibration.

  tri_cli.py --port /dev/ttyACM0            interactive
  tri_cli.py --sim ./test_core_sim [--script file]   simulated device

IMPORTANT (ESP32-S3 USB Serial/JTAG): opening the port with DTR/RTS asserted can
reset the chip. This tool opens with both de-asserted. A reset is safe (boots
DISARMED, PWM off) but drops any held object."""
import argparse, json, subprocess, sys, threading, time, queue

class Link:
    def __init__(self, port=None, sim=None, sim_args=()):
        self.q = queue.Queue(maxsize=512); self.seq = 0; self.sim = None; self.ser = None
        if sim:
            self.sim = subprocess.Popen([sim, *sim_args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
            self.rd = self.sim.stdout
        else:
            import serial
            self.ser = serial.Serial(); self.ser.port = port; self.ser.baudrate = 115200
            self.ser.dtr = False; self.ser.rts = False; self.ser.timeout = 0.2; self.ser.write_timeout = 0.3; self.ser.open()
        threading.Thread(target=self._reader, daemon=True).start()
    def _reader(self):
        while True:
            line = self.rd.readline() if self.sim else self.ser.readline().decode(errors="replace")
            if self.sim and not line: return
            line = line.strip()
            if line.startswith("{"):
                try:
                    msg=json.loads(line)
                    if not isinstance(msg,dict): continue
                    if getattr(self, "stamp_rx", False): msg["_rx"] = time.monotonic()
                    try: self.q.put_nowait(msg)
                    except queue.Full:
                        try: self.q.get_nowait()
                        except queue.Empty: pass
                        self.q.put_nowait(msg)
                except ValueError: pass
    def raw(self, s):
        if self.sim: self.sim.stdin.write(s + "\n"); self.sim.stdin.flush()
        else: self.ser.write((s + "\n").encode())
    def send(self, c, **kw):
        self.seq += 1
        self.raw(json.dumps({"c": c, "seq": self.seq, **kw}, separators=(",", ":")))
        return self.seq
    def wait(self, pred, timeout=5.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try: m = self.q.get(timeout=0.1)
            except queue.Empty: continue
            show(m)
            if pred(m): return m
        return None

last_tel = {}
def show(m):
    if m.get("t") == "tel": last_tel.update(m); return
    print("  <", json.dumps(m, separators=(",", ":")))

def ack(l, c, **kw):
    s = l.send(c, **kw)
    m = l.wait(lambda m: m.get("t") == "ack" and m.get("seq") == s)
    return bool(m and m.get("ok"))

def guided_cal(l, auto):
    if not ack(l, "CAL_START"): return print("CAL_START refused")
    if not ack(l, "CAL_REST", n=300): return print("rest refused")
    r = l.wait(lambda m: m.get("t") == "cal" and m.get("ph") == "rest", 8)
    if not r or not r["ok"]: return print("rest phase failed:", r)
    for i in range(3):
        if not auto: input(f"capture {i+1}/3: press Enter, then press+HOLD the fingertip on its mechanical stop ~1.5 s, then release > ")
        if not ack(l, "CAL_PRESS"): return print("capture refused")
        if auto: l.raw("#press 400")
        time.sleep(1.8 if auto else 0.1)
        if not auto: input("release, then press Enter > ")
        if auto: l.raw("#press 0"); time.sleep(0.4)
        if not ack(l, "CAL_PRESS_END"): return print("capture failed, restart cal")
    ack(l, "CAL_ACCEPT")
    l.wait(lambda m: m.get("t") == "cal" and m.get("ph") == "accept", 3)

def hold(l, g, w, secs):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        l.seq += 1; l.raw(json.dumps({"c": "SET", "seq": l.seq, "g": g, "w": w, "en": 1}, separators=(",", ":")))
        time.sleep(0.05)
        while not l.q.empty(): show(l.q.get())

def run(l, line, auto):
    p = line.split()
    if not p: return True
    c = p[0].lower()
    if c in ("q", "quit", "exit"): return False
    elif c == "hello": l.send("HELLO"); l.wait(lambda m: m.get("t") == "hello")
    elif c == "status": l.send("STATUS"); l.wait(lambda m: m.get("t") == "status")
    elif c == "noise": s = l.send("NOISE", n=int(p[1]) if len(p) > 1 else 300); l.wait(lambda m: m.get("t") == "noise", 15)
    elif c == "cal": guided_cal(l, auto)
    elif c == "arm": ack(l, "ARM", mode=p[1] if len(p) > 1 else "normal")
    elif c == "disarm": ack(l, "DISARM")
    elif c == "stop": ack(l, "STOP")
    elif c == "release": ack(l, "RELEASE")
    elif c == "reset": ack(l, "FAULT_RESET")
    elif c == "cfg": ack(l, "CFG", k=p[1], v=int(p[2]))
    elif c == "dump": l.send("CFG_DUMP"); l.wait(lambda m: m.get("t") == "cfg" and m.get("last"))
    elif c == "cfg_default": ack(l, "CFG_DEFAULT")
    elif c == "save": ack(l, "CFG_SAVE")
    elif c == "set":            # set g w secs : fresh activation (en 0 then 1) and hold
        g, w, secs = int(p[1]), int(p[2]), float(p[3]) if len(p) > 3 else 2.0
        if not (0<=g<=1000 and 0<=w<=1000 and 0<secs<=10): return print("expected 0..1000 and 0 < seconds <= 10") or True
        l.send("SET",g=g,w=w,en=0); time.sleep(0.1)
        hold(l, g, w, secs)
        l.seq += 1; l.raw(json.dumps({"c": "SET", "seq": l.seq, "g": g, "w": w, "en": 0}, separators=(",", ":")))
        time.sleep(0.1)
        t = last_tel; print(f"  state={t.get('st')} grip_cmd={t.get('cm_g')} lim={t.get('lim')} ci={t.get('ci')}‰ d={t.get('d')}")
    elif c == "abort": ack(l,"CAL_ABORT")
    elif c == "tel": t = l.wait(lambda m:m.get("t")=="tel",1) or {}; print("  ", {k: t.get(k) for k in ("st", "raw", "flt", "d", "ci", "cm_g", "lim", "flt_r", "stop", "prot")})
    elif c == "press" and auto: l.raw(f"#press {p[1]}")
    elif c == "drop" and auto: l.raw("#drop")
    elif c == "sleep": time.sleep(float(p[1]))
    else: print("commands: hello status noise [n] cal arm [normal|bench] disarm stop release reset cfg K V cfg_default dump save abort set G W [secs] tel quit")
    return True

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port"); ap.add_argument("--sim"); ap.add_argument("--sim-arg", action="append", default=[])
    ap.add_argument("--script"); a = ap.parse_args()
    if not (a.port or a.sim): ap.error("need --port or --sim")
    link = Link(a.port, a.sim, a.sim_arg)
    link.send("HELLO")
    if not link.wait(lambda m: m.get("t") == "hello", 5): sys.exit("No HELLO. Check port and firmware.")
    print("Ctrl+C requests STOP and leaves PWM holding. DISARM explicitly before disconnecting.")
    lines = open(a.script).read().splitlines() if a.script else None
    try:
      while True:
        try: line = lines.pop(0) if lines is not None and lines else (None if lines is not None else input("tri> "))
        except EOFError: break
        if line is None: break
        if line.strip().startswith("#") or not line.strip(): continue
        print("tri>", line) if lines is not None else None
        try:
            if not run(link,line,auto=bool(a.sim)): break
        except (ValueError,IndexError):
            link.send("STOP"); print("Invalid input, STOP requested")
        time.sleep(0.05);
        while not link.q.empty(): show(link.q.get())
    except KeyboardInterrupt:
        print("Interrupted")
    finally:
        link.send("STOP")
        if link.sim: link.sim.terminate(); link.sim.wait()
        elif link.ser: link.ser.close()
