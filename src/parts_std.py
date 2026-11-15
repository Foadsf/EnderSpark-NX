# SPDX-License-Identifier: CERN-OHL-S-2.0
# EnderSpark-NX: parametric rebuild of EnderSpark (c) Almostcompletedprojects, CERN-OHL-S-v2.
"""Purchased parts as simplified envelope models (for the assembly, clearance checks and the BOM), the
anti-backlash nut checked against its upstream STEP, and the Ender-3 V2 frame extrusions at nominal
length (Creality's published sizes, not measured on a machine)."""
import math

import FreeCAD as App

import esbuild as B
from esbuild import define, x, V
from parts_head import holes

G = "purchased"
define(G, "tr8_d", 18, "T8 anti-backlash nut body diameter")
define(G, "tr8_l", 8, "T8 nut body length")
define(G, "tr8_spigot_d", 12, "T8 nut spigot diameter")
define(G, "tr8_spigot_l", 0.5, "T8 nut spigot length")
define(G, "tr8_minor", 7.2, "T8 thread minor diameter (nut bore)")
define(G, "tr8_slit", 1, "T8 nut anti-backlash slit width")
define(G, "tr8_slit_y", 3.19, "T8 nut slit inner end from the axis")
define(G, "tr8_trap_w", 8, "T8 nut M3 nut trap width")
define(G, "tr8_trap_y0", 4.386, "T8 nut M3 nut trap inner face from the axis")
define(G, "tr8_trap_t", 3.2, "T8 nut M3 nut trap thickness")
define(G, "tr8_screw_y", 5.99, "T8 nut preload screw axis from the nut axis")
define(G, "tr8_screw_cb", 5.5, "T8 nut preload screw head counterbore")

define(G, "mgn_rail_w", 12, "MGN12 rail width")
define(G, "mgn_rail_h", 8, "MGN12 rail height")
define(G, "mgn_rail_l", 300, "MGN12 rail length (X axis)")
define(G, "mgn_pitch", 25, "MGN12 rail hole pitch")
define(G, "mgn_blk_w", 27, "MGN12H block width")
define(G, "mgn_blk_l", 45.4, "MGN12H block length")
define(G, "mgn_blk_h", 10, "MGN12H block height above the rail top + 3 mm")
define(G, "mgn_h_total", 13, "MGN12H assembly height (rail bottom to block top)")
define(G, "nema_body", 42.3, "NEMA 17 body square")
define(G, "nema_len", 40, "NEMA 17 body length")
define(G, "nema_shaft_d", 5, "NEMA 17 shaft diameter")
define(G, "nema_shaft_l", 24, "NEMA 17 shaft length")
define(G, "nema_pilot_d", 22, "NEMA 17 pilot diameter")
define(G, "nema_pilot_h", 2, "NEMA 17 pilot height")
define(G, "t8_d", 8, "T8 lead screw diameter (2 mm lead)")
define(G, "t8_l_x", 350, "X lead screw length (upstream gives none: reaches both X holders' bearings, x -160..+165)")
define(G, "t8_l_y", 400, "Y lead screw length (upstream gives none: spans the bearings at both Y-rail ends, 381 mm apart)")
define(G, "gt2_60_od", 38.2, "GT2 60T pulley outside diameter")
define(G, "gt2_20_od", 16, "GT2 20T pulley outside diameter")
define(G, "gt2_w", 7, "GT2 pulley tooth width (6 mm belt)")
define(G, "gt2_hub_d", 16, "GT2 60T pulley hub diameter")
define(G, "gt2_hub_l", 8, "GT2 pulley hub length")
define(G, "brg625_d", 16, "625 ceramic bearing outer diameter (5x16x5)")
define(G, "brg625_w", 5, "625 bearing width")
define(G, "brg625_bore", 5, "625 bearing bore")
define(G, "f688_flange_t", 1.1, "F688 flange thickness")
define(G, "f688_w", 5, "F688 width")
define(G, "f688_bore", 8, "F688 / 698 bore")

define("layout", "xtravel_half", 50, "Head X travel each side of centre used for its volume claim")

