# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Print every PartDesign feature's volume and bounding box in feature order (to find the feature
that goes wrong).  env: ES_PART=path.FCStd"""
import os
import FreeCAD as App

doc = App.openDocument(os.environ["ES_PART"])
doc.recompute()
for b in [o for o in doc.Objects if o.TypeId == "PartDesign::Body"]:
    for f in b.Group:
        if f.TypeId == "Sketcher::SketchObject":
            print(f"FEAT {f.Name:22s} sketch dof-full {f.FullyConstrained} wires {len(f.Shape.Wires)} "
                  f"bbox {[round(v, 2) for v in (f.Shape.BoundBox.XMin, f.Shape.BoundBox.YMin, f.Shape.BoundBox.ZMin, f.Shape.BoundBox.XMax, f.Shape.BoundBox.YMax, f.Shape.BoundBox.ZMax)]}")
            continue
        s = f.Shape
        if s.isNull():
            print(f"FEAT {f.Name:22s} NULL {f.State} {f.getStatusString()}")
            continue
        bb = s.BoundBox
        print(f"FEAT {f.Name:22s} vol {s.Volume:10.2f} solids {len(s.Solids)} valid {s.isValid()} "
              f"bbox {[round(v, 2) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)]} {f.State}")
