# SPDX-License-Identifier: CERN-OHL-S-2.0
# EnderSpark-NX: parametric rebuild of EnderSpark (c) Almostcompletedprojects, CERN-OHL-S-v2.
"""Y axis: the lead-screw bearing holders and the bearing + motor holder (printed; the 6 mm aluminium
version is the sheet-metal part built in the GUI stage). The motor swings about a pivot screw in three
arc slots to tension the GT2 belt of the 1:3 reduction."""
import math

import Part
import Sketcher

import esbuild as B
from esbuild import define, x, V
from parts_head import holes

G = "yaxis"
define(G, "brg_698_d", 19, "698 bearing outer diameter (8x19x6)")
define(G, "brg_698_w", 6, "698 bearing width = seat depth")
define(G, "ya_relief_d", 12, "Relief under the 698 bearing (lead-screw side)")
define(G, "ya_w", 40, "Y bearing holder width")
define(G, "ya_base_h", 20, "Y bearing holder rectangular base height")
define(G, "ya_bx", 20, "Y bearing axis X")
define(G, "ya_by", 34, "Y bearing axis Y")
define(G, "ya_lobe_r", 13.5, "Y bearing holder lobe radius around the bearing")
define(G, "ya_t", 7, "Y bearing holder thickness")
define(G, "ya_z0", -1, "Y bearing holder bottom face Z (the seat floor is Z 0)")
define(G, "ya_hole_x1", 10, "Y bearing holder frame screw X1 (2020 slot)")
define(G, "ya_hole_x2", 30, "Y bearing holder frame screw X2")
define(G, "ya_hole_y", 10, "Y bearing holder frame screws Y")

define(G, "yb_t", 8, "Y bearing holder B thickness")
define(G, "yb_z0", -2, "Y bearing holder B bottom face Z")
define(G, "yb_bx", 22, "Y bearing holder B bearing axis X")
define(G, "yb_by", 28, "Y bearing holder B bearing axis Y")
define(G, "yb_boss_r", 12.5, "Y bearing holder B boss radius")
define(G, "yb_side_r", 35, "Y bearing holder B flank radius")
define(G, "yb_c1x", 9.248, "Y bearing holder B top flank centre X")
define(G, "yb_c3x", 0.615, "Y bearing holder B lower flank centre X")
define(G, "yb_screw_d", 5.7, "Y bearing holder B side screw holes (M5 into the 2020 end tap)")
define(G, "yb_screw_l", 8.5, "Y bearing holder B side screw hole depth")
define(G, "yb_screw_z", 2, "Y bearing holder B side screw axis Z")
define(G, "yb_screw_y1", 10, "Y bearing holder B side screw 1 Y")
define(G, "yb_screw_y2", 30, "Y bearing holder B side screw 2 Y")

define(G, "ym_x1", 95.261, "Y motor holder right edge")
define(G, "ym_y0", -20, "Y motor holder bottom edge")
define(G, "ym_y1", 19.83, "Y motor holder top edge (right of the lobe)")
define(G, "ym_r", 4, "Y motor holder corner radius")
define(G, "ym_notch_x", 40.067, "Y motor holder: lobe flank meets the top edge")
define(G, "ym_mx", 75.346, "Y motor axis X")
define(G, "ym_my", -0.085, "Y motor axis Y")
define(G, "ym_bore", 28, "Y motor pilot / pulley clearance bore")
define(G, "ym_sq", 30.83, "Y motor screw square (pivot to adjacent screw)")
define(G, "ym_ring_r", 22, "Y motor holder: material ring radius round the motor (window boundary)")
define(G, "ym_win_x0", 38, "Y motor holder window left edge")
define(G, "ym_win_y0", -12, "Y motor holder window bottom edge")
define(G, "ym_win_y1", 11.83, "Y motor holder window top edge")
define(G, "ym_slot_w", 3.2, "Y motor holder arc slot width (M3)")
define(G, "ym_s1_a0", -2.5, "Arc slot 1 (motor screw at 0 deg) start angle", unit="deg")
define(G, "ym_s1_a1", 7.5, "Arc slot 1 end angle", unit="deg")
define(G, "ym_s2_a0", 85, "Arc slot 2 (motor screw at 90 deg) start angle", unit="deg")
define(G, "ym_s2_a1", 95, "Arc slot 2 end angle", unit="deg")
define(G, "ym_s3_a0", 42.5, "Arc slot 3 (diagonal screw) start angle", unit="deg")
define(G, "ym_s3_a1", 47.5, "Arc slot 3 end angle", unit="deg")


