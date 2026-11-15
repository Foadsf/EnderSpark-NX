# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Interface probe of the machine assembly (run in FreeCAD, headless: tools/fcrun.py cmd tools/interfaces.py).
Places every component's exported STEP (export/step) where src/layout.py puts it and reports:
  - the gap between each pair of components closer than 5 mm (contacts are gaps under 0.05 mm);
  - near-coaxial holes of components closer than 3 mm: same axis direction, axes within 3 mm, axial ends
    within 3 mm: candidate fastener interfaces, with the misalignment that a correct assembly makes ~0;
  - per component, the nearest neighbour, so a floating part shows.
Writes verification/interfaces.json and verification/interfaces.txt."""
import json
import os
import sys

import FreeCAD as App
import Part

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import layout as L  # noqa: E402

COMPLEX = {"ES_TK_401_FixturePlate"}       # 121 pockets: distances on its bounding box


def holes(shape):
    """Cylindrical holes/bosses r 1.2..6.5 mm: (radius, axis point, axis dir, axial min, axial max)."""
    out = {}
    for f in shape.Faces:
        s = f.Surface
        if type(s).__name__ != "Cylinder" or not 1.2 <= s.Radius <= 6.5:
            continue
        d = App.Vector(s.Axis)
        d.normalize()
        c = App.Vector(s.Center)
        # canonical point on the axis: closest to the origin
        p = c - d * c.dot(d)
        ts = [(v.Point - p).dot(d) for v in f.Vertexes] or [0.0]
        key = (round(s.Radius, 2), round(p.x, 1), round(p.y, 1), round(p.z, 1), round(abs(d.x), 2),
               round(abs(d.y), 2), round(abs(d.z), 2))
        lo, hi = min(ts), max(ts)
        if key in out:
            o = out[key]
            out[key] = (o[0], o[1], o[2], min(o[3], lo), max(o[4], hi))
        else:
            out[key] = (s.Radius, p, d, lo, hi)
    return list(out.values())


def main():
    comps = []
    for sname, _, members, top in L.SUBASSEMBLIES:
        if top is None:                         # a stand-alone unit, not part of the machine
            continue
        for pdoc, label, plc in members:
            path = os.path.join(ROOT, "export", "step", pdoc + ".step")
            if os.path.exists(path):
                s = Part.read(path)
            else:                                   # a part without a STEP export yet: its body from the FCStd
                import glob
                fc = glob.glob(os.path.join(ROOT, "parts", "*", pdoc + ".FCStd"))[0]
                d = App.openDocument(fc)
                s = [o for o in d.Objects if o.TypeId == "PartDesign::Body"][0].Shape.copy()
                App.closeDocument(d.Name)
            s.Placement = top.multiply(plc).multiply(s.Placement)
            geo = None
            if pdoc in COMPLEX:
                b = s.BoundBox
                geo = Part.makeBox(b.XLength, b.YLength, b.ZLength, App.Vector(b.XMin, b.YMin, b.ZMin))
            comps.append({"label": label, "sub": sname, "doc": pdoc, "shape": s, "geo": geo or s,
                          "holes": holes(s)})
    pairs, hole_pairs = [], []
    near = {c["label"]: (1e9, None) for c in comps}
    for i, a in enumerate(comps):
        for b in comps[i + 1:]:
            ba, bb = a["geo"].BoundBox, b["geo"].BoundBox
            gap_bb = max(ba.XMin - bb.XMax, bb.XMin - ba.XMax, ba.YMin - bb.YMax, bb.YMin - ba.YMax,
                         ba.ZMin - bb.ZMax, bb.ZMin - ba.ZMax, 0.0)
            if gap_bb > 5.0:
                continue
            d = a["geo"].distToShape(b["geo"])[0]
            for x, y in ((a, b), (b, a)):
                if d < near[x["label"]][0]:
                    near[x["label"]] = (d, y["label"])
            if d > 5.0:
                continue
            pairs.append({"a": a["label"], "b": b["label"], "gap": round(d, 3)})
            if d > 3.0:
                continue
            for ra, pa, da, loa, hia in a["holes"]:
                for rb, pb, db, lob, hib in b["holes"]:
                    if abs(abs(da.dot(db)) - 1) > 1e-3:
                        continue
                    w = pb - pa
                    lateral = (w - da * w.dot(da)).Length
                    if lateral > 3.0:
                        continue
                    # axial ranges on a's axis
                    s0 = (pb - pa).dot(da)
                    sb = sorted([s0 + lob * db.dot(da), s0 + hib * db.dot(da)])
                    axial_gap = max(sb[0] - hia, loa - sb[1], 0.0)
                    if axial_gap > 3.0:
                        continue
                    hole_pairs.append({"a": a["label"], "b": b["label"], "ra": round(ra, 2), "rb": round(rb, 2),
                                       "lateral": round(lateral, 3), "axial_gap": round(axial_gap, 3),
                                       "axis": [round(v, 3) for v in da], "at": [round(v, 2) for v in pa + da * hia]})
    import joints as J
    exempt = {frozenset(p) for p in J.DESIGNED_OVERLAPS}
    by_label = {c["label"]: c for c in comps}

    def interferences(moved, offset):
        """Overlaps (common volume > 0.5 mm3) between the moved components (translated by offset) and the rest."""
        found = []
        rest = [c for c in comps if c["label"] not in moved]
        for lab in moved:
            a = by_label[lab]["geo"].copy()
            a.translate(offset)
            for c in rest:
                if frozenset((lab, c["label"])) in exempt:
                    continue
                b = c["geo"]
                ba, bb = a.BoundBox, b.BoundBox
                if not ba.intersect(bb):
                    continue
                try:
                    v = a.common(b).Volume
                except Exception:
                    v = -1.0
                if v > 0.5 or v < 0:
                    found.append({"a": lab, "b": c["label"], "volume": round(v, 2)})
        return found

    children = {}
    for child, (parent, jt, ev) in J.JOINTS.items():
        children.setdefault(parent, []).append(child)

    def subtree(root):
        out_, st = set(), [root]
        while st:
            n = st.pop()
            if n in out_:
                continue
            out_.add(n)
            st += children.get(n, [])
        return out_
    # every pair once at home. (An earlier version passed all components as "moved", which left nothing to
    # compare them with and reported no interference without measuring; NX-Style's clearance caught a real one.)
    home_unique, home_unmeasured = [], []
    for i, a in enumerate(comps):
        for b in comps[i + 1:]:
            if frozenset((a["label"], b["label"])) in exempt or not a["geo"].BoundBox.intersect(b["geo"].BoundBox):
                continue
            try:
                v = a["geo"].common(b["geo"]).Volume
            except Exception:
                v = None                                  # the boolean failed: unmeasured, not a pass
            if v is None:
                home_unmeasured.append({"a": a["label"], "b": b["label"]})
            elif v > 0.5:
                home_unique.append({"a": a["label"], "b": b["label"], "volume": round(v, 2)})
    # control: the check must see a known overlap (a part against a 1 mm shifted copy of itself)
    probe_part = comps[0]["geo"].copy()
    probe_part.translate(App.Vector(1, 0, 0))
    control_ok = comps[0]["geo"].common(probe_part).Volume > 0.5
    travel, reach = [], {}
    for child, (parent, jt, ev) in J.JOINTS.items():
        if jt not in J.TRAVEL:
            continue
        axis = App.Vector(1, 0, 0) if jt == "prismatic_x" else App.Vector(0, 1, 0)
        moved = subtree(child) & set(by_label)
        for sgn in (-1, 1):
            off = axis * (sgn * J.TRAVEL[jt])
            travel.append({"joint": child, "type": jt, "offset_mm": sgn * J.TRAVEL[jt], "moved": len(moved),
                           "interferences": interferences(moved, off)})
            # how far it can go: 5 mm steps to the first interference (cap 150), then bisect to 0.5 mm
            lo, hi, first = 0.0, None, None
            s = 5.0
            while s <= 150.0:
                f = interferences(moved, axis * (sgn * s))
                if f:
                    hi, first = s, f
                    break
                lo = s
                s += 5.0
            if hi is not None:
                while hi - lo > 0.5:
                    mid = (lo + hi) / 2
                    f = interferences(moved, axis * (sgn * mid))
                    if f:
                        hi, first = mid, f
                    else:
                        lo = mid
            reach[(child, sgn)] = {"free_mm": round(lo, 1), "stopped_by": first[:3] if first else "cap 150 mm"}
    for t in travel:
        t["free_travel"] = reach[(t["joint"], 1 if t["offset_mm"] > 0 else -1)]
    # URDF: one link per component, its mesh exported in machine coordinates (all link frames at the origin
    # at the modelled position), joints from src/joints.py, prismatic limits from the travel
    import MeshPart
    udir = os.path.join(ROOT, "export", "urdf")
    os.makedirs(os.path.join(udir, "meshes"), exist_ok=True)

    def slug(s):
        return "".join(ch if ch.isalnum() else "_" for ch in s).strip("_").lower()
    xml = ['<?xml version="1.0"?>', '<robot name="enderspark_nx">', '  <link name="world"/>']
    for c in comps:
        n = slug(c["label"])
        m = MeshPart.meshFromShape(Shape=c["shape"], LinearDeflection=0.3, AngularDeflection=0.35)
        m.write(os.path.join(udir, "meshes", n + ".stl"))
        xml += [f'  <link name="{n}">', '    <visual><geometry><mesh filename="meshes/' + n +
                '.stl" scale="0.001 0.001 0.001"/></geometry></visual>', '  </link>']
    for root, why in J.ROOTS.items():
        xml += [f'  <joint name="world__{slug(root)}" type="fixed"><parent link="world"/><child link="{slug(root)}"/>'
                f'</joint>  <!-- {why} -->']
    for child, (parent, jt, ev) in J.JOINTS.items():
        t = {"fixed": "fixed", "revolute": "continuous", "prismatic_x": "prismatic", "prismatic_y": "prismatic"}[jt]
        body = f'<parent link="{slug(parent)}"/><child link="{slug(child)}"/>'
        if jt == "revolute":
            body += '<axis xyz="1 0 0"/>'
        if jt.startswith("prismatic"):
            lo_m = -reach[(child, -1)]["free_mm"] / 1000.0          # the free travel found above
            hi_m = reach[(child, 1)]["free_mm"] / 1000.0
            body += ('<axis xyz="1 0 0"/>' if jt == "prismatic_x" else '<axis xyz="0 1 0"/>') + \
                f'<limit lower="{lo_m}" upper="{hi_m}" effort="100" velocity="0.01"/>'
        xml.append(f'  <joint name="{slug(parent)}__{slug(child)}" type="{t}">{body}</joint>')
    xml.append("</robot>")
    with open(os.path.join(udir, "enderspark_nx.urdf"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(xml) + "\n")
    out = {"pairs": pairs, "hole_pairs": hole_pairs, "interferences_home": home_unique, "travel": travel,
           "interference_control_ok": control_ok, "interferences_unmeasured": home_unmeasured,
           "nearest": {k: {"gap": round(v[0], 3), "to": v[1]} for k, v in near.items()}}
    with open(os.path.join(ROOT, "verification", "interfaces.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    lines = ["Interface probe of the machine assembly (layout.py placements, export/step shapes)", "",
             "Nearest neighbour of each component (gap mm):"]
    for k, v in sorted(out["nearest"].items(), key=lambda kv: -kv[1]["gap"]):
        lines.append(f"  {v['gap']:9.3f}  {k}  ->  {v['to']}")
    lines += ["", "Near-coaxial holes across components (lateral misalignment, axial gap, radii):"]
    for h in sorted(hole_pairs, key=lambda h: -h["lateral"]):
        lines.append(f"  lat {h['lateral']:6.3f}  gap {h['axial_gap']:6.3f}  r {h['ra']}/{h['rb']}  {h['a']}  <->  {h['b']}  at {h['at']}")
    lines += ["", "Interferences at the modelled position (designed screw/nut overlaps excluded):"]
    lines += [f"  {f['volume']:9.2f} mm3  {f['a']}  <->  {f['b']}" for f in home_unique] or ["  none"]
    lines += ["", "Interferences at the ends of travel:"]
    for t in travel:
        ft = t["free_travel"]
        stop = ft["stopped_by"] if isinstance(ft["stopped_by"], str) else \
            ", ".join(f"{f['a']} <-> {f['b']}" for f in ft["stopped_by"])
        lines.append(f"  {t['joint']} ({t['type']}) {t['offset_mm']:+.0f} mm, {t['moved']} components moved: "
                     + (", ".join(f"{f['a']} <-> {f['b']} {f['volume']} mm3" for f in t["interferences"]) or "none")
                     + f"   | free travel {ft['free_mm']} mm, stopped by {stop}")
    with open(os.path.join(ROOT, "verification", "interfaces.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


main()
