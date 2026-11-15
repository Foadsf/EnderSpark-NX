# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Probe: run inside FreeCAD GUI started with NX-Style's environment; report what is loaded, then quit."""
import json
import os
import sys
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui

OUT = os.environ.get("ES_OUT", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "verification", "gui_probe.json"))


def main():
    from PySide import QtWidgets, QtCore
    t0 = time.time()
    res = {"python": sys.version, "freecad": App.Version()[:4]}
    # wait for NX-Style to finish booting (its shell is installed from a timer)
    while time.time() - t0 < 60:
        QtWidgets.QApplication.processEvents()
        if "nxstyle" in sys.modules and getattr(sys.modules["nxstyle"], "__file__", None):
            break
        time.sleep(0.2)
    for mod in ("nxstyle", "nxstyle.pmi_ui", "nxstyle.stackup_ui", "nxstyle.clearance", "nxstyle.claims",
                "nxstyle.sheetmetal_ui", "nxstyle.package_ui", "SheetMetalTools", "strata.project", "Draft"):
        try:
            __import__(mod)
            res[mod] = "ok"
        except Exception as ex:
            res[mod] = f"{type(ex).__name__}: {ex}"
    try:
        import nxstyle.shell as sh
        res["app"] = (getattr(sh, "current_app", None) or {}).get("id") if hasattr(sh, "current_app") else "?"
    except Exception as ex:
        res["app"] = str(ex)
    res["workbench"] = Gui.activeWorkbench().name() if Gui.activeWorkbench() else None
    res["seconds"] = round(time.time() - t0, 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)


try:
    main()
except Exception:
    with open(OUT + ".err", "w") as fh:
        fh.write(traceback.format_exc())
finally:
    os._exit(0)