G = "yaxis_alu"
define(G, "yal_t", 6, "Aluminium Y holder plate thickness (6082 plate, CNC cut)")
define(G, "yal_x1", 94.95, "Aluminium Y holder right edge")
define(G, "yal_by", 34, "Aluminium Y holder bearing axis Y (ECO-001: was 34.5; now on the rear holder's axis)")
define(G, "yal_mx", 75.035, "Aluminium Y holder motor axis X")
define(G, "yal_notch_x", 40.067, "Aluminium Y holder: lobe flank meets the top edge")
define(G, "yal_slit", 0.4, "Aluminium Y holder flexure slit width")
define(G, "yal_clamp_slit", 1.0, "Aluminium Y holder bearing clamp slit width")
define(G, "yal_tongue_x", 2, "Aluminium Y holder bearing clamp tongue face X")
define(G, "yal_notch_r", 5, "Aluminium Y holder clamp relief radius")


def bearing_seat(body, bx, by, top, top_e, name="Bearing"):
    """698 seat from the top face, 6 deep; relief Ø12 through below it."""
    s = B.sketch(body, B.XY, f"{name}SeatSketch", offset=V(0, 0, top))
    if top_e:
        s.setExpression(".AttachmentOffset.Base.z", top_e)
    B.circle(s, bx, by, (B.val("brg_698_d"), x("brg_698_d")))
    B.pocket(body, s, (B.val("brg_698_w"), x("brg_698_w")), f"{name}Seat")
    s2 = B.sketch(body, B.XY, f"{name}ReliefSketch")
    B.circle(s2, bx, by, (B.val("ya_relief_d"), x("ya_relief_d")))
    B.pocket(body, s2, None, f"{name}Relief", through=True)


def y_holder():
    doc, body = B.new_part("parts/yaxis", "ES_YA_201_YBearingHolder", "Y bearing holder",
                           {"PartNumber": "ES-YA-201", "Description": "Y lead-screw end bearing holder (698)",
                            "Upstream": "Parts/Printed parts/Head/y bearing holder ender 3v2.STEP"})
    B.material(body, "PETG", 1270, "FDM print")
    w, h, z0, t = B.val("ya_w"), B.val("ya_base_h"), B.val("ya_z0"), B.val("ya_t")
    sk = B.sketch(body, B.XY, "Outline", offset=V(0, 0, z0))
    sk.setExpression(".AttachmentOffset.Base.z", x("ya_z0"))
    B.profile(sk, [("P", 0, 0), ("P", (w, x("ya_w")), 0), ("P", (w, x("ya_w")), (h, x("ya_base_h"))),
                   ("C", (B.val("ya_bx"), x("ya_bx")), (B.val("ya_by"), x("ya_by")), (B.val("ya_lobe_r"), x("ya_lobe_r"))),
                   ("P", 0, (h, x("ya_base_h")))])
    B.pad(body, sk, (t, x("ya_t")), "Plate")
    bearing_seat(body, (B.val("ya_bx"), x("ya_bx")), (B.val("ya_by"), x("ya_by")), z0 + t, f"{x('ya_z0')} + {x('ya_t')}")
    holes(body, B.XY, [((B.val("ya_hole_x1"), x("ya_hole_x1")), (B.val("ya_hole_y"), x("ya_hole_y"))),
                       ((B.val("ya_hole_x2"), x("ya_hole_x2")), (B.val("ya_hole_y"), x("ya_hole_y")))],
          (B.val("m5_clear"), x("m5_clear")), "FrameScrews", midplane=True)
    return B.finish(doc, body, "y_bearing_holder_ender_3v2.json")


