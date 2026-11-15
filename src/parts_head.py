# SPDX-License-Identifier: CERN-OHL-S-2.0
# EnderSpark-NX: parametric rebuild of EnderSpark (c) Almostcompletedprojects, CERN-OHL-S-v2.
"""Wire feeder head and X carriage: steel frame (powder-coated, insulated from the wire), the printed
feeder frame that carries the two NEMA 17 motors, the X carriage, the X motor support, the X lead-screw
bearing holders, the water nozzle, the brass wire guide and the spacer."""
import math

import FreeCAD as App

import esbuild as B
from esbuild import define, x, V

G = "std"
define(G, "m3_clear", 3.2, "M3 clearance hole")
define(G, "m3_tap", 2.5, "M3 tap drill")
define(G, "m4_clear", 4.2, "M4 clearance hole")
define(G, "m5_clear", 5.2, "M5 clearance hole (2020 extrusion)")
define(G, "nema_pitch", 31.0, "NEMA 17 hole spacing (31 mm square)")
define(G, "nema_boss", 22.5, "NEMA 17 pilot boss clearance")

G = "head"
define(G, "sf_t", 4, "Steel frame plate thickness (S235, powder coated)")
define(G, "sf_w", 106.9, "Steel frame overall width (X)")
define(G, "sf_h", 99, "Steel frame overall height (Y)")
define(G, "sf_arm", 10, "Steel frame side and bottom arm width")
define(G, "sf_top_arm", 9, "Steel frame top arm width (under the feeder frame lap)")
define(G, "sf_top_len", 96.9, "Steel frame top arm length")
define(G, "sf_r_out", 4, "Steel frame outer corner radius (bottom left)")
define(G, "sf_r_tl", 5, "Steel frame outer corner radius (top left)")
define(G, "sf_r_in", 4, "Steel frame inner corner radius")
define(G, "sf_r_end", 2, "Steel frame top arm end radius")
define(G, "sf_hole_y", 94.5, "Steel frame top-arm hole row (Y)")
define(G, "sf_hole_bot_y", 5, "Steel frame bottom-arm hole row (Y)")
define(G, "sf_pivot_d", 5, "Steel frame pivot holes (bottom corners)")
define(G, "sf_lap_d", 4, "Steel frame holes shared with the feeder frame lap")

define(G, "ff_t", 8, "Feeder frame thickness")
define(G, "ff_x1", 119.5, "Feeder frame width (X)")
define(G, "ff_y0", 90, "Feeder frame bottom edge (Y, in the steel frame's coordinates)")
define(G, "ff_y1", 171.5, "Feeder frame top edge (Y)")
define(G, "ff_r", 4, "Feeder frame corner radius")
define(G, "ff_lap_t", 4, "Feeder frame lap thickness over the steel frame")
define(G, "ff_lap_x", 96.9, "Feeder frame lap length (X)")
define(G, "ff_lap_y", 99, "Feeder frame lap top edge (Y)")
define(G, "ff_m1_x", 22.5, "Feeder motor 1 axis X (extruder)")
define(G, "ff_m2_x", 98, "Feeder motor 2 axis X (tensioner drive)")
define(G, "ff_m_y", 149, "Feeder motors axis Y")
define(G, "ff_cb_d", 6, "Motor screw counterbore diameter")
define(G, "ff_cb_depth", 3, "Motor screw counterbore depth")
define(G, "ff_m_screw", 3.5, "Motor screw clearance (printed M3)")

define(G, "xc_w", 50, "X carriage width (X)")
define(G, "xc_t", 3, "X carriage plate thickness")
define(G, "xc_h", 34, "X carriage plate height below the flange")
define(G, "xc_flange_d", 15, "X carriage top flange depth (Y)")
define(G, "xc_flange_t", 7.5, "X carriage top flange thickness")
define(G, "xc_taper_x", 16, "X carriage: plate width lost to the taper at the bottom")
define(G, "xc_hole_x", 40, "X carriage M5 holes X")
define(G, "xc_hole_z1", -7, "X carriage upper M5 hole Z")
define(G, "xc_hole_z2", -27, "X carriage lower M5 hole Z")
define(G, "xc_m5", 5.5, "X carriage M5 clearance (MGN12H block screws)")
define(G, "xc_top_hole_y", 12, "X carriage flange holes Y")
define(G, "xc_top_hole_x", 4.5, "X carriage flange holes from the ends")

define(G, "xm_x0", -3, "X motor support left face")
define(G, "xm_x1", 45, "X motor support right face")
define(G, "xm_y0", -4, "X motor support back face")
define(G, "xm_y1", 47, "X motor support front edge")
define(G, "xm_t", 5, "X motor support plate thickness")
define(G, "xm_wall", 4, "X motor support wall thickness")
define(G, "xm_side", 3, "X motor support gusset thickness")
define(G, "xm_drop", 50, "X motor support wall height below the plate")
define(G, "xm_mx", 21, "X motor axis X")
define(G, "xm_my", 26, "X motor axis Y")
define(G, "xm_bc", 44, "X motor bolt circle (31.1 mm square)")
define(G, "xm_boss", 23, "X motor pilot clearance")
define(G, "xm_slot_w", 6, "X motor support mounting slot width")
define(G, "xm_slot_x1", 16, "X motor support slot centre X1")
define(G, "xm_slot_x2", 26, "X motor support slot centre X2")
define(G, "xm_slot_z1", -12.54, "X motor support upper slot Z")
define(G, "xm_slot_z2", -38.54, "X motor support lower slot Z")
define(G, "xm_bevel_y", 1.46, "X motor support: gusset slope reaches the plate's front edge at this Z")
define(G, "xm_toe", 1.372, "X motor support: gusset toe in front of the wall (Y)")

