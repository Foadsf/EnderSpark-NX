# SPDX-License-Identifier: CERN-OHL-S-2.0
# EnderSpark-NX: parametric rebuild of EnderSpark (c) Almostcompletedprojects, CERN-OHL-S-v2.
"""Water tank: fixture plate with nut traps, the nut-trap test coupon, and the corner braces that hold
the acrylic walls (printed, PLA)."""
import math

import FreeCAD as App

import esbuild as B
from esbuild import define, x, V

G = "tank"
define(G, "tk_plate_w", 232, "Fixture plate width (X) and depth (Y)")
define(G, "tk_plate_t", 5, "Fixture plate thickness")
define(G, "tk_plate_x0", -6, "Fixture plate corner X from the first nut trap's datum")
define(G, "tk_plate_y0", -206, "Fixture plate corner Y")
define(G, "tk_pitch", 20, "Nut-trap grid pitch")
define(G, "tk_rows", 11, "Nut traps per row and column", unit="")
define(G, "tk_first", 10, "First nut trap centre from the grid datum (X and Y offset)")
define(G, "tk_hex_af", 7, "Hex nut trap across flats (M4 nut 7 mm)")
define(G, "tk_hex_depth", 3, "Hex nut trap depth from the bottom")
define(G, "tk_slot_w", 4.2, "Bolt slot width (M4 clearance) above the trap")
define(G, "tk_slot_len", 5, "Nut slot length beyond the hex (the nut slides in along +Y)")
define(G, "tk_hex_off", 5, "Hex centre offset towards -Y from the bolt axis")
define(G, "tk_coupon_w", 20, "Nut-trap coupon width")
define(G, "tb_w", 244, "Water tank outside width (X); upstream Water_container.svg is 240, widened so the 232 mm "
       "fixture plate fits with 1 mm per side (upstream's 230 mm interior was 2 mm too small)")
define(G, "tb_d", 244, "Water tank outside depth (Y); 240 upstream, widened like tb_w")
define(G, "tb_h", 100, "Water tank outside height (Z)")
define(G, "tb_t", 5, "Water tank acrylic sheet thickness")
define(G, "br_h", 110, "Corner brace height")
define(G, "br_cap_h", 5, "Corner brace cap height (top)")
define(G, "br_wall", 2, "Corner brace wall thickness (holds 5 mm acrylic)")
define(G, "br_leg", 10, "Corner brace leg length (90 deg brace)")
define(G, "br_cap", 4.5, "Corner brace cap thickness")
define(G, "br_end", 1.5, "Flat at the end of each leg")
define(G, "bi_leg", 6, "Inner corner brace leg length")
define(G, "bi_h", 92, "Inner corner brace height")
define(G, "b60_leg_a", 15, "60-deg corner brace long leg")
define(G, "b60_leg_b", 10, "60-deg corner brace short leg")
define(G, "b60_tip", 0.277, "60-deg corner brace: flat left at the short leg tip")


def hexagon(cx, cy, af, stretch=0.0):
    """Hexagon with two flats parallel to Y (across flats af) about (cx, cy); stretch lengthens it
    towards +Y (a nut slot)."""
    r = af / math.sqrt(3)
    return [(cx, cy - r), (cx + af / 2, cy - r / 2), (cx + af / 2, cy + r / 2 + stretch), (cx, cy + r + stretch),
            (cx - af / 2, cy + r / 2 + stretch), (cx - af / 2, cy - r / 2)]


