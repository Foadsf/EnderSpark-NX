# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Dump section outlines of reference STEP files as lines and arcs, to read dimensions for the
parametric rebuild.  env: ES_JOBS="file|axis|at;file|axis|at;..."  ES_OUT=txt
"""
import os
import FreeCAD as App
import Part

N = {"x": App.Vector(1, 0, 0), "y": App.Vector(0, 1, 0), "z": App.Vector(0, 0, 1)}
cache = {}
out = []


def fmt(p):
    return f"({p.x:.3f},{p.y:.3f},{p.z:.3f})"


jobs = os.environ.get("ES_JOBS") or open(os.environ["ES_JOBS_FILE"], encoding="utf-8-sig").read()
for job in jobs.split(";"):
    if not job.strip():
        continue
    path, axis, at = job.split("|")
    if path not in cache:
        s = Part.Shape()
        s.read(path)
        cache[path] = s
    wires = cache[path].slice(N[axis], float(at))
    out.append(f"=== {os.path.basename(path)} section {axis}={at}: {len(wires)} wires")
    for wi, w in enumerate(wires):
        try:
            a = Part.Face(w).Area
        except Exception:
            a = 0
        out.append(f"wire {wi}: {len(w.Edges)} edges, closed {w.isClosed()}, area {a:.3f}")
        for e in Part.__sortEdges__(w.Edges):
            c = e.Curve
            p0, p1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
            t = type(c).__name__
            if t == "Line":
                out.append(f"  L {fmt(p0)} -> {fmt(p1)}  len {e.Length:.3f}")
            elif t == "Circle":
                out.append(f"  A c{fmt(c.Center)} r{c.Radius:.3f} {fmt(p0)} -> {fmt(p1)}")
            else:
                out.append(f"  {t} {fmt(p0)} -> {fmt(p1)} len {e.Length:.3f}")
open(os.environ["ES_OUT"], "w").write("\n".join(out) + "\n")
