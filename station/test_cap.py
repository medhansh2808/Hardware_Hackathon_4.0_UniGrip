from cap import Cap
from engine import ROOT
import numpy as np, csv

for drag in [0.006, 0.04]:
    h = Cap(drag)
    name = "loose" if drag < 0.01 else "resistant"
    with (ROOT.parent / "evidence" / ("cap_" + name + ".csv")).open("w") as file:
        out = csv.writer(file)
        out.writerow(
            [
                "time_s",
                "turn_deg",
                "guide_deg",
                "free",
                "rise_mm",
                "wrist_deg",
                "pad_mm",
                "sensor_N",
                "passive1_N",
                "passive2_N",
                "stroke",
            ]
        )
        hold = []
        unlock = None
        for i in range(32000):
            h.step(True, True, True)
            if h.free and unlock is None:
                unlock = (h.elapsed, h.stroke)
            if i % 10 == 0:
                s = h.status()
                out.writerow(
                    [
                        h.elapsed,
                        s["turn"],
                        np.degrees(h.d.joint("thread").qpos[0]),
                        s["free"],
                        s["rise"],
                        s["wrist"],
                        s["pad"],
                        *s["forces"],
                        s["stroke"],
                    ]
                )
            if i >= 30000:
                hold.append([h.d.qpos[-5] * 1000 - 31, min(h.contacts()[0])])
        print(
            name,
            unlock,
            "degrees",
            s["turn"],
            "last 2s minimum rise and minimum tip N",
            np.min(hold, axis=0),
        )
        assert np.isfinite(h.d.qpos).all() and not any(h.d.warning.number)
        if name == "loose":
            assert (
                h.free
                and np.min(hold, axis=0)[0] > 90
                and np.min(hold, axis=0)[1] > 0.01
            )
        else:
            assert not h.free