def fixture_plate():
    doc, body = B.new_part("parts/tank", "ES_TK_401_FixturePlate", "Fixture plate",
                           {"PartNumber": "ES-TK-401", "Description": "Tank fixture plate, 11x11 M4 nut traps",
                            "Upstream": "Parts/Printed parts/Tank/Plate.STEP"})
    B.material(body, "PLA", 1240, "FDM print")
    W, T = B.val("tk_plate_w"), B.val("tk_plate_t")
    sk = B.sketch(body, B.XY, "PlateSketch")
    B.rect(sk, (B.val("tk_plate_x0"), x("tk_plate_x0")), (B.val("tk_plate_y0"), x("tk_plate_y0")), (W, x("tk_plate_w")),
           (W, x("tk_plate_w")))
    pad = B.pad(body, sk, (T, x("tk_plate_t")), "Plate")
    cell = cell_features(body, B.val("tk_first"), B.val("tk_first"), "Cell")
    # pattern the cell: 11 x 11 at 20 mm, towards +X and -Y (the upstream plate's layout)
    lp = body.newObject("PartDesign::LinearPattern", "NutTrapGrid")
    lp.Originals = cell
    span = (B.val("tk_rows") - 1) * B.val("tk_pitch")
    lp.Direction = (body.Origin.OriginFeatures[0], [""])
    lp.Length = span
    lp.setExpression("Length", f"({x('tk_rows')} - 1) * {x('tk_pitch')}")
    lp.Occurrences = int(B.val("tk_rows"))
    lp.setExpression("Occurrences", x("tk_rows"))
    lp.Direction2 = (body.Origin.OriginFeatures[1], [""])
    lp.Reversed2 = True
    lp.Length2 = span
    lp.setExpression("Length2", f"({x('tk_rows')} - 1) * {x('tk_pitch')}")
    lp.Occurrences2 = int(B.val("tk_rows"))
    lp.setExpression("Occurrences2", x("tk_rows"))
    return B.finish(doc, body, "Plate.json", note="11x11 nut-trap grid: one two-direction Linear Pattern of the cell")


def cell_features(body, cx, cy, name):
    """One cell, bolt axis at (cx, cy): an M4 nut slot from the bottom (the nut slides in along +Y),
    a hex through below the bolt and a bolt slot ending round at the bolt axis."""
    af, off, st = B.val("tk_hex_af"), B.val("tk_hex_off"), B.val("tk_slot_len")
    sk = B.sketch(body, B.XY, f"{name}NutSlotSketch")
    B.polygon(sk, hexagon(cx, cy - off, af, st))
    trap = B.pocket(body, sk, (B.val("tk_hex_depth"), x("tk_hex_depth")), f"{name}NutSlot", reversed_=True)
    sk1 = B.sketch(body, B.XY, f"{name}HexSketch")
    B.polygon(sk1, hexagon(cx, cy - off, af))
    hexthru = B.pocket(body, sk1, None, f"{name}HexThrough", through=True, reversed_=True)
    sw = B.val("tk_slot_w")
    sk2 = B.sketch(body, B.XY, f"{name}SlotSketch")
    B.slot(sk2, (cx, cy - off), (cx, cy), (sw, x("tk_slot_w")))
    slot = B.pocket(body, sk2, None, f"{name}BoltSlot", through=True, reversed_=True)
    return [trap, hexthru, slot]


def coupon():
    doc, body = B.new_part("parts/tank", "ES_TK_402_NutTrapCoupon", "Nut-trap coupon",
                           {"PartNumber": "ES-TK-402", "Description": "Print test coupon of one fixture-plate cell",
                            "Upstream": "Parts/Printed parts/Tank/2020test.STEP"})
    B.material(body, "PLA", 1240, "FDM print")
    W, T = B.val("tk_coupon_w"), B.val("tk_plate_t")
    sk = B.sketch(body, B.XY, "CouponSketch")
    B.rect(sk, 0, 0, (W, x("tk_coupon_w")), (W, x("tk_coupon_w")))
    B.pad(body, sk, (T, x("tk_plate_t")), "Coupon")
    cell_features(body, W / 2, W / 2, "Cell")
    return B.finish(doc, body, "2020test.json")


def brace_profile(leg, wall, end, cap, angle_deg):
    """Local L-brace outlines (lower = walls only, upper = with the cap), legs along +X and +Y."""
    t = math.tan(math.radians(angle_deg))
    lower = [(0, 0), (leg, 0), (leg, end), (leg - (wall - end) / t, wall), (wall, wall),
             (wall, leg - (wall - end) / t), (end, leg), (0, leg)]
    upper = [(0, 0), (leg, 0), (leg, end), (leg - (cap - end) / t, cap), (cap, cap),
             (cap, leg - (cap - end) / t), (end, leg), (0, leg)]
    return lower, upper


