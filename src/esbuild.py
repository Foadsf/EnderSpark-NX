# SPDX-License-Identifier: CERN-OHL-S-2.0
# EnderSpark-NX: parametric rebuild of EnderSpark (c) Almostcompletedprojects, CERN-OHL-S-v2.
"""Build helpers: the master parameter sheet, PartDesign bodies with fully constrained sketches whose
driving dimensions are expressions on the master sheet, and a check against the upstream STEP reference.

Every driving dimension lives in params/EnderSpark_Params.FCStd (spreadsheet "Params"). A part feature
binds it with an expression such as  EnderSpark_Params#Params.yb_bore_d .
"""
import json
import math
import os

import FreeCAD as App
import Part
import Sketcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_NAME = "EnderSpark_Params"
MASTER_PATH = os.path.join(ROOT, "params", MASTER_NAME + ".FCStd")
REF = os.path.join(ROOT, "reference", "upstream")
V = App.Vector
XY, XZ, YZ = 3, 4, 5            # Body.Origin.OriginFeatures index of the planes
REGISTRY = {}                   # alias -> (value, unit, group, description)


# ------------------------------------------------------------------ parameters
def define(group, alias, value, desc, unit="mm"):
    """Declare a driving parameter; returns the expression that reads it from the master sheet."""
    if alias in REGISTRY and abs(REGISTRY[alias][0] - value) > 1e-12:
        raise ValueError(f"parameter {alias} defined twice with different values")
    REGISTRY[alias] = (value, unit, group, desc)
    return f"{MASTER_NAME}#Params.{alias}"


def x(alias):
    """Expression for an already defined parameter."""
    if alias not in REGISTRY:
        raise KeyError(alias)
    return f"{MASTER_NAME}#Params.{alias}"


def val(alias):
    return REGISTRY[alias][0]


def write_master():
    """Write params/EnderSpark_Params.FCStd from REGISTRY (group, alias, value, unit, description)."""
    os.makedirs(os.path.dirname(MASTER_PATH), exist_ok=True)
    if MASTER_NAME in App.listDocuments():
        App.closeDocument(MASTER_NAME)
    doc = App.newDocument(MASTER_NAME)
    s = doc.addObject("Spreadsheet::Sheet", "Params")
    s.Label = "Params"
    for col, head in zip("ABCDE", ("Group", "Parameter", "Value", "Unit", "Description")):
        s.set(f"{col}1", head)
        s.setStyle(f"{col}1", "bold")
    row = 2
    for alias, (value, unit, group, desc) in sorted(REGISTRY.items(), key=lambda kv: (kv[1][2], kv[0])):
        s.set(f"A{row}", group)
        s.set(f"B{row}", alias)
        # a formula, so that negative values are numbers too ("-6 mm" typed plainly becomes text)
        s.set(f"C{row}", f"={value:.10g} {unit}" if unit else f"={value:.10g}")
        s.setAlias(f"C{row}", alias)
        s.set(f"D{row}", unit or "-")
        s.set(f"E{row}", desc)
        row += 1
    s.setColumnWidth("A", 110)
    s.setColumnWidth("B", 150)
    s.setColumnWidth("E", 420)
    doc.recompute()
    doc.saveAs(MASTER_PATH)
    return doc


def open_master():
    if MASTER_NAME in App.listDocuments():
        return App.getDocument(MASTER_NAME)
    return App.openDocument(MASTER_PATH)


def write_param_table(path):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("group,parameter,value,unit,description\n")
        for alias, (value, unit, group, desc) in sorted(REGISTRY.items(), key=lambda kv: (kv[1][2], kv[0])):
            fh.write(f"{group},{alias},{value:g},{unit},\"{desc}\"\n")


