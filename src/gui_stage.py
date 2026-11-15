# SPDX-License-Identifier: CERN-OHL-S-2.0
# EnderSpark-NX: parametric rebuild of EnderSpark (c) Almostcompletedprojects, CERN-OHL-S-v2.
"""GUI stages, run inside FreeCAD with NX-Style (tools/fcrun.py nx src/gui_stage.py, env ES_STEPS=a,b,...).
Each step drives NX-Style's and its bundled add-ons' commands through their Python entry points (the same
functions the ribbon buttons call) and writes verification/gui_<step>.json."""
import importlib
import json
import math
import os
import sys
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import esbuild as B  # noqa: E402
from esbuild import x, V  # noqa: E402

for _m in ("parts_tank", "parts_head", "parts_yaxis", "parts_ebox", "parts_std"):
    importlib.import_module(_m)              # registers the parameter aliases (the master sheet is not rewritten)
import parts_head as PH  # noqa: E402
import parts_yaxis as PY  # noqa: E402

ROOT = B.ROOT
LOG = []


def log(*a):
    s = " ".join(str(v) for v in a)
    LOG.append(s)
    with open(os.path.join(ROOT, "verification", "gui_log.txt"), "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


def pump(ms=200):
    from PySide import QtWidgets
    t = time.time()
    while time.time() - t < ms / 1000:
        QtWidgets.QApplication.processEvents()
        time.sleep(0.02)


def set_active_body(doc, body):
    Gui.ActiveDocument = Gui.getDocument(doc.Name)
    v = Gui.getDocument(doc.Name).ActiveView
    if hasattr(v, "setActiveObject"):
        v.setActiveObject("pdbody", body)


def shot(name, doc=None, iso=True):
    try:
        v = Gui.getDocument((doc or App.ActiveDocument).Name).ActiveView
        if iso:
            v.viewIsometric()
        v.fitAll()
        pump(300)
        os.makedirs(os.path.join(ROOT, "docs", "img"), exist_ok=True)
        v.saveImage(os.path.join(ROOT, "docs", "img", name), 1400, 1000, "White")
    except Exception as ex:
        log("shot failed", name, ex)


# ------------------------------------------------------------------ sheet metal
def base_wall(doc, body, sketch, thickness_alias):
    """SheetMetal 'Make Base Wall' (NX: Tab) from a closed sketch, the way the command builds it."""
    import SheetMetalTools
    import SheetMetalBaseCmd as SB
    set_active_body(doc, body)
    obj, active = SheetMetalTools.smCreateNewObject(sketch, "BaseBend")
    SB.SMBaseBend(obj, sketch)
    SheetMetalTools.SMViewProvider(obj.ViewObject)
    SheetMetalTools.smAddNewObject(sketch, obj, active, None)
    obj.Thickness = B.val(thickness_alias)
    obj.setExpression("Thickness", x(thickness_alias))
    obj.Label = "Tab"
    doc.recompute()
    return obj


def flat_pattern_dxf(doc, feat, name):
    """NX-Style Flat Pattern from the top face, then its outline to DXF for the cutter."""
    from nxstyle import sheetmetal_ui
    doc.recompute()
    top = max(((i, f) for i, f in enumerate(feat.Shape.Faces, 1) if type(f.Surface).__name__ == "Plane"
               and abs(abs(f.normalAt(0, 0).z) - 1) < 1e-6), key=lambda t: (t[1].CenterOfMass.z, t[1].Area))
    unf = sheetmetal_ui.flat_pattern(feat, [f"Face{top[0]}"], panel=False)
    doc.recompute()
    res = {"flat_pattern": unf.Name if unf else None}
    if unf is None:
        return res
    sh = unf.Shape
    res["flat_area_mm2"] = round(max(f.Area for f in sh.Faces), 2) if sh.Faces else None
    res["flat_bbox"] = [round(v, 3) for v in (sh.BoundBox.XLength, sh.BoundBox.YLength, sh.BoundBox.ZLength)]
    res["unfold_props"] = {p: str(getattr(unf, p)) for p in unf.PropertiesList if p in ("KFactor", "KFactorStandard",
                                                                                         "GenerateSketch", "Material")}
    # outline for the cutter: the largest planar face of the flat pattern, exported as DXF
    os.makedirs(os.path.join(ROOT, "flat"), exist_ok=True)
    face = max(sh.Faces, key=lambda f: f.Area)
    tmp = doc.addObject("Part::Feature", f"{name}_FlatOutline")
    import Part
    tmp.Shape = Part.Compound(face.Wires)
    doc.recompute()
    import importDXF
    path = os.path.join(ROOT, "flat", f"{name}_flat.dxf")
    importDXF.export([tmp], path)
    res["dxf"] = os.path.relpath(path, ROOT)
    res["dxf_bytes"] = os.path.getsize(path) if os.path.exists(path) else 0
    tmp.Visibility = False
    return res


def step_sheetmetal():
    out = {}
    from nxstyle import sheetmetal_ui
    # Sheet Metal Preferences (NX: per part): steel 4 mm, r 4, K 0.41
    sheetmetal_ui.set_preferences(B.val("sf_t"), 4.0, 0.41)
    # ---- steel frame: 4 mm S235 plate, laser cut, powder coated
    doc, body = B.new_part("parts/head", "ES_HD_101_SteelFrame", "Steel frame",
                           {"PartNumber": "ES-HD-101", "Description": "Wire feeder steel frame, 4 mm S235 sheet, laser cut, "
                            "powder coated (insulating)", "Upstream": "Parts/Sheetmetal/Steel framev5.STEP"})
    B.material(body, "S235JR steel, powder coated", 7850, "sheet metal, laser cut")
    sk = B.sketch(body, B.XY, "TabSketch")
    PH.steel_frame_profile(sk)
    for alias, pts in PH.STEEL_HOLES.items():
        for (cx, cy) in pts:
            B.circle(sk, cx, cy, (B.val(alias), x(alias)))
    tab = base_wall(doc, body, sk, "sf_t")
    tab_name = tab.Name
    r = B.finish(doc, body, "Steel_framev5.json", note="SheetMetal base wall (NX Tab) from one sketch with the holes")
    doc = App.getDocument("ES_HD_101_SteelFrame")
    tab = doc.getObject(tab_name)
    r.update(flat_pattern_dxf(doc, tab, "ES_HD_101_SteelFrame"))
    doc.save()
    shot("ES_HD_101_SteelFrame.png", doc)
    out["steel_frame"] = r
    # ES_ALU_LEGACY=1 builds the holder as rev A was released (with the clamp relief that ECO-002 removes), so a
    # replay of the release history starts from what was released
    out["alu_holder"] = build_alu_holder(legacy=os.environ.get("ES_ALU_LEGACY") == "1")
    return out


def build_alu_holder(legacy=False):
    """Aluminium Y bearing + motor holder: 6 mm 6082 plate, CNC cut, flexure clamps. legacy=True: as released
    at rev A/B (Ø10 'ClampRelief' pocket, no jaw round), the state ECO-002 corrects."""
    from nxstyle import sheetmetal_ui
    sheetmetal_ui.set_preferences(B.val("yal_t"), 6.0, 0.41)
    doc, body = B.new_part("parts/yaxis", "ES_YA_204_YBearingMotorHolderAlu", "Y bearing + motor holder (aluminium)",
                           {"PartNumber": "ES-YA-204", "Description": "Y bearing and motor holder, 6 mm aluminium plate "
                            "with flexure clamps", "Upstream": "Parts/Sheetmetal/y bearing +motor holder ender 3v2_alu.STEP"})
    B.material(body, "EN AW-6082-T6", 2700, "sheet/plate, CNC profile cut")
    r_ = (B.val("ym_r"), x("ym_r"))
    sk = B.sketch(body, B.XY, "TabSketch")
    X1, Y0, Y1 = (B.val("yal_x1"), x("yal_x1")), (B.val("ym_y0"), x("ym_y0")), (B.val("ym_y1"), x("ym_y1"))
    B.profile(sk, [("F", 0, Y0, r_), ("F", X1, Y0, r_), ("F", X1, Y1, r_),
                   ("F", (B.val("yal_notch_x"), x("yal_notch_x")), Y1, r_),
                   ("C", (B.val("ya_bx"), x("ya_bx")), (B.val("yal_by"), x("yal_by")), (B.val("ya_lobe_r"), x("ya_lobe_r"))),
                   ("P", 0, (B.val("ya_base_h"), x("ya_base_h")))])
    fy = B.val("ya_hole_y")
    for a in ("ya_hole_x1", "ya_hole_x2"):
        for sy in (-1, 1):
            B.circle(sk, (B.val(a), x(a)), (sy * fy, f"{'-' if sy < 0 else ''}{x('ya_hole_y')}"), (B.val("m5_clear"), x("m5_clear")))
    B.circle(sk, (B.val("ya_bx"), x("ya_bx")), (B.val("yal_by"), x("yal_by")), (B.val("brg_698_d"), x("brg_698_d")))
    mx, my = (B.val("yal_mx"), x("yal_mx")), (B.val("ym_my"), x("ym_my"))
    B.circle(sk, mx, my, (B.val("ym_bore"), x("ym_bore")))
    PY.motor_window(sk, "yal_mx")
    sq = B.val("ym_sq")
    px = (mx[0] - sq / 2, f"{x('yal_mx')} - {x('ym_sq')} / 2")
    py = (my[0] - sq / 2, f"{x('ym_my')} - {x('ym_sq')} / 2")
    B.circle(sk, px, py, (B.val("ym_slot_w"), x("ym_slot_w")))
    w = (B.val("ym_slot_w"), x("ym_slot_w"))
    for (r_s, re_s), a0, a1 in (((sq, x("ym_sq")), "ym_s1_a0", "ym_s1_a1"), ((sq, x("ym_sq")), "ym_s2_a0", "ym_s2_a1"),
                               ((sq * math.sqrt(2), f"{x('ym_sq')} * sqrt(2)"), "ym_s3_a0", "ym_s3_a1")):
        B.arc_slot(sk, (px, py), (r_s, re_s), w, (B.val(a0), x(a0)), (B.val(a1), x(a1)))
    tab = base_wall(doc, body, sk, "yal_t")
    # bearing clamp tongue (left of the lobe), then the flexure slits. Their Y follows the bearing axis yal_by
    # (measured at 34.5 upstream): ECO-001 moved the axis and fixed Y left a sliver cut off by the slit.
    # ECO-002: no 'ClampRelief' pocket. Upstream's r5 at (12.391, 38.288) is a convex rounding of the lobe (material
    # inside it); pocketing the Ø10 disc cut a notch into the bearing ring and left a 0.20 mm web (DFM error).
    def by(y):
        d = y - 34.5
        return (B.val("yal_by") + d, f"{x('yal_by')} {'+' if d >= 0 else '-'} {abs(d):.3f} mm")
    s = B.sketch(body, B.XY, "TongueSketch")
    tx = B.val("yal_tongue_x")
    B.polygon(s, [(0, by(19.908)), (tx, by(25.321)), (tx, by(37.411)), (6.891, by(37.411)), (7.391, by(38.288)),
                  (8.5, by(36.0)), (6.0, by(30.0)), (2.0, by(22.0))])   # outside the Ø19 bore (clearance check)
    B.pad(body, s, (B.val("yal_t"), x("yal_t")), "ClampTongue")
    if legacy:
        s = B.sketch(body, B.XY, "ReliefSketch")
        B.circle(s, 12.391, by(38.288), (2 * B.val("yal_notch_r"), f"2 * {x('yal_notch_r')}"))
        B.pocket(body, s, None, "ClampRelief", through=True, midplane=True)
    s = B.sketch(body, B.XY, "SlitSketch")
    sw = B.val("yal_slit")
    cw = B.val("yal_clamp_slit")
    B.rect(s, (53.0, None), (-0.285, None), (8.3, None), (sw, x("yal_slit")))                      # window -> motor bore
    B.rect(s, (74.835, None), (-20.5, None), (sw, x("yal_slit")), (6.8, None))                    # motor bore -> edge
    B.rect(s, (-0.5, None), (-10.0, None), (8.5, None), (sw, x("yal_slit")))                      # screw -> edge
    B.rect(s, (-0.5, None), (10.0, None), (8.5, None), (sw, x("yal_slit")))
    B.rect(s, (1.0, None), by(34.5), (10.0, None), (cw, x("yal_clamp_slit")))                     # bearing clamp
    for (ax, ay), (bx2, by2) in (((64.80, -10.33), (61.02, -14.10)), ((86.61, -8.79), (88.60, -10.29)),
                                 ((85.28, 10.16), (88.96, 13.84)), ((65.77, 11.05), (63.57, 13.69))):
        d = V(bx2 - ax, by2 - ay, 0)
        d.normalize()
        nrm = V(-d.y, d.x, 0) * (sw / 2)
        e = d * 0.6
        B.polygon(s, [(ax - e.x + nrm.x, ay - e.y + nrm.y), (bx2 + e.x + nrm.x, by2 + e.y + nrm.y),
                      (bx2 + e.x - nrm.x, by2 + e.y - nrm.y), (ax - e.x - nrm.x, ay - e.y - nrm.y)])
    slits = B.pocket(body, s, None, "FlexureSlits", through=True, midplane=True)
    doc.recompute()
    final_name = slits.Name
    if not legacy:
        # upstream's r0.5 rounds on the two concave corners of the left side (DFM: sharp internal corners):
        # the upper jaw's top edge (2.911 above the bearing axis) meeting the lobe's flank (69.07 deg), and the
        # left edge's chamfer turning vertical at x 2 (21.44 deg; found with concave_corners, upstream at y 25.3)
        yj = B.val("yal_by") + 2.911

        def vertical_edges(xlo, xhi, ylo, yhi):
            return [(i, e) for i, e in enumerate(slits.Shape.Edges, 1)
                    if type(e.Curve).__name__ == "Line" and abs(abs(e.tangentAt(e.FirstParameter).z) - 1) < 1e-6
                    and xlo < e.Vertexes[0].Point.x < xhi and ylo < e.Vertexes[0].Point.y < yhi]
        jaw = vertical_edges(6.0, 7.2, yj - 0.05, yj + 0.05)
        chamfer = vertical_edges(1.95, 2.05, B.val("yal_by") - 10.5, B.val("yal_by") - 8.5)
        if len(jaw) != 1 or len(chamfer) != 1:
            raise RuntimeError(f"alu holder: corner edges for the r0.5 rounds: jaw {[(i, round(e.Vertexes[0].Point.x, 3)) for i, e in jaw]}, "
                               f"chamfer {[(i, round(e.Vertexes[0].Point.y, 3)) for i, e in chamfer]}")
        rnd = body.newObject("PartDesign::Fillet", "ClampCornerRound")
        rnd.Base = (slits, [f"Edge{jaw[0][0]}", f"Edge{chamfer[0][0]}"])
        rnd.Radius = 0.5
        doc.recompute()
        final_name = rnd.Name
    note = ("SheetMetal base wall + clamp tongue + clamp relief + slits (as released at rev A)" if legacy else
            "SheetMetal base wall + clamp tongue + slits + r0.5 jaw round; slit-end radii r0.5, the lips' r2 and "
            "upstream's convex r5 lobe rounding simplified")
    r = B.finish(doc, body, "y_bearing_pmotor_holder_ender_3v2_alu.json", tol_vol=0.03, note=note)
    doc = App.getDocument("ES_YA_204_YBearingMotorHolderAlu")
    r.update(flat_pattern_dxf(doc, doc.getObject(final_name), "ES_YA_204_YBearingMotorHolderAlu"))
    doc.save()
    shot("ES_YA_204_YBearingMotorHolderAlu.png", doc)
    return r


# ------------------------------------------------------------------ laser-cut tank
def find_button(text):
    from PySide import QtWidgets
    for b in Gui.getMainWindow().findChildren(QtWidgets.QAbstractButton):
        if b.text().replace("&", "") == text and b.isVisible() and b.isEnabled():
            return b
    return None


def click(text, wait=400):
    b = find_button(text)
    if b is None:
        raise RuntimeError(f"no visible button '{text}'")
    b.click()
    pump(wait)


def step_tank():
    """Open acrylic tank (5 panels) joined with finger joints by LCInterlocking's Tabs and Slots, then
    laid flat with Export Flat Parts and written as DXF and SVG for the laser cutter."""
    from PySide import QtWidgets
    folder = os.path.join(ROOT, "parts", "tank")
    name = "ES_TK_410_WaterTank"
    path = os.path.join(folder, name + ".FCStd")
    B.open_master()
    if name in App.listDocuments():
        App.closeDocument(name)
    if os.path.exists(path):
        os.remove(path)
    doc = App.newDocument(name)
    doc.saveAs(path)
    Gui.ActiveDocument = Gui.getDocument(name)
    W, D, H, T = (B.val(a) for a in ("tb_w", "tb_d", "tb_h", "tb_t"))
    e = {a: x(a) for a in ("tb_w", "tb_d", "tb_h", "tb_t")}
    spec = {  # label: (size, position) as expressions
        "Bottom": ((e["tb_w"], e["tb_d"], e["tb_t"]), ("0 mm", "0 mm", "0 mm")),
        "Front": ((e["tb_w"], e["tb_t"], f"{e['tb_h']} - {e['tb_t']}"), ("0 mm", "0 mm", e["tb_t"])),
        "Back": ((e["tb_w"], e["tb_t"], f"{e['tb_h']} - {e['tb_t']}"), ("0 mm", f"{e['tb_d']} - {e['tb_t']}", e["tb_t"])),
        "Left": ((e["tb_t"], f"{e['tb_d']} - 2 * {e['tb_t']}", f"{e['tb_h']} - {e['tb_t']}"), ("0 mm", e["tb_t"], e["tb_t"])),
        "Right": ((e["tb_t"], f"{e['tb_d']} - 2 * {e['tb_t']}", f"{e['tb_h']} - {e['tb_t']}"),
                  (f"{e['tb_w']} - {e['tb_t']}", e["tb_t"], e["tb_t"])),
    }
    panels = {}
    for label, (size, pos) in spec.items():
        o = doc.addObject("Part::Box", label)
        o.Label = f"Panel {label}"
        for prop, ex in zip(("Length", "Width", "Height"), size):
            o.setExpression(prop, ex)
        for i, ex in enumerate(pos):
            o.setExpression(f".Placement.Base.{'xyz'[i]}", ex)
        panels[label] = o
    doc.recompute()
    # Laser Cut > Tabs and Slots
    from nxstyle import shell
    shell.switch_application("laser_cut")            # Application > Laser Cut (loads LCInterlocking's commands)
    pump(2500)
    Gui.Selection.clearSelection()
    Gui.runCommand("multiple_tabs_command")
    pump(1500)
    join = next((o for o in doc.Objects if o.Name.startswith("MultiJoin")), None)
    for o in panels.values():
        Gui.Selection.addSelection(o)
    click("Add parts", 800)
    parts = list(join.parts.lst) if join is not None else []
    # the faces where the panels meet: each wall's bottom on the floor, the side walls' ends on front/back
    def face_of(o, test):
        for i, f in enumerate(o.Shape.Faces, 1):
            if test(f.CenterOfMass, f.normalAt(0, 0)):
                return f"Face{i}"
    picks = [(panels[k], face_of(panels[k], lambda c, n: n.z < -0.99)) for k in ("Front", "Back", "Left", "Right")]
    picks += [(panels[k], face_of(panels[k], lambda c, n, s=s: n.y * s > 0.99)) for k in ("Left", "Right") for s in (-1, 1)]
    Gui.Selection.clearSelection()
    for o, f in picks:
        Gui.Selection.addSelection(doc.Name, o.Name, f)
    combo = next((c for c in Gui.getMainWindow().findChildren(QtWidgets.QComboBox)
                  if c.isVisible() and c.findText("Continuous") >= 0), None)
    jt = os.environ.get("ES_TANK_JOINT", "Tab")
    if combo is not None:
        combo.setCurrentIndex(combo.findText(jt))
        pump(200)
    joint_type = combo.currentText() if combo is not None else None
    click("Add faces", 800)
    joints = list(join.faces.lst) if join is not None else []
    jattrs = {k: str(v)[:60] for k, v in vars(joints[0]).items()} if joints else {}
    for j in joints:                        # several tabs along each 244 mm edge
        for attr in ("tabs_number", "tab_number", "number"):
            if hasattr(j, attr) and jt == "Tab":
                setattr(j, attr, int(os.environ.get("ES_TANK_TABS", "4")))
    ok_btn = find_button("OK")
    if ok_btn is not None:
        ok_btn.click()
    else:
        Gui.Control.closeDialog()
    pump(4000)
    doc.recompute()
    gen = list(join.generatedParts) if join is not None and hasattr(join, "generatedParts") else []
    res = {"parts_added": len(parts), "thickness_found": sorted({round(p.thickness, 3) for p in parts}),
           "joints": len(joints), "joint_type": joint_type, "generated": len(gen),
           "solids_ok": all(o.Shape.isValid() and len(o.Shape.Solids) == 1 for o in gen),
           "volume_before": round(sum(o.Shape.Volume for o in panels.values()), 1),
           "volume_after": round(sum(o.Shape.Volume for o in gen), 1)}
    overlap = 0.0
    for i, a in enumerate(gen):
        for b in gen[i + 1:]:
            overlap += a.Shape.common(b.Shape).Volume
    res["overlap_mm3"] = round(overlap, 2)
    res["joint_attrs"] = jattrs
    res["per_part"] = [{"name": o.Label, "valid": o.Shape.isValid(), "solids": len(o.Shape.Solids),
                        "shells": len(o.Shape.Shells), "volume": round(o.Shape.Volume, 1),
                        "source_volume": round(src.Shape.Volume, 1)} for o, src in zip(gen, panels.values())]
    for o in gen:
        if not o.Shape.isValid():
            try:
                o.Shape.check(True)
            except Exception as ex:
                res.setdefault("check", {})[o.Label] = str(ex)[:600]
    doc.save()
    shot("ES_TK_410_WaterTank.png", doc)
    # Laser Cut > Export Flat Parts, then the outlines as DXF and SVG
    before = set(App.listDocuments())
    Gui.Selection.clearSelection()
    for o in gen:
        Gui.Selection.addSelection(o)
    Gui.runCommand("export_command")
    pump(3000)
    new = sorted(set(App.listDocuments()) - before)
    if new:
        fdoc = App.getDocument(new[0])
        views = [o for o in fdoc.Objects if o.TypeId == "Part::Part2DObjectPython"]
        os.makedirs(os.path.join(ROOT, "flat"), exist_ok=True)
        import importDXF
        import importSVG
        dxf = os.path.join(ROOT, "flat", f"{name}_panels.dxf")
        svg = os.path.join(ROOT, "flat", f"{name}_panels.svg")
        importDXF.export(views, dxf)
        importSVG.export(views, svg)
        fdoc.saveAs(os.path.join(folder, f"{name}_Flat.FCStd"))
        res.update({"flat_views": len(views), "dxf": os.path.relpath(dxf, ROOT), "svg": os.path.relpath(svg, ROOT),
                    "dxf_bytes": os.path.getsize(dxf) if os.path.exists(dxf) else 0})
    res["pass"] = res["generated"] == 5 and res["solids_ok"] and res["joints"] == 8
    return res


# ------------------------------------------------------------------ assemblies
def part_path(name):
    for root, _, files in os.walk(os.path.join(ROOT, "parts")):
        if name + ".FCStd" in files:
            return os.path.join(root, name + ".FCStd")
    raise FileNotFoundError(name)


def part_targets(name):
    """What a component links to: the part's Body, or (the tank) its joined panels."""
    doc = App.listDocuments().get(name) or App.openDocument(part_path(name))
    bodies = [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]
    if bodies:
        return [bodies[0]]
    gen = [o for o in doc.Objects if o.Name.endswith("_tab") or o.Label.endswith("_tab")]
    return gen or [o for o in doc.Objects if o.isDerivedFrom("Part::Feature") and o.Visibility]


def new_assembly(name, label):
    path = os.path.join(ROOT, "assy", name + ".FCStd")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if name in App.listDocuments():
        App.closeDocument(name)
    if os.path.exists(path):
        os.remove(path)
    doc = App.newDocument(name)
    doc.saveAs(path)
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    asm.Label = label
    return doc, asm


def ground(asm, link):
    """NX Fix: FreeCAD's Grounded joint on the first component."""
    try:
        import JointObject
        jg = next((o for o in asm.Group if o.TypeId == "Assembly::JointGroup"), None) or \
            asm.newObject("Assembly::JointGroup", "Joints")
        j = jg.newObject("App::FeaturePython", "GroundedJoint")
        JointObject.GroundedJoint(j, link)
        if App.GuiUp:
            JointObject.ViewProviderGroundedJoint(j.ViewObject)
            # the grounded joint draws a red padlock in the 3D view: hidden, so views and screenshots are clean
            # (the joint still holds; show it again with Space on the Joints folder)
            j.ViewObject.Visibility = False
            jg.ViewObject.Visibility = False
        return j.Name
    except Exception as ex:
        log("ground failed", ex)
        return None


def add_component(asm, target, label, placement):
    link = asm.newObject("App::Link", "Link")
    link.LinkedObject = target
    link.Label = label
    link.Placement = placement
    return link


def step_assemblies():
    import layout as L
    importlib.reload(L)
    from nxstyle import clearance, claims
    out = {"subassemblies": {}}
    sub_docs = {}
    for name, label, comps, _ in L.SUBASSEMBLIES:
        doc, asm = new_assembly(name, label)
        links = []
        for pdoc, clabel, pl in comps:
            for i, t in enumerate(part_targets(pdoc)):
                links.append(add_component(asm, t, clabel if i == 0 else f"{clabel} {i + 1}", pl))
        g = ground(asm, links[0]) if links else None
        doc.recompute()
        doc.save()
        sub_docs[name] = (doc, asm)
        out["subassemblies"][name] = {"components": len(links), "grounded": g}
        shot(f"{name}.png", doc)
    # top level: the sub-assemblies as components of the machine
    doc, asm = new_assembly("ES_AS_000_Machine", "EnderSpark wire EDM on Ender-3 V2")
    tops = []
    for name, label, _, pl in L.SUBASSEMBLIES:
        if pl is None:                         # a stand-alone unit (the electronics box): not in the machine
            continue
        tops.append(add_component(asm, sub_docs[name][1], label, pl))
    ground(asm, tops[-1])                     # the printer frame is fixed
    doc.recompute()
    doc.save()
    shot("ES_AS_000_Machine.png", doc)
    # Assembly Clearance (NX): every solid, 1 mm clearance zone, touching pairs reported
    cset = clearance.create(doc, objects=(), zone=1.0, label="Machine clearance")
    clearance.perform(cset)
    rows, gone = clearance.results_of(cset)
    rep = clearance.report(cset)
    with open(os.path.join(ROOT, "verification", "clearance_machine.txt"), "w", encoding="utf-8") as fh:
        fh.write(rep if isinstance(rep, str) else json.dumps(rep, indent=1, default=str))
    kinds = {}
    for r in rows:
        k = r.get("kind") if isinstance(r, dict) else getattr(r, "kind", str(r))
        kinds[k] = kinds.get(k, 0) + 1
    out["clearance_machine_level"] = {"pairs": len(rows), "by_kind": kinds}
    doc.save()

    def run_clearance(d, label, fname, rules=()):
        cs = clearance.create(d, objects=(), zone=1.0, label=label)
        if rules:
            cs.PairRules = list(rules)            # NX: Exclude Pair
        log("clearance", label, "rules", list(rules))
        clearance.perform(cs)
        rr, _ = clearance.results_of(cs)
        txt = clearance.report(cs)
        with open(os.path.join(ROOT, "verification", fname), "w", encoding="utf-8") as fh:
            fh.write(txt if isinstance(txt, str) else json.dumps(txt, indent=1, default=str))
        kk = {}
        for r in rr:
            k = r.get("kind") if isinstance(r, dict) else str(r)
            kk[k] = kk.get(k, 0) + 1
        d.save()
        return {"pairs": len(rr), "by_kind": kk, "report": fname}
    # inside each sub-assembly (its components are links in that document)
    def designed(links):
        """Pairs that interfere by design, excluded as NX's Exclude Pair does: the tank's tab/slot press fits
        (kerf allowance) and the lead screws in their nuts (thread engagement, nut modelled at the minor
        diameter). The fixture plate is checked (NX-Style 4068f75 computes it in seconds): it clashes."""
        L_ = [o for o in links if o.TypeId == "App::Link"]
        out_ = []
        for i, a in enumerate(L_):
            for b in L_[i + 1:]:
                la, lb = a.Label, b.Label
                tank = la.startswith("Water tank") and lb.startswith("Water tank")
                nut = any({la, lb} == {s, n} for s, n in (("Y lead screw", "Y nut"),
                                                         ("X lead screw (behind the beam)", "X nut")))
                if tank or nut:
                    out_.append(f"{a.Name}|{b.Name}=exclude")
        return out_
    out["clearance_subassemblies"] = {}
    for n, (d, a) in sub_docs.items():
        rules = designed(d.Objects)
        out["clearance_subassemblies"][n] = run_clearance(d, f"{n} clearance", f"clearance_{n}.txt", rules)
    # component level across the machine: NX-Style's clearance and claims take the open document's own
    # solids, so a linked sub-assembly is one solid; a flattened copy lists every component at its place
    fdoc, fasm = new_assembly("ES_AS_001_MachineComponents", "EnderSpark machine, flattened for analysis")
    comp = {}
    for name, label, comps, top in L.SUBASSEMBLIES:
        if top is None:
            continue
        comp[name] = []
        for pdoc, clabel, pl in comps:
            for i, t in enumerate(part_targets(pdoc)):
                comp[name].append(add_component(fasm, t, f"{clabel}{'' if i == 0 else ' ' + str(i + 1)}",
                                                top.multiply(pl)))
    fdoc.recompute()
    rules = designed(fdoc.Objects)
    out["clearance_components"] = run_clearance(fdoc, "Component clearance", "clearance_components.txt", rules)
    # volume claims (space reservations): each module owns the union of its parts' boxes (a claim's Source
    # shape); the head owns its envelope swept over the X travel; the cutting wire is a keep-out
    import Part

    def boxes(links, dx=0.0, grow=0.5):
        solids = []
        for o in links:
            bb = claims.global_shape(o).BoundBox
            solids.append(Part.makeBox(bb.XLength + 2 * grow + 2 * dx, bb.YLength + 2 * grow, bb.ZLength + 2 * grow,
                                       V(bb.XMin - grow - dx, bb.YMin - grow, bb.ZMin - grow)))
        shape = solids[0]
        for s_ in solids[1:]:
            shape = shape.fuse(s_)
        return shape.removeSplitter()
    by_label = {o.Label: o for links in comp.values() for o in links}
    rail, block = by_label["MGN12 rail"], by_label["MGN12H block"]
    groups = {
        "Head": (list(comp["ES_AS_100_Head"]) + [block], B.val("xtravel_half")),
        "X drive": ([o for o in comp["ES_AS_300_XDrive"] if o not in (rail, block)], 0.0),
        "Y axis": (comp["ES_AS_200_YAxis"], 0.0),
        "Tank": (comp["ES_AS_400_Tank"], 0.0),
        "Frame": (list(comp["ES_AS_900_Ender3V2Frame"]) + [rail], 0.0),
    }
    made, shapes = [], []
    for owner, (members, dx) in groups.items():
        src = fdoc.addObject("Part::Feature", f"ClaimShape_{owner.replace(' ', '')}")
        src.Shape = boxes(members, dx)
        src.Visibility = False
        bb = src.Shape.BoundBox
        c = claims.create(fdoc, owner=owner, members=members, size=(bb.XLength, bb.YLength, bb.ZLength),
                          kind="Keep-in", margin=0.0, source=src)
        made.append(c.Name)
        shapes.append(src)
    # NX-Style counts a claim's Source as a layout part (claims.parts skips only objects consumed by a non-claim
    # Part feature): a hidden, shapeless Part::Feature that lists the sources takes them out of the count.
    host = fdoc.addObject("Part::Feature", "ClaimSources")
    host.addProperty("App::PropertyLinkList", "Sources", "Claims", "Shapes the volume claims take their size from")
    host.Sources = shapes
    host.Visibility = False
    # keep-out: the wire from its tangent on the lower ceramic bearing up towards the nozzle exit
    # (from the head's placement: fixed coordinates stayed behind when the head moved onto the MGN12H block)
    hb = L.HEAD_IN_MACHINE.Base
    wire_x = hb.x + 101.9 + B.val("brg625_d") / 2
    ko = claims.create(fdoc, owner="Wire path", members=(), size=(1.0, 2.0, 50),
                       placement=App.Placement(V(wire_x + 0.1, hb.y - 11.5, hb.z + 9), App.Rotation()),
                       kind="Keep-out")
    made.append(ko.Name)
    findings, bad = claims.check(fdoc)
    txt = claims.report(fdoc, findings)
    with open(os.path.join(ROOT, "verification", "volume_claims.txt"), "w", encoding="utf-8") as fh:
        fh.write(txt if isinstance(txt, str) else json.dumps(txt, indent=1, default=str))
    kinds = {}
    for f in findings:
        kinds[f.get("kind")] = kinds.get(f.get("kind"), 0) + 1
    out["volume_claims"] = {"claims": len(made), "findings": kinds}
    fdoc.save()
    shot("ES_AS_001_MachineComponents_claims.png", fdoc)
    return out


# ------------------------------------------------------------------ PMI, stack-up, drawings
def open_part(name):
    doc = App.listDocuments().get(name) or App.openDocument(part_path(name))
    App.setActiveDocument(doc.Name)
    Gui.ActiveDocument = Gui.getDocument(doc.Name)
    body = next(o for o in doc.Objects if o.TypeId == "PartDesign::Body")
    doc.recompute()
    return doc, body


def plane(body, axis, value, tol=1e-4, pick="largest"):
    k = "xyz".index(axis)
    hits = []
    for i, f in enumerate(body.Shape.Faces, 1):
        if type(f.Surface).__name__ != "Plane":
            continue
        n = f.normalAt(*f.Surface.parameter(f.CenterOfMass))
        if abs(abs((n.x, n.y, n.z)[k]) - 1) < 1e-6 and abs((f.CenterOfMass.x, f.CenterOfMass.y, f.CenterOfMass.z)[k] - value) < tol:
            hits.append((f.Area, f"Face{i}"))
    if not hits:
        raise LookupError(f"{body.Document.Name}: no plane {axis}={value}")
    return max(hits)[1]


def cylinder(body, d, near, tol=0.02):
    """The cylindrical face of diameter d whose axis passes nearest the point near (x, y, z)."""
    best = None
    p = V(*near)
    for i, f in enumerate(body.Shape.Faces, 1):
        s = f.Surface
        if type(s).__name__ != "Cylinder" or abs(2 * s.Radius - d) > tol:
            continue
        a = V(s.Axis)
        a.normalize()
        w = p - s.Center
        dist = (w - a * w.dot(a)).Length
        if best is None or dist < best[0]:
            best = (dist, f"Face{i}")
    if best is None or best[0] > 1.0:
        raise LookupError(f"{body.Document.Name}: no cylinder d{d} near {near}")
    return best[1]


def pmi_on(name, build):
    """Tolerancing ISO GPS + ISO 2768-mK, then the part's PMI; inspection plan and checks written out."""
    from nxstyle import pmi, pmi_ui
    B.open_master()                       # the part's expressions read the master sheet: load it first
    doc, body = open_part(name)
    for o in doc.Objects:
        o.touch()
    doc.recompute()
    for o in list(pmi_ui.all_pmi(doc)):
        doc.removeObject(o.Name)
    g = pmi_ui.folder(doc)
    for prop, val in (("Standard", "ISO GPS"), ("GeneralTolerance", "ISO 2768-mK")):
        if prop in g.PropertiesList:
            try:
                setattr(g, prop, val)
            except Exception:
                pass
    made = build(doc, body, lambda kind, picks, **v: pmi_ui.create(kind, [(body, p) for p in picks], doc, **v))
    doc.recompute()
    anns = pmi_ui.annotations(doc)
    std, general = pmi_ui.settings(doc)
    issues = pmi.check(anns, std, general)
    plan = pmi.inspection_plan(anns, general=general)
    txt = pmi_ui.plan_text(doc)
    with open(os.path.join(ROOT, "verification", f"{name}_inspection_plan.txt"), "w", encoding="utf-8") as fh:
        fh.write(txt)
    doc.save()
    invalid = [o.Label for o in pmi_ui.all_pmi(doc) if not o.Valid]
    return doc, body, {"pmi": len(pmi_ui.all_pmi(doc)), "invalid": invalid, "standard": std, "general": general,
                       "characteristics": len(plan), "callouts": [o.Callout for o in pmi_ui.all_pmi(doc)],
                       "checks": [list(i) for i in issues]}


def pmi_alu_holder(doc, body, P):
    by, bx = B.val("yal_by"), B.val("ya_bx")
    mx, my = B.val("yal_mx"), B.val("ym_my")
    top = B.val("yal_t")
    A = plane(body, "z", 0.0)
    bore = cylinder(body, 19, (bx, by, 3))
    P("Datum Feature", [A], Letter="A")
    P("Dimension", [bore], DimensionType="Diameter", Fit="H7", Envelope=True)
    P("Datum Feature", [bore], Letter="B")
    P("Feature Control Frame", [bore], Characteristic="Perpendicularity", Tolerance=0.02, ZoneDiameter=True,
      DatumReferences=["A"])
    P("Feature Control Frame", [A], Characteristic="Flatness", Tolerance=0.05)
    mb = cylinder(body, 28, (mx, my, 3))
    P("Dimension", [mb], DimensionType="Diameter", UpperDeviation=0.1, LowerDeviation=0.0)
    P("Feature Control Frame", [mb], Characteristic="Position", Tolerance=0.1, ZoneDiameter=True,
      DatumReferences=["A", "B"])
    # on the hole at (30, 10): the flexure slit cuts the one at (10, 10) open, and NX-Style's STEP writer cannot
    # attach a callout to that split face ("not on an exported solid")
    h = cylinder(body, 5.2, (B.val("ya_hole_x2"), B.val("ya_hole_y"), 3))
    P("Dimension", [h], DimensionType="Diameter", UpperDeviation=0.1, LowerDeviation=0.0, Quantity=4)
    P("Feature Control Frame", [h], Characteristic="Position", Tolerance=0.2, ZoneDiameter=True,
      MaterialCondition="MMC", DatumReferences=["A", "B"])
    P("Dimension", [A, plane(body, "z", top)], DimensionType="Distance", UpperDeviation=0.1, LowerDeviation=0.1)


def pmi_printed_holder(doc, body, P):
    bx, by = B.val("ya_bx"), B.val("ya_by")
    A = plane(body, "z", B.val("ya_z0"))
    seat = cylinder(body, 19, (bx, by, 3))
    P("Datum Feature", [A], Letter="A")
    P("Dimension", [seat], DimensionType="Diameter", Fit="H8", Envelope=True)
    P("Datum Feature", [seat], Letter="B")
    P("Feature Control Frame", [seat], Characteristic="Perpendicularity", Tolerance=0.05, ZoneDiameter=True,
      DatumReferences=["A"])
    P("Dimension", [plane(body, "z", 0.0, pick="seat"), plane(body, "z", B.val("ya_z0") + B.val("ya_t"))],
      DimensionType="Distance", UpperDeviation=0.2, LowerDeviation=0.0)
    h = cylinder(body, 5.2, (10, 10, 3))
    P("Dimension", [h], DimensionType="Diameter", UpperDeviation=0.2, LowerDeviation=0.0, Quantity=2)
    P("Feature Control Frame", [h], Characteristic="Position", Tolerance=0.3, ZoneDiameter=True,
      MaterialCondition="MMC", DatumReferences=["A", "B"])


def pmi_xbearing(doc, body, P):
    bx, by, top = B.val("xb_bx"), B.val("xb_by"), B.val("xb_top")
    A = plane(body, "z", top)
    seat = cylinder(body, 16, (bx, by, 2))
    P("Datum Feature", [A], Letter="A")
    P("Dimension", [seat], DimensionType="Diameter", Fit="H7", Envelope=True)
    P("Datum Feature", [seat], Letter="B")
    P("Feature Control Frame", [seat], Characteristic="Perpendicularity", Tolerance=0.03, ZoneDiameter=True,
      DatumReferences=["A"])
    rec = cylinder(body, 18, (bx, by, 5))
    P("Dimension", [rec], DimensionType="Diameter", UpperDeviation=0.1, LowerDeviation=0.0)
    P("Dimension", [A, plane(body, "z", top - B.val("brg_f688_fdep"))], DimensionType="Distance",
      UpperDeviation=0.1, LowerDeviation=0.0)
    sc = cylinder(body, 8.5, (bx, by, -5))
    P("Feature Control Frame", [sc], Characteristic="Concentricity", Tolerance=0.2, ZoneDiameter=True,
      DatumReferences=["B"])


def pmi_nozzle(doc, body, P):
    A = cylinder(body, 16, (0, 10, 0))
    P("Datum Feature", [A], Letter="A")
    g = cylinder(body, 8, (0, 1, 0))
    P("Dimension", [g], DimensionType="Diameter", Fit="H8", Envelope=True)
    P("Feature Control Frame", [g], Characteristic="Concentricity", Tolerance=0.05, ZoneDiameter=True,
      DatumReferences=["A"])
    P("Dimension", [plane(body, "y", 0.0), plane(body, "y", B.val("wn_l") + B.val("wn_tip_l"))],
      DimensionType="Distance", UpperDeviation=0.1, LowerDeviation=0.1)
    P("Note", [plane(body, "y", 0.0)], Text=["Print in PLA, 0.1 mm layers, tip up", "Ruby guide bore: ream H8 after printing"])


def pmi_wire_guide(doc, body, P):
    A = plane(body, "z", 0.0)
    C = plane(body, "y", B.val("wg_h"))
    P("Datum Feature", [A], Letter="A")
    P("Datum Feature", [C], Letter="C")
    bore = cylinder(body, B.val("wg_hole_d"), (8.3, B.val("wg_axis_y"), B.val("wg_axis_z")))
    P("Dimension", [bore], DimensionType="Diameter", Fit="H7", Envelope=True)
    P("Feature Control Frame", [bore], Characteristic="Position", Tolerance=0.05, ZoneDiameter=True,
      DatumReferences=["A", "C"])
    P("Dimension", [plane(body, "x", 2.9), plane(body, "x", 6.1)], DimensionType="Distance",
      UpperDeviation=0.1, LowerDeviation=0.0, Quantity=2)
    P("Dimension", [A, plane(body, "z", B.val("wg_t"))], DimensionType="Distance", UpperDeviation=0.05,
      LowerDeviation=0.05)


def pmi_steel_frame(doc, body, P):
    A = plane(body, "z", 0.0)
    P("Datum Feature", [A], Letter="A")
    P("Feature Control Frame", [A], Characteristic="Flatness", Tolerance=0.2)
    hb = cylinder(body, 4, (36, 94.5, 2))
    hc = cylinder(body, 4, (77, 94.5, 2))
    P("Dimension", [hb], DimensionType="Diameter", UpperDeviation=0.1, LowerDeviation=0.0, Quantity=2)
    P("Datum Feature", [hb], Letter="B")
    P("Datum Feature", [hc], Letter="C")
    ax = cylinder(body, 5, (101.9, 5, 2))
    P("Dimension", [ax], DimensionType="Diameter", Fit="H7", Envelope=True, Quantity=2)
    P("Feature Control Frame", [ax], Characteristic="Position", Tolerance=0.1, ZoneDiameter=True,
      DatumReferences=["A", "B", "C"])


def wire_stackup(doc):
    """Wire alignment along X: lower guide (tangent of the ceramic bearing on the steel frame's Ø5 axle)
    against the upper guide (ruby holder on the feeder frame's M4 hole), both from datum B of the frame."""
    from nxstyle import pmi_ui, stackup_ui
    for s in stackup_ui.stackups(doc):
        doc.removeObject(s.Name)
    pos = next(o for o in pmi_ui.all_pmi(doc) if o.PMIType == "Feature Control Frame" and o.Characteristic == "Position")
    rows = [
        {"name": "Steel frame: datum B to lower-guide axle (basic)", "nominal": 65.9, "direction": 1, "plus": 0.0,
         "minus": 0.0, "kind": "dimension", "source": "ES-HD-101 drawing, theoretically exact"},
        {"name": "Lower-guide axle hole position (PMI)", "nominal": 0.0, "direction": 1, "kind": "position",
         "pmi": pos.Name, "pmi_part": "tolerance", "plus": 0.05, "minus": 0.05},
        {"name": "Axle in Ø5 H7 hole (floats)", "nominal": 0.0, "direction": 1, "plus": 0.01, "minus": 0.01,
         "kind": "assembly shift", "source": "hole LMC 5.012 - axle MMC 4.992"},
        {"name": "Ceramic bearing 625: outer radius", "nominal": 8.0, "direction": 1, "plus": 0.0, "minus": 0.004,
         "kind": "dimension", "source": "ISO 492 normal class, D 16 0/-0.008"},
        {"name": "Bearing radial clearance (C0)", "nominal": 0.0, "direction": 1, "plus": 0.0065, "minus": 0.0065,
         "kind": "other", "source": "625 C0: 0.002-0.013"},
        {"name": "Steel / feeder frame lap: M4 in Ø4.1 holes (floats)", "nominal": 0.0, "direction": 1, "plus": 0.075,
         "minus": 0.075, "kind": "assembly shift", "source": "hole LMC 4.1 - screw MMC 3.95"},
        {"name": "Feeder frame: lap hole to upper-guide M4 hole", "nominal": 72.0, "direction": -1, "plus": 0.1,
         "minus": 0.1, "kind": "dimension", "source": "ES-HD-102, printed (FDM capability)"},
        {"name": "Ruby guide holder: hole to wire axis", "nominal": 1.9, "direction": -1, "plus": 0.05, "minus": 0.05,
         "kind": "dimension", "source": "holder not in upstream; required offset"},
    ]
    s = stackup_ui.create(doc, "Wire alignment X (lower vs upper guide)")
    s.Direction = V(1, 0, 0)
    stackup_ui.set_rows(s, rows, [])
    s.CheckMinimum, s.Minimum, s.CheckMaximum, s.Maximum = True, -0.1, True, 0.1
    doc.recompute()
    rep = s.Report if "Report" in s.PropertiesList else ""
    with open(os.path.join(ROOT, "verification", "stackup_wire_alignment.txt"), "w", encoding="utf-8") as fh:
        fh.write(rep)
    with open(os.path.join(ROOT, "verification", "stackup_wire_alignment.csv"), "w", encoding="utf-8") as fh:
        for r in stackup_ui.csv_rows(s):
            fh.write(",".join(f"\"{c}\"" for c in r) + "\n")
    keys = ("Nominal", "WorstCaseMin", "WorstCaseMax", "RSSMin", "RSSMax", "AdjustedMin", "AdjustedMax",
            "MonteCarloPPM", "Verdict", "Valid")
    res = {"as_designed": {k: getattr(s, k) for k in keys if k in s.PropertiesList}}
    # proposal: the ruby holder is located on the steel frame by two Ø3 m6 dowels in reamed holes, so the
    # printed feeder frame and the floating M4 lap leave the loop
    rows2 = rows[:5] + [
        {"name": "Steel frame: datum B to ruby-holder dowel hole (basic)", "nominal": 72.0, "direction": -1, "plus": 0.0,
         "minus": 0.0, "kind": "dimension", "source": "proposal: holder on the steel frame"},
        {"name": "Dowel hole position (laser cut + reamed, Ø0.05)", "nominal": 0.0, "direction": 1, "plus": 0.025,
         "minus": 0.025, "kind": "position", "source": "proposal"},
        {"name": "Dowel Ø3 m6 in Ø3 H7 (fit clearance)", "nominal": 0.0, "direction": 1, "plus": 0.004, "minus": 0.004,
         "kind": "assembly shift", "source": "ISO 286 3 H7/m6: -0.008..+0.008, half the max clearance"},
        {"name": "Ruby guide holder: dowel to wire axis (machined)", "nominal": 1.9, "direction": -1, "plus": 0.02,
         "minus": 0.02, "kind": "dimension", "source": "proposal: machined holder"},
    ]
    s2 = stackup_ui.create(doc, "Wire alignment X, proposal: holder doweled to the steel frame")
    s2.Direction = V(1, 0, 0)
    stackup_ui.set_rows(s2, rows2, [])
    s2.CheckMinimum, s2.Minimum, s2.CheckMaximum, s2.Maximum = True, -0.1, True, 0.1
    doc.recompute()
    with open(os.path.join(ROOT, "verification", "stackup_wire_alignment_proposal.txt"), "w", encoding="utf-8") as fh:
        fh.write(s2.Report if "Report" in s2.PropertiesList else "")
    res["proposal_doweled_holder"] = {k: getattr(s2, k) for k in keys if k in s2.PropertiesList}
    return res


def drawing(doc, body, views, scale, number, name):
    """A3 sheet with base views, PMI inherited into them, ISO title block; PDF and DXF written."""
    from nxstyle import pmi_ui, titleblock_ui
    import TechDraw
    for o in [o for o in doc.Objects if o.TypeId == "TechDraw::DrawPage"]:
        for v in list(o.Views):
            try:
                doc.removeObject(v.Name)
            except Exception:
                pass
        doc.removeObject(o.Name)
    page = doc.addObject("TechDraw::DrawPage", "Sheet")
    tpl = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    tpl.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", "ISO", "A3_Landscape_ISO5457_advanced.svg")
    page.Template = tpl
    page.Label = f"{number} drawing"
    made = []
    for direction, xdir, pos in views:
        v = doc.addObject("TechDraw::DrawViewPart", "View")
        page.addView(v)
        v.Source = [body]
        v.Direction, v.XDirection = direction, xdir
        v.ScaleType = "Custom"
        v.Scale = scale
        v.X, v.Y = pos
        made.append(v)
    doc.recompute()
    pump(500)
    # TechDraw delivers a view's edges from its hidden-line thread: inherit only once they are there
    for v in made:
        t0 = time.time()
        while time.time() - t0 < 30 and not v.getVisibleEdges():
            pump(250)
    inherited = 0
    skipped = []
    for v in made:
        before = len(page.Views)
        pmi_ui.inherit(v)
        doc.recompute()
        inherited += len(page.Views) - before
        skipped.append(str(getattr(pmi_ui, "last_inherit", ""))[:400])
    try:
        values = titleblock_ui.info(page)
        values.update({"title": body.Label, "part_number": number, "document_number": number,
                       "material": getattr(body, "ES_Material", ""), "company": "EnderSpark-NX (CERN-OHL-S-2.0)"})
        values["scale"] = f"{scale:g}:1" if scale >= 1 else f"1:{1 / scale:g}"
        titleblock_ui.apply(page, values, template=titleblock_ui.iso_template(page))   # canonical keys (#71)
    except Exception as ex:
        log("title block", number, ex)
    # MBD: the model and its PMI define the part; the sheet shows the controlled characteristics
    from nxstyle import drafting_ui
    mbd = None
    try:
        mbd = drafting_ui.make_note(page, ["Dimensions not shown: per 3D model and its PMI (ISO 16792).",
                                     "Model: EnderSpark-NX " + number + ", CERN-OHL-S-2.0"], height=3.5, offset=(0, 0))
    except Exception as ex:
        log("mbd note", number, ex)
    for o in page.Views:
        if getattr(o, "NX_Pmi", "") == "tolerancing-note":
            o.X, o.Y = 120.0, 45.0
    for o in (mbd if isinstance(mbd, (list, tuple)) else [mbd]):
        if o is not None and hasattr(o, "X"):
            o.X, o.Y = 120.0, 30.0
    doc.recompute()
    try:
        page.ViewObject.doubleClicked()       # open the sheet: the template is drawn by its view
    except Exception as ex:
        log("open sheet", number, ex)
    pump(2500)
    os.makedirs(os.path.join(ROOT, "drawings"), exist_ok=True)
    pdf = os.path.join(ROOT, "drawings", f"{name}.pdf")
    dxf = os.path.join(ROOT, "drawings", f"{name}.dxf")
    try:
        import TechDrawGui
        TechDrawGui.exportPageAsPdf(page, pdf)
    except Exception as ex:
        log("pdf", name, ex)
    try:
        TechDraw.writeDXFPage(page, dxf)
    except Exception as ex:
        log("dxf", name, ex)
    doc.save()
    return {"views": len(made), "inherited": inherited, "skipped": skipped, "pdf": os.path.exists(pdf) and os.path.getsize(pdf),
            "dxf": os.path.exists(dxf) and os.path.getsize(dxf)}


TOP = (V(0, 0, 1), V(1, 0, 0))
FRONT = (V(0, -1, 0), V(1, 0, 0))
RIGHT = (V(1, 0, 0), V(0, 1, 0))

PMI_PARTS = [  # name, part number, build, drawing views (direction, xdir, sheet position), scale
    ("ES_YA_204_YBearingMotorHolderAlu", "ES-YA-204", pmi_alu_holder, [(*TOP, (185, 175)), (*FRONT, (185, 95))], 1.5),
    ("ES_YA_201_YBearingHolder", "ES-YA-201", pmi_printed_holder, [(*TOP, (140, 160)), (*FRONT, (300, 160))], 2.5),
    ("ES_HD_105_XBearingHolderL", "ES-HD-105", pmi_xbearing, [(*TOP, (140, 170)), (*FRONT, (300, 170))], 2.5),
    ("ES_HD_107_WaterNozzle", "ES-HD-107", pmi_nozzle, [(*FRONT, (140, 160)), (*TOP, (300, 160))], 4.0),
    ("ES_HD_108_WireGuide", "ES-HD-108", pmi_wire_guide, [(*TOP, (140, 170)), (*FRONT, (300, 170))], 5.0),
    ("ES_HD_101_SteelFrame", "ES-HD-101", pmi_steel_frame, [(*TOP, (175, 170))], 1.5),
]


def step_pmi():
    from nxstyle import pmi_ui
    out = {}
    for name, number, build, views, scale in PMI_PARTS:
        r = {}
        try:
            doc, body, r = pmi_on(name, build)
            if name == "ES_HD_101_SteelFrame":
                r["stackup"] = wire_stackup(doc)
            os.makedirs(os.path.join(ROOT, "export", "step_ap242"), exist_ok=True)
            sp = os.path.join(ROOT, "export", "step_ap242", f"{name}.step")
            try:
                res = pmi_ui.export_step(doc, sp)
                r["step_ap242"] = {"bytes": os.path.getsize(sp) if os.path.exists(sp) else 0, "result": str(res)[:400]}
            except Exception as ex:
                r["step_ap242"] = f"{type(ex).__name__}: {ex}"
            r["drawing"] = drawing(doc, body, views, scale, number, name)
            doc.save()
        except Exception as ex:
            r["exception"] = f"{type(ex).__name__}: {ex}"
            r["trace"] = traceback.format_exc()[-1500:]
        out[name] = r
        log("PMI", name, r.get("pmi"), r.get("exception", ""))
    return out


# ------------------------------------------------------------------ DFM
DFM_PARTS = [  # part, process, material, build / pull direction (part coordinates)
    ("ES_HD_102_FeederFrame", "FDM 3D Printing", "PETG", (0, 0, 1)),
    ("ES_HD_103_XCarriage", "FDM 3D Printing", "PETG", (0, 1, 0)),
    ("ES_HD_104_XMotorSupport", "FDM 3D Printing", "PETG", (0, 1, 0)),
    ("ES_HD_105_XBearingHolderL", "FDM 3D Printing", "PETG", (0, 0, 1)),
    ("ES_HD_107_WaterNozzle", "FDM 3D Printing", "PLA", (0, 1, 0)),
    ("ES_YA_201_YBearingHolder", "FDM 3D Printing", "PETG", (0, 0, 1)),
    ("ES_YA_203_YBearingMotorHolder", "FDM 3D Printing", "PETG", (0, 0, 1)),
    ("ES_TK_402_NutTrapCoupon", "FDM 3D Printing", "PLA", (0, 0, 1)),   # one cell of the fixture plate (121 cells: too slow)
    ("ES_TK_403_CornerBrace", "FDM 3D Printing", "PLA", (0, 0, 1)),
    ("ES_YA_204_YBearingMotorHolderAlu", "CNC Profile Cutting", "Aluminium 6082", (0, 0, 1)),
    ("ES_HD_101_SteelFrame", "CNC Profile Cutting", "Steel S235 (laser)", (0, 0, 1)),
    ("ES_HD_108_WireGuide", "CNC Profile Cutting", "Default", (0, 0, 1)),
]
DFM_SKIPPED = {"ES_EB_501_FrontPanel": "not analysed: the engraved lettering gives the solid thousands of faces and the "
               "DFM add-on's wall/overhang analysis ran for more than 35 min without finishing (2026-11-15)"}


def step_dfm():
    import shutil
    from OCP.gp import gp_Dir
    udir = os.path.join(App.getUserAppDataDir(), "dfm", "processes")
    os.makedirs(udir, exist_ok=True)
    for f in os.listdir(os.path.join(ROOT, "dfm")):
        if f.endswith(".yaml"):
            shutil.copy(os.path.join(ROOT, "dfm", f), os.path.join(udir, f))     # Process Library: user processes
    from freecad.DFM.core.registries.process_registry import ProcessRegistry
    from freecad.DFM.app.analysis_runner import AnalysisRunner
    reg = ProcessRegistry.get_instance()
    reg.discover_processes()
    out = {"processes": sorted(p.name for p in getattr(reg, "processes", {}).values())
           if isinstance(getattr(reg, "processes", None), dict) else str(getattr(reg, "processes", ""))[:300]}
    rows = []
    for name, proc, mat, pull in DFM_PARTS:
        r = {"part": name, "process": proc, "material": mat}
        try:
            doc, body = open_part(name)
            t0 = time.time()
            kw = {"PULL_DIRECTION": gp_Dir(*pull), "PRINT_ORIENTATION": gp_Dir(*pull)}
            res = AnalysisRunner().run_analysis(proc, mat, body.Shape, **kw)
            r["seconds"] = round(time.time() - t0, 1)
            summary = {}
            for c in res:
                key = f"{c.rule_id.name}:{c.severity.name}"
                summary[key] = summary.get(key, 0) + 1
            r["findings"] = summary
            r["examples"] = [{"rule": c.rule_id.name, "severity": c.severity.name, "value": round(c.value, 3)
                              if isinstance(c.value, float) else c.value, "limit": c.limit,
                              "where": [str(g) for g in c.refs[:4]], "msg": c.message[:160]}
                             for c in res if c.severity.name in ("ERROR", "WARNING")][:6]
        except Exception as ex:
            r["exception"] = f"{type(ex).__name__}: {ex}"
            r["trace"] = traceback.format_exc()[-1200:]
        rows.append(r)
        log("DFM", name, r.get("findings"), r.get("exception", ""))
    rows += [{"part": n, "skipped": why} for n, why in DFM_SKIPPED.items()]
    with open(os.path.join(ROOT, "verification", "dfm_results.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1, default=str)
    out["parts"] = rows
    return out


# ------------------------------------------------------------------ PLM with Strata
RELEASES = [("ES_YA_204_YBearingMotorHolderAlu", "ES-YA-204", "Y bearing + motor holder, 6 mm aluminium"),
            ("ES_YA_201_YBearingHolder", "ES-YA-201", "Y rear bearing holder (printed)"),
            ("ES_HD_105_XBearingHolderL", "ES-HD-105", "X bearing holder left (printed)"),
            ("ES_HD_107_WaterNozzle", "ES-HD-107", "Water nozzle (printed)"),
            ("ES_HD_108_WireGuide", "ES-HD-108", "Lower wire guide (brass)"),
            ("ES_HD_101_SteelFrame", "ES-HD-101", "Wire feeder steel frame (sheet metal)")]


def publish_release(project, rel, out_root):
    import tempfile
    from nxstyle import package, package_ui
    meta = package_ui.release_meta(rel)
    tmp = tempfile.mkdtemp(prefix="es-pkg-")
    released = project.export_document(rel.sha, rel.document, tmp)
    name = os.path.splitext(os.path.basename(rel.document))[0]
    doc, body = open_part(name)
    folder, m, z = package_ui.publish(doc, out_root, meta, None, released, True)
    problems = package.verify(folder)
    files = [e["path"] for e in m.get("files", [])]
    return {"package": os.path.relpath(folder, ROOT), "zip": os.path.relpath(z, ROOT) if z else None, "files": len(files),
            "verify": problems or "all files match", "step_pmi": m.get("package", {}).get("step_pmi", ""),
            "state": meta["state"], "revision": meta["revision"]}


def stamp(doc, revision, state="Released"):
    """Write the revision being released onto the part's drawing sheets (title block revision, status, issue
    date) BEFORE Strata records the version, so the released copy, and every package made from it, states its
    own revision. Then export the working drawing (drawings/) from the stamped sheet."""
    import datetime
    import TechDraw
    import TechDrawGui
    pages = [o for o in doc.Objects if o.TypeId == "TechDraw::DrawPage"]
    for page in pages:
        texts = dict(page.Template.EditableTexts)
        for field, value in (("revision_index", revision), ("document_status", state),
                             ("date_of_issue", datetime.date.today().isoformat())):
            if field in texts:
                texts[field] = value
        page.Template.EditableTexts = texts
    doc.recompute()
    for page in pages:
        try:
            page.ViewObject.doubleClicked()
        except Exception:
            pass
        pump(2000)
        TechDrawGui.exportPageAsPdf(page, os.path.join(ROOT, "drawings", f"{doc.Name}.pdf"))
        TechDraw.writeDXFPage(page, os.path.join(ROOT, "drawings", f"{doc.Name}.dxf"))
    doc.save()
    return {"pages": len(pages), "revision": revision, "state": state}


def concave_corners(shape, z=3.0, limit=150.0):
    """Sharp concave corners of a plate's outline: at each vertex of the section at z, the share of a 0.02 mm
    circle that lies outside the part, as an angle. A straight or tangent join leaves 180 deg, a sharp inside
    corner less (a right-angle inside corner 90). Returns [(x, y, empty-side angle)] below limit."""
    import Part
    wires = shape.slice(V(0, 0, 1), z)
    face = Part.makeFace(wires, "Part::FaceMakerBullseye")
    out = []
    seen = set()
    rr = 0.05
    for vx in face.Vertexes:
        p = vx.Point
        key = (round(p.x, 3), round(p.y, 3))
        if key in seen:
            continue
        seen.add(key)
        disc = Part.Face(Part.Wire(Part.makeCircle(rr, V(p.x, p.y, p.z), V(0, 0, 1))))
        inside = face.common(disc).Area / disc.Area          # share of a small disc at the vertex inside the part
        ang = 360.0 * (1.0 - inside)                          # the empty side as an angle
        if 1.0 < ang < limit:
            out.append((round(p.x, 3), round(p.y, 3), round(ang, 1)))
    return out


def corner_finder_control():
    """Positive control: an L-shaped plate has exactly one 90 deg inside corner, at (10, 10)."""
    import Part
    pts = [V(0, 0, 0), V(20, 0, 0), V(20, 10, 0), V(10, 10, 0), V(10, 20, 0), V(0, 20, 0), V(0, 0, 0)]
    plate = Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, 6))
    found = concave_corners(plate)
    ok = len(found) == 1 and abs(found[0][0] - 10) < 1e-3 and abs(found[0][1] - 10) < 1e-3 and abs(found[0][2] - 90) < 2
    return {"found": found, "ok": ok}


def eco_reexport(doc, name):
    """After a change: the flat pattern's cutting outline and the drawing (PDF, DXF) written again from the
    recomputed model, so the new revision's files match it."""
    import Part
    import importDXF
    import TechDraw
    import TechDrawGui
    res = {}
    unf = next((o for o in doc.Objects if "KFactor" in o.PropertiesList and getattr(o, "Shape", None)
                and not o.Shape.isNull()), None)
    outline = doc.getObject(f"{name}_FlatOutline")
    if unf is not None and outline is not None:
        face = max(unf.Shape.Faces, key=lambda f: f.Area)
        outline.Shape = Part.Compound(face.Wires)
        doc.recompute()
        path = os.path.join(ROOT, "flat", f"{name}_flat.dxf")
        importDXF.export([outline], path)
        bb = unf.Shape.BoundBox
        res["flat_dxf"] = {"bytes": os.path.getsize(path), "flat_bbox": [round(bb.XLength, 3), round(bb.YLength, 3)]}
    else:
        res["flat_dxf"] = f"not found (unfold {unf}, outline {outline})"
    page = next((o for o in doc.Objects if o.TypeId == "TechDraw::DrawPage"), None)
    if page is not None:
        try:
            page.ViewObject.doubleClicked()
        except Exception:
            pass
        pump(2500)
        pdf = os.path.join(ROOT, "drawings", f"{name}.pdf")
        TechDrawGui.exportPageAsPdf(page, pdf)
        TechDraw.writeDXFPage(page, os.path.join(ROOT, "drawings", f"{name}.dxf"))
        res["drawing_pdf"] = os.path.getsize(pdf)
    return res


def step_plm():
    from strata.project import Project
    out = {}
    proj = Project.locate(os.path.join(ROOT, "params", "EnderSpark_Params.FCStd")) or \
        Project.create(ROOT, "EnderSpark-NX build", "noreply@example.invalid")
    out["project"] = proj.root
    if not any(v.name == "V1" for v in proj.versions()):
        # the drawings state rev A, Released, in the copy V1 records (and so in every rev A package)
        out["stamped_A"] = {n: stamp(open_part(n)[0], "A") for n, _, _ in RELEASES}
    proj.record()
    v1 = next((v for v in proj.versions() if v.name == "V1"), None) or \
        proj.create_version("V1", "Parametric rebuild of EnderSpark (CERN-OHL-S-v2), verified against the upstream STEP")
    rels = {(r.part_number, r.revision): r for r in proj.releases()}
    pk = os.path.join(ROOT, "packages")
    out["releases_A"] = []
    for doc_name, pn, desc in RELEASES:
        rel = rels.get((pn, "A")) or proj.release(v1, proj.rel(part_path(doc_name)), pn, description=desc)
        r = {"part_number": pn, "revision": rel.revision, "state": rel.state}
        try:
            r.update(publish_release(proj, rel, pk))
        except Exception as ex:
            r["publish_error"] = f"{type(ex).__name__}: {ex}"
            r["trace"] = traceback.format_exc()[-800:]
        out["releases_A"].append(r)
        log("release", pn, r.get("revision"), r.get("verify"), r.get("publish_error", ""))
    # ECO-001: the aluminium holder's bearing sits 0.5 mm above the rear holder's (34.5 vs 34.0 over the same
    # screw row), tilting the Y lead screw; move it to 34.0 in the master sheet
    m = B.open_master()
    sheet = m.getObject("Params")
    cell = next(c for c in sheet.getUsedCells() if sheet.getAlias(c) == "yal_by")
    before = sheet.get(cell)
    sheet.set(cell, "=34 mm")
    m.recompute()
    m.save()
    doc, body = open_part("ES_YA_204_YBearingMotorHolderAlu")
    for o in doc.Objects:
        o.touch()
    doc.recompute()
    from nxstyle import pmi_ui
    pmi_ui.refresh_inherited(doc)
    doc.recompute()
    # gate: the changed part must still be one valid solid before a revision is released
    nsol = len(body.Shape.Solids)
    out["eco_check"] = {"solids": nsol, "valid": body.Shape.isValid(), "volume": round(body.Shape.Volume, 2)}
    if nsol != 1 or not body.Shape.isValid():
        raise RuntimeError(f"ECO-001: the holder recomputes to {nsol} solids (valid {body.Shape.isValid()}); not released")
    out["eco_outputs"] = eco_reexport(doc, "ES_YA_204_YBearingMotorHolderAlu")
    out["stamped_B"] = stamp(doc, "B")
    doc.save()
    bore = next(o for o in pmi_ui.all_pmi(doc) if o.PMIType == "Dimension" and getattr(o, "Fit", "") == "H7")
    out["eco"] = {"parameter": "yal_by", "before": str(before), "after": "34 mm", "bore_callout": bore.Callout,
                  "bore_valid": bore.Valid, "volume": round(body.Shape.Volume, 2)}
    proj.record()
    v2 = next((v for v in proj.versions() if v.name == "V2"), None) or \
        proj.create_version("V2", "ECO-001: Y holder bearing axis 34.5 -> 34.0 mm, in line with the rear holder")
    diff = proj.diff(v1.sha, v2.sha)
    out["compare_V1_V2"] = {k: str(v)[:300] for k, v in diff.items()}
    relB = rels.get(("ES-YA-204", "B")) or proj.release(v2, proj.rel(part_path("ES_YA_204_YBearingMotorHolderAlu")),
                                                         "ES-YA-204", description="ECO-001: bearing axis 34.0 mm")
    relA = next(r for r in proj.releases() if r.part_number == "ES-YA-204" and r.revision == "A")
    if relA.state != "Obsolete":
        proj.set_release_state(relA, "Obsolete", comment="Replaced by rev B (ECO-001)")
    relA = next(r for r in proj.releases() if r.part_number == "ES-YA-204" and r.revision == "A")
    out["rev_B"] = publish_release(proj, relB, pk)
    out["rev_A_reissued"] = publish_release(proj, relA, os.path.join(ROOT, "packages", "reissued"))
    out["register"] = [(r.part_number, r.revision, r.state, r.version) for r in proj.releases()]
    out["versions"] = [v.name for v in proj.versions()]
    return out


UPSTREAM_ALU = os.path.join(os.path.dirname(ROOT), "EnderSpark", "Parts", "Sheetmetal",
                            "y bearing +motor holder ender 3v2_alu.STEP")


def min_wall(shape, process="CNC Profile Cutting", material="Aluminium 6082"):
    """DFM add-on run on a shape: the thinnest wall/web it reports, and the error/warning counts."""
    from OCP.gp import gp_Dir
    from freecad.DFM.app.analysis_runner import AnalysisRunner
    from freecad.DFM.core.registries.process_registry import ProcessRegistry
    ProcessRegistry.get_instance().discover_processes()    # the user processes from dfm/ (copied by step dfm)
    res = AnalysisRunner().run_analysis(process, material, shape, PULL_DIRECTION=gp_Dir(0, 0, 1),
                                        PRINT_ORIENTATION=gp_Dir(0, 0, 1))
    walls = [c.value for c in res if c.rule_id.name == "MIN_WALL_THICKNESS" and isinstance(c.value, (int, float))]
    counts = {}
    for c in res:
        k = f"{c.rule_id.name}:{c.severity.name}"
        counts[k] = counts.get(k, 0) + 1
    return {"min_wall_mm": round(min(walls), 3) if walls else None, "findings": counts}


def step_dfm_compare():
    """The same DFM rules on upstream's STEP and on the rebuilt part (same coordinates: the rebuild matches the
    STEP's bounding box), so each finding is traced to upstream's design or to the rebuild."""
    import Part
    from OCP.gp import gp_Dir
    from freecad.DFM.app.analysis_runner import AnalysisRunner
    from freecad.DFM.core.registries.process_registry import ProcessRegistry
    ProcessRegistry.get_instance().discover_processes()
    up_root = os.path.join(os.path.dirname(ROOT), "EnderSpark")
    rows = []

    def run_on(shape, proc, mat, pull):
        res = AnalysisRunner().run_analysis(proc, mat, shape, PULL_DIRECTION=gp_Dir(*pull), PRINT_ORIENTATION=gp_Dir(*pull))
        counts, walls = {}, []
        for c in res:
            if c.severity.name in ("ERROR", "WARNING"):
                k = f"{c.rule_id.name}:{c.severity.name}"
                counts[k] = counts.get(k, 0) + 1
            if c.rule_id.name == "MIN_WALL_THICKNESS" and isinstance(c.value, (int, float)):
                walls.append(c.value)
        return {"findings": counts, "min_wall_mm": round(min(walls), 3) if walls else None}
    for name, proc, mat, pull in DFM_PARTS:
        r = {"part": name}
        try:
            with open(os.path.join(ROOT, "verification", name + ".json"), encoding="utf-8") as fh:
                ref = json.load(fh)["reference"]
            r["upstream"] = run_on(Part.read(os.path.join(up_root, *ref.split("/"))), proc, mat, pull)
            doc, body = open_part(name)
            r["rebuild"] = run_on(body.Shape, proc, mat, pull)
        except Exception as ex:
            r["exception"] = f"{type(ex).__name__}: {ex}"
        rows.append(r)
        log("DFM compare", name, r.get("upstream"), r.get("rebuild"), r.get("exception", ""))
    with open(os.path.join(ROOT, "verification", "dfm_compare.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)
    return rows


def step_corners():
    """Where the aluminium holder's remaining sharp internal corners are, against upstream's STEP."""
    import Part
    out = {"control": corner_finder_control()}
    if not out["control"]["ok"]:
        raise RuntimeError(f"corner finder failed its control: {out['control']}")
    doc, body = open_part("ES_YA_204_YBearingMotorHolderAlu")
    # DFM reports the turn (180 - empty side): its 69.07 was the jaw corner with ~111 deg empty; look up to 179
    out.update({"rebuild": concave_corners(body.Shape, limit=179.0),
                "upstream": concave_corners(Part.read(UPSTREAM_ALU), limit=179.0)})
    from OCP.gp import gp_Dir
    from freecad.DFM.app.analysis_runner import AnalysisRunner
    from freecad.DFM.core.registries.process_registry import ProcessRegistry
    ProcessRegistry.get_instance().discover_processes()
    res = AnalysisRunner().run_analysis("CNC Profile Cutting", "Aluminium 6082", body.Shape,
                                        PULL_DIRECTION=gp_Dir(0, 0, 1), PRINT_ORIENTATION=gp_Dir(0, 0, 1))
    out["dfm"] = [{k: str(v)[:200] for k, v in vars(c).items()} for c in res if c.severity.name == "ERROR"]
    log("corners", out["rebuild"], "upstream", out["upstream"])
    return out


def step_eco002():
    """ECO-002 on ES-YA-204: the 'ClampRelief' pocket removed a Ø10 disc at (12.39, 38.29); upstream's r5 there is a
    convex rounding of the lobe (material inside it), so the pocket cut a notch into the bearing ring and left a
    0.20 mm web (DFM: MIN_WALL_THICKNESS error). The same DFM check on upstream's STEP separates the cause."""
    import Part
    from strata.project import Project
    from nxstyle import pmi_ui
    name = "ES_YA_204_YBearingMotorHolderAlu"
    out = {}
    up = Part.read(UPSTREAM_ALU)
    out["dfm_upstream"] = min_wall(up)
    B.open_master()
    doc, body = open_part(name)
    out["dfm_before"] = min_wall(body.Shape)
    if not out["dfm_before"]["findings"].get("MIN_WALL_THICKNESS:ERROR"):
        out["skipped"] = "the released holder has no thin-web error: nothing to change"
        return out
    # rebuild from the corrected source (build_alu_holder: no relief pocket, r0.5 jaw round), at the current
    # master values (ECO-001's bearing axis), then its PMI and drawing as in step pmi
    vpath = os.path.join(ROOT, "verification", name + ".json")
    rev_a_check = open(vpath, encoding="utf-8").read()          # the upstream comparison stays the rev A one
    App.closeDocument(doc.Name)
    out["rebuild"] = {k: v for k, v in build_alu_holder().items() if k in ("volume", "volume_dev_pct", "solids", "pass")}
    os.replace(vpath, os.path.join(ROOT, "verification", name + "_revC.json"))
    with open(vpath, "w", encoding="utf-8") as fh:
        fh.write(rev_a_check)
    _, number, build, views, scale = next(p for p in PMI_PARTS if p[0] == name)
    doc, body, r = pmi_on(name, build)
    out["pmi"] = {"pmi": r["pmi"], "invalid": r["invalid"]}
    sp = os.path.join(ROOT, "export", "step_ap242", f"{name}.step")
    pmi_ui.export_step(doc, sp)
    out["drawing"] = drawing(doc, body, views, scale, number, name)
    doc.save()
    nsol = len(body.Shape.Solids)
    out["check"] = {"solids": nsol, "valid": body.Shape.isValid(), "volume": round(body.Shape.Volume, 2),
                    "errors": [f"{o.Name}: {o.State}" for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]}
    if nsol != 1 or not body.Shape.isValid() or out["check"]["errors"]:
        raise RuntimeError(f"ECO-002: not one valid solid: {out['check']}")
    out["dfm_after"] = min_wall(body.Shape)
    # gate: upstream's STEP has no DFM findings on this part, so rev C may have no thin-web and no sharp-corner error
    left = {k: v for k, v in out["dfm_after"]["findings"].items()
            if k in ("MIN_WALL_THICKNESS:ERROR", "SHARP_INTERNAL_CORNERS:ERROR")}
    if left:
        raise RuntimeError(f"ECO-002: DFM errors remain: {left}")
    # still the upstream part (shape comparison as at the rebuild; the bearing axis differs by ECO-001's 0.5 mm)
    with open(os.path.join(B.REF, "y_bearing_pmotor_holder_ender_3v2_alu.json"), encoding="utf-8") as fh:
        ref = json.load(fh)
    out["volume_vs_upstream_pct"] = round(100 * (body.Shape.Volume - ref["volume"]) / ref["volume"], 2)
    out["pmi_invalid"] = [o.Label for o in pmi_ui.all_pmi(doc) if not o.Valid]
    # sharp concave corners left in the outline, with upstream's STEP as the control
    out["corners_rebuild"] = concave_corners(body.Shape)
    out["corners_upstream"] = concave_corners(up)
    proj = Project.locate(os.path.join(ROOT, "params", "EnderSpark_Params.FCStd"))
    revs = sorted(r.revision for r in proj.releases() if r.part_number == "ES-YA-204")
    out["stamped"] = stamp(doc, chr(ord(revs[-1]) + 1))
    proj.record()
    v2 = next(v for v in proj.versions() if v.name == "V2")
    v3 = next((v for v in proj.versions() if v.name == "V3"), None) or \
        proj.create_version("V3", "ECO-002: Y holder clamp relief removed (0.20 mm web, DFM error)")
    out["compare_V2_V3"] = {k: str(v)[:300] for k, v in proj.diff(v2.sha, v3.sha).items() if "packages" not in k}
    rels = {(r.part_number, r.revision): r for r in proj.releases()}
    relC = rels.get(("ES-YA-204", "C")) or proj.release(v3, proj.rel(part_path(name)), "ES-YA-204",
                                                         description="ECO-002: clamp relief removed")
    relB = rels[("ES-YA-204", "B")]
    if relB.state != "Obsolete":
        proj.set_release_state(relB, "Obsolete", comment="Replaced by rev C (ECO-002)")
    out["rev_C"] = publish_release(proj, relC, os.path.join(ROOT, "packages"))
    relB = next(r for r in proj.releases() if r.part_number == "ES-YA-204" and r.revision == "B")
    out["rev_B_reissued"] = publish_release(proj, relB, os.path.join(ROOT, "packages", "reissued"))
    out["register"] = [(r.part_number, r.revision, r.state, r.version) for r in proj.releases()]
    out["versions"] = [v.name for v in proj.versions()]
    log("ECO-002", out["dfm_upstream"], out["dfm_before"], out["dfm_after"], out["check"])
    return out


# ------------------------------------------------------------------ STEP exports
def scene_size(doc):
    """Bounding box of what the 3D view actually draws (Coin scene graph), in mm: a check on the display,
    independent of the model shapes that clearance and claims read through the links."""
    from pivy import coin
    v = Gui.getDocument(doc.Name).ActiveView
    act = coin.SoGetBoundingBoxAction(v.getViewer().getSoRenderManager().getViewportRegion())
    act.apply(v.getSceneGraph())
    box = act.getBoundingBox()
    if box.isEmpty():
        return None
    lo, hi = box.getMin().getValue(), box.getMax().getValue()
    return [round(hi[i] - lo[i], 1) for i in range(3)]


# colours by part, after upstream's photos (V1, V2, CAD.jpg) and the materials: (r, g, b[, transparency %])
PRINT_BLACK, PRINT_BLUE, PRINT_GREEN = (0.13, 0.13, 0.14), (0.12, 0.45, 0.85), (0.22, 0.58, 0.36)
COLOURS = {
    "ES_HD_101": (0.74, 0.07, 0.09),        # steel frame, red powder coat
    "ES_HD_102": (0.80, 0.44, 0.23),        # feeder frame, copper
    "ES_HD_103": PRINT_BLACK, "ES_HD_107": PRINT_BLACK,
    "ES_HD_104": PRINT_BLUE, "ES_HD_105": PRINT_BLUE, "ES_HD_106": PRINT_BLUE, "ES_HD_109": PRINT_BLUE,
    "ES_HD_108": (0.86, 0.66, 0.26),        # brass
    "ES_YA_201": PRINT_BLUE, "ES_YA_202": PRINT_BLUE, "ES_YA_203": PRINT_BLUE,
    "ES_YA_204": (0.80, 0.82, 0.85),        # aluminium plate
    "ES_TK_401": PRINT_GREEN, "ES_TK_402": PRINT_GREEN, "ES_TK_403": PRINT_GREEN, "ES_TK_404": PRINT_GREEN,
    "ES_TK_405": PRINT_GREEN,
    "ES_TK_410": (0.62, 0.82, 0.96, 65),    # cast acrylic, transparent
    "ES_EB_501": PRINT_BLACK, "ES_EB_502": (0.96, 0.96, 0.96), "ES_EB_503": PRINT_BLACK,
    "ES_PP_901": (0.93, 0.90, 0.82),        # POM nut
    "ES_PP_902": (0.62, 0.64, 0.68), "ES_PP_903": (0.62, 0.64, 0.68),     # MGN12 steel
    "ES_PP_904": (0.16, 0.16, 0.17),        # NEMA 17
    "ES_PP_905": (0.76, 0.77, 0.79), "ES_PP_906": (0.76, 0.77, 0.79),     # stainless lead screws
    "ES_PP_907": (0.56, 0.58, 0.61), "ES_PP_908": (0.56, 0.58, 0.61), "ES_PP_909": (0.22, 0.22, 0.24),
    "ES_PP_910": (0.82, 0.82, 0.84), "ES_PP_911": (0.82, 0.82, 0.84),
    "ES_FR_921": (0.20, 0.20, 0.22), "ES_FR_922": (0.20, 0.20, 0.22), "ES_FR_923": (0.20, 0.20, 0.22),
    "ES_FR_924": (0.20, 0.20, 0.22), "ES_FR_925": (0.20, 0.20, 0.22),   # black anodised extrusions
    "ES_FR_926": (0.72, 0.74, 0.78),        # Y carriage (aluminium)
}


def colour(doc):
    """Give the part document's solids its colour (and transparency) from COLOURS."""
    c = COLOURS.get(doc.Name[:9])
    if c is None:
        return None
    rgb, tr = c[:3], (c[3] if len(c) > 3 else 0)
    for o in doc.Objects:
        vo = getattr(o, "ViewObject", None)
        if vo is None or not hasattr(o, "Shape") or o.TypeId.startswith("Sketcher"):
            continue
        if "ShapeAppearance" in vo.PropertiesList:          # FreeCAD 1.x: the colour is a material
            m = App.Material()
            m.DiffuseColor = rgb
            m.AmbientColor = tuple(0.3 * v for v in rgb)
            m.Transparency = tr / 100.0
            vo.ShapeAppearance = m
        elif "ShapeColor" in vo.PropertiesList:
            vo.ShapeColor = rgb
        if "Transparency" in vo.PropertiesList:
            vo.Transparency = tr
    return c


README_SHOTS = [   # document, image name, view, width x height
    ("assy/ES_AS_000_Machine.FCStd", "hero_machine", "iso", (2000, 1500)),
    ("assy/ES_AS_100_Head.FCStd", "head_front", "top", (1600, 1400)),
    ("assy/ES_AS_100_Head.FCStd", "head_iso", "iso", (1600, 1200)),
    ("assy/ES_AS_200_YAxis.FCStd", "yaxis", "iso", (1600, 1200)),
    ("assy/ES_AS_300_XDrive.FCStd", "xdrive", "iso", (1600, 1200)),
    ("assy/ES_AS_400_Tank.FCStd", "tank", "iso", (1600, 1200)),
    ("assy/ES_AS_500_EBox.FCStd", "ebox", "iso", (1200, 1200)),
    ("parts/head/ES_HD_101_SteelFrame.FCStd", "part_steel_frame", "iso", (1400, 1100)),
    ("parts/head/ES_HD_102_FeederFrame.FCStd", "part_feeder_frame", "iso", (1400, 1100)),
    ("parts/head/ES_HD_107_WaterNozzle.FCStd", "part_water_nozzle", "iso", (1100, 1100)),
    ("parts/head/ES_HD_108_WireGuide.FCStd", "part_wire_guide", "iso", (1100, 1100)),
    ("parts/yaxis/ES_YA_204_YBearingMotorHolderAlu.FCStd", "part_alu_holder", "iso", (1400, 1100)),
    ("parts/yaxis/ES_YA_201_YBearingHolder.FCStd", "part_y_holder", "iso", (1100, 1100)),
    ("parts/tank/ES_TK_401_FixturePlate.FCStd", "part_fixture_plate", "iso", (1400, 1100)),
]


def step_readme_shots():
    """Renders for the README (docs/img/readme): the machine, sub-assemblies and key parts, in colour, with the
    construction geometry (sketches, origins, PMI, drawings) hidden; tools/readme_images.py crops them."""
    out = {}
    d = os.path.join(ROOT, "docs", "img", "readme")
    os.makedirs(d, exist_ok=True)
    for rel, name, view, (w, h) in README_SHOTS:
        for n in list(App.listDocuments()):
            App.closeDocument(n)
        doc = App.openDocument(os.path.join(ROOT, *rel.split("/")))
        doc.recompute()
        gdoc = Gui.getDocument(doc.Name)
        for o in doc.Objects:                          # only the solids: no sketches, origins, PMI or claims
            vo = getattr(o, "ViewObject", None)
            if vo is None:
                continue
            if o.TypeId.startswith(("Sketcher", "App::Origin", "App::Line", "App::Plane")) or \
                    getattr(o, "PMIType", None) or "Pmi" in o.Name or "PMI" in o.Name:
                vo.Visibility = False
        pump(1500)
        # a part with a drawing opens on its sheet: take its 3D view instead
        views = gdoc.mdiViewsOfType("Gui::View3DInventor")
        if not views:
            gdoc.createView("Gui::View3DInventor")
            pump(500)
            views = gdoc.mdiViewsOfType("Gui::View3DInventor")
        v = views[0]
        try:
            gdoc.setActiveView(v)
        except Exception:
            pass
        {"iso": v.viewIsometric, "top": v.viewTop, "front": v.viewFront}[view]()
        v.fitAll()
        pump(500)
        path = os.path.join(d, name + ".png")
        v.saveImage(path, w, h, "White")
        out[name] = os.path.getsize(path) if os.path.exists(path) else 0
        log("readme shot", name, out[name])
    for n in list(App.listDocuments()):
        App.closeDocument(n)
    return out


def step_display():
    """Part documents saved by the headless build have no GuiDocument.xml; opened through the assembly links,
    their bodies drew nothing (only the GUI-built tank showed). Open and save each part in the GUI so it carries
    its display state, then reopen the machine and measure what the view draws."""
    out = {"parts": {}}
    # control: what the machine draws before the fix (expected: only the tank, about 244 x 244 x 100)
    doc = App.openDocument(os.path.join(ROOT, "assy", "ES_AS_000_Machine.FCStd"))
    doc.recompute()
    pump(1500)
    out["before"] = {"scene_mm": scene_size(doc)}
    log("display before", out["before"])
    for name in [n for n in App.listDocuments()]:
        App.closeDocument(name)
    for root, _, files in os.walk(os.path.join(ROOT, "parts")):
        for f in sorted(files):
            if not f.endswith(".FCStd"):
                continue
            path = os.path.join(root, f)
            import zipfile
            with zipfile.ZipFile(path) as z:
                had = "GuiDocument.xml" in z.namelist()
            doc = App.openDocument(path)
            doc.recompute()
            for body in [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]:
                body.ViewObject.Visibility = True
                if body.Tip is not None:
                    body.Tip.ViewObject.Visibility = True
            colour(doc)
            doc.save()
            with zipfile.ZipFile(path) as z:
                now = "GuiDocument.xml" in z.namelist()
            out["parts"][f[:-6]] = {"gui_before": had, "gui_after": now}
            App.closeDocument(doc.Name)
    for name in [n for n in App.listDocuments()]:
        App.closeDocument(name)
    import layout as L
    for asm in ("ES_AS_000_Machine",) + tuple(s[0] for s in L.SUBASSEMBLIES):
        doc = App.openDocument(os.path.join(ROOT, "assy", asm + ".FCStd"))
        doc.recompute()
        pump(1500)
        shot(f"{asm}.png", doc)
        # joint markers must come back hidden from the saved file (counted over every open document, so the
        # sub-assemblies' joints that show through the machine's links count too)
        shown = [f"{d.Name}:{o.Name}" for d in App.listDocuments().values() for o in d.Objects
                 if (o.TypeId == "Assembly::JointGroup" or hasattr(o, "ObjectToGround"))
                 and getattr(o, "ViewObject", None) is not None and o.ViewObject.Visibility]
        out[asm] = {"scene_mm": scene_size(doc), "joint_markers_shown": shown}
        log("display", asm, out[asm])
        for name in [n for n in App.listDocuments()]:
            App.closeDocument(name)
    return out


def step_exports():
    import Import
    out = {}
    d = os.path.join(ROOT, "export", "step")
    os.makedirs(d, exist_ok=True)
    for root, _, files in os.walk(os.path.join(ROOT, "parts")):
        for f in sorted(files):
            if not f.endswith(".FCStd") or f.endswith("_Flat.FCStd"):
                continue
            name = f[:-6]
            try:
                doc = App.openDocument(os.path.join(root, f))
                doc.recompute()
                objs = [o for o in doc.Objects if o.TypeId == "PartDesign::Body"] or \
                    [o for o in doc.Objects if o.Name.endswith("_tab")]
                path = os.path.join(d, name + ".step")
                Import.export(objs, path)
                out[name] = os.path.getsize(path)
            except Exception as ex:
                out[name] = f"{type(ex).__name__}: {ex}"
    for name in ("ES_AS_000_Machine", "ES_AS_001_MachineComponents"):
        try:
            doc = App.openDocument(os.path.join(ROOT, "assy", name + ".FCStd"))
            doc.recompute()
            asm = [o for o in doc.Objects if o.TypeId == "Assembly::AssemblyObject"]
            path = os.path.join(d, name + ".step")
            Import.export(asm, path)
            out[name] = os.path.getsize(path)
        except Exception as ex:
            out[name] = f"{type(ex).__name__}: {ex}"
    return out


STEPS = {"sheetmetal": step_sheetmetal, "tank": step_tank, "assemblies": step_assemblies, "pmi": step_pmi,
         "dfm": step_dfm, "plm": step_plm, "exports": step_exports, "display": step_display,
         "eco002": step_eco002, "dfm_compare": step_dfm_compare, "corners": step_corners,
         "readme_shots": step_readme_shots}


def standard_unit_schema():
    """Back to FreeCAD's Standard schema (index 0). An earlier run set MmMin in this profile to get mm tolerances on
    the drawings; it did not help (TechDraw formats deviations itself) and NX-Style 4068f75 writes them as mm text."""
    try:
        App.Units.setSchema(0)
        App.ParamGet("User parameter:BaseApp/Preferences/Units").SetInt("UserSchema", 0)
        log("unit schema", list(App.Units.listSchemas())[0])
    except Exception as ex:
        log("unit schema", "could not set", ex)


def formed_part_not_flat_pattern():
    """Workaround until NX-Style's fix/package-formed-part-not-flat-pattern merges: package_ui.solids() counts a
    Body used by a SheetMetal Unfold as consumed, so the package STEP, AP242 export and mass properties got the
    flat pattern. Here the Unfold is replaced by the formed Body it unfolds."""
    from nxstyle import package_ui
    if getattr(package_ui.solids, "_es_formed", False):
        return
    orig = package_ui.solids

    def solids(doc):
        out = orig(doc)
        if any(o.isDerivedFrom("Assembly::AssemblyObject") for o in out):
            return out
        unfolds = [o for o in out if "KFactor" in o.PropertiesList]
        if not unfolds:
            return out
        bodies = [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]
        return bodies + [o for o in out if o not in unfolds and o not in bodies]
    solids._es_formed = True
    package_ui.solids = solids


def run():
    from PySide import QtWidgets
    t0 = time.time()
    while time.time() - t0 < 30 and "nxstyle" not in sys.modules:
        pump(200)
    pump(1500)
    standard_unit_schema()
    formed_part_not_flat_pattern()
    steps = [s for s in os.environ.get("ES_STEPS", "").split(",") if s]
    for name in steps:
        res = {"step": name}
        try:
            res["result"] = STEPS[name]()
            res["ok"] = True
        except Exception as ex:
            res["ok"] = False
            res["exception"] = f"{type(ex).__name__}: {ex}"
            res["trace"] = traceback.format_exc()
        with open(os.path.join(ROOT, "verification", f"gui_{name}.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
        log("STEP", name, res.get("ok"), res.get("exception", ""))


def quit_cleanly():
    for dn in list(App.listDocuments()):
        try:
            App.closeDocument(dn)
        except Exception:
            pass
    Gui.getMainWindow().close()


try:
    run()
finally:
    from PySide import QtCore
    QtCore.QTimer.singleShot(500, quit_cleanly)