def y_holder_b():
    doc, body = B.new_part("parts/yaxis", "ES_YA_202_YBearingHolderB", "Y bearing holder B",
                           {"PartNumber": "ES-YA-202", "Description": "Y lead-screw bearing holder, end-mounted on the "
                            "2020 extrusion", "Upstream": "Parts/Printed parts/Head/y bearing holder b.STEP"})
    B.material(body, "PETG", 1270, "FDM print")
    z0, t, rs, rb = B.val("yb_z0"), B.val("yb_t"), B.val("yb_side_r"), B.val("yb_boss_r")
    c1 = V(B.val("yb_c1x"), 0, 0)
    c2 = V(B.val("yb_bx"), B.val("yb_by"), 0)
    c3 = V(B.val("yb_c3x"), 0, 0)
    sk = B.sketch(body, B.XY, "Outline", offset=V(0, 0, z0))
    sk.setExpression(".AttachmentOffset.Base.z", x("yb_z0"))

    def cc(ca, ra, cb, rb_, pick_upper):
        """Intersection of two circles; pick the point with the larger (or smaller) cross value."""
        d = (cb - ca).Length
        a = (ra ** 2 - rb_ ** 2 + d ** 2) / (2 * d)
        hh = math.sqrt(max(0.0, ra ** 2 - a ** 2))
        u = (cb - ca) * (1 / d)
        p = ca + u * a
        n = V(-u.y, u.x, 0)
        q1, q2 = p + n * hh, p - n * hh
        return q1 if (q1.y > q2.y) == pick_upper else q2
    # the r35 flanks are tangent to the r12.5 boss: the top one outside it, the lower one round it
    c1 = V(c1.x, c2.y + math.sqrt((rs + rb) ** 2 - (c1.x - c2.x) ** 2), 0)
    c3 = V(c3.x, c2.y + math.sqrt((rs - rb) ** 2 - (c3.x - c2.x) ** 2), 0)
    A = V(0, c1.y - math.sqrt(rs ** 2 - c1.x ** 2), 0)          # top flank meets X = 0
    D = V(0, c3.y - math.sqrt(rs ** 2 - c3.x ** 2), 0)          # lower flank meets X = 0
    Bp = c2 + (c1 - c2) * (rb / (rs + rb))
    u = c2 - c3
    u.normalize()
    Cp = c3 + u * rs
    ang = lambda p, c: math.atan2(p.y - c.y, p.x - c.x)
    ln = sk.addGeometry(Part.LineSegment(D, A), False)
    a1 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(c1, V(0, 0, 1), rs), ang(A, c1), ang(Bp, c1)), False)
    a2 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(c2, V(0, 0, 1), rb), ang(Cp, c2), ang(Bp, c2)), False)
    a3s, a3e = ang(D, c3), ang(Cp, c3)
    while a3e <= a3s:
        a3e += 2 * math.pi
    a3 = sk.addGeometry(Part.ArcOfCircle(Part.Circle(c3, V(0, 0, 1), rs), a3s, a3e), False)
    C = Sketcher.Constraint
    for c in (C("Coincident", ln, 1, a3, 1), C("Coincident", ln, 2, a1, 1), C("Tangent", a1, 2, a2, 2),
              C("Tangent", a2, 1, a3, 2), C("Vertical", ln), C("PointOnObject", ln, 1, -2)):
        sk.addConstraint(c)
    B._con(sk, C("Radius", a1, rs), x("yb_side_r"))
    B._con(sk, C("Radius", a2, rb), x("yb_boss_r"))
    B._con(sk, C("Radius", a3, rs), x("yb_side_r"))
    B._con(sk, C("DistanceX", -1, 1, a1, 3, c1.x), x("yb_c1x"))
    B.fix_point(sk, a2, 3, (c2.x, x("yb_bx")), (c2.y, x("yb_by")))
    B._con(sk, C("DistanceX", -1, 1, a3, 3, c3.x), x("yb_c3x"))
    B.pad(body, sk, (t, x("yb_t")), "Plate")
    bearing_seat(body, (c2.x, x("yb_bx")), (c2.y, x("yb_by")), z0 + t, f"{x('yb_z0')} + {x('yb_t')}")
    # side screws into the extrusion end: blind holes along +X from the X = 0 face
    s = B.sketch(body, B.YZ, "SideScrewSketch")
    for ya in ("yb_screw_y1", "yb_screw_y2"):
        B.circle(s, (B.val(ya), x(ya)), (B.val("yb_screw_z"), x("yb_screw_z")), (B.val("yb_screw_d"), x("yb_screw_d")))
    B.pocket(body, s, (B.val("yb_screw_l"), x("yb_screw_l")), "SideScrews", reversed_=True)
    return B.finish(doc, body, "y_bearing_holder_b.json")