# ------------------------------------------------------------------ documents and bodies
def new_part(folder, name, label=None, meta=None):
    """A new part document saved at <ROOT>/<folder>/<name>.FCStd with one PartDesign Body."""
    open_master()
    path = os.path.join(ROOT, folder, name + ".FCStd")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if name in App.listDocuments():
        App.closeDocument(name)
    if os.path.exists(path):
        os.remove(path)
    doc = App.newDocument(name)
    doc.saveAs(path)                     # cross-document expressions need a saved owner
    body = doc.addObject("PartDesign::Body", "Body")
    body.Label = label or name
    meta = dict(meta or {})
    meta.setdefault("License", "CERN-OHL-S-2.0")
    meta.setdefault("Origin", "Rebuilt from EnderSpark (c) Almostcompletedprojects, CERN-OHL-S-v2; "
                    "https://github.com/Almostcompletedprojects/EnderSpark")
    doc.Comment = meta["Origin"]
    doc.License = "CERN Open Hardware Licence Version 2 - Strongly Reciprocal"
    doc.LicenseURL = "https://ohwr.org/cern_ohl_s_v2.txt"
    for k, v in meta.items():
        prop = "ES_" + k.replace(" ", "")
        if prop not in body.PropertiesList:
            body.addProperty("App::PropertyString", prop, "EnderSpark", k)
        setattr(body, prop, str(v))
    return doc, body


def sketch(body, plane=XY, name="Sketch", offset=None, rot=None, support=None):
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(support or body.Origin.OriginFeatures[plane], "")]
    sk.MapMode = "FlatFace"
    if offset is not None or rot is not None:
        sk.AttachmentOffset = App.Placement(offset or V(), rot or App.Rotation())
    sk.Visibility = False
    return sk


def _bind(sk, idx, expr):
    if expr is not None and not isinstance(expr, (int, float)):
        sk.setExpression(f"Constraints[{idx}]", expr)


def _con(sk, c, expr=None, name=None):
    i = sk.addConstraint(c)
    _bind(sk, i, expr)
    if name:
        sk.renameConstraint(i, name)
    return i


def _num(v):
    """A value given as a number or as (number, expression)."""
    return (v[0], v[1]) if isinstance(v, tuple) else (v, None)


def fix_point(sk, gi, pos, xv, yv):
    """Constrain point pos of geometry gi to (x, y) from the sketch origin; each may be (value, expr)."""
    xval, xe = _num(xv)
    yval, ye = _num(yv)
    if abs(xval) < 1e-12 and xe is None:
        _con(sk, Sketcher.Constraint("PointOnObject", gi, pos, -2))
    else:
        _con(sk, Sketcher.Constraint("DistanceX", -1, 1, gi, pos, xval), xe)
    if abs(yval) < 1e-12 and ye is None:
        _con(sk, Sketcher.Constraint("PointOnObject", gi, pos, -1))
    else:
        _con(sk, Sketcher.Constraint("DistanceY", -1, 1, gi, pos, yval), ye)


def circle(sk, cx, cy, d, construction=False):
    """Fully constrained circle; cx, cy, d are numbers or (number, expression)."""
    cxv, _ = _num(cx)
    cyv, _ = _num(cy)
    dv, de = _num(d)
    g = sk.addGeometry(Part.Circle(V(cxv, cyv, 0), V(0, 0, 1), dv / 2), construction)
    _con(sk, Sketcher.Constraint("Diameter", g, dv), de)
    if abs(cxv) < 1e-12 and abs(cyv) < 1e-12 and _num(cx)[1] is None and _num(cy)[1] is None:
        _con(sk, Sketcher.Constraint("Coincident", g, 3, -1, 1))
    else:
        fix_point(sk, g, 3, cx, cy)
    return g


def polygon(sk, pts):
    """Closed polyline; every vertex is fixed from the origin (each coordinate a number or (value, expr))."""
    n = len(pts)
    first = None
    gs = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        g = sk.addGeometry(Part.LineSegment(V(_num(a[0])[0], _num(a[1])[0], 0), V(_num(b[0])[0], _num(b[1])[0], 0)), False)
        gs.append(g)
    for i, g in enumerate(gs):
        _con(sk, Sketcher.Constraint("Coincident", g, 2, gs[(i + 1) % n], 1))
    # every vertex fixed from the origin; no horizontal/vertical constraints, so nothing is redundant
    for i in range(n):
        fix_point(sk, gs[i], 1, *pts[i])
    return gs


def _xy(v):
    return _num(v[0])[0], _num(v[1])[0]


