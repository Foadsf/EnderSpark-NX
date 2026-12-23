# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Pictures of the live machine at positions that a run on the panel has recorded.

    python tools/fcrun.py nx --gb 6 --timeout 560 --env ES_RECORD=record.txt --env ES_OUT=folder src/live_pictures.py

``ES_RECORD`` has a line "t x y" for each picture: time in s, position of the wire on the workpiece in mm. The parts are
put where the slides then were, so the pictures and the panel show the same run. ``ES_VIEWS``: which cameras (names)."""
import os
import sys
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin
from PySide import QtWidgets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import joints as J  # noqa: E402

OUT = os.environ["ES_OUT"]
V, P = App.Vector, App.Placement
# camera: where it looks at, from which direction, height of what it shows (mm); size of the picture
VIEWS = {
    "machine": (V(0, 0, 225), V(0.62, -1.0, 0.55), 560, (1200, 1000)),
    "cut": (V(35, -20, 175), V(0.55, -1.0, 0.95), 235, (900, 900)),
}


def pump(seconds):
    end = time.time() + seconds
    while time.time() < end:
        QtWidgets.QApplication.processEvents()
        time.sleep(0.01)


def slide_of(label):
    """"x", "y" or "" for the parts that stand still, from the joint graph; the additions of the demonstration too."""
    more = {"Water in the tank": "y", "Workpiece on its stand": "y", "Wire": "x"}
    if label in more:
        return more[label]
    while label not in J.JOINTS and label[-1:].isdigit():             # "Water tank (acrylic, laser cut) 2"
        label = label.rsplit(" ", 1)[0]
    while label in J.JOINTS:
        holder, kind = J.JOINTS[label][:2]
        if kind.startswith("prismatic"):
            return kind[-1]
        label = holder
    return ""


def camera(view, at, towards, height):
    view.setCameraType("Orthographic")
    z = V(towards).normalize()
    x = V(0, 0, 1).cross(z).normalize()
    y = z.cross(x)
    view.setCameraOrientation(App.Rotation(x, y, z, "ZXY"))
    node = view.getCameraNode()
    node.position.setValue(coin.SbVec3f(*(at + z * 1500)))
    node.focalDistance.setValue(1500)
    node.nearDistance.setValue(100)
    node.farDistance.setValue(4000)
    node.height.setValue(height)


def main():
    begin = time.time()
    while time.time() - begin < 30 and "nxstyle" not in sys.modules:
        pump(0.1)
    doc = App.openDocument(os.path.join(ROOT, "assy", "ES_AS_002_LiveMachine.FCStd"))
    pump(2)
    asm = next(o for o in doc.Objects if o.isDerivedFrom("Assembly::AssemblyObject"))
    parts = {"x": [], "y": []}
    for o in asm.Group:
        if o.TypeId == "App::Link" and slide_of(o.Label):
            parts[slide_of(o.Label)].append((o, P(o.Placement)))
    for o in doc.Objects:
        if o.TypeId == "Assembly::JointGroup" or hasattr(o, "JointType") or hasattr(o, "ObjectToGround"):
            o.ViewObject.Visibility = False
    with open(os.environ["ES_RECORD"], encoding="utf-8") as f:
        rows = [[float(w) for w in line.split()] for line in f if line[:1].isdigit()]
    view = Gui.getDocument(doc.Name).mdiViewsOfType("Gui::View3DInventor")[0]
    names = [n for n in os.environ.get("ES_VIEWS", "machine,cut").split(",") if n]
    for k, (_t, x, y) in enumerate(rows):
        for axis, move in (("x", V(x, 0, 0)), ("y", V(0, -y, 0))):    # along Y the tank moves, the other way
            for o, home in parts[axis]:
                o.Placement = P(home.Base + move, home.Rotation)
        pump(0.02)
        for name in names:
            at, towards, height, size = VIEWS[name]
            camera(view, at, towards, height)
            view.saveImage(os.path.join(OUT, f"{name}_{k:03d}.png"), *size, "White")
    return f"{len(rows)} positions, {len(parts['x'])} parts on X, {len(parts['y'])} on Y, {time.time() - begin:.0f} s"


try:
    text, code = main(), 0
except BaseException:
    text, code = traceback.format_exc(), 1
with open(os.path.join(OUT, "pictures.log"), "w", encoding="utf-8") as f:
    f.write(text + "\n")
os._exit(code)                                                       # nothing is saved
