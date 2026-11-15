# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Measure upstream STEP reference parts: solids, volume, area, bounding box, centre of mass,
cylinders (holes/bosses), plane positions, and write JSON plus three-view edge plots.

Run with FreeCAD's freecadcmd:  set ES_IN=<folder or file>, ES_OUT=<folder>; freecadcmd measure_step.py
"""
import json
import os
import sys

import FreeCAD as App
import Part

IN = os.environ["ES_IN"]
OUT = os.environ["ES_OUT"]
PLOT = os.environ.get("ES_PLOT", "1") == "1"
os.makedirs(OUT, exist_ok=True)


def r(v, n=3):
    return round(float(v), n)


def vec(v):
    return [r(v.x), r(v.y), r(v.z)]


def feature_summary(shape):
    cyl = {}
    planes = {}
    other = {}
    for f in shape.Faces:
        s = f.Surface
        name = type(s).__name__
        if name == "Cylinder":
            a = s.Axis
            # canonical axis direction
            ax = [r(a.x, 3), r(a.y, 3), r(a.z, 3)]
            if [abs(x) for x in ax].index(max(abs(x) for x in ax)) >= 0:
                k = max(range(3), key=lambda i: abs(ax[i]))
                if ax[k] < 0:
                    ax = [-x for x in ax]
            c = s.Center
            # project centre onto the plane normal to the axis for a stable key
            av = App.Vector(*ax)
            cp = c - av * c.dot(av)
            key = (r(s.Radius * 2, 3), tuple(ax), tuple(r(x, 2) for x in (cp.x, cp.y, cp.z)))
            bb = f.BoundBox
            span = [bb.XMin, bb.XMax] if abs(ax[0]) > 0.9 else ([bb.YMin, bb.YMax] if abs(ax[1]) > 0.9 else [bb.ZMin, bb.ZMax])
            e = cyl.setdefault(key, {"d": key[0], "axis": ax, "centre": list(key[2]), "faces": 0,
                                     "span": [1e9, -1e9], "area": 0.0})
            e["faces"] += 1
            e["span"] = [r(min(e["span"][0], span[0])), r(max(e["span"][1], span[1]))]
            e["area"] = r(e["area"] + f.Area, 2)
        elif name == "Plane":
            n = f.normalAt(0, 0)
            k = max(range(3), key=lambda i: abs([n.x, n.y, n.z][i]))
            if abs([n.x, n.y, n.z][k]) > 0.999:
                ax = "XYZ"[k]
                pos = r([f.CenterOfMass.x, f.CenterOfMass.y, f.CenterOfMass.z][k], 2)
                planes.setdefault(ax, {}).setdefault(pos, 0.0)
                planes[ax][pos] = r(planes[ax][pos] + f.Area, 1)
            else:
                other.setdefault("Plane(oblique)", 0)
                other["Plane(oblique)"] += 1
        else:
            other.setdefault(name, 0)
            other[name] += 1
    cyls = sorted(cyl.values(), key=lambda e: (-e["d"], e["centre"]))
    pl = {ax: [[p, a] for p, a in sorted(v.items())] for ax, v in planes.items()}
    return cyls, pl, other


def plot(shape, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(18, 6))
    views = [("Top (X,Y)", 0, 1), ("Front (X,Z)", 0, 2), ("Right (Y,Z)", 1, 2)]
    pts_all = []
    for e in shape.Edges:
        try:
            pts = e.discretize(Deflection=0.05) if e.Length > 0.5 else [v.Point for v in e.Vertexes]
        except Exception:
            continue
        pts_all.append([(p.x, p.y, p.z) for p in pts])
    for ax, (t, i, j) in zip(axs, views):
        for pts in pts_all:
            ax.plot([p[i] for p in pts], [p[j] for p in pts], "k-", lw=0.4)
        ax.set_aspect("equal")
        ax.set_title(t)
        ax.grid(True, lw=0.2)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def measure(path):
    shape = Part.Shape()
    shape.read(path)
    solids = shape.Solids
    bb = shape.BoundBox
    res = {
        "file": os.path.relpath(path, os.environ.get("ES_ROOT", os.path.dirname(path))).replace("\\", "/"),
        "solids": len(solids),
        "shells": len(shape.Shells),
        "faces": len(shape.Faces),
        "volume": r(sum(s.Volume for s in solids), 2),
        "area": r(shape.Area, 2),
        "bbox": {"min": [r(bb.XMin), r(bb.YMin), r(bb.ZMin)], "max": [r(bb.XMax), r(bb.YMax), r(bb.ZMax)],
                 "size": [r(bb.XLength), r(bb.YLength), r(bb.ZLength)]},
        "valid": shape.isValid(),
    }
    if solids:
        com = sum((s.CenterOfMass * s.Volume for s in solids), App.Vector()) * (1.0 / max(1e-12, sum(s.Volume for s in solids)))
        res["com"] = vec(com)
    res["per_solid"] = [{"volume": r(s.Volume, 2), "bbox_size": [r(s.BoundBox.XLength), r(s.BoundBox.YLength),
                                                                 r(s.BoundBox.ZLength)], "bbox_min": vec(App.Vector(s.BoundBox.XMin, s.BoundBox.YMin, s.BoundBox.ZMin))}
                        for s in solids[:40]]
    cyls, planes, other = feature_summary(shape)
    res["cylinders"] = cyls[:80]
    res["planes"] = planes
    res["other_surfaces"] = other
    return res, shape


def main():
    files = []
    if os.path.isdir(IN):
        for root, _, names in os.walk(IN):
            files += [os.path.join(root, n) for n in names if n.lower().endswith((".step", ".stp"))]
    else:
        files = [IN]
    allres = []
    for p in sorted(files):
        try:
            res, shape = measure(p)
        except Exception as ex:
            res, shape = {"file": p, "error": str(ex)}, None
        stem = os.path.splitext(os.path.basename(p))[0].replace(" ", "_").replace("+", "p")
        with open(os.path.join(OUT, stem + ".json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
        if PLOT and shape is not None and len(shape.Edges) < 60000:
            try:
                plot(shape, os.path.join(OUT, stem + ".png"), res["file"])
            except Exception as ex:
                res["plot_error"] = str(ex)
        allres.append({k: res.get(k) for k in ("file", "solids", "volume", "bbox", "faces", "valid", "error")})
        print("MEASURED", res.get("file"), res.get("volume"), (res.get("bbox") or {}).get("size"), flush=True)
    with open(os.path.join(OUT, "_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(allres, fh, indent=1)


main()