def profile(sk, items):
    """Closed outline of lines joined by sharp corners, fillets and tangent arcs, fully constrained.

    items, in order round the outline:
      ("P", x, y)            sharp corner at (x, y)
      ("F", x, y, r)         corner at (x, y) rounded with radius r (a construction point keeps the corner)
      ("C", cx, cy, r)       a convex arc of radius r about (cx, cy), tangent to the lines either side
    Coordinates and radii are numbers or (value, expression). No horizontal/vertical constraints are
    added: every line is fixed by its ends, so the sketch has no redundancy.
    """
    n = len(items)
    pts = [_xy(it[1:3]) for it in items]
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) / 2
    ccw = area > 0 or (abs(area) < 1e-9 and all(it[0] == "C" for it in items))
    sgn = 1 if ccw else -1

    def unit(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        return dx / L, dy / L

    def tangent_point(c, r, q, after):
        """Tangent point on circle (c, r) of the line through q, the circle on the material side.
        after=True: the line leaves the arc towards q."""
        dx, dy = c[0] - q[0], c[1] - q[1]
        d = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        off = math.asin(min(1.0, r / d))
        L = math.sqrt(max(0.0, d * d - r * r))
        t = None
        for phi in (ang + off, ang - off):
            t = (q[0] + L * math.cos(phi), q[1] + L * math.sin(phi))
            if after:
                dirx, diry, base = q[0] - t[0], q[1] - t[1], t
            else:
                dirx, diry, base = t[0] - q[0], t[1] - q[1], q
            if (dirx * (c[1] - base[1]) - diry * (c[0] - base[0])) * sgn > 0:
                return t
        return t

    def common_tangent(c1, r1, c2, r2):
        """Points (p1, p2) of the line from circle 1 to circle 2 with both on the material side."""
        dx, dy = c2[0] - c1[0], c2[1] - c1[1]
        Lc = math.hypot(dx, dy)
        th = math.acos(max(-1.0, min(1.0, (r2 - r1) / Lc)))
        base = math.atan2(dy, dx)
        for s in (1, -1):
            nx, ny = math.cos(base + s * th), math.sin(base + s * th)     # normal from the line to the centres
            if sgn < 0:
                pass
            dirx, diry = (ny, -nx) if sgn > 0 else (-ny, nx)              # direction with the centres on the left (CCW)
            if dirx * dx + diry * dy > 0:
                return (c1[0] - r1 * nx, c1[1] - r1 * ny), (c2[0] - r2 * nx, c2[1] - r2 * ny)
        return c1, c2

    # ends[i] = (point where the incoming line ends, point where the outgoing line starts, centre, convex)
    ends = [(p, p, None, None) for p in pts]

    def anchor_prev(i):        # a point on the line arriving at item i
        j = (i - 1) % n
        return ends[j][1] if items[j][0] == "C" else pts[j]

    def anchor_next(i):        # a point on the line leaving item i
        j = (i + 1) % n
        return ends[j][0] if items[j][0] == "C" else pts[j]

    for _ in range(6):         # F and C tangent points depend on each other's lines: iterate
        for i, it in enumerate(items):
            if it[0] == "F":
                p = pts[i]
                r = _num(it[3])[0]
                u_in = unit(anchor_prev(i), p)
                u_out = unit(p, anchor_next(i))
                half = math.acos(max(-1.0, min(1.0, -(u_in[0] * u_out[0] + u_in[1] * u_out[1])))) / 2
                t = r / math.tan(half)
                a = (p[0] - u_in[0] * t, p[1] - u_in[1] * t)
                b = (p[0] + u_out[0] * t, p[1] + u_out[1] * t)
                bis = (u_out[0] - u_in[0], u_out[1] - u_in[1])
                bl = math.hypot(*bis)
                dist = r / math.sin(half)
                cen = (p[0] + bis[0] / bl * dist, p[1] + bis[1] / bl * dist)
                convex = ((u_in[0] * u_out[1] - u_in[1] * u_out[0]) > 0) == ccw
                ends[i] = (a, b, cen, convex)
            elif it[0] == "C":
                c = pts[i]
                r = _num(it[3])[0]
                jp, jn = (i - 1) % n, (i + 1) % n
                if items[jp][0] == "C":
                    a = common_tangent(pts[jp], _num(items[jp][3])[0], c, r)[1]
                else:
                    qp = ends[jp][1] if items[jp][0] != "P" and ends[jp][2] is not None else pts[jp]
                    a = tangent_point(c, r, qp, False)
                if items[jn][0] == "C":
                    b = common_tangent(c, r, pts[jn], _num(items[jn][3])[0])[0]
                else:
                    qn = ends[jn][0] if items[jn][0] != "P" and ends[jn][2] is not None else pts[jn]
                    b = tangent_point(c, r, qn, True)
                ends[i] = (a, b, c, True)
    lines = []
    for i in range(n):
        a = ends[i][1]
        b = ends[(i + 1) % n][0]
        lines.append(sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)), False))
    for i, it in enumerate(items):
        lin_in, lin_out = lines[i - 1], lines[i]
        if it[0] == "P":
            _con(sk, Sketcher.Constraint("Coincident", lin_in, 2, lin_out, 1))
            fix_point(sk, lin_out, 1, it[1], it[2])
            continue
        a, b, cen, convex = ends[i]
        r, re_ = _num(it[3])
        a0 = math.atan2(a[1] - cen[1], a[0] - cen[0])
        b0 = math.atan2(b[1] - cen[1], b[0] - cen[0])
        forward = (convex is not False) == ccw          # arc runs CCW from a to b
        if forward:
            s_, e_ = a0, b0
        else:
            s_, e_ = b0, a0
        while e_ <= s_:
            e_ += 2 * math.pi
        arc = sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(cen[0], cen[1], 0), V(0, 0, 1), r), s_, e_), False)
        pa, pb = (1, 2) if forward else (2, 1)
        _con(sk, Sketcher.Constraint("Tangent", lin_in, 2, arc, pa))
        _con(sk, Sketcher.Constraint("Tangent", arc, pb, lin_out, 1))
        _con(sk, Sketcher.Constraint("Radius", arc, r), re_)
        if it[0] == "F":
            cp = sk.addGeometry(Part.Point(V(pts[i][0], pts[i][1], 0)), True)
            fix_point(sk, cp, 1, it[1], it[2])
            _con(sk, Sketcher.Constraint("PointOnObject", cp, 1, lin_in))
            _con(sk, Sketcher.Constraint("PointOnObject", cp, 1, lin_out))
        else:
            fix_point(sk, arc, 3, it[1], it[2])
    return lines


