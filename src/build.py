# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Build the EnderSpark-NX parts: write the master parameter sheet, then each part document, then check
each against its upstream STEP.  Run with freecadcmd (tools/fcrun.py cmd src/build.py).
env ES_ONLY=comma list of function names to build (default all).
"""
import importlib
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import esbuild as B  # noqa: E402

MODULES = [m for m in ("parts_tank", "parts_head", "parts_yaxis", "parts_ebox", "parts_std")
           if os.path.exists(os.path.join(HERE, m + ".py"))]
mods = [importlib.import_module(m) for m in MODULES]
B.write_master()
B.write_param_table(os.path.join(B.ROOT, "params", "parameters.csv"))
only = [s.strip() for s in os.environ.get("ES_ONLY", "").split(",") if s.strip()]
results = []
for m in mods:
    for fn in getattr(m, "BUILD", []):
        if only and fn.__name__ not in only:
            continue
        try:
            r = fn()
        except Exception as ex:
            r = {"part": fn.__name__, "pass": False, "exception": f"{type(ex).__name__}: {ex}",
                 "trace": traceback.format_exc()}
        results.append(r)
        print("BUILT", json.dumps({k: r.get(k) for k in ("part", "pass", "volume_dev_pct", "bbox_dev_mm",
                                                           "hole_diameters_missing", "hole_diameters_extra",
                                                           "sketches_fully_constrained", "exception")}), flush=True)
with open(os.path.join(B.ROOT, "verification", "_last_build.json"), "w", encoding="utf-8") as fh:
    json.dump(results, fh, indent=1)
