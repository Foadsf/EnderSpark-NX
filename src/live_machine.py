# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The EnderSpark-NX machine as a virtual twin: assy/ES_AS_002_LiveMachine.FCStd and live/enderspark.fmu.

    python tools/fcrun.py nx --gb 6 --timeout 1500 src/live_machine.py

Every component stands where src/layout.py puts it and is joined as src/joints.py says. The two slides get the free
travel that tools/interfaces.py measured, and a stepper motor with upstream's drive: 1:3 belt, T8 screw with 2 mm lead.
Needs NX-Style with Motion > Machine, and JModelica (Motion > Install JModelica). Writes verification/live_machine.json.

Not modelled as moving: the lead screws, their pulleys and the ceramic bearings turn in the real machine. Here they
stand still, and the inertia of screw and pulleys is added to that of the motor."""
import json
import math
import os
import sys
import time
import traceback

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
if not App.GuiUp:                              # without the window nobody has loaded NX-Style: NXSTYLE_DIR as in fcrun.py
    sys.path.append(os.path.join(os.environ.get("NXSTYLE_DIR") or os.path.join(os.path.dirname(ROOT), "freecad-nxstyle"),
                                 "NXStyle"))
import contour  # noqa: E402
import joints as J  # noqa: E402
import layout as L  # noqa: E402

V, R, P = App.Vector, App.Rotation, App.Placement
BEGIN = time.time()
NAME, FMU = "ES_AS_002_LiveMachine", os.path.join(ROOT, "live", "enderspark.fmu")

# ---- the drives. Published by upstream: belt 1:3 and screw lead (README), 16 microsteps, 500 mm/s2 and the homing speed
# of 50 mm/s (Firmware/Ender3V2/Configuration*.h). ASSUMED, because upstream does not say: everything marked so.
RATIO, LEAD, MICROSTEPS, STEPS = 3.0, 2.0, 16, 200
STEPS_PER_MM = STEPS * MICROSTEPS * RATIO / LEAD                    # 4800
FASTEST, ACCELERATION = 50.0, 500.0                                 # mm/s, mm/s2: the most the driver is asked for
HOLDING = 0.20            # N m, ASSUMED: a 0.4 N m NEMA 17 of 40 mm at about half of its rated current
HALF_TORQUE = 2500.0      # full steps/s at which half of it is left, ASSUMED for 24 V
ROTOR = 62.0              # g cm2: rotor 54 (ASSUMED, usual for 40 mm), pulley 20T 2, screw and pulley 60T 52 / 3^2
DAMPING = 0.05            # ASSUMED
DRAG = 30.0               # N on each slide from guide and preloaded nut, ASSUMED

# free travel from the drawn position, measured on the solids (verification/assembly_check.txt)
TRAVEL = {"X": (-51.9, 60.3), "Y": (-90.0, 70.0)}

# kg/m3 for components whose document gives no density; kg for purchased ones that are solid blocks in the model
DENSITY = {"ES_TK_410": 1190.0, "ES_FR_926": 2700.0, "ES_PP_901": 1410.0, "ES_PP_909": 5000.0}
MASS = {"ES_PP_904": 0.280, "ES_PP_903": 0.054}                     # NEMA 17 of 40 mm, MGN12H block: catalogue values

WATER_DEPTH = 50.0                                                  # mm; makes the tank about the 4 kg upstream gives
WIRE = V(50.5, -33.5, 0)                                            # where the wire runs, from the lower ceramic bearing
PLATE_Z, PLATE_T = 165.0, 6.0


def log(text):
    """Progress, with the seconds since the start, for a run on a hidden desktop."""
    if os.environ.get("ES_LOG"):
        with open(os.environ["ES_LOG"], "a", encoding="utf-8") as f:
            f.write(f"{time.time() - BEGIN:7.1f} {text}\n")


def find(name):
    for root, _dirs, files in os.walk(os.path.join(ROOT, "parts")):
        if name + ".FCStd" in files:
            return os.path.join(root, name + ".FCStd")
    raise FileNotFoundError(name)


def targets(name):
    """What a component links to: the part's Body, or the tank's joined panels (as in gui_stage.py)."""
    doc = App.listDocuments().get(name) or App.openDocument(find(name), True)           # hidden: no window each
    bodies = [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]
    return bodies[:1] or [o for o in doc.Objects if o.Name.endswith("_tab") or o.Label.endswith("_tab")] or \
        [o for o in doc.Objects if o.isDerivedFrom("Part::Feature") and o.Visibility]


def density(name, body):
    if name[:9] in MASS:
        return MASS[name[:9]] / (body.Shape.Volume * 1e-9)
    return DENSITY.get(name[:9]) or float(body.ES_Density)


def solid(doc, name, shape, colour, transparency=0):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    if App.GuiUp:
        look = App.Material()
        look.DiffuseColor, look.Transparency = colour, transparency / 100
        o.ViewObject.ShapeAppearance = look
        o.ViewObject.Transparency = transparency
    return o


def workpiece():
    """A plate with the contour marked on it as a groove, on a stand behind the lower arm's reach."""
    box = lambda x, y, z, dx, dy, dz: Part.makeBox(dx, dy, dz, WIRE + V(x, y, z))       # noqa: E731
    plate = box(-28, 4, PLATE_Z, 56, 80, PLATE_T)
    outline = Part.makePolygon([WIRE + V(x, y, PLATE_Z + PLATE_T - 0.6) for x, y in contour.gear()])
    groove = Part.Face(outline.makeOffset2D(0.35)).cut(Part.Face(outline.makeOffset2D(-0.35))).extrude(V(0, 0, 2))
    return plate.cut(groove).fuse(box(-20, 66, 130, 40, 18, PLATE_Z - 130)).removeSplitter()