def rect(sk, x0, y0, w, h):
    """Axis-aligned rectangle: corner (x0, y0), width w, height h (each number or (value, expr))."""
    x0v, y0v, wv, hv = (_num(v)[0] for v in (x0, y0, w, h))
    pts = [(x0v, y0v), (x0v + wv, y0v), (x0v + wv, y0v + hv), (x0v, y0v + hv)]
    gs = []
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        gs.append(sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)), False))
    for i in range(4):
        _con(sk, Sketcher.Constraint("Coincident", gs[i], 2, gs[(i + 1) % 4], 1))
    _con(sk, Sketcher.Constraint("Horizontal", gs[0]))
    _con(sk, Sketcher.Constraint("Horizontal", gs[2]))
    _con(sk, Sketcher.Constraint("Vertical", gs[1]))
    _con(sk, Sketcher.Constraint("Vertical", gs[3]))
    fix_point(sk, gs[0], 1, x0, y0)
    _con(sk, Sketcher.Constraint("DistanceX", gs[0], 1, gs[0], 2, wv), _num(w)[1])
    _con(sk, Sketcher.Constraint("DistanceY", gs[1], 1, gs[1], 2, hv), _num(h)[1])
    return gs


def slot(sk, c1, c2, w):
    """Obround slot between centres c1 and c2 (parallel to X or Y), width w."""
    (x1, y1), (x2, y2) = [(_num(a)[0], _num(b)[0]) for a, b in (c1, c2)]
    wv, we = _num(w)
    r = wv / 2
    horiz = abs(y1 - y2) < 1e-9
    if horiz:
        if x2 < x1:
            (x1, x2), c1, c2 = (x2, x1), c2, c1
        a1 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(x1, y1, 0), V(0, 0, 1), r), math.pi / 2, 3 * math.pi / 2), False)
        a2 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(x2, y2, 0), V(0, 0, 1), r), -math.pi / 2, math.pi / 2), False)
        l1 = sk.addGeometry(Part.LineSegment(V(x1, y1 - r, 0), V(x2, y2 - r, 0)), False)
        l2 = sk.addGeometry(Part.LineSegment(V(x2, y2 + r, 0), V(x1, y1 + r, 0)), False)
        _con(sk, Sketcher.Constraint("Tangent", a1, 2, l1, 1))
        _con(sk, Sketcher.Constraint("Tangent", l1, 2, a2, 1))
        _con(sk, Sketcher.Constraint("Tangent", a2, 2, l2, 1))
        _con(sk, Sketcher.Constraint("Tangent", l2, 2, a1, 1))
    else:
        if y2 < y1:
            (y1, y2), c1, c2 = (y2, y1), c2, c1
        a1 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(x1, y1, 0), V(0, 0, 1), r), math.pi, 2 * math.pi), False)
        a2 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(x2, y2, 0), V(0, 0, 1), r), 0, math.pi), False)
        l1 = sk.addGeometry(Part.LineSegment(V(x1 + r, y1, 0), V(x2 + r, y2, 0)), False)
        l2 = sk.addGeometry(Part.LineSegment(V(x2 - r, y2, 0), V(x1 - r, y1, 0)), False)
        _con(sk, Sketcher.Constraint("Tangent", a1, 2, l1, 1))
        _con(sk, Sketcher.Constraint("Tangent", l1, 2, a2, 1))
        _con(sk, Sketcher.Constraint("Tangent", a2, 2, l2, 1))
        _con(sk, Sketcher.Constraint("Tangent", l2, 2, a1, 1))
    _con(sk, Sketcher.Constraint("Equal", a1, a2))
    _con(sk, Sketcher.Constraint("Radius", a1, r), f"({we}) / 2" if we else None)
    fix_point(sk, a1, 3, *c1)
    fix_point(sk, a2, 3, *c2)
    return [a1, a2, l1, l2]