G = "ender"
define(G, "en_y_rail_l", 380, "Ender-3 V2 Y rail (4040) length, nominal")
define(G, "en_cross_l", 350, "Ender-3 V2 base crossbars (2040) length, nominal")
define(G, "en_upright_l", 420, "Ender-3 V2 Z uprights (2040) length, nominal")
define(G, "en_top_l", 350, "Ender-3 V2 top bar (2020) length, nominal")
define(G, "en_xbeam_l", 330, "Ender-3 V2 X beam (2020) length, nominal")
define(G, "en_slot_bore", 4.2, "Extrusion centre bore (M5 tap)")
# Y carriage: not in upstream's files (the Ender-3 V2's own bed carriage carries the tank). A simplified stand-in
# so the tank has a load path: plate under the tank's corner-brace feet, runners on the 4040 rail's sides, and a
# bracket to the Y nut. Origin: plate top centre.
define(G, "yc_plate", 260, "Y carriage plate side (covers the tank's corner-brace feet)")
define(G, "yc_t", 4, "Y carriage plate thickness")
define(G, "yc_run_x", 20, "Y carriage runner inner face from the rail centre (4040 half width)")
define(G, "yc_run_w", 10, "Y carriage runner thickness")
define(G, "yc_run_l", 200, "Y carriage runner length (Y)")
define(G, "yc_run_h", 71, "Y carriage runner depth below the plate (down the rail's sides)")
define(G, "yc_br_y", -20, "Y nut bracket centre Y (the Y nut's position when the carriage is centred)")
define(G, "yc_br_w", 20, "Y nut bracket width and length")
define(G, "yc_br_h", 25, "Y nut bracket depth below the plate")


def tr8_nut():
    doc, body = B.new_part("parts/std", "ES_PP_901_Tr8AntiBacklashNut", "Tr8x2 anti-backlash nut",
                           {"PartNumber": "ES-PP-901", "Description": "Tr8x2 anti-backlash nut (plastic), purchased",
                            "Upstream": "Parts/Printed parts/Head/Tr8x2 nut set.STEP", "Make": "buy"})
    B.material(body, "POM", 1410, "purchased")
    sk = B.sketch(body, B.XY, "Section")
    B.circle(sk, 0, 0, (B.val("tr8_d"), x("tr8_d")))
    B.pad(body, sk, (B.val("tr8_l"), x("tr8_l")), "Body")
    s = B.sketch(body, B.XY, "SpigotSketch", offset=V(0, 0, B.val("tr8_l")))
    s.setExpression(".AttachmentOffset.Base.z", x("tr8_l"))
    B.circle(s, 0, 0, (B.val("tr8_spigot_d"), x("tr8_spigot_d")))
    B.pad(body, s, (B.val("tr8_spigot_l"), x("tr8_spigot_l")), "Spigot")
    holes(body, B.XY, [(0, 0)], (B.val("tr8_minor"), x("tr8_minor")), "ThreadBore", reversed_=True)
    s = B.sketch(body, B.XY, "SlitSketch")
    sw, sy = B.val("tr8_slit"), B.val("tr8_slit_y")
    B.rect(s, (-sw / 2, f"-{x('tr8_slit')} / 2"), (-10, None), (sw, x("tr8_slit")), (10 - sy, f"10 mm - {x('tr8_slit_y')}"))
    tw, ty, tt = B.val("tr8_trap_w"), B.val("tr8_trap_y0"), B.val("tr8_trap_t")
    B.pocket(body, s, (B.val("tr8_l"), x("tr8_l")), "Slit", reversed_=True)
    s = B.sketch(body, B.XY, "TrapSketch")
    B.rect(s, (-tw / 2, f"-{x('tr8_trap_w')} / 2"), (-ty - tt, f"-{x('tr8_trap_y0')} - {x('tr8_trap_t')}"), (tw, x("tr8_trap_w")),
           (tt, x("tr8_trap_t")))
    B.pocket(body, s, (B.val("tr8_l"), x("tr8_l")), "NutTrap", reversed_=True)
    s = B.sketch(body, B.YZ, "ScrewSketch")
    B.circle(s, (-B.val("tr8_screw_y"), f"-{x('tr8_screw_y')}"), (B.val("tr8_l") / 2, f"{x('tr8_l')} / 2"), (B.val("m3_clear"), x("m3_clear")))
    B.pocket(body, s, None, "PreloadScrew", through=True, midplane=True)
    return B.finish(doc, body, "Tr8x2_nut_set.json", tol_vol=0.05, tol_bbox=1.0,
                    note="purchased part, simplified: no thread form, square nut trap through the length")


