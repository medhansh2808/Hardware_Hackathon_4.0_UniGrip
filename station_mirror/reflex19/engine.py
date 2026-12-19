"""UniGrip V2 physics and repeatable trials. Coordinates and commands in SI."""

import csv, json, time, math
from pathlib import Path
import numpy as np
import mujoco as mj

ROOT = Path(__file__).resolve().parent
FULL = 0.20943951


class Hand:
    KINDS = {
        # kind: (geom xml, centre height m, break/yield load N assumed, label)
        "cylinder": ('type="cylinder" size="{r} .030" name="part" mass="0.05" rgba="1 .53 .09 1"', .0301, None),
        "egg": ('type="ellipsoid" size=".0245 .0245 .031" name="part" mass="0.06" rgba=".96 .91 .80 1"', .0311, "egg"),
        "cup": ('type="cylinder" size=".024 .040" name="part" mass="0.012" rgba=".93 .93 .90 1"', .0401, "cup"),
        "glass": ('type="cylinder" size=".024 .036" name="part" mass="0.08" rgba=".70 .88 .98 .55"', .0361, "glass"),
    }
    LIMITS = {"egg": 3.2, "cup": 2.6, "glass": 4.0}  # assumed, simulation only (cup: dent onset)

    def __init__(self, diam=48, kind="cylinder"):
        path = ROOT / "V2" / "hand.xml"
        if not path.is_file():
            raise SystemExit(
                "Private simulation assets missing. Restore station/V2 from the team bundle or use bash start.sh --mock."
            )
        self.kind = kind if kind in self.KINDS else "cylinder"
        g, z, _ = self.KINDS[self.kind]
        xml = path.read_text().replace(
            '<body name="object" pos="0 0 .0301">', f'<body name="object" pos="0 0 {z}">'
        ).replace('type="cylinder" size=".024 .030" name="part" mass="0.05" rgba="1 .53 .09 1"', g.format(r=diam / 2000))
        self.threshold = self.LIMITS.get(self.kind)
        self.trip = 0.2
        import xml.etree.ElementTree as ET

        tree = ET.fromstring(xml)
        tree.find("compiler").set("meshdir", str(path.parent))
        self.m = mj.MjModel.from_xml_string(ET.tostring(tree, encoding="unicode"))
        self.d = mj.MjData(self.m)
        self.gid = self.m.geom("part").id
        self.size0 = self.m.geom_size[self.gid].copy()
        self.reset()

    def reset(self):
        mj.mj_resetData(self.m, self.d)
        mj.mj_forward(self.m, self.d)
        self.target = np.zeros(3)
        self.rate = np.zeros(3)
        self.cap = None
        self.req = 0.0
        if hasattr(self, "gid"):
            self.m.geom_size[self.gid] = self.size0
            self.m.geom_rgba[self.gid][:3] = [float(x) for x in self.KINDS[self.kind][0].split('rgba="')[1].split()[:3]]
        self.broken = False
        self.dent = 0.0
        self.load = 0.0
        self.peak = 0.0

    def step(self, auto=False, limit=False, rotate=False):
        d = self.d
        t = round(d.time, 6)
        if auto:
            self.target[:] = [
                np.interp(t, [0, 0.7, 1.4, 2.2], [0, -0.12, -0.12, 0]),
                np.interp(t, [3, 4, 5, 6], [0, 0.35, 0.35, 0]) if rotate else 0,
                np.interp(t, [0.8, 1.25, 7.3, 7.8], [0, FULL, FULL, 0]),
            ]
        self.req = self.target[2]
        if self.req < 0.002:
            self.cap = None
        if limit and self.cap is None and self.pad() >= getattr(self, "trip", 0.2):
            self.cap = float(d.ctrl[2])
        cmd = self.target.copy()
        if self.cap is not None:
            cmd[2] = min(cmd[2], self.cap)
        if auto:
            d.ctrl[:] = cmd
        else:
            # Critically damped rate limiter, velocities in m/s or rad/s
            for i, (v, a) in enumerate(((0.17, 2.0), (0.7, 4.0), (0.53, 6.0))):
                err = cmd[i] - d.ctrl[i]
                want = math.copysign(
                    min(v, abs(err) * 45, math.sqrt(a * abs(err))), err
                )
                self.rate[i] += max(-a * 0.001, min(a * 0.001, want - self.rate[i]))
                d.ctrl[i] += self.rate[i] * 0.001
            d.ctrl[:] = np.clip(d.ctrl, [-0.12, -0.5, 0], [0, 0.5, FULL])
        if self.cap is not None and d.ctrl[2] > self.cap:
            d.ctrl[2] = self.cap
            self.rate[2] = min(0.0, self.rate[2])
        external = getattr(self, "external", None)
        if external is not None and d.ctrl[2] >= external:
            d.ctrl[2] = external
            self.rate[2] = min(self.rate[2],0.)
        mj.mj_step(self.m, d)
        if getattr(self, "threshold", None) and int(round(d.time * 1000)) % 4 == 0:
            self.material()

    def material(self):
        """Simulated failure model. Threshold loads are assumed values, not measured."""
        f = self.contacts()[0]
        self.load = float(f.sum())
        self.peak = max(self.peak, self.load)
        if self.broken or self.threshold is None:
            return
        m, g = self.m, self.gid
        if self.kind == "cup":
            # Permanent dent above yield; tear above 1.5x yield
            if self.load > self.threshold:
                self.dent = min(0.010, self.dent + 0.00004 * (self.load - self.threshold))
                m.geom_size[g][0] = self.size0[0] - self.dent
            if self.load > 1.5 * self.threshold:
                self.broken = True
                m.geom_size[g][0] = self.size0[0] * 0.55
                m.geom_rgba[g][:3] = [.75, .55, .45]
        elif self.load > self.threshold:
            self.broken = True
            if self.kind == "egg":
                m.geom_size[g] = self.size0 * 0.5
                m.geom_rgba[g][:3] = [.98, .78, .15]
            else:
                m.geom_size[g] = self.size0 * [0.4, 0.4, 0.25]
                m.geom_rgba[g][:3] = [.85, .95, 1.0]

    def pad(self):
        return self.d.joint("flex0").qpos[0] * 1000

    def contacts(self):
        f = np.zeros(3)
        points = []
        table = False
        for i, c in enumerate(self.d.contact):
            names = {self.m.geom(x).name for x in c.geom}
            if "part" not in names:
                continue
            name = (names - {"part"}).pop()
            if name in ("table","neck","bottle"):
                table = True
                continue
            k = {"g20": 0, "g30": 1, "g36": 2}.get(name)
            if k is None:
                k = int(name[1])
            wrench = np.zeros(6)
            mj.mj_contactForce(self.m, self.d, i, wrench)
            f[k] += wrench[0]
            points.append([*c.pos, wrench[0], k])
        return f, points, table

    def geometry(self):
        m = self.m
        return [
            dict(
                n=m.geom(i).name,
                mesh=int(j),
                rgba=m.geom_rgba[i].tolist(),
                t=int(m.geom_type[i]),
                size=m.geom_size[i].tolist(),
            )
            for i, j in enumerate(m.geom_dataid)
        ]

    def status(self):
        d = self.d
        f, p, table = self.contacts()
        return dict(
            time=d.time,
            pose=np.column_stack((d.geom_xpos, d.geom_xmat)).tolist(),
            spots=p,
            forces=f.tolist(),
            table=table,
            rise=float(d.qpos[-5] * 1000 - 30),
            pad=self.pad(),
            request=self.req / FULL,
            cmd=d.ctrl[2] / FULL,
            limited=self.cap is not None,
            wrist=float(np.degrees(d.joint("wrist").qpos[0])),
            angle=float(np.degrees(d.joint("c0").qpos[0])),
            kind=getattr(self, "kind", "cap"),
            broken=getattr(self, "broken", False),
            dent_mm=getattr(self, "dent", 0.0) * 1000,
            load=getattr(self, "load", 0.0),
            peak_load=getattr(self, "peak", 0.0),
            threshold=getattr(self, "threshold", None),
            size=self.m.geom_size[self.gid].tolist() if hasattr(self, "gid") else None,
            rgba=self.m.geom_rgba[self.gid].tolist() if hasattr(self, "gid") else None,
        )