define(G, "xb_w", 21, "X bearing holder width (X)")
define(G, "xb_y", 20, "X bearing holder bearing block length (Y)")
define(G, "xb_top", 5.5, "X bearing holder top plate thickness")
define(G, "xb_web", 1, "X bearing holder side web thickness")
define(G, "xb_drop", 21, "X bearing holder web depth below the plate")
define(G, "xb_r_web", 20, "X bearing holder web arc radius")
define(G, "xb_web_cy", -3.98, "X bearing holder web arc centre Y")
define(G, "xb_web_cz", -20.1, "X bearing holder web arc centre Z")
define(G, "xb_r_toe", 4, "X bearing holder web toe radius")
define(G, "xb_shoulder", 0.5, "X bearing holder: web starts this far below the plate")
define(G, "xb_bx", 10, "X bearing axis X")
define(G, "xb_by", 10, "X bearing axis Y")
define(G, "brg_f688_d", 16, "F688 bearing outer diameter (8x16x5, flange 18x1.1)")
define(G, "brg_f688_seat", 4, "F688 seat depth below the flange recess")
define(G, "brg_f688_fd", 18, "F688 flange recess diameter")
define(G, "brg_f688_fdep", 1.5, "F688 flange recess depth")
define(G, "xb_relief_d", 12, "X bearing holder relief under the bearing")
define(G, "xb_relief_dep", 1, "X bearing holder relief depth")
define(G, "xb_screw_d", 8.5, "X bearing holder lead-screw clearance (T8)")
define(G, "xb_clamp_z", -6.5, "X bearing holder clamp screw Z")
define(G, "xb_clamp_cb_y", 17.5, "X bearing holder clamp screw counterbore end Y")
define(G, "xb_hole2_y", 30, "X bearing holder (left) M4 hole Y")
define(G, "xb_m4", 4.5, "X bearing holder M4 clearance")

define(G, "sp_od", 20, "Spacer outer diameter")
define(G, "sp_id", 5, "Spacer bore")
define(G, "sp_l", 12, "Spacer length")

define(G, "wg_l", 24, "Wire guide length (X)")
define(G, "wg_h", 10, "Wire guide plate height (Y)")
define(G, "wg_t", 7.5, "Wire guide thickness")
define(G, "wg_r", 3, "Wire guide corner radius")
define(G, "wg_tab_x0", 8, "Wire guide tab left edge")
define(G, "wg_tab_x1", 16, "Wire guide tab right edge")
define(G, "wg_tab_y", -6, "Wire guide tab bottom edge")
define(G, "wg_slot_x1", 4.5, "Wire guide slot 1 X")
define(G, "wg_slot_x2", 19.5, "Wire guide slot 2 X")
define(G, "wg_slot_y0", 4, "Wire guide slots lower centre Y")
define(G, "wg_slot_y1", 7, "Wire guide slots upper centre Y")
define(G, "wg_axis_y", -1, "Wire guide wire axis Y")
define(G, "wg_axis_z", 3.5, "Wire guide wire axis Z")
define(G, "wg_hole_d", 2, "Wire guide wire bore (brass insert seat)")
define(G, "wg_bore_end", 8.67, "Wire guide wire bore end X")
define(G, "wg_hex_r", 3.5, "Wire guide hex pocket corner radius (M3.5 nut / 6 mm insert)")
define(G, "wg_hex_end", 12.229, "Wire guide hex pocket end X")
define(G, "wg_cone", 60, "Wire guide lead-in cone angle (deg)", unit="deg")

define(G, "wn_d", 16, "Water nozzle body diameter")
define(G, "wn_l", 21, "Water nozzle body length (Y)")
define(G, "wn_tip_l", 4, "Water nozzle conical tip length")
define(G, "wn_tip_r", 2.75, "Water nozzle tip end radius")
define(G, "wn_exit_r", 1.343, "Water nozzle exit radius")
define(G, "wn_bore", 12, "Water nozzle bore (thread root)")
define(G, "wn_crest", 8, "Water nozzle thread crest diameter / guide bore")
define(G, "wn_pitch", 3.5, "Water nozzle internal thread pitch")
define(G, "wn_thr_y0", 6, "Water nozzle thread start Y")
define(G, "wn_thr_y1", 20, "Water nozzle thread end Y")
define(G, "wn_inlet_z", -11, "Water nozzle inlet axis Z")
define(G, "wn_inlet_od", 8, "Water nozzle inlet boss diameter")
define(G, "wn_inlet_id", 4, "Water nozzle inlet bore (4 mm silicone tube)")
define(G, "wn_inlet_l", 6, "Water nozzle inlet boss length (Y)")
define(G, "wn_chan_ang", 21.34, "Water nozzle feed channel angle from vertical", unit="deg")


def holes(body, plane, pts, d, name, depth=None, through=True, reversed_=False, offset=None, rot=None, midplane=False):
    """One sketch of circles (same diameter) and a pocket."""
    sk = B.sketch(body, plane, f"{name}Sketch", offset=offset, rot=rot)
    for (cx, cy) in pts:
        B.circle(sk, cx, cy, d)
    return B.pocket(body, sk, depth, name, through=through and depth is None, reversed_=reversed_, midplane=midplane)