def corner_brace():
    doc, body = B.new_part("parts/tank", "ES_TK_403_CornerBrace", "Corner brace",
                           {"PartNumber": "ES-TK-403", "Description": "Outside corner brace for the 5 mm acrylic tank",
                            "Upstream": "Parts/Printed parts/Tank/Equerre.STEP"})
    B.material(body, "PLA", 1240, "FDM print")
    leg, wall, end, cap = (B.val(a) for a in ("br_leg", "br_wall", "br_end", "br_cap"))
    lower, upper = brace_profile(leg, wall, end, cap, 45)
    sk = B.sketch(body, B.XY, "CapProfile")
    B.polygon(sk, upper)
    B.pad(body, sk, (B.val("br_h"), x("br_h")), "Brace")
    # the walls below the cap: remove the region between the wall and the cap outline
    inner = [(wall, wall), (leg - (wall - end), wall), (leg - (cap - end), cap), (cap, cap), (cap, leg - (cap - end)),
             (wall, leg - (wall - end))]
    sk2 = B.sketch(body, B.XY, "WallRelief")
    B.polygon(sk2, inner)
    B.pocket(body, sk2, (B.val("br_h") - B.val("br_cap_h"), f"{x('br_h')} - {x('br_cap_h')}"), "WallRelief",
             reversed_=True)
    return B.finish(doc, body, "Equerre.json")


def inner_brace():
    doc, body = B.new_part("parts/tank", "ES_TK_404_InnerCornerBrace", "Inner corner brace",
                           {"PartNumber": "ES-TK-404", "Description": "Inside corner fillet strip for the acrylic tank",
                            "Upstream": "Parts/Printed parts/Tank/equereinterne.STEP"})
    B.material(body, "PLA", 1240, "FDM print")
    leg, wall = B.val("bi_leg"), B.val("br_wall")
    pts = [(0, 0), (leg, 0), (leg - wall, wall), (wall, wall), (wall, leg - wall), (0, leg)]
    sk = B.sketch(body, B.XY, "Profile")
    B.polygon(sk, pts)
    B.pad(body, sk, (B.val("bi_h"), x("bi_h")), "Strip")
    return B.finish(doc, body, "equereinterne.json")


def brace60():
    doc, body = B.new_part("parts/tank", "ES_TK_405_CornerBrace60", "Corner brace 15/10",
                           {"PartNumber": "ES-TK-405", "Description": "Corner brace with 15 and 10 mm legs and 30-degree "
                            "end chamfers", "Upstream": "Parts/Printed parts/Tank/equerrere60.STEP"})
    B.material(body, "PLA", 1240, "FDM print")
    la, lb, wall, end, cap = (B.val(a) for a in ("b60_leg_a", "b60_leg_b", "br_wall", "br_end", "br_cap"))
    t30 = math.tan(math.radians(30))
    tip = B.val("b60_tip")
    # the short leg ends in a 30-degree chamfer from (wall, 9.005) to (tip, lb)
    upper = [(0, 0), (la, 0), (la, end), (la - (cap - end) / t30, cap), (wall, cap), (wall, lb - (wall - tip) * t30),
             (tip, lb), (0, lb)]
    place = dict(offset=V(10, -17.321, 0), rot=App.Rotation(V(0, 0, 1), -30))
    sk = B.sketch(body, B.XY, "CapProfile", **place)
    B.polygon(sk, upper)
    B.pad(body, sk, (B.val("br_h"), x("br_h")), "Brace")
    sk2 = B.sketch(body, B.XY, "WallRelief", **place)
    B.polygon(sk2, [(wall, wall), (la - (wall - end) / t30, wall), (la - (cap - end) / t30, cap), (wall, cap)])
    B.pocket(body, sk2, (B.val("br_h") - B.val("br_cap_h"), f"{x('br_h')} - {x('br_cap_h')}"), "WallRelief",
             reversed_=True)
    return B.finish(doc, body, "equerrere60.json")


BUILD = [fixture_plate, coupon, corner_brace, inner_brace, brace60]
