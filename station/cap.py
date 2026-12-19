"""Fixed bottle fixture. A passive screw guide releases the cap after one turn."""

from engine import Hand, ROOT, FULL, mj, np, math
import xml.etree.ElementTree as ET


class Cap(Hand):
    def __init__(self, drag=0.006):
        self.drag = drag
        path = ROOT / "V2/hand.xml"
        tree = ET.parse(path)
        tree.find("compiler").set("meshdir", str(path.parent))
        world = tree.find("worldbody")
        world.find("geom").set("pos", "0 0 -.095")
        obj = world.find("body[@name='object']")
        obj.set("pos", "0 0 .031")
        obj.find("geom").attrib.update(size=".024 .014", mass=".025")
        world.remove(obj)
        guide = ET.SubElement(world, "body", name="guide", pos="0 0 .031")
        ET.SubElement(
            guide, "inertial", pos="0 0 0", mass=".003", diaginertia="1e-6 1e-6 1e-6"
        )
        ET.SubElement(
            guide, "joint", type="slide", axis="0 0 1", name="advance", damping="0.1"
        )
        ET.SubElement(
            guide,
            "joint",
            type="hinge",
            axis="0 0 1",
            name="thread",
            frictionloss=str(drag),
            damping=".0002",
            solreffriction=".002 1",
        )
        world.append(obj)
        for name, z, r, h in [
            ("bottle", -0.057, 0.033, 0.038),
            ("neck", -0.0015, 0.014, 0.0175),
        ]:
            ET.SubElement(
                world,
                "geom",
                name=name,
                type="cylinder",
                pos=f"0 0 {z}",
                size=f"{r} {h}",
                rgba=".1 .36 .53 1",
            )
        eq = tree.find("equality")
        ET.SubElement(
            eq,
            "joint",
            joint1="advance",
            joint2="thread",
            polycoef=f"0 {.003/(2*math.pi)} 0 0 0",
            solref=".002 1",
            solimp=".999 .999 .001",
        )
        ET.SubElement(
            eq,
            "weld",
            name="threadSeat",
            body1="guide",
            body2="object",
            solref=".002 1",
            solimp=".999 .999 .001",
            torquescale=".025",
        )
        self.m = mj.MjModel.from_xml_string(
            ET.tostring(tree.getroot(), encoding="unicode")
        )
        self.d = mj.MjData(self.m)
        self.reset()

    def reset(self):
        super().reset()
        self.free = False
        self.phase = "Ready"
        self.turn = 0.0
        self.prev = 0.0
        self.elapsed = 0.0
        self.stroke = 1
        self.previous_grip = False
        self.manual_turns = 0
        self.slip_ms = self.tangent = 0
        self.ticks = 0

    def step(self, auto=False, limit=False, rotate=False):
        d = self.d
        if auto:
            self.elapsed += 0.001
            t = self.elapsed
            dt = max(0, t - 1)
            u = dt % 3.3
            if not self.free:
                self.stroke = min(9, 1 + int(dt / 3.3))
            self.phase = (
                "Approach"
                if t < 1
                else "Grip" if u < 0.55 else "Turn" if u < 1.95 else "Regrip"
            )
            g = np.interp(u, [0, 0.43, 1.95, 2.35, 3.3], [0, 1, 1, 0, 0])
            w = np.interp(
                u, [0, 0.55, 1.85, 2.4, 3.3], [0.49, 0.49, -0.49, -0.49, 0.49]
            )
            z = -0.12 * min(1, t / 0.88) + 0.003 * min(1, self.turn / math.tau)
            if self.free:
                self.phase = (
                    "Lift"
                    if t - self.unlock < 1
                    else "Cap removed" if d.qpos[-5] > 0.09 else "Dropped"
                )
                z = min(-0.015, -0.117 + 0.117 * (t - self.unlock))
                w = self.endw
                g = 1
            elif dt >= 29.7:
                self.phase = "Stalled"
                w = 0.49
                g = 0
            self.target[:] = [z, w * min(1, t / 0.9), g * FULL]
        if not auto:
            self.elapsed += 0.001
            if not self.previous_grip and self.target[2] > 0.85 * FULL:
                self.manual_turns += 1
                self.previous_grip = True
            if self.target[2] < 0.25 * FULL:
                self.previous_grip = False
            self.stroke = self.manual_turns
        super().step(False, limit, rotate)
        # Elliptic contact rows are normal, two tangents, then torsion.
        self.ticks += 1
        if self.ticks % 10 == 0:
            speed = 0.0
            if self.req > 0.83 * FULL:
                for contact in d.contact:
                    k = contact.efc_address
                    if k < 0 or contact.dim < 3 or d.efc_force[k] < 0.05:
                        continue
                    n = {self.m.geom(g).name for g in contact.geom}
                    if "part" in n and not n.intersection(("table", "neck", "bottle")):
                        speed = max(speed, 1000 * math.hypot(*d.efc_vel[k + 1 : k + 3]))
            self.tangent = speed
            self.slip_ms = (
                min(160, self.slip_ms + 10)
                if speed > 0.45
                else max(0, self.slip_ms - 20)
            )
        a, b, c, e = d.qpos[-4:]
        angle = math.atan2(2 * (a * e + b * c), 1 - 2 * (c * c + e * e))
        self.turn += math.remainder(angle - self.prev, math.tau)
        self.prev = angle
        if (
            not self.free
            and self.turn >= math.tau
            and d.joint("thread").qpos[0] >= math.tau
        ):
            d.eq_active[self.m.equality("threadSeat").id] = 0
            self.free = True
            self.unlock = self.elapsed
            self.endw = d.ctrl[1]

    def status(self):
        s = super().status()
        s.update(
            turn=math.degrees(self.turn),
            free=self.free,
            stroke=self.stroke,
            phase=self.phase,
            sliding=self.slip_ms >= 100,
            tangent_mm_s=self.tangent,
            rise=self.d.qpos[-5] * 1000 - 31,
        )
        return s