def build():
    from nxstyle import jmodelica, motion_doc, motion_fc, twin_doc
    from nxstyle import motion_examples as ex
    out = {}
    path = os.path.join(ROOT, "assy", NAME + ".FCStd")
    if os.path.exists(path):
        os.remove(path)
    doc = App.newDocument(NAME)
    doc.License, doc.LicenseURL = "CERN-OHL-S-2.0", "https://ohwr.org/cern_ohl_s_v2.txt"
    doc.saveAs(path)
    asm = ex.new_assembly(doc, "EnderSpark live machine")
    links, heavy = {}, []                                           # by label; (link, density)

    def add(target, label, placement, rho=None):
        link = asm.newObject("App::Link", "Link")
        link.LinkedObject, link.Label, link.Placement = target, label, placement
        links[label] = link
        if rho:
            heavy.append((link, rho))
        return link

    parent = {}
    for _name, _label, components, top in L.SUBASSEMBLIES:
        if top is None:
            continue
        for part, label, place in components:
            for i, body in enumerate(targets(part)):
                log(f"  {part}")
                own = label if i == 0 else f"{label} {i + 1}"
                add(body, own, top.multiply(place), density(part, body) if moves(label, J.JOINTS) else None)
                parent[own] = (J.JOINTS.get(label) or (None, "ground"))[:2] if i == 0 else (label, "fixed")

    log("components")
    # ---- what the demonstration adds: water, a workpiece on a stand, and the wire (drawn thicker than its 0.25 mm)
    floor = L.TANK_IN_MACHINE.Base.z + 5
    extra = (("Water in the tank", Part.makeBox(234, 234, WATER_DEPTH, V(-117, -117, floor)), (0.35, 0.65, 0.95), 75, 1000.0,
              "Water tank (acrylic, laser cut)"),
             ("Workpiece on its stand", workpiece(), (0.85, 0.86, 0.88), 0, 2700.0, "Fixture plate"),
             ("Wire", Part.makeCylinder(0.4, 62, WIRE + V(0, 0, 146)), (0.95, 0.75, 0.15), 0, 8500.0, "Steel frame"))
    sources = doc.addObject("App::DocumentObjectGroup", "Added_for_the_demonstration")
    for label, shape, colour, transparency, rho, holder in extra:
        body = solid(doc, label.split()[0], shape, colour, transparency)
        body.Label = f"{label}, solid"                  # or the component would be renamed "Wire001"
        sources.addObject(body)
        add(body, label, P(), rho)
        body.Visibility = False
        parent[label] = (holder, "fixed")
    doc.recompute()

    log("additions")
    # ---- joints
    slides = {}
    for label, link in links.items():
        holder, kind = parent[label]
        if not moves(label, parent):                    # one Fixed joint each would be too many: FreeCAD 1.1.4's solver
            ex.ground(asm, link)                        # fails with "invalid vector subscript" from about 40 joints on
            continue
        base, here = links[holder], link.Placement
        if kind.startswith("prismatic"):
            axis = kind[-1].upper()
            frame = P(here.Base, R(V(0, 0, 1), V(1, 0, 0) if axis == "X" else V(0, 1, 0)))
            j = ex.joint(asm, f"{axis}_slide", "Slider", (base, base.Placement.inverse().multiply(frame)),
                         (link, here.inverse().multiply(frame)))
            j.EnableLengthMin = j.EnableLengthMax = True
            j.LengthMin, j.LengthMax = TRAVEL[axis]
            slides[axis] = j
        else:
            ex.joint(asm, "Fix", "Fixed", (base, base.Placement.inverse().multiply(here)), (link, P()))
    doc.recompute()
    log("joints")
    before = {k: P(o.Placement) for k, o in links.items()}
    out["solver"] = asm.solve()                         # 0: solved; or "nothing has moved" would mean nothing
    assert out["solver"] == 0
    moved = [k for k, o in links.items() if not o.Placement.isSame(before[k], 1e-6)]
    out["moved_by_the_solver"] = moved
    assert not moved, moved

    log("solved")
    # ---- drives, sensors, masses
    sim = motion_doc.create_simulation(asm, 1.0, 200)
    twin_doc.settings(sim)                                          # adds the machine's own properties
    sim.MachineStep = 0.002     # s; at 0.005 the driver's ramp of 500 mm/s2 is so coarse that it costs steps by itself
    for axis, j in slides.items():
        motion_doc.create_element(sim, "Stepper", f"{axis}Motor", Joint=j, StepsPerTurn=float(STEPS),
                                  Microsteps=float(MICROSTEPS), HoldingTorque=HOLDING, HalfTorqueRate=HALF_TORQUE,
                                  RotorInertia=ROTOR, Damping=DAMPING, Ratio=RATIO, Lead=LEAD,
                                  StepRate=FASTEST * STEPS_PER_MM / MICROSTEPS,
                                  StepAcceleration=ACCELERATION * STEPS_PER_MM / MICROSTEPS)
        motion_doc.create_element(sim, "Sensor", f"{axis}Axis", Joint=j, Type="Position")
        motion_doc.create_element(sim, "JointProperties", f"{axis} drag", Joint=j, Friction=DRAG, Transition=0.5)
    for link, rho in heavy:
        motion_doc.create_element(sim, "Link", f"Mass of {link.Label}", Part=link, Source="Density", Density=rho)
    doc.recompute()
    log("elements")
    reading, twin = twin_doc.machine(sim)
    log("machine")
    out["moving"] = [{"parts": k.parts, "mass_kg": round(float(k.mass), 3)} for k in reading.mechanism.links[1:]]
    out["steps_per_mm"] = STEPS_PER_MM
    out["description"] = twin_doc.describe(twin.document).splitlines()
    out["report"] = motion_fc.describe(reading).splitlines()
    hide(doc)
    doc.recompute()
    doc.save()
    os.makedirs(os.path.dirname(FMU), exist_ok=True)
    twin_doc.machine(sim)[1].write(FMU, jmodelica.require(""))
    log("exported")
    out["interference_mm3"] = interference(links, parent)
    log("interference")
    App.closeDocument(doc.Name)
    doc = App.openDocument(path)
    sim = next(o for o in doc.Objects if motion_doc.is_simulation(o))
    out["stale_after_reopening"] = twin_doc.stale(FMU, sim)
    assert not out["stale_after_reopening"], out["stale_after_reopening"]
    return out