def _simple(folder, name, label, pn, desc, material, density, build):
    doc, body = B.new_part(folder, name, label, {"PartNumber": pn, "Description": desc, "Make": "buy",
                                                 "Model": "simplified envelope for assembly and clearance"})
    B.material(body, material, density, "purchased")
    build(doc, body)
    return B.finish(doc, body, None)


def mgn_rail():
    def b(doc, body):
        s = B.sketch(body, B.YZ, "Profile")
        w, h = B.val("mgn_rail_w"), B.val("mgn_rail_h")
        B.rect(s, (-w / 2, f"-{x('mgn_rail_w')} / 2"), 0, (w, x("mgn_rail_w")), (h, x("mgn_rail_h")))
        B.pad(body, s, (B.val("mgn_rail_l"), x("mgn_rail_l")), "Rail")
        s2 = B.sketch(body, B.XY, "HoleSketch")
        B.circle(s2, (B.val("mgn_pitch") / 2, f"{x('mgn_pitch')} / 2"), 0, (3.5, None))
        hp = B.pocket(body, s2, None, "Hole", through=True, midplane=True)
        doc.recompute()
        lp = body.newObject("PartDesign::LinearPattern", "Holes")
        lp.Originals = [hp]
        lp.Direction = (body.Origin.OriginFeatures[0], [""])
        n = int(B.val("mgn_rail_l") // B.val("mgn_pitch"))
        lp.Length = (n - 1) * B.val("mgn_pitch")
        lp.setExpression("Length", f"(floor({x('mgn_rail_l')} / {x('mgn_pitch')}) - 1) * {x('mgn_pitch')}")
        lp.Occurrences = n
        lp.setExpression("Occurrences", f"floor({x('mgn_rail_l')} / {x('mgn_pitch')})")
        body.Tip = lp
    return _simple("parts/std", "ES_PP_902_MGN12Rail", "MGN12 rail 300", "ES-PP-902", "Linear rail MGN12, 300 mm",
                   "steel", 7850, b)


def mgn_block():
    def b(doc, body):
        s = B.sketch(body, B.XY, "Outline", offset=V(0, 0, 3))
        w, l = B.val("mgn_blk_w"), B.val("mgn_blk_l")
        B.rect(s, (-l / 2, f"-{x('mgn_blk_l')} / 2"), (-w / 2, f"-{x('mgn_blk_w')} / 2"), (l, x("mgn_blk_l")), (w, x("mgn_blk_w")))
        B.pad(body, s, (B.val("mgn_blk_h"), x("mgn_blk_h")), "Block")
        s2 = B.sketch(body, B.XY, "RailClearance")
        B.rect(s2, (-l, None), (-B.val("mgn_rail_w") / 2 - 0.5, f"-{x('mgn_rail_w')} / 2 - 0.5 mm"), (2 * l, None),
               (B.val("mgn_rail_w") + 1, f"{x('mgn_rail_w')} + 1 mm"))
        B.pocket(body, s2, (B.val("mgn_rail_h"), x("mgn_rail_h")), "Channel", reversed_=True)   # the rail runs through the block
        holes(body, B.XY, [(sx * 10, sy * 10) for sx in (-1, 1) for sy in (-1, 1)], 3.0, "M3Taps", reversed_=True)
    return _simple("parts/std", "ES_PP_903_MGN12HBlock", "MGN12H block", "ES-PP-903", "MGN12H carriage block",
                   "steel", 7850, b)


def nema17():
    def b(doc, body):
        s = B.sketch(body, B.XY, "Body")
        a = B.val("nema_body")
        B.rect(s, (-a / 2, f"-{x('nema_body')} / 2"), (-a / 2, f"-{x('nema_body')} / 2"), (a, x("nema_body")), (a, x("nema_body")))
        B.pad(body, s, (B.val("nema_len"), x("nema_len")), "Case", reversed_=True)
        s2 = B.sketch(body, B.XY, "Pilot")
        B.circle(s2, 0, 0, (B.val("nema_pilot_d"), x("nema_pilot_d")))
        B.pad(body, s2, (B.val("nema_pilot_h"), x("nema_pilot_h")), "PilotBoss")
        s3 = B.sketch(body, B.XY, "Shaft")
        B.circle(s3, 0, 0, (B.val("nema_shaft_d"), x("nema_shaft_d")))
        B.pad(body, s3, (B.val("nema_shaft_l"), x("nema_shaft_l")), "ShaftPad")
        hp = B.val("nema_pitch") / 2
        holes(body, B.XY, [(sx * hp, sy * hp) for sx in (-1, 1) for sy in (-1, 1)], 3.0, "M3Taps", depth=(4.5, None))
    return _simple("parts/std", "ES_PP_904_Nema17", "NEMA 17 stepper", "ES-PP-904", "NEMA 17 stepper 42x40",
                   "steel/aluminium", 3600, b)


def leadscrew(name, pn, alias):
    def b(doc, body):
        s = B.sketch(body, B.XY, "Section")
        B.circle(s, 0, 0, (B.val("t8_d"), x("t8_d")))
        B.pad(body, s, (B.val(alias), x(alias)), "Screw")
    return _simple("parts/std", name, f"T8 lead screw {int(B.val(alias))}", pn, "T8x2 lead screw, 2 mm lead",
                   "stainless steel", 7900, b)


def bearing(name, pn, label, od, bore, w, flange=None):
    def b(doc, body):
        s = B.sketch(body, B.XY, "Section")
        B.circle(s, 0, 0, od)
        B.circle(s, 0, 0, bore)
        B.pad(body, s, w, "Ring")
        if flange:
            s2 = B.sketch(body, B.XY, "FlangeSketch")
            B.circle(s2, 0, 0, flange[0])
            B.circle(s2, 0, 0, od)
            B.pad(body, s2, flange[1], "Flange")
    return _simple("parts/std", name, label, pn, label, "steel / ceramic", 7800, b)


def pulley(name, pn, label, od_alias):
    def b(doc, body):
        s = B.sketch(body, B.XY, "Teeth")
        B.circle(s, 0, 0, (B.val(od_alias), x(od_alias)))
        B.circle(s, 0, 0, (B.val("t8_d") if "60" in od_alias else B.val("nema_shaft_d"), None))
        B.pad(body, s, (B.val("gt2_w"), x("gt2_w")), "Toothed")
        s2 = B.sketch(body, B.XY, "Hub", offset=V(0, 0, B.val("gt2_w")))
        B.circle(s2, 0, 0, (min(B.val("gt2_hub_d"), B.val(od_alias) - 0.01), None))
        B.circle(s2, 0, 0, (B.val("t8_d") if "60" in od_alias else B.val("nema_shaft_d"), None))
        B.pad(body, s2, (B.val("gt2_hub_l"), x("gt2_hub_l")), "HubPad")
    return _simple("parts/std", name, label, pn, label, "aluminium", 2700, b)


def extrusion(name, pn, label, w, h, alias):
    """Aluminium V-slot envelope: w x h section (multiples of 20) with the centre bores, along +X."""
    def b(doc, body):
        s = B.sketch(body, B.YZ, "Profile")
        B.rect(s, (-w / 2, None), 0, (w, None), (h, None))
        for i in range(int(w // 20)):
            for j in range(int(h // 20)):
                B.circle(s, -w / 2 + 10 + 20 * i, 10 + 20 * j, (B.val("en_slot_bore"), x("en_slot_bore")))
        B.pad(body, s, (B.val(alias), x(alias)), "Extrusion")
    return _simple("parts/frame", name, label, pn, label + " (nominal length)", "aluminium 6063-T5", 2700, b)


def y_carriage():
    """Simplified Y carriage (stand-in for the Ender-3 V2 bed carriage, which upstream does not supply)."""
    doc, body = B.new_part("parts/frame", "ES_FR_926_YCarriage", "Y carriage (simplified)",
                           {"PartNumber": "ES-FR-926", "Description": "Y carriage, simplified stand-in for the Ender-3 V2 "
                            "bed carriage: plate, rail runners, Y nut bracket", "Make": "buy",
                            "Model": "simplified envelope for assembly, load path and clearance"})
    B.material(body, "aluminium", 2700, "purchased (Ender-3 V2)")
    p, t = B.val("yc_plate"), B.val("yc_t")
    s = B.sketch(body, B.XY, "PlateSketch")
    B.rect(s, (-p / 2, f"-{x('yc_plate')} / 2"), (-p / 2, f"-{x('yc_plate')} / 2"), (p, x("yc_plate")), (p, x("yc_plate")))
    B.pad(body, s, (t, x("yc_t")), "Plate", reversed_=True)
    s = B.sketch(body, B.XY, "RunnerSketch", offset=V(0, 0, -t))
    ri, rw, rl = B.val("yc_run_x"), B.val("yc_run_w"), B.val("yc_run_l")
    for sx in (-1, 1):
        x0 = ri if sx > 0 else -ri - rw
        e0 = x("yc_run_x") if sx > 0 else f"-{x('yc_run_x')} - {x('yc_run_w')}"
        B.rect(s, (x0, e0), (-rl / 2, f"-{x('yc_run_l')} / 2"), (rw, x("yc_run_w")), (rl, x("yc_run_l")))
    B.pad(body, s, (B.val("yc_run_h"), x("yc_run_h")), "Runners", reversed_=True)
    s = B.sketch(body, B.XY, "BracketSketch", offset=V(0, 0, -t))
    bw, by_ = B.val("yc_br_w"), B.val("yc_br_y")
    B.rect(s, (-bw / 2, f"-{x('yc_br_w')} / 2"), (by_ - bw / 2, f"{x('yc_br_y')} - {x('yc_br_w')} / 2"),
           (bw, x("yc_br_w")), (bw, x("yc_br_w")))
    B.pad(body, s, (B.val("yc_br_h"), x("yc_br_h")), "NutBracket", reversed_=True)
    return B.finish(doc, body, None)


def std_parts():
    out = [mgn_rail(), mgn_block(), nema17(),
           leadscrew("ES_PP_905_LeadScrewX", "ES-PP-905", "t8_l_x"),
           leadscrew("ES_PP_906_LeadScrewY", "ES-PP-906", "t8_l_y"),
           bearing("ES_PP_907_Bearing698", "ES-PP-907", "Bearing 698 (8x19x6)", (19, x("brg_698_d")), 8, (6, x("brg_698_w"))),
           bearing("ES_PP_908_BearingF688", "ES-PP-908", "Flanged bearing F688 (8x16x5)", (16, x("brg_f688_d")), 8,
                   (5, x("f688_w")), flange=((18, None), (1.1, x("f688_flange_t")))),
           bearing("ES_PP_909_Bearing625Ceramic", "ES-PP-909", "Hybrid ceramic bearing 625 (5x16x5)",
                   (16, x("brg625_d")), (5, x("brg625_bore")), (5, x("brg625_w"))),
           pulley("ES_PP_910_PulleyGT2_60T", "ES-PP-910", "GT2 pulley 60T, 8 mm bore", "gt2_60_od"),
           pulley("ES_PP_911_PulleyGT2_20T", "ES-PP-911", "GT2 pulley 20T, 5 mm bore", "gt2_20_od"),
           extrusion("ES_FR_921_Ext4040_YRail", "ES-FR-921", "Extrusion 4040, Y rail", 40, 40, "en_y_rail_l"),
           extrusion("ES_FR_922_Ext2040_Cross", "ES-FR-922", "Extrusion 2040, base crossbar", 40, 20, "en_cross_l"),
           extrusion("ES_FR_923_Ext2040_Upright", "ES-FR-923", "Extrusion 2040, Z upright", 40, 20, "en_upright_l"),
           extrusion("ES_FR_924_Ext2020_Top", "ES-FR-924", "Extrusion 2020, top bar", 20, 20, "en_top_l"),
           extrusion("ES_FR_925_Ext2020_XBeam", "ES-FR-925", "Extrusion 2020, X beam", 20, 20, "en_xbeam_l")]
    return {"part": "std_parts", "pass": all("exception" not in r for r in out), "built": [r["part"] for r in out]}


BUILD = [tr8_nut, std_parts, y_carriage]
