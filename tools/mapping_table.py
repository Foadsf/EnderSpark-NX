# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Markdown table: each upstream STEP file, its parametric replacement and the verification numbers
(verification/<part>.json, written when the part is rebuilt and reopened). Pure Python.
usage: python tools/mapping_table.py > docs/mapping.md"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "verification", "ES_*.json"))):
    if os.path.basename(f).endswith("_revC.json"):      # a later revision's comparison, not the rebuild's
        continue
    r = json.load(open(f, encoding="utf-8"))
    if "reference" not in r:
        continue
    doc = r["part"]
    path = next((p for p in glob.glob(os.path.join(ROOT, "parts", "*", doc + ".FCStd"))), "")
    rows.append((r["reference"], doc, os.path.relpath(path, ROOT).replace("\\", "/") if path else "", r))
print("| Upstream STEP | Parametric part | Volume (rebuilt / upstream) mm³ | Δ volume | Δ bbox mm | Sketches fully constrained | Check | Note |")
print("|---|---|---|---|---|---|---|---|")
for ref, doc, path, r in sorted(rows, key=lambda t: (t[0], t[1])):
    tol = r.get("tolerance", {})
    print(f"| `{ref}` | [{doc}]({path}) | {r['volume']:.2f} / {r['ref_volume']:.2f} | {r['volume_dev_pct']:+.2f} % | "
          f"{r['bbox_dev_mm']:.3f} | {r.get('sketches_fully_constrained', '')} | "
          f"{'pass' if r.get('pass') else 'FAIL'} (±{tol.get('volume_pct', 2):g} %, {tol.get('bbox_mm', 0.05):g} mm) | "
          f"{r.get('note', '')} |")