def arc_slot(sk, c, R, w, a0, a1):
    """Slot along an arc about c = (x, y) (numbers or (value, expr)): mean radius R, width w, from angle
    a0 to a1 (degrees, CCW), round ends. Fully constrained: centre, radii, end angles."""
    cxv, cyv = _num(c[0])[0], _num(c[1])[0]
    Rv, Re = _num(R)
    wv, we = _num(w)
    A0v, A0e = _num(a0)
    A1v, A1e = _num(a1)
    t0, t1 = math.radians(A0v), math.radians(A1v)
    cen = V(cxv, cyv, 0)
    ri, ro, rc = Rv - wv / 2, Rv + wv / 2, wv / 2
    inner = sk.addGeometry(Part.ArcOfCircle(Part.Circle(cen, V(0, 0, 1), ri), t0, t1), False)
    outer = sk.addGeometry(Part.ArcOfCircle(Part.Circle(cen, V(0, 0, 1), ro), t0, t1), False)
    c0 = cen + V(math.cos(t0), math.sin(t0), 0) * Rv
    c1 = cen + V(math.cos(t1), math.sin(t1), 0) * Rv
    cap0 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(c0, V(0, 0, 1), rc), t0 + math.pi, t0 + 2 * math.pi), False)
    cap1 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(c1, V(0, 0, 1), rc), t1, t1 + math.pi), False)
    C = Sketcher.Constraint
    _con(sk, C("Coincident", outer, 3, inner, 3))
    _con(sk, C("Tangent", inner, 1, cap0, 1))
    _con(sk, C("Tangent", cap0, 2, outer, 1))
    _con(sk, C("Tangent", outer, 2, cap1, 1))
    _con(sk, C("Tangent", cap1, 2, inner, 2))
    _con(sk, C("Radius", inner, ri), f"({Re}) - ({we}) / 2" if Re and we else None)
    _con(sk, C("Radius", outer, ro), f"({Re}) + ({we}) / 2" if Re and we else None)
    fix_point(sk, inner, 3, c[0], c[1])
    # end angles: construction lines from the centre to each cap centre
    for cap, cc, Av, Ae in ((cap0, c0, A0v, A0e), (cap1, c1, A1v, A1e)):
        ln = sk.addGeometry(Part.LineSegment(cen, cc), True)
        _con(sk, C("Coincident", ln, 1, inner, 3))
        _con(sk, C("Coincident", ln, 2, cap, 3))
        _con(sk, C("Angle", ln, math.radians(Av)), Ae)
    return [inner, outer, cap0, cap1]