# ------------------------------------------------------------------ steel frame
def steel_frame_profile(sk):
    w, h, a = B.val("sf_w"), B.val("sf_h"), B.val("sf_arm")
    tl, ta = B.val("sf_top_len"), B.val("sf_top_arm")
    return B.profile(sk, [
        ("F", 0, 0, (B.val("sf_r_out"), x("sf_r_out"))),
        ("C", (w - a / 2, f"{x('sf_w')} - {x('sf_arm')} / 2"), (a / 2, f"{x('sf_arm')} / 2"), (a / 2, f"{x('sf_arm')} / 2")),
        ("F", (a, x("sf_arm")), (a, x("sf_arm")), (B.val("sf_r_in"), x("sf_r_in"))),
        ("F", (a, x("sf_arm")), (h - ta, f"{x('sf_h')} - {x('sf_top_arm')}"), (B.val("sf_r_in"), x("sf_r_in"))),
        ("F", (tl, x("sf_top_len")), (h - ta, f"{x('sf_h')} - {x('sf_top_arm')}"), (B.val("sf_r_end"), x("sf_r_end"))),
        ("F", (tl, x("sf_top_len")), (h, x("sf_h")), (B.val("sf_r_end"), x("sf_r_end"))),
        ("F", 0, (h, x("sf_h")), (B.val("sf_r_tl"), x("sf_r_tl"))),
    ])


STEEL_HOLES = {      # diameter alias: [(x, y)]
    "sf_pivot_d": [(6, 5.5), (101.9, 5)],
    "m3_tap": [(58.9, 5), (73.9, 5), (93.9, 5), (6, 53.25), (6, 68.25), (6, 94.5), (26, 94.5), (56.5, 94.5), (91.9, 94.5)],
    "sf_lap_d": [(36, 94.5), (77, 94.5)],
}


def steel_frame_plain():
    """The steel frame as a PartDesign plate (the sheet-metal version is built in the GUI stage)."""
    doc, body = B.new_part("parts/head", "ES_HD_101_SteelFrame", "Steel frame",
                           {"PartNumber": "ES-HD-101", "Description": "Wire feeder steel frame, 4 mm S235, powder coated",
                            "Upstream": "Parts/Sheetmetal/Steel framev5.STEP"})
    B.material(body, "S235JR steel, powder coated (insulating)", 7850, "laser cut plate")
    sk = B.sketch(body, B.XY, "Outline")
    steel_frame_profile(sk)
    B.pad(body, sk, (B.val("sf_t"), x("sf_t")), "Plate")
    for alias, pts in STEEL_HOLES.items():
        holes(body, B.XY, pts, (B.val(alias), x(alias)), f"Holes_{alias}", reversed_=True)
    return B.finish(doc, body, "Steel_framev5.json")


# ------------------------------------------------------------------ feeder frame
def feeder_frame():
    doc, body = B.new_part("parts/head", "ES_HD_102_FeederFrame", "Feeder frame",
                           {"PartNumber": "ES-HD-102", "Description": "Wire feeder frame carrying the extruder and "
                            "tensioner motors", "Upstream": "Parts/Printed parts/Head/plastic framev5.STEP"})
    B.material(body, "PETG", 1270, "FDM print")
    X1, Y0, Y1, R = B.val("ff_x1"), B.val("ff_y0"), B.val("ff_y1"), B.val("ff_r")
    sk = B.sketch(body, B.XY, "Outline")
    B.profile(sk, [("P", 0, (Y0, x("ff_y0"))),
                   ("F", (X1, x("ff_x1")), (Y0, x("ff_y0")), (R, x("ff_r"))),
                   ("F", (X1, x("ff_x1")), (Y1, x("ff_y1")), (R, x("ff_r"))),
                   ("F", 0, (Y1, x("ff_y1")), (R, x("ff_r")))])
    B.pad(body, sk, (B.val("ff_t"), x("ff_t")), "Plate")
    # lap over the steel frame's top arm: 4 mm left
    sk2 = B.sketch(body, B.XY, "LapSketch", offset=V(0, 0, B.val("ff_t")))
    sk2.setExpression(".AttachmentOffset.Base.z", x("ff_t"))
    B.rect(sk2, (-1, None), (Y0 - 1, f"{x('ff_y0')} - 1 mm"), (B.val("ff_lap_x") + 1, f"{x('ff_lap_x')} + 1 mm"),
           (B.val("ff_lap_y") - Y0 + 1, f"{x('ff_lap_y')} - {x('ff_y0')} + 1 mm"))
    B.pocket(body, sk2, (B.val("ff_t") - B.val("ff_lap_t"), f"{x('ff_t')} - {x('ff_lap_t')}"), "Lap")
    through = {
        "m3_clear": [(6, 94.5), (26, 94.5), (56.5, 94.5), (91.9, 94.5), (49.5, 101.5), (49.5, 121.5), (64.5, 101.5),
                     (64.5, 121.5), (69.5, 101.5), (69.5, 121.5)],
        "sf_lap_d": [(36, 94.5), (77, 94.5), (6, 106.5), (69, 144)],
        "m3_tap": [(102, 100), (114, 100), (102, 110), (114, 110)],
        "m4_clear": [(115, 157), (106, 167)],
    }
    for alias, pts in through.items():
        holes(body, B.XY, pts, (B.val(alias), x(alias)), f"Holes_{alias}", reversed_=True)
    holes(body, B.XY, [(108, 95)], 3.3, "Hole_M4tap", reversed_=True)
    m_y = B.val("ff_m_y")
    sk3 = B.sketch(body, B.XY, "MotorBossSketch")
    for mx, ax in ((B.val("ff_m1_x"), "ff_m1_x"), (B.val("ff_m2_x"), "ff_m2_x")):
        B.circle(sk3, (mx, x(ax)), (m_y, x("ff_m_y")), (B.val("nema_boss"), x("nema_boss")))
    B.pocket(body, sk3, None, "MotorBosses", through=True, reversed_=True)
    # motor screws: counterbored from the top face
    p, hp = B.val("nema_pitch"), B.val("nema_pitch") / 2
    sk4 = B.sketch(body, B.XY, "MotorScrewSketch", offset=V(0, 0, B.val("ff_t")))
    sk4.setExpression(".AttachmentOffset.Base.z", x("ff_t"))
    for mx, ax in ((B.val("ff_m1_x"), "ff_m1_x"), (B.val("ff_m2_x"), "ff_m2_x")):
        for sx in (-1, 1):
            for sy in (-1, 1):
                B.circle(sk4, (mx + sx * hp, f"{x(ax)} {'+' if sx > 0 else '-'} {x('nema_pitch')} / 2"),
                         (m_y + sy * hp, f"{x('ff_m_y')} {'+' if sy > 0 else '-'} {x('nema_pitch')} / 2"),
                         (B.val("ff_m_screw"), x("ff_m_screw")))
    doc.recompute()                       # the Hole reads its base shape when it is set up
    hole = body.newObject("PartDesign::Hole", "MotorScrews")
    hole.Profile = sk4
    hole.Diameter = B.val("ff_m_screw")
    hole.setExpression("Diameter", x("ff_m_screw"))
    hole.DepthType = "ThroughAll"
    hole.HoleCutType = "Counterbore"
    hole.HoleCutDiameter = B.val("ff_cb_d")
    hole.setExpression("HoleCutDiameter", x("ff_cb_d"))
    hole.HoleCutDepth = B.val("ff_cb_depth")
    hole.setExpression("HoleCutDepth", x("ff_cb_depth"))
    hole.DrillPoint = "Flat"
    return B.finish(doc, body, "plastic_framev5.json")


