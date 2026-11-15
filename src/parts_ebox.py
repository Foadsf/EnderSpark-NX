# SPDX-License-Identifier: CERN-OHL-S-2.0
# EnderSpark-NX: parametric rebuild of EnderSpark (c) Almostcompletedprojects, CERN-OHL-S-v2.
"""Electronics box (arc generator): the printed front panel with engraved labels, the label inlay
printed in a second colour, and the RJ45 plug. Labels use DejaVu Sans Bold (fonts/, free licence)
instead of upstream's unnamed Fusion 360 font."""
import math
import os

import FreeCAD as App

import esbuild as B
from esbuild import define, x, V
from parts_head import holes

FONT = os.path.join(B.ROOT, "fonts", "DejaVuSans-Bold.ttf")
G = "ebox"
define(G, "fp_x0", -64, "Front panel left edge (pot 1 axis at the origin)")
define(G, "fp_y0", -17, "Front panel bottom edge")
define(G, "fp_w", 75, "Front panel width")
define(G, "fp_h", 62, "Front panel height")
define(G, "fp_t", 1.9, "Front panel thickness")
define(G, "fp_chamfer", 1.5, "Front panel top edge chamfer (45 deg)")
define(G, "fp_pot_d", 14, "Potentiometer / encoder hole")
define(G, "fp_pot2_y", 25, "Second potentiometer Y")
define(G, "fp_sw_w", 8.8, "Rocker switch cutout width")
define(G, "fp_sw_h", 14, "Rocker switch cutout height")
define(G, "fp_sw1_x", -56.3, "Switch 1 cutout left edge")
define(G, "fp_sw2_x", -37.5, "Switch 2 cutout left edge")
define(G, "fp_sw_y", -2.5, "Switch cutouts bottom edge")
define(G, "fp_oled_x", -52.5, "OLED window left edge")
define(G, "fp_oled_y", 21.5, "OLED window bottom edge")
define(G, "fp_oled_w", 23, "OLED window width")
define(G, "fp_oled_h", 13, "OLED window height")
define(G, "fp_pcb_depth", 1.5, "OLED module recess depth from the back")
define(G, "fp_engrave", 0.2, "Label engraving depth / inlay thickness")
define(G, "fp_font_on", 3.617, "Label size 'On time' (fits upstream width in DejaVu Sans Bold)")
define(G, "fp_font_off", 3.552, "Label size 'Off time'")
define(G, "fp_font_speed", 3.842, "Label size 'Speed'")
define(G, "fp_font_control", 3.756, "Label size 'Control'")
define(G, "fp_font_cut", 4.85, "Label size 'Cut'")

define(G, "rj_flange_r", 14, "RJ45 plug flange radius")
define(G, "rj_flange_t", 1, "RJ45 plug flange thickness")
define(G, "rj_top_r", 12, "RJ45 plug top face radius (45 deg chamfer)")
define(G, "rj_top_z", 3, "RJ45 plug top face Z")
define(G, "rj_body_r", 11, "RJ45 plug body radius (22 mm panel hole)")
define(G, "rj_body_l", 8, "RJ45 plug body length below the flange")
define(G, "rj_flat_y", 6.6, "RJ45 plug body flat (anti-rotation) distance")
define(G, "rj_jack_w", 16, "RJ45 jack opening width")
define(G, "rj_jack_h", 13.2, "RJ45 jack opening height")
define(G, "rj_snap_r", 0.725, "RJ45 plug snap bump radius")
define(G, "rj_snap_z", -1.5, "RJ45 plug snap bump Z")
define(G, "rj_pin_x", 6, "RJ45 plug latch pin holes X (both sides)")
define(G, "rj_pin_z", -5, "RJ45 plug latch pin holes Z")
define(G, "rj_pin_d", 3, "RJ45 plug latch pin hole")
define(G, "rj_pin_cb", 4, "RJ45 plug latch pin counterbore")
define(G, "rj_pin_cb_y", 8.1, "RJ45 plug latch pin counterbore start Y")

LABELS = [("On time", -26.469, 31.949, "fp_font_on"), ("Off time", -25.669, 6.949, "fp_font_off"),
          ("Speed", -59.442, -8.551, "fp_font_speed"), ("Control", -60.856, -14.051, "fp_font_control"),
          ("Cut", -37.908, -11.064, "fp_font_cut")]


def label_strings(doc, z):
    """Draft ShapeStrings of the panel labels at height z, grouped; returns the objects."""
    import Draft
    out = []
    for text, lx, ly, size in LABELS:
        ss = Draft.make_shapestring(String=text, FontFile=FONT, Size=B.val(size), Tracking=0)
        ss.Placement = App.Placement(V(lx - 0.0642 * B.val(size), ly, z), App.Rotation())   # glyph side bearing
        ss.Label = f"Label {text}"
        ss.setExpression("Size", x(size))
        out.append(ss)
    doc.recompute()
    return out


