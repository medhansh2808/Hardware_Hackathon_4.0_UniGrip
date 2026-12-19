"""UniGrip direct grasp-servo test (no Studio, no sim). Board must be calibrated (cal 1).
Run from the folder that contains host/:  python3 servo_direct_test.py /dev/ttyACM0
Ramps the grasp command 0 -> 500 -> 0 (of g_max) over ~6 s and prints what the ESP32 reports."""
import sys, time, queue
sys.path.insert(0, ".")
from host.tri_cli import Link

port = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyACM0"
L = Link(port=port)
tel = {}
def pump(t=0.0):
    end = time.time() + t
    while True:
        try:
            x = L.q.get(timeout=0.02)
        except queue.Empty:
            x = None
        if x:
            if x.get("t") == "tel":
                tel.update(x)
            elif x.get("t") in ("hello", "ack", "err", "ev", "cal"):
                if not (x.get("e") == "STATE" and {x.get("from"), x.get("to")} <= {"HOLD", "CLOSING", "OPENING"}):
                    print("<", x)
        if time.time() >= end:
            break

L.send("HELLO"); pump(1.0)
print("STATE", tel.get("st"), "cal", tel.get("cal"), "arm", tel.get("arm"))
if not tel.get("cal"):
    print("\n=== Calibrating now (the ESP forgets calibration on every reconnect) ===")
    L.send("DISARM"); pump(0.5); L.send("CAL_ABORT"); pump(0.5)
    L.send("CAL_START"); pump(0.8)
    print(">>> HANDS OFF the sensor for 4 s"); L.send("CAL_REST", n=200); pump(4.0)
    for i in range(1, 4):
        L.send("CAL_PRESS")
        print(f">>> PRESS {i}/3: press the pad firmly to the stop and HOLD (3 s)"); pump(3.0)
        print(">>> RELEASE"); pump(1.2)
        L.send("CAL_PRESS_END"); pump(0.6)
    L.send("CAL_ACCEPT"); pump(1.0)
    if not tel.get("cal"):
        sys.exit("Calibration not accepted (see '<' message). Rerun and press the same way all 3 times.")
    print("=== Calibrated (cal 1) ===\n")
L.send("DISARM"); pump(0.5)
L.send("ARM", mode="normal"); pump(1.0)
print("after ARM:", tel.get("st"), "arm", tel.get("arm"))
L.send("SET", en=0, g=tel.get("cm_g", 0), w=tel.get("cm_w", 500)); pump(0.05)
prof = [int(500 * min(1, i / 60)) for i in range(60)] + [500] * 20 + [int(500 * (1 - i / 60)) for i in range(60)]
for i, g in enumerate(prof):
    L.send("SET", en=1, g=g, w=500)
    pump(0.05)
    if i % 8 == 0:
        print(f"sent g={g:4d} | ESP st={tel.get('st')} cm_g={tel.get('cm_g')} rq_g={tel.get('rq_g')} lim={tel.get('lim')} raw={tel.get('raw')}")
L.send("STOP"); pump(0.3); L.send("DISARM"); pump(0.3)
print("DONE. If cm_g rose but the servo did not move: power/wiring on header A (5V, GND, PWM). If cm_g stayed 0: read the '<' messages above.")
