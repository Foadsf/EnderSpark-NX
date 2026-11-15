# SPDX-License-Identifier: CERN-OHL-S-2.0
"""For pairs of components that should be fastened together, find the translation of the second that lines
up the most of its holes with the first's (same axis direction, within ES_LAT mm), using the layout.py
placements. Run in FreeCAD (tools/fcrun.py cmd). env: ES_PAIRS="label A|label B;..." [ES_LAT=40]
Writes verification/pair_holes.txt."""
import os
import sys
from collections import Counter

import FreeCAD as App
import Part

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import layout as L  # noqa: E402

LAT = float(os.environ.get("ES_LAT", "40"))
RMAX = float(os.environ.get("ES_RMAX", "6.5"))


def world(label):
    for sname, _, members, top in L.SUBASSEMBLIES:
        if top is None:
            continue
        for pdoc, lab, plc in members:
            if lab == label:
                s = Part.read(os.path.join(ROOT, "export", "step", pdoc + ".step"))
                s.Placement = top.multiply(plc).multiply(s.Placement)
                return s
    raise KeyError(label)


def holes(s):
    out = {}
    for f in s.Faces:
        c = f.Surface
        if type(c).__name__ != "Cylinder" or not 1.2 <= c.Radius <= RMAX:
            continue
        d = App.Vector(c.Axis)
        d.normalize()
        if d.x + d.y + d.z < 0:
            d = -d
        p = App.Vector(c.Center)
        mid = sum(((v.Point - p).dot(d) for v in f.Vertexes), 0.0) / max(len(f.Vertexes), 1)
        p = p + d * mid
        out[(round(c.Radius, 2), round(p.x, 1), round(p.y, 1), round(p.z, 1))] = (c.Radius, p, d)
    return list(out.values())


lines = []
for job in os.environ["ES_PAIRS"].split(";"):
    if not job.strip():
        continue
    la, lb = job.split("|")
    A, B = world(la), world(lb)
    ha, hb = holes(A), holes(B)
    lines.append(f"=== {la}  <-  {lb}   (holes {len(ha)} / {len(hb)}, gap {A.distToShape(B)[0]:.3f} mm)")
    lines.append("  A holes: " + "; ".join(f"r{r:.2f} ({p.x:.1f},{p.y:.1f},{p.z:.1f}) d({d.x:.0f},{d.y:.0f},{d.z:.0f})"
                                          for r, p, d in ha[:16]))
    lines.append("  B holes: " + "; ".join(f"r{r:.2f} ({p.x:.1f},{p.y:.1f},{p.z:.1f}) d({d.x:.0f},{d.y:.0f},{d.z:.0f})"
                                          for r, p, d in hb[:16]))
    votes = Counter()
    for ra, pa, da in ha:
        for rb, pb, db in hb:
            if abs(abs(da.dot(db)) - 1) > 1e-3:
                continue
            w = pa - pb
            lat = w - da * w.dot(da)           # move B by this (perpendicular to the axis) to make the axes coincide
            if lat.Length <= LAT:
                votes[(round(lat.x, 1), round(lat.y, 1), round(lat.z, 1), round(abs(da.x)), round(abs(da.y)),
                       round(abs(da.z)))] += 1
    for (x, y, z, ax, ay, az), n in votes.most_common(6):
        lines.append(f"  move B by ({x}, {y}, {z})  aligns {n} hole pairs  (axis |{ax},{ay},{az}|)")
open(os.path.join(ROOT, "verification", "pair_holes.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