def check_sketch(sk):
    """Solve and report degrees of freedom; raise on conflicts or redundancy."""
    rc = sk.solve()
    if rc != 0:
        raise RuntimeError(f"{sk.Document.Name}.{sk.Name}: solver returned {rc} "
                           f"(conflicting {list(getattr(sk, 'Conflicting', []))}, redundant {list(getattr(sk, 'Redundant', []))})")
    return sk.FullyConstrained if "FullyConstrained" in sk.PropertiesList else None


# ------------------------------------------------------------------ features
def pad(body, sk, length, name="Pad", reversed_=False, midplane=False, offset=None):
    lv, le = _num(length)
    f = body.newObject("PartDesign::Pad", name)
    f.Profile = sk
    f.Length = lv
    if le:
        f.setExpression("Length", le)
    f.Reversed = reversed_
    f.Midplane = midplane
    if offset is not None:
        f.Offset = offset
    return f


def pocket(body, sk, length=None, name="Pocket", through=False, reversed_=False, midplane=False):
    f = body.newObject("PartDesign::Pocket", name)
    f.Profile = sk
    if through:
        f.Type = "ThroughAll"
        f.Midplane = midplane
    else:
        lv, le = _num(length)
        f.Length = lv
        if le:
            f.setExpression("Length", le)
        f.Midplane = midplane
    f.Reversed = reversed_
    return f


def revolve(body, sk, axis="V_Axis", angle=360, name="Revolution"):
    f = body.newObject("PartDesign::Revolution", name)
    f.Profile = sk
    f.ReferenceAxis = (sk, [axis])
    f.Angle = angle
    return f


def groove(body, sk, axis="V_Axis", angle=360, name="Groove"):
    f = body.newObject("PartDesign::Groove", name)
    f.Profile = sk
    f.ReferenceAxis = (sk, [axis])
    f.Angle = angle
    return f


def edges_where(feature, test):
    """Names of the feature's shape edges that pass test(edge)."""
    feature.Document.recompute()
    return [f"Edge{i}" for i, e in enumerate(feature.Shape.Edges, start=1) if test(e)]


def vertical_edges_at(points, tol=1e-3):
    """Test for straight edges parallel to Z through any of the (x, y) points."""
    def t(e):
        if type(e.Curve).__name__ != "Line":
            return False
        a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if abs(a.x - b.x) > tol or abs(a.y - b.y) > tol:
            return False
        return any(abs(a.x - p[0]) < tol and abs(a.y - p[1]) < tol for p in points)
    return t


def fillet(body, base, edge_names, radius, name="Fillet"):
    rv, re_ = _num(radius)
    f = body.newObject("PartDesign::Fillet", name)
    f.Base = (base, edge_names)
    f.Radius = rv
    if re_:
        f.setExpression("Radius", re_)
    return f


def chamfer(body, base, edge_names, size, name="Chamfer"):
    sv, se = _num(size)
    f = body.newObject("PartDesign::Chamfer", name)
    f.Base = (base, edge_names)
    f.Size = sv
    if se:
        f.setExpression("Size", se)
    return f


def material(body, name, density_kg_m3, process):
    for prop, kind, value in (("ES_Material", "App::PropertyString", name),
                              ("ES_Density", "App::PropertyFloat", density_kg_m3),
                              ("ES_Process", "App::PropertyString", process)):
        if prop not in body.PropertiesList:
            body.addProperty(kind, prop, "EnderSpark", prop[3:])
        setattr(body, prop, value)


