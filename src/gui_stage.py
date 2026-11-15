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
    # ---- aluminium Y bearing + motor holder: 6 mm 6082 plate, CNC cut, flexure clamps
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
    # bearing clamp tongue (left of the lobe) and its relief, then the flexure slits
    s = B.sketch(body, B.XY, "TongueSketch")
    tx = B.val("yal_tongue_x")
    B.polygon(s, [(0, 19.908), (tx, 25.321), (tx, 37.411), (6.891, 37.411), (7.391, 38.288), (12.0, 36.0), (10.0, 30.0),
                  (2.0, 22.0)])
    tongue = B.pad(body, s, (B.val("yal_t"), x("yal_t")), "ClampTongue")
    s = B.sketch(body, B.XY, "ReliefSketch")
    B.circle(s, 12.391, 38.288, (2 * B.val("yal_notch_r"), f"2 * {x('yal_notch_r')}"))
    B.pocket(body, s, None, "ClampRelief", through=True, midplane=True)
    s = B.sketch(body, B.XY, "SlitSketch")
    sw = B.val("yal_slit")
    cw = B.val("yal_clamp_slit")
    B.rect(s, (53.0, None), (-0.285, None), (8.3, None), (sw, x("yal_slit")))                      # window -> motor bore
    B.rect(s, (74.835, None), (-20.5, None), (sw, x("yal_slit")), (6.8, None))                    # motor bore -> edge
    B.rect(s, (-0.5, None), (-10.0, None), (8.5, None), (sw, x("yal_slit")))                      # screw -> edge
    B.rect(s, (-0.5, None), (10.0, None), (8.5, None), (sw, x("yal_slit")))
    B.rect(s, (1.0, None), (34.5, None), (10.0, None), (cw, x("yal_clamp_slit")))                 # bearing clamp
    for (ax, ay), (bx, by) in (((64.80, -10.33), (61.02, -14.10)), ((86.61, -8.79), (88.60, -10.29)),
                               ((85.28, 10.16), (88.96, 13.84)), ((65.77, 11.05), (63.57, 13.69))):
        d = V(bx - ax, by - ay, 0)
        L = d.Length
        d.normalize()
        nrm = V(-d.y, d.x, 0) * (sw / 2)
        e = d * 0.6
        B.polygon(s, [(ax - e.x + nrm.x, ay - e.y + nrm.y), (bx + e.x + nrm.x, by + e.y + nrm.y),
                      (bx + e.x - nrm.x, by + e.y - nrm.y), (ax - e.x - nrm.x, ay - e.y - nrm.y)])
    slits = B.pocket(body, s, None, "FlexureSlits", through=True, midplane=True)
    slits_name = slits.Name
    r = B.finish(doc, body, "y_bearing_pmotor_holder_ender_3v2_alu.json", tol_vol=0.03,
                 note="SheetMetal base wall + clamp tongue + slits; slit-end radii r0.5 and the tongue's r2/r5 blends "
                      "simplified")
    doc = App.getDocument("ES_YA_204_YBearingMotorHolderAlu")
    r.update(flat_pattern_dxf(doc, doc.getObject(slits_name), "ES_YA_204_YBearingMotorHolderAlu"))
    doc.save()
    shot("ES_YA_204_YBearingMotorHolderAlu.png", doc)
    out["alu_holder"] = r
    return out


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
    for j in joints:                        # several tabs along each 240 mm edge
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


STEPS = {"sheetmetal": step_sheetmetal, "tank": step_tank}


def run():
    from PySide import QtWidgets
    t0 = time.time()
    while time.time() - t0 < 30 and "nxstyle" not in sys.modules:
        pump(200)
    pump(1500)
    for name in [s for s in os.environ.get("ES_STEPS", "").split(",") if s]:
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