def xz_sketch(body, name, y=0.0, y_expr=None):
    """Sketch in a vertical XZ plane at Y = y: sketch u = global X, v = global Z, normal -Y.
    (Attached to XY with a fixed rotation, so its orientation does not depend on the XZ plane's.)"""
    sk = B.sketch(body, B.XY, name, offset=V(0, y, 0), rot=App.Rotation(V(1, 0, 0), 90))
    if y_expr:
        sk.setExpression(".AttachmentOffset.Base.y", y_expr)
    return sk


# ------------------------------------------------------------------ X carriage
def xcarriage():
    doc, body = B.new_part("parts/head", "ES_HD_103_XCarriage", "X carriage",
                           {"PartNumber": "ES-HD-103", "Description": "X carriage on the MGN12H block, carries the "
                            "feeder", "Upstream": "Parts/Printed parts/Head/xcarriage for v2.STEP"})
    B.material(body, "PETG", 1270, "FDM print")
    t, h, fd, ft = (B.val(a) for a in ("xc_t", "xc_h", "xc_flange_d", "xc_flange_t"))
    # side profile in the YZ plane (u = Y, v = Z), padded along +X
    sk = B.sketch(body, B.YZ, "SideProfile")
    B.profile(sk, [("P", (t, x("xc_t")), 0),
                   ("P", (t, x("xc_t")), (-h, f"-{x('xc_h')}")),
                   ("F", 0, (-h, f"-{x('xc_h')}"), 2),
                   ("P", 0, 1.5),
                   ("P", (ft - 1.5) / math.tan(math.radians(60)), (ft, x("xc_flange_t"))),
                   ("P", (fd, x("xc_flange_d")), (ft, x("xc_flange_t"))),
                   ("P", (fd, x("xc_flange_d")), 0)])
    B.pad(body, sk, (B.val("xc_w"), x("xc_w")), "Body")
    # taper: the plate narrows towards the bottom on the left
    sk2 = xz_sketch(body, "TaperSketch")
    tx = B.val("xc_taper_x")
    B.polygon(sk2, [(0, 0), (tx * 1.2, -h * 1.2), (-1, -h * 1.2), (-1, 0)])
    B.pocket(body, sk2, None, "Taper", through=True, midplane=True)
    sk3 = xz_sketch(body, "MGNScrewSketch")
    for za in ("xc_hole_z1", "xc_hole_z2"):
        B.circle(sk3, (B.val("xc_hole_x"), x("xc_hole_x")), (B.val(za), x(za)), (B.val("xc_m5"), x("xc_m5")))
    B.pocket(body, sk3, None, "MGNScrews", through=True, midplane=True)
    hx = B.val("xc_top_hole_x")
    holes(body, B.XY, [((hx, x("xc_top_hole_x")), (B.val("xc_top_hole_y"), x("xc_top_hole_y"))),
                       ((B.val("xc_w") - hx, f"{x('xc_w')} - {x('xc_top_hole_x')}"),
                        (B.val("xc_top_hole_y"), x("xc_top_hole_y")))],
          (B.val("m4_clear"), x("m4_clear")), "FlangeHoles", reversed_=True)
    return B.finish(doc, body, "xcarriage_for_v2.json")