# ------------------------------------------------------------------ verification
def _cyl_set(shape):
    out = {}
    for f in shape.Faces:
        s = f.Surface
        if type(s).__name__ == "Cylinder":
            d = round(s.Radius * 2, 2)
            out[d] = out.get(d, 0) + 1
    return out


def compare(doc, body, ref_json, tol_vol=0.02, out=None, note="", tol_bbox=0.05):
    """Compare the body with the upstream STEP measurements; returns a result dict."""
    doc.recompute()
    shp = body.Shape
    with open(os.path.join(REF, ref_json), encoding="utf-8") as fh:
        ref = json.load(fh)
    bb = shp.BoundBox
    rb = ref["bbox"]
    dmin = max(abs(a - b) for a, b in zip((bb.XMin, bb.YMin, bb.ZMin), rb["min"]))
    dmax = max(abs(a - b) for a, b in zip((bb.XMax, bb.YMax, bb.ZMax), rb["max"]))
    ref_d = sorted({c["d"] for c in ref.get("cylinders", [])})
    our_d = sorted(_cyl_set(shp))
    missing = [d for d in ref_d if all(abs(d - o) > 0.02 for o in our_d)]
    extra = [d for d in our_d if all(abs(d - r) > 0.02 for r in ref_d)]
    vol_dev = (shp.Volume - ref["volume"]) / ref["volume"] if ref["volume"] else 0.0
    errors = [f"{o.Name}: {o.State}" for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    res = {
        "part": doc.Name, "reference": ref["file"], "volume": round(shp.Volume, 2), "ref_volume": ref["volume"],
        "volume_dev_pct": round(100 * vol_dev, 2), "bbox_min": [round(v, 3) for v in (bb.XMin, bb.YMin, bb.ZMin)],
        "bbox_max": [round(v, 3) for v in (bb.XMax, bb.YMax, bb.ZMax)], "ref_bbox_min": rb["min"],
        "ref_bbox_max": rb["max"], "bbox_dev_mm": round(max(dmin, dmax), 3), "solids": len(shp.Solids),
        "valid": shp.isValid(), "hole_diameters_missing": missing, "hole_diameters_extra": extra,
        "features": len(body.Group), "errors": errors, "note": note,
    }
    res["ref_solids"] = ref.get("solids", 1)
    # as many solids as upstream (one for a part; lettering is one solid per glyph piece)
    res["pass"] = bool(abs(vol_dev) <= tol_vol and res["bbox_dev_mm"] <= tol_bbox and res["valid"]
                       and len(shp.Solids) == res["ref_solids"] and not errors)
    if out:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    return res


def finish(doc, body, ref_json=None, tol_vol=0.02, note="", tol_bbox=0.05):
    """Recompute, check every sketch, save, compare with the reference; returns the comparison."""
    solids = [o for o in body.Group if o.isDerivedFrom("PartDesign::Feature") and o.TypeId != "Sketcher::SketchObject"]
    if solids and body.Tip != solids[-1]:
        body.Tip = solids[-1]           # a pattern made by script does not always become the Tip
    doc.recompute()
    dof = {}
    for o in doc.Objects:
        if o.TypeId == "Sketcher::SketchObject":
            check_sketch(o)
            dof[o.Name] = bool(o.FullyConstrained)
    doc.recompute()
    doc.save()
    # verify the saved file, not the session: reopen it and recompute (cross-document expressions resolve
    # in order then; measured: a pattern driven from the master sheet read one occurrence before this)
    path, name, bname = doc.FileName, doc.Name, body.Name
    App.closeDocument(name)
    doc = App.openDocument(path)
    for o in doc.Objects:
        o.touch()
    doc.recompute()
    body = doc.getObject(bname)
    res = {"part": doc.Name}
    if ref_json:
        res = compare(doc, body, ref_json, tol_vol, note=note, tol_bbox=tol_bbox)
        res["tolerance"] = {"volume_pct": 100 * tol_vol, "bbox_mm": tol_bbox}
    res["sketches_fully_constrained"] = f"{sum(dof.values())}/{len(dof)}"
    res["under_constrained"] = [k for k, v in dof.items() if not v]
    out = os.path.join(ROOT, "verification", doc.Name + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    return res
