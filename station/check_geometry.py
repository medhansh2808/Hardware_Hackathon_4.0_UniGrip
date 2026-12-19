"""Cross-check UG6 pivot data against V2. All transforms expressed in the palm frame."""

import json, numpy as np
from engine import Hand, ROOT, FULL

h = Hand()
m = h.m
data = json.loads((ROOT / "V2/assets/cad.json").read_text())
R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])


def pos(i):
    return R @ (np.array(data[i][3]) - [45.53, 102.14, -93.23])


for k, i in enumerate([14, 25, 31]):
    c = m.body(f"c{k}").pos * 1000
    p = c + m.body(f"end{k}").pos * 1000
    q = m.body(f"l{k}").pos * 1000
    j = np.where((m.eq_type == 0) & (m.eq_obj1id == m.body(f"end{k}").id))[0][0]
    r = p + m.eq_data[j, :3] * 1000
    err = max(
        np.linalg.norm(a - pos(b)) for a, b in [(p, i + 2), (q, i + 3), (r, i + 4)]
    )
    print(
        k,
        "crank pivot",
        c.round(3),
        "upper",
        p.round(3),
        "lower",
        r.round(3),
        "base",
        q.round(3),
        "max pin error mm",
        err,
    )
    assert err < 0.001
    M = np.array(data[i + 1][5]).reshape(3, 3)
    angle = np.arccos((np.trace(M) - 1) / 2)
    assert abs(FULL - angle) < 1e-4
    print("CAD endpoint sweep deg", np.degrees(angle), "command deg", np.degrees(FULL))
print(
    "Open metadata verification only. Rigid joint axes, transmission and print tolerances remain assumptions."
)