# ------------------------------------------------------------------ X motor support
def xmotor_support():
    doc, body = B.new_part("parts/head", "ES_HD_104_XMotorSupport", "X motor support",
                           {"PartNumber": "ES-HD-104", "Description": "X motor support (NEMA 17) with the 1:3 belt "
                            "reduction", "Upstream": "Parts/Printed parts/Head/X motor support.STEP"})
    B.material(body, "PETG", 1270, "FDM print")
    y0, y1, tp, drop = B.val("xm_y0"), B.val("xm_y1"), B.val("xm_t"), B.val("xm_drop")
    sk = B.sketch(body, B.YZ, "SideProfile", offset=V(0, 0, B.val("xm_x0")))
    sk.setExpression(".AttachmentOffset.Base.z", x("xm_x0"))
    B.polygon(sk, [((y0, x("xm_y0")), (tp, x("xm_t"))), ((y1, x("xm_y1")), (tp, x("xm_t"))),
                   ((y1, x("xm_y1")), (B.val("xm_bevel_y"), x("xm_bevel_y"))),
                   ((-B.val("xm_toe"), f"-{x('xm_toe')}"), (-drop, f"-{x('xm_drop')}")),
                   ((y0, x("xm_y0")), (-drop, f"-{x('xm_drop')}"))])
    B.pad(body, sk, (B.val("xm_x1") - B.val("xm_x0"), f"{x('xm_x1')} - {x('xm_x0')}"), "Body")
    s = B.val("xm_side")
    sk2 = B.sketch(body, B.XY, "HollowSketch")
    B.rect(sk2, (B.val("xm_x0") + s, f"{x('xm_x0')} + {x('xm_side')}"), (y0 + B.val("xm_wall"), f"{x('xm_y0')} + {x('xm_wall')}"),
           (B.val("xm_x1") - B.val("xm_x0") - 2 * s, f"{x('xm_x1')} - {x('xm_x0')} - 2 * {x('xm_side')}"),
           (y1 - y0, f"{x('xm_y1')} - {x('xm_y0')}"))
    B.pocket(body, sk2, (drop + 1, f"{x('xm_drop')} + 1 mm"), "Hollow")
    mx, my, bc = B.val("xm_mx"), B.val("xm_my"), B.val("xm_bc")
    sk3 = B.sketch(body, B.XY, "MotorSketch")
    B.circle(sk3, (mx, x("xm_mx")), (my, x("xm_my")), (B.val("xm_boss"), x("xm_boss")))
    h = bc / 2 / math.sqrt(2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.circle(sk3, (mx + sx * h, f"{x('xm_mx')} {'+' if sx > 0 else '-'} {x('xm_bc')} / 2 / sqrt(2)"),
                     (my + sy * h, f"{x('xm_my')} {'+' if sy > 0 else '-'} {x('xm_bc')} / 2 / sqrt(2)"),
                     (B.val("m3_clear"), x("m3_clear")))
    B.pocket(body, sk3, None, "MotorHoles", through=True, reversed_=True)
    sk4 = xz_sketch(body, "SlotSketch")
    for za in ("xm_slot_z1", "xm_slot_z2"):
        B.slot(sk4, ((B.val("xm_slot_x1"), x("xm_slot_x1")), (B.val(za), x(za))),
               ((B.val("xm_slot_x2"), x("xm_slot_x2")), (B.val(za), x(za))), (B.val("xm_slot_w"), x("xm_slot_w")))
    B.pocket(body, sk4, None, "WallSlots", through=True, midplane=True)
    return B.finish(doc, body, "X_motor_support.json")


# ------------------------------------------------------------------ X bearing holders
def web_profile(sk, full):
    """YZ profile of an X bearing holder (u = Y, v = Z): the top plate and, below it, a web bounded by
    r20 arcs whose centres lie outside the part, ending in an r4 toe at Z = -drop. full=True: the V for
    the left holder (Y 0..40, symmetric about Y = 20); False: the half V of the right holder ending at
    the vertical face Y = 20. Explicit geometry, fully constrained without redundancy."""
    import Part
    import Sketcher
    C = Sketcher.Constraint
    top, sh, rw, cy, cz, rt, drop, yb = (B.val(a) for a in ("xb_top", "xb_shoulder", "xb_r_web", "xb_web_cy",
                                                             "xb_web_cz", "xb_r_toe", "xb_drop", "xb_y"))
    tz = -drop + rt
    ty = cy + math.sqrt((rw + rt) ** 2 - (tz - cz) ** 2)            # toe centre (external tangency)
    d = V(ty - cy, tz - cz, 0)
    d.normalize()
    T1 = V(cy, cz, 0) + d * rw                                       # tangent point arc / toe
    y_sh = 0.0
    z_sh = cz + math.sqrt(rw ** 2 - (y_sh - cy) ** 2)                # arc meets Y = 0 (Z = -sh)
    L = lambda a, b: sk.addGeometry(Part.LineSegment(a, b), False)
    arc = lambda c, r, a0, a1: sk.addGeometry(Part.ArcOfCircle(Part.Circle(c, V(0, 0, 1), r), a0, a1), False)
    ang = lambda p, c: math.atan2(p.y - c.y, p.x - c.x)
    cb1 = V(cy, cz, 0)
    ct1 = V(ty, tz, 0)
    yend = 2 * yb if full else yb
    g_top = L(V(0, top, 0), V(yend, top, 0))
    g_left = L(V(0, z_sh, 0), V(0, top, 0))
    a_big1 = arc(cb1, rw, ang(T1, cb1), ang(V(0, z_sh, 0), cb1))      # T1 -> (0, z_sh), CCW
    a_toe1 = arc(ct1, rt, ang(T1, ct1), -math.pi / 2)                 # T1 -> bottom, CCW
    con = []
    con += [C("Coincident", g_left, 2, g_top, 1), C("Horizontal", g_top), C("Vertical", g_left),
            C("Coincident", a_big1, 2, g_left, 1), C("Tangent", a_toe1, 1, a_big1, 1),
            C("Radius", a_big1, rw), C("Radius", a_toe1, rt)]
    exprs = {}
    con_fix = []
    if full:
        cb2 = V(2 * yb - cy, cz, 0)
        ct2 = V(2 * yb - ty, tz, 0)
        T2 = V(2 * yb - T1.x, T1.y, 0)
        g_bot = L(V(ct2.x, -drop, 0), V(ty, -drop, 0))
        a_toe2 = arc(ct2, rt, -math.pi / 2, ang(T2, ct2))              # bottom -> T2, CCW
        a_big2 = arc(cb2, rw, ang(V(2 * yb, z_sh, 0), cb2), ang(T2, cb2))  # (40, z_sh) -> T2, CCW
        g_right = L(V(2 * yb, top, 0), V(2 * yb, z_sh, 0))
        con += [C("Tangent", a_toe1, 2, g_bot, 2), C("Tangent", g_bot, 1, a_toe2, 1), C("Tangent", a_toe2, 2, a_big2, 2),
                C("Coincident", a_big2, 1, g_right, 2), C("Coincident", g_top, 2, g_right, 1), C("Vertical", g_right),
                C("Horizontal", g_bot), C("Radius", a_big2, rw), C("Radius", a_toe2, rt)]
    else:
        g_bot = L(V(yb, -drop, 0), V(ty, -drop, 0))
        g_right = L(V(yb, top, 0), V(yb, -drop, 0))
        con += [C("Tangent", a_toe1, 2, g_bot, 2), C("Coincident", g_bot, 1, g_right, 2),
                C("Coincident", g_top, 2, g_right, 1), C("Vertical", g_right), C("Horizontal", g_bot)]
    for c in con:
        sk.addConstraint(c)
    # positions: plate corner on the origin line, top at xb_top, web arc centres, bottom at -drop, far end
    B.fix_point(sk, g_top, 1, 0, (top, x("xb_top")))
    B.fix_point(sk, a_big1, 3, (cy, x("xb_web_cy")), (cz, x("xb_web_cz")))
    if full:
        B.fix_point(sk, a_big2, 3, (2 * yb - cy, f"2 * {x('xb_y')} - {x('xb_web_cy')}"), (cz, x("xb_web_cz")))
        B._con(sk, C("DistanceX", -1, 1, g_right, 1, 2 * yb), f"2 * {x('xb_y')}")
    else:
        B._con(sk, C("DistanceX", -1, 1, g_right, 1, yb), x("xb_y"))
    B._con(sk, C("DistanceY", -1, 1, g_bot, 2, -drop), f"-{x('xb_drop')}")
    # radii from the sheet
    for i, c in enumerate(sk.Constraints):
        if c.Type == "Radius":
            sk.setExpression(f"Constraints[{i}]", x("xb_r_web") if abs(c.Value - rw) < 1e-9 else x("xb_r_toe"))


def xbearing(left=True):
    name = "ES_HD_105_XBearingHolderL" if left else "ES_HD_106_XBearingHolderR"
    up = "xbearingholder left.STEP" if left else "xbearingholder right.STEP"
    doc, body = B.new_part("parts/head", name, f"X bearing holder {'left' if left else 'right'}",
                           {"PartNumber": "ES-HD-105" if left else "ES-HD-106",
                            "Description": "X lead-screw bearing holder (F688), " + ("left, with the M4 tab" if left else "right"),
                            "Upstream": "Parts/Printed parts/Head/" + up})
    B.material(body, "PETG", 1270, "FDM print")
    w, wb, yb, top = B.val("xb_w"), B.val("xb_web"), B.val("xb_y"), B.val("xb_top")
    sk = B.sketch(body, B.YZ, "WebProfile", offset=V(0, 0, 0 if left else -wb))
    if not left:
        sk.setExpression(".AttachmentOffset.Base.z", f"-{x('xb_web')}")
    web_profile(sk, left)
    B.pad(body, sk, (w, x("xb_w")), "Body")
    if left:
        # the tab half (Y 20..40) keeps only the plate and a 1 mm web on its outer side
        sk2 = B.sketch(body, B.XY, "TabReliefSketch")
        B.rect(sk2, (-1, None), (yb, x("xb_y")), (w - wb + 1, f"{x('xb_w')} - {x('xb_web')} + 1 mm"), (yb + 1, f"{x('xb_y')} + 1 mm"))
        B.pocket(body, sk2, (B.val("xb_drop") + 1, f"{x('xb_drop')} + 1 mm"), "TabRelief")
    bx, by = (B.val("xb_bx"), x("xb_bx")), (B.val("xb_by"), x("xb_by"))
    fdep, seat = B.val("brg_f688_fdep"), B.val("brg_f688_seat")
    # bearing seat stack from the top face down
    levels = [(top, x("xb_top"), "brg_f688_fd", (fdep, x("brg_f688_fdep")), "FlangeRecess"),
              (top - fdep, f"{x('xb_top')} - {x('brg_f688_fdep')}", "brg_f688_d", (seat, x("brg_f688_seat")), "BearingSeat"),
              (0, None, "xb_relief_d", (B.val("xb_relief_dep"), x("xb_relief_dep")), "Relief")]
    for z, ze, dal, depth, nm in levels:
        s = B.sketch(body, B.XY, nm + "Sketch", offset=V(0, 0, z))
        if ze:
            s.setExpression(".AttachmentOffset.Base.z", ze)
        B.circle(s, bx, by, (B.val(dal), x(dal)))
        B.pocket(body, s, depth, nm)
    s = B.sketch(body, B.XY, "ScrewClearanceSketch", offset=V(0, 0, -B.val("xb_relief_dep")))
    s.setExpression(".AttachmentOffset.Base.z", f"-{x('xb_relief_dep')}")
    B.circle(s, bx, by, (B.val("xb_screw_d"), x("xb_screw_d")))
    B.pocket(body, s, None, "ScrewClearance", through=True)
    # radial clamp screw from the Y = 20 face: M3 through, M3 head counterbore into the bore
    cz = (B.val("xb_clamp_z"), x("xb_clamp_z"))
    s1 = xz_sketch(body, "ClampScrewSketch", yb, x("xb_y"))
    B.circle(s1, bx, cz, (B.val("m3_clear"), x("m3_clear")))
    B.pocket(body, s1, (yb - B.val("xb_clamp_cb_y"), f"{x('xb_y')} - {x('xb_clamp_cb_y')}"), "ClampScrew", reversed_=True)
    s2 = xz_sketch(body, "ClampHeadSketch", B.val("xb_clamp_cb_y"), x("xb_clamp_cb_y"))
    B.circle(s2, bx, cz, (B.val("ff_cb_d"), x("ff_cb_d")))
    B.pocket(body, s2, (5, None), "ClampHead", reversed_=True)
    if left:
        holes(body, B.XY, [(bx, (B.val("xb_hole2_y"), x("xb_hole2_y")))], (B.val("xb_m4"), x("xb_m4")), "TabHole",
              reversed_=True)
    return B.finish(doc, body, "xbearingholder_left.json" if left else "xbearingholder_right.json")


def xbearing_left():
    return xbearing(True)


def xbearing_right():
    return xbearing(False)


# ------------------------------------------------------------------ small parts
def spacer():
    doc, body = B.new_part("parts/head", "ES_HD_109_Spacer", "Spacer",
                           {"PartNumber": "ES-HD-109", "Description": "Spacer 20/5 x 12",
                            "Upstream": "Parts/Printed parts/Head/spacer.STEP"})
    B.material(body, "PETG", 1270, "FDM print")
    sk = B.sketch(body, B.XY, "Section")
    B.circle(sk, 0, 0, (B.val("sp_od"), x("sp_od")))
    B.circle(sk, 0, 0, (B.val("sp_id"), x("sp_id")))
    B.pad(body, sk, (B.val("sp_l"), x("sp_l")), "Spacer")
    return B.finish(doc, body, "spacer.json")


def wire_guide():
    doc, body = B.new_part("parts/head", "ES_HD_108_WireGuide", "Wire guide",
                           {"PartNumber": "ES-HD-108", "Description": "Lower wire guide block (brass), holds the 0.4 mm "
                            "brass nozzle that pushes the wire onto the ceramic bearing",
                            "Upstream": "Parts/Printed parts/Head/wire guide brass.STEP"})
    B.material(body, "CuZn39Pb3 brass", 8470, "CNC machined")
    L, H, T, R = (B.val(a) for a in ("wg_l", "wg_h", "wg_t", "wg_r"))
    t0, t1, ty = B.val("wg_tab_x0"), B.val("wg_tab_x1"), B.val("wg_tab_y")
    r = (R, x("wg_r"))
    sk = B.sketch(body, B.XY, "Outline")
    B.profile(sk, [("F", 0, 0, r), ("P", (t0, x("wg_tab_x0")), 0), ("F", (t0, x("wg_tab_x0")), (ty, x("wg_tab_y")), r),
                   ("F", (t1, x("wg_tab_x1")), (ty, x("wg_tab_y")), r), ("P", (t1, x("wg_tab_x1")), 0),
                   ("F", (L, x("wg_l")), 0, r), ("F", (L, x("wg_l")), (H, x("wg_h")), r), ("F", 0, (H, x("wg_h")), r)])
    B.pad(body, sk, (T, x("wg_t")), "Block")
    sk2 = B.sketch(body, B.XY, "SlotSketch")
    for xa in ("wg_slot_x1", "wg_slot_x2"):
        B.slot(sk2, ((B.val(xa), x(xa)), (B.val("wg_slot_y0"), x("wg_slot_y0"))),
               ((B.val(xa), x(xa)), (B.val("wg_slot_y1"), x("wg_slot_y1"))), (B.val("m3_clear"), x("m3_clear")))
    B.pocket(body, sk2, None, "MountSlots", through=True, reversed_=True)
    # hex pocket along X from the right face (u = Y, v = Z on the YZ plane at X = wg_l)
    ay, az, hr = B.val("wg_axis_y"), B.val("wg_axis_z"), B.val("wg_hex_r")
    sk3 = B.sketch(body, B.YZ, "HexSketch", offset=V(0, 0, L))
    sk3.setExpression(".AttachmentOffset.Base.z", x("wg_l"))
    af = hr * math.sqrt(3)
    B.polygon(sk3, [(ay, az - hr), (ay + af / 2, az - hr / 2), (ay + af / 2, az + hr / 2), (ay, az + hr),
                    (ay - af / 2, az + hr / 2), (ay - af / 2, az - hr / 2)])
    B.pocket(body, sk3, (L - B.val("wg_hex_end"), f"{x('wg_l')} - {x('wg_hex_end')}"), "HexPocket")
    # wire bore and 60-degree lead-in, revolved about the wire axis
    sk4 = B.sketch(body, B.XY, "BoreSketch", offset=V(0, ay, az))
    sk4.setExpression(".AttachmentOffset.Base.y", x("wg_axis_y"))
    sk4.setExpression(".AttachmentOffset.Base.z", x("wg_axis_z"))
    be, he = B.val("wg_bore_end"), B.val("wg_hex_end")
    rb = B.val("wg_hole_d") / 2
    re_ = rb + (he - be) * math.tan(math.radians(B.val("wg_cone") / 2))
    B.polygon(sk4, [(t0 - 0.5, 0), (t0 - 0.5, rb), (be, rb), (he, re_), (he, 0)])
    B.groove(body, sk4, "H_Axis", 360, "WireBore")
    return B.finish(doc, body, "wire_guide_brass.json")


def water_nozzle():
    doc, body = B.new_part("parts/head", "ES_HD_107_WaterNozzle", "Water nozzle",
                           {"PartNumber": "ES-HD-107", "Description": "Upper water nozzle around the ruby wire guide; "
                            "water enters at the 4 mm inlet", "Upstream": "Parts/Printed parts/Head/water_nozzle.STEP"})
    B.material(body, "PLA", 1240, "FDM print")
    R, L, tl, tr, er = (B.val(a) for a in ("wn_d", "wn_l", "wn_tip_l", "wn_tip_r", "wn_exit_r"))
    R /= 2
    rb, rc = B.val("wn_bore") / 2, B.val("wn_crest") / 2
    Re = f"{x('wn_d')} / 2"
    Le, Te = x("wn_l"), f"{x('wn_l')} + {x('wn_tip_l')}"
    rbe, rce = f"{x('wn_bore')} / 2", f"{x('wn_crest')} / 2"
    # outer solid of revolution about Y (sketch u = X = radius, v = Y)
    sk = B.sketch(body, B.XY, "OuterSection")
    B.polygon(sk, [(0, 0), ((R, Re), 0), ((R, Re), (L, Le)), ((tr, x("wn_tip_r")), (L + tl, Te)), (0, (L + tl, Te))])
    B.revolve(body, sk, "V_Axis", 360, "Body")
    # inlet boss: a teardrop (body circle + inlet circle, tangent lines) from Y 0 to 6
    iz = B.val("wn_inlet_z")
    ize = x("wn_inlet_z")
    ro, roe = B.val("wn_inlet_od") / 2, f"{x('wn_inlet_od')} / 2"
    sk2 = xz_sketch(body, "InletSketch")
    B.profile(sk2, [("C", 0, 0, (R, Re)), ("C", 0, (iz, ize), (ro, roe))])
    B.pad(body, sk2, (B.val("wn_inlet_l"), x("wn_inlet_l")), "InletBoss", reversed_=True)
    # transition: ruled loft from the teardrop at Y = 6 to a small lobe that merges into the body
    s_a = xz_sketch(body, "LoftStart", B.val("wn_inlet_l"), x("wn_inlet_l"))
    B.profile(s_a, [("C", 0, 0, (R, Re)), ("C", 0, (iz, ize), (ro, roe))])
    s_b = xz_sketch(body, "LoftEnd", 15.539)
    B.profile(s_b, [("C", 0, 0, (R, Re)), ("C", 0, -7.0, 1.5)])
    loft = body.newObject("PartDesign::AdditiveLoft", "InletTransition")
    loft.Profile = s_a
    loft.Sections = [s_b]
    loft.Ruled = True
    # the bore: guide bore below, plain bore, then the conical tip to the exit
    sk3 = B.sketch(body, B.XY, "BoreSection")
    B.polygon(sk3, [(0, 0), ((rc, rce), 0), ((rc, rce), 2), ((rb, rbe), 2), ((rb, rbe), (L, Le)), (1.221, 24.641),
                    ((er, x("wn_exit_r")), (L + tl, Te)), (0, (L + tl, Te))])
    B.groove(body, sk3, "V_Axis", 360, "Bore")
    # internal ridges at the thread pitch (crest at the guide diameter, radial flanks, root chamfers);
    # upstream sweeps the same section along a helix, which FreeCAD 1.1.4's AdditiveHelix distorts here
    y0 = 5.416
    sk4 = B.sketch(body, B.XY, "RidgeSection")
    B.polygon(sk4, [((rc, rce), y0), ((rc, rce), y0 + 1.166), (5.491, y0 + 1.166), (rb + 0.3, y0 + 1.811 + 0.38),
                    (rb + 0.3, y0 - 0.645 - 0.38), (5.491, y0)])
    ridge = body.newObject("PartDesign::Revolution", "Ridge")
    ridge.Profile = sk4
    ridge.ReferenceAxis = (sk4, ["V_Axis"])
    ridge.Angle = 360
    doc.recompute()
    lp = body.newObject("PartDesign::LinearPattern", "Ridges")
    lp.Originals = [ridge]
    lp.Direction = (body.Origin.OriginFeatures[1], [""])
    lp.Length = 4 * B.val("wn_pitch")
    lp.setExpression("Length", f"4 * {x('wn_pitch')}")
    lp.Occurrences = 5
    body.Tip = lp                 # a scripted pattern does not move the Tip; later features go after the Tip
    # trim the ridges back to the threaded length (plain bore below Y 6, the bore end above Y 20)
    sk5 = B.sketch(body, B.XY, "TrimBelowSection")
    B.polygon(sk5, [(0, 2), ((rb, rbe), 2), ((rb, rbe), (B.val("wn_thr_y0"), x("wn_thr_y0"))), (0, (B.val("wn_thr_y0"), x("wn_thr_y0")))])
    B.groove(body, sk5, "V_Axis", 360, "TrimBelow")
    sk6 = B.sketch(body, B.XY, "TrimAboveSection")
    B.polygon(sk6, [(0, (B.val("wn_thr_y1"), x("wn_thr_y1"))), ((rb, rbe), (B.val("wn_thr_y1"), x("wn_thr_y1"))),
                    ((rb, rbe), (L, Le)), (0, (L, Le))])
    B.groove(body, sk6, "V_Axis", 360, "TrimAbove")
    # inlet bore and the two inclined feed channels into the bore
    sk7 = xz_sketch(body, "InletBoreSketch")
    B.circle(sk7, 0, (iz, ize), (B.val("wn_inlet_id"), x("wn_inlet_id")))
    B.pocket(body, sk7, (3, None), "InletBore")
    a = B.val("wn_chan_ang")
    for i, sgn in enumerate((-1, 1)):
        cyl = body.newObject("PartDesign::SubtractiveCylinder", f"FeedChannel{i + 1}")
        cyl.Radius = B.val("wn_inlet_id") / 2
        cyl.setExpression("Radius", f"{x('wn_inlet_id')} / 2")
        cyl.Height = 9.0
        cyl.Placement = App.Placement(V(0, 3, iz), App.Rotation(V(0, 1, 0), sgn * a))
    return B.finish(doc, body, "water_nozzle.json", tol_vol=0.05, tol_bbox=0.5,
                    note="helical ridge modelled as 5 annular ridges of the same pitch and section (FreeCAD 1.1.4's "
                         "AdditiveHelix sweeps this section out to r 11.7); rounds r0.2/r0.5 left out; the inlet "
                         "transition is a ruled loft (upstream: a B-spline blend)")


BUILD = [feeder_frame,   # the steel frame is built as sheet metal in gui_stage.py (step sheetmetal)
         xcarriage, xmotor_support, xbearing_left, xbearing_right, spacer, wire_guide,
         water_nozzle]