def front_panel():
    doc, body = B.new_part("parts/ebox", "ES_EB_501_FrontPanel", "Front panel",
                           {"PartNumber": "ES-EB-501", "Description": "Arc generator front panel with engraved labels",
                            "Upstream": "Parts/Printed parts/Board/text plate.STEP"})
    B.material(body, "PETG", 1270, "FDM print")
    sk = B.sketch(body, B.XY, "Outline")
    B.rect(sk, (B.val("fp_x0"), x("fp_x0")), (B.val("fp_y0"), x("fp_y0")), (B.val("fp_w"), x("fp_w")),
           (B.val("fp_h"), x("fp_h")))
    pad = B.pad(body, sk, (B.val("fp_t"), x("fp_t")), "Panel")
    t = B.val("fp_t")
    top = B.edges_where(pad, lambda e: type(e.Curve).__name__ == "Line" and abs(e.Vertexes[0].Point.z - t) < 1e-6
                        and abs(e.Vertexes[1].Point.z - t) < 1e-6)
    B.chamfer(body, pad, top, (B.val("fp_chamfer"), x("fp_chamfer")), "EdgeChamfer")
    s = B.sketch(body, B.XY, "CutoutSketch")
    for xa in ("fp_sw1_x", "fp_sw2_x"):
        B.rect(s, (B.val(xa), x(xa)), (B.val("fp_sw_y"), x("fp_sw_y")), (B.val("fp_sw_w"), x("fp_sw_w")),
               (B.val("fp_sw_h"), x("fp_sw_h")))
    B.circle(s, 0, 0, (B.val("fp_pot_d"), x("fp_pot_d")))
    B.circle(s, 0, (B.val("fp_pot2_y"), x("fp_pot2_y")), (B.val("fp_pot_d"), x("fp_pot_d")))
    B.rect(s, (B.val("fp_oled_x"), x("fp_oled_x")), (B.val("fp_oled_y"), x("fp_oled_y")), (B.val("fp_oled_w"), x("fp_oled_w")),
           (B.val("fp_oled_h"), x("fp_oled_h")))
    B.pocket(body, s, None, "Cutouts", through=True, reversed_=True)
    # OLED module recess from the back: the PCB outline with the header ears
    s2 = B.sketch(body, B.XY, "OledRecessSketch")
    B.polygon(s2, [(-53.5, 20.5), (-28.5, 20.5), (-28.5, 38.5), (-35, 38.5), (-35, 41.5), (-47, 41.5), (-47, 38.5),
                   (-53.5, 38.5)])
    B.pocket(body, s2, (B.val("fp_pcb_depth"), x("fp_pcb_depth")), "OledRecess", reversed_=True)
    # engraved labels: ShapeStrings brought into the body with a binder, pocketed 0.2 deep from the top
    doc.recompute()
    strings = label_strings(doc, t)
    grp = doc.addObject("App::DocumentObjectGroup", "Labels")
    for ss in strings:
        grp.addObject(ss)
        ss.Visibility = False
    binder = body.newObject("PartDesign::SubShapeBinder", "LabelBinder")
    binder.Support = [(ss, "") for ss in strings]
    binder.Visibility = False
    doc.recompute()
    eng = body.newObject("PartDesign::Pocket", "Engraving")
    eng.Profile = binder
    eng.Length = B.val("fp_engrave")
    eng.setExpression("Length", x("fp_engrave"))
    return B.finish(doc, body, "text_plate.json", tol_vol=0.02,
                    note="labels in DejaVu Sans Bold (upstream font unknown); engraving volume differs accordingly")


def inlay():
    doc, body = B.new_part("parts/ebox", "ES_EB_502_LabelInlay", "Label inlay",
                           {"PartNumber": "ES-EB-502", "Description": "Front panel labels printed in a second colour",
                            "Upstream": "Parts/Printed parts/Board/aluminium box_text.STEP"})
    B.material(body, "PLA (contrast colour)", 1240, "FDM print, colour change")
    t = B.val("fp_t")
    strings = label_strings(doc, t)
    grp = doc.addObject("App::DocumentObjectGroup", "Labels")
    for ss in strings:
        grp.addObject(ss)
        ss.Visibility = False
    binder = body.newObject("PartDesign::SubShapeBinder", "LabelBinder")
    binder.Support = [(ss, "") for ss in strings]
    binder.Visibility = False
    doc.recompute()
    p = body.newObject("PartDesign::Pad", "Labels3D")
    p.Profile = binder
    p.Length = B.val("fp_engrave")
    p.setExpression("Length", x("fp_engrave"))
    return B.finish(doc, body, "aluminium_box_text.json", tol_vol=0.35, tol_bbox=1.5,
                    note="DejaVu Sans Bold instead of upstream's font: same strings, sizes and baselines; letter "
                         "shapes and so the volume differ")