def moves(label, parent):
    """Whether a component is carried by one of the slides. ``parent``: {label: (holder, joint type, ...)}."""
    while label in parent:
        holder, kind = parent[label][:2]
        if kind.startswith("prismatic"):
            return True
        label = holder
    return False

def interference(links, parent):
    """Overlap of the workpiece with everything on the head, over the whole cut, and a control that must overlap."""
    def on_head(label):
        while label:
            if label == "MGN12H block":
                return True
            label = parent[label][0]
        return False
    shape = lambda k: Part.getShape(links[k], "", transform=True)                      # noqa: E731
    work, head = shape("Workpiece on its stand"), {k: shape(k) for k in links if on_head(k) and k != "Wire"}
    out, wire = {}, shape("Wire")
    for x, y in [(0, 0), (0, 10), (20, 30), (-20, 30), (0, 50), (15, 45), (-15, 45), (15, 15), (-15, 15)]:
        there = work.translated(V(-x, -y, 0))                       # seen from the head
        total = sum(there.common(s).Volume for s in head.values())
        out[f"{x},{y}"] = round(total, 3)
    out["control: the wire in the plate at 0,30"] = round(work.translated(V(0, -30, 0)).common(wire).Volume, 3)
    assert not any(v for k, v in out.items() if not k.startswith("control")), out
    assert out["control: the wire in the plate at 0,30"] > 1, out
    return out


def hide(doc):
    """Joint markers out of the picture, and the whole machine in it when the file is opened."""
    if App.GuiUp:
        for o in doc.Objects:
            if o.TypeId == "Assembly::JointGroup" or hasattr(o, "JointType") or hasattr(o, "ObjectToGround"):
                o.ViewObject.Visibility = False
        import FreeCADGui as Gui
        for view in Gui.getDocument(doc.Name).mdiViewsOfType("Gui::View3DInventor"):
            view.viewIsometric()
            view.fitAll()


def main():
    result, begin = {}, time.time()
    try:
        if App.GuiUp:
            from PySide import QtWidgets
            while time.time() - begin < 30 and "nxstyle" not in sys.modules:
                QtWidgets.QApplication.processEvents()
                time.sleep(0.05)
        result.update(ok=True, **build())
    except BaseException as error:
        result.update(ok=False, error=f"{type(error).__name__}: {error}", trace=traceback.format_exc().splitlines())
    with open(os.path.join(ROOT, "verification", "live_machine.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=1, ensure_ascii=False, default=str)
    if App.GuiUp:                              # everything is saved; closing the window would ask about the opened parts
        os._exit(0 if result["ok"] else 1)


assert math.isclose(STEPS_PER_MM, 4800)
main()