def trial(folder, tag, diam=48, limit=False, wrist=False):
    h = Hand(diam)
    m = h.m
    d = h.d
    z = []
    all3 = []
    rest = False
    rows = []
    peak = np.zeros(3)
    penetration = link = bend = pad = turn = pre = object_turn = 0.0
    js = [m.joint("bend%d_%d" % (i, j)).qposadr[0] for i in (1, 2) for j in (1, 2, 3)]
    start = time.perf_counter()
    for i in range(9000):
        h.step(True, limit, wrist)
        f, p, table = h.contacts()
        height = d.qpos[-5] * 1000
        if i == 750:
            ref = height
        if 2250 <= i < 7250:
            z.append(height - ref)
            all3.append(min(f) > 0.01)
            rest |= table
        if i < 7250:
            peak = np.maximum(peak, f)
            pre = max(pre, max((-1000 * c.dist for c in d.contact), default=0.0))
        if 4000 <= i < 5000:
            w, x, y, zq = d.qpos[-4:]
            object_turn = max(
                object_turn,
                abs(
                    math.degrees(
                        math.atan2(2 * (w * zq + x * y), 1 - 2 * (y * y + zq * zq))
                    )
                ),
            )
        for c in d.contact:
            penetration = max(penetration, -1000 * c.dist)
        if i == 0:
            mask = np.where(
                (d.efc_type == 0) & (m.eq_type[d.efc_id.clip(0, m.neq - 1)] == 0)
            )[0]
        link = max(link, 1000 * max(abs(d.efc_pos[mask])))
        bend = max(bend, np.degrees(max(abs(d.qpos[js]))))
        pad = max(pad, h.pad())
        yaw = np.degrees(d.joint("wrist").qpos[0])
        turn = max(turn, abs(yaw))
        if i % 5 == 0:
            rows.append(
                [
                    d.time,
                    height,
                    *f,
                    h.pad(),
                    int(table),
                    len(p),
                    h.req,
                    d.ctrl[2],
                    d.ctrl[0],
                    yaw,
                    d.joint("c0").qpos[0],
                    *d.qpos[js],
                ]
            )
    assert np.isfinite(rows).all() and not any(d.warning.number)
    result = dict(
        case=tag,
        diameter_mm=diam,
        min_rise_mm=min(z),
        max_rise_mm=max(z),
        three_fraction=np.mean(all3),
        table_hold=bool(rest),
        released=bool(table and max(f) < 0.01),
        peak_N=peak.tolist(),
        pad_mm=pad,
        link_axis_error_mm=link,
        max_penetration_mm=penetration,
        max_hinge_deg=bend,
        wrist_deg=turn,
        pre_release_penetration_mm=pre,
        object_abs_yaw_deg=object_turn,
        rtf_instrumented=9 / (time.perf_counter() - start),
    )
    result["pass"] = bool(
        min(z) >= 100 and not rest and np.mean(all3) > 0.99 and result["released"]
    )
    with open(folder / (tag + ".csv"), "w", newline="") as file:
        w = csv.writer(file)
        w.writerow(
            "s z_mm tactile_N left_N right_N pad_mm table ncontact request_rad command_rad lift_m wrist_deg crank_rad a1 a2 a3 b1 b2 b3".split()
        )
        w.writerows(rows)
    return result


if __name__ == "__main__":
    folder = ROOT.parent / "evidence"
    folder.mkdir(exist_ok=True)
    results = []
    for args in [
        ("base1",),
        ("base2",),
        ("base3",),
        ("small", 38),
        ("limited", 48, True),
        ("wrist", 48, False, True),
    ]:
        r = trial(folder, *args)
        results.append(r)
        print(r, flush=True)
    (folder / "results.json").write_text(json.dumps(results, indent=2))
    assert [x["pass"] for x in results] == [True, True, True, False, True, True]
    assert results[-1]["wrist_deg"] > 19 and results[-1]["object_abs_yaw_deg"] > 10
    assert results[0]["peak_N"][0] > results[-2]["peak_N"][0]
    assert all(x["link_axis_error_mm"] < 0.1 for x in results)