def motor_window(sk, mx_alias="ym_mx"):
    """The window between the frame screws and the motor: straight left, top and bottom edges with r4
    corners, its right side following the r22 ring round the motor (r4 blends tangent to the ring)."""
    C = Sketcher.Constraint
    r = B.val("ym_r")
    x0, y0, y1 = B.val("ym_win_x0"), B.val("ym_win_y0"), B.val("ym_win_y1")
    m = V(B.val(mx_alias), B.val("ym_my"), 0)
    R = B.val("ym_ring_r")
    # blend centres: on y0 + r / y1 - r, at distance R + r from the motor axis, left of it
    cb = V(m.x - math.sqrt((R + r) ** 2 - (y0 + r - m.y) ** 2), y0 + r, 0)
    ct = V(m.x - math.sqrt((R + r) ** 2 - (y1 - r - m.y) ** 2), y1 - r, 0)
    cbl, ctl = V(x0 + r, y0 + r, 0), V(x0 + r, y1 - r, 0)
    tb = m + (cb - m) * (R / (R + r))                       # ring / blend tangent points
    tt = m + (ct - m) * (R / (R + r))
    ang = lambda p, c: math.atan2(p.y - c.y, p.x - c.x)
    L = lambda a, b: sk.addGeometry(Part.LineSegment(a, b), False)
    A = lambda c, rr, s, e: sk.addGeometry(Part.ArcOfCircle(Part.Circle(c, V(0, 0, 1), rr), s, e), False)
    bot = L(V(cbl.x, y0, 0), V(cb.x, y0, 0))
    b_bl = A(cb, r, -math.pi / 2, ang(tb, cb))                  # bottom edge -> ring (CCW)
    ring = A(m, R, ang(tt, m), ang(tb, m) + 2 * math.pi)        # concave: CCW from top blend round the far side?
    # the window's right edge is the ring's left part, between the blends: CCW from tb to tt the short way
    sk.delGeometry(ring)
    a_tb, a_tt = ang(tb, m), ang(tt, m)
    while a_tb <= a_tt:
        a_tb += 2 * math.pi
    ring = A(m, R, a_tt, a_tb)                                   # from tt CCW (through 180 deg) to tb
    b_tl = A(ct, r, ang(tt, ct), math.pi / 2)                    # ring -> top edge (CCW)
    top = L(V(ct.x, y1, 0), V(ctl.x, y1, 0))
    c_tl = A(ctl, r, math.pi / 2, math.pi)
    left = L(V(x0, ctl.y, 0), V(x0, cbl.y, 0))
    c_bl = A(cbl, r, math.pi, 3 * math.pi / 2)
    for c in (C("Tangent", bot, 2, b_bl, 1), C("Tangent", b_bl, 2, ring, 2), C("Tangent", ring, 1, b_tl, 1),
              C("Tangent", b_tl, 2, top, 1), C("Tangent", top, 2, c_tl, 1), C("Tangent", c_tl, 2, left, 1),
              C("Tangent", left, 2, c_bl, 1), C("Tangent", c_bl, 2, bot, 1), C("Horizontal", bot), C("Horizontal", top),
              C("Vertical", left)):
        sk.addConstraint(c)
    for arc in (b_bl, b_tl, c_tl, c_bl):
        B._con(sk, C("Radius", arc, r), x("ym_r"))
    B._con(sk, C("Radius", ring, R), x("ym_ring_r"))
    B.fix_point(sk, ring, 3, (m.x, x(mx_alias)), (m.y, x("ym_my")))
    B._con(sk, C("DistanceX", -1, 1, left, 1, x0), x("ym_win_x0"))
    B._con(sk, C("DistanceY", -1, 1, bot, 1, y0), x("ym_win_y0"))
    B._con(sk, C("DistanceY", -1, 1, top, 1, y1), x("ym_win_y1"))