def rj45_plug():
    doc, body = B.new_part("parts/ebox", "ES_EB_503_RJ45Plug", "RJ45 plug",
                           {"PartNumber": "ES-EB-503", "Description": "Panel plug holding an RJ45 keystone jack in the "
                            "22 mm hole", "Upstream": "Parts/Printed parts/Board/rj45plug.STEP"})
    B.material(body, "PETG", 1270, "FDM print")
    fr, ft, tr, tz, br, bl = (B.val(a) for a in ("rj_flange_r", "rj_flange_t", "rj_top_r", "rj_top_z", "rj_body_r", "rj_body_l"))
    sr, sz = B.val("rj_snap_r"), B.val("rj_snap_z")
    # revolved outer shape (u = radius along X, v = Z) on the XZ plane; the snap bump as an arc
    import Part
    import Sketcher
    sk = B.sketch(body, B.XY, "Section", rot=App.Rotation(V(1, 0, 0), 90))
    B.polygon(sk, [(0, -bl), (br, -bl), (br, sz - 0.5), (br, sz + 0.5), (br, 0), (fr, 0), (fr, ft), (tr, tz), (0, tz)])
    B.revolve(body, sk, "V_Axis", 360, "Body")
    s_b = B.sketch(body, B.XY, "SnapSketch", rot=App.Rotation(V(1, 0, 0), 90))
    B.circle(s_b, (br - sr * math.sqrt(1 - (0.5 / sr) ** 2), f"{x('rj_body_r')} - 0.525 mm"), (sz, x("rj_snap_z")),
             (2 * sr, f"2 * {x('rj_snap_r')}"))
    snap = body.newObject("PartDesign::Revolution", "SnapBump")
    snap.Profile = s_b
    snap.ReferenceAxis = (s_b, ["V_Axis"])
    snap.Angle = 360
    # anti-rotation flat: remove the body below Y = -flat (under the flange)
    s = B.sketch(body, B.XY, "FlatSketch", offset=V(0, 0, 0))
    fy = B.val("rj_flat_y")
    B.rect(s, (-br - 2, f"-{x('rj_body_r')} - 2 mm"), (-br - 2, f"-{x('rj_body_r')} - 2 mm"), (2 * br + 4, f"2 * {x('rj_body_r')} + 4 mm"),
           (br + 2 - fy, f"{x('rj_body_r')} + 2 mm - {x('rj_flat_y')}"))
    B.pocket(body, s, (bl + 1, f"{x('rj_body_l')} + 1 mm"), "Flat")
    s = B.sketch(body, B.XY, "JackSketch")
    B.rect(s, (-B.val("rj_jack_w") / 2, f"-{x('rj_jack_w')} / 2"), (-B.val("rj_jack_h") / 2, f"-{x('rj_jack_h')} / 2"),
           (B.val("rj_jack_w"), x("rj_jack_w")), (B.val("rj_jack_h"), x("rj_jack_h")))
    B.pocket(body, s, None, "JackOpening", through=True, midplane=True)
    # latch pin holes through the top wall (along Y): Ø3 into the opening, Ø4 counterbore from outside
    px, pz = B.val("rj_pin_x"), B.val("rj_pin_z")
    s = B.sketch(body, B.XY, "PinSketch", offset=V(0, B.val("rj_pin_cb_y"), 0), rot=App.Rotation(V(1, 0, 0), 90))
    s.setExpression(".AttachmentOffset.Base.y", x("rj_pin_cb_y"))
    for sx in (-1, 1):
        B.circle(s, (sx * px, f"{'-' if sx < 0 else ''}{x('rj_pin_x')}"), (pz, x("rj_pin_z")), (B.val("rj_pin_d"), x("rj_pin_d")))
    B.pocket(body, s, (B.val("rj_pin_cb_y") - fy, f"{x('rj_pin_cb_y')} - {x('rj_flat_y')}"), "PinHoles")
    s = B.sketch(body, B.XY, "PinCbSketch", offset=V(0, B.val("rj_pin_cb_y"), 0), rot=App.Rotation(V(1, 0, 0), 90))
    s.setExpression(".AttachmentOffset.Base.y", x("rj_pin_cb_y"))
    for sx in (-1, 1):
        B.circle(s, (sx * px, f"{'-' if sx < 0 else ''}{x('rj_pin_x')}"), (pz, x("rj_pin_z")), (B.val("rj_pin_cb"), x("rj_pin_cb")))
    B.pocket(body, s, (5, None), "PinCounterbores", reversed_=True)
    return B.finish(doc, body, "rj45plug.json")


BUILD = [front_panel, inlay, rj45_plug]