def y_motor_holder():
    doc, body = B.new_part("parts/yaxis", "ES_YA_203_YBearingMotorHolder", "Y bearing + motor holder (printed)",
                           {"PartNumber": "ES-YA-203", "Description": "Y bearing and motor holder, printed version",
                            "Upstream": "Parts/Printed parts/Head/y bearing +motor holder ender 3v2.STEP (identical: "
                                        "y bearing holder ender 3v2_alu.STEP in Printed parts)"})
    B.material(body, "PETG", 1270, "FDM print")
    z0, t, r = B.val("ya_z0"), B.val("ya_t"), (B.val("ym_r"), x("ym_r"))
    X1, Y0, Y1 = (B.val("ym_x1"), x("ym_x1")), (B.val("ym_y0"), x("ym_y0")), (B.val("ym_y1"), x("ym_y1"))
    sk = B.sketch(body, B.XY, "Outline", offset=V(0, 0, z0))
    sk.setExpression(".AttachmentOffset.Base.z", x("ya_z0"))
    B.profile(sk, [("F", 0, Y0, r), ("F", X1, Y0, r), ("F", X1, Y1, r),
                   ("F", (B.val("ym_notch_x"), x("ym_notch_x")), Y1, r),
                   ("C", (B.val("ya_bx"), x("ya_bx")), (B.val("ya_by"), x("ya_by")), (B.val("ya_lobe_r"), x("ya_lobe_r"))),
                   ("P", 0, (B.val("ya_base_h"), x("ya_base_h")))])
    B.pad(body, sk, (t, x("ya_t")), "Plate")
    bearing_seat(body, (B.val("ya_bx"), x("ya_bx")), (B.val("ya_by"), x("ya_by")), z0 + t, f"{x('ya_z0')} + {x('ya_t')}")
    fy = B.val("ya_hole_y")
    holes(body, B.XY, [((B.val(a), x(a)), (sy * fy, f"{'-' if sy < 0 else ''}{x('ya_hole_y')}"))
                       for a in ("ya_hole_x1", "ya_hole_x2") for sy in (-1, 1)],
          (B.val("m5_clear"), x("m5_clear")), "FrameScrews", midplane=True)
    mx, my = (B.val("ym_mx"), x("ym_mx")), (B.val("ym_my"), x("ym_my"))
    s = B.sketch(body, B.XY, "MotorBoreSketch")
    B.circle(s, mx, my, (B.val("ym_bore"), x("ym_bore")))
    B.pocket(body, s, None, "MotorBore", through=True, midplane=True)
    s = B.sketch(body, B.XY, "WindowSketch")
    motor_window(s)
    B.pocket(body, s, None, "Window", through=True, midplane=True)
    # pivot screw and the three arc slots about it
    sq = B.val("ym_sq")
    px = (mx[0] - sq / 2, f"{x('ym_mx')} - {x('ym_sq')} / 2")
    py = (my[0] - sq / 2, f"{x('ym_my')} - {x('ym_sq')} / 2")
    s = B.sketch(body, B.XY, "PivotSlotsSketch")
    B.circle(s, px, py, (B.val("ym_slot_w"), x("ym_slot_w")))
    w = (B.val("ym_slot_w"), x("ym_slot_w"))
    B.arc_slot(s, (px, py), (sq, x("ym_sq")), w, (B.val("ym_s1_a0"), x("ym_s1_a0")), (B.val("ym_s1_a1"), x("ym_s1_a1")))
    B.arc_slot(s, (px, py), (sq, x("ym_sq")), w, (B.val("ym_s2_a0"), x("ym_s2_a0")), (B.val("ym_s2_a1"), x("ym_s2_a1")))
    B.arc_slot(s, (px, py), (sq * math.sqrt(2), f"{x('ym_sq')} * sqrt(2)"), w, (B.val("ym_s3_a0"), x("ym_s3_a0")),
               (B.val("ym_s3_a1"), x("ym_s3_a1")))
    B.pocket(body, s, None, "PivotSlots", through=True, midplane=True)
    return B.finish(doc, body, "y_bearing_pmotor_holder_ender_3v2.json")


BUILD = [y_holder, y_holder_b, y_motor_holder]
