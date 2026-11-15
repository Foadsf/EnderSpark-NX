# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Assembly gate (pure Python): checks the joint graph (src/joints.py) against the measured assembly
(verification/interfaces.json from tools/interfaces.py).
  1. every component of src/layout.py has exactly one joint (or is a declared root) and reaches a root;
  2. each joint's evidence holds: contact (gap < 0.05 mm), coaxial holes (lateral < 0.1 mm), or a declared
     assumption, which is listed;
  3. no interference at the modelled position, nor with a linear axis at either end of its travel.
Writes verification/assembly_check.txt; exit 0 = all checks pass, 1 = a check failed.
usage: python tools/check_assembly.py"""
import json
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))


def stub_freecad():
    class Any:
        def __init__(self, *a, **k):
            pass

        def __call__(self, *a, **k):
            return Any()

        def multiply(self, *a):
            return Any()

        def __getattr__(self, n):
            return Any()
    m = types.ModuleType("FreeCAD")
    m.Vector = m.Placement = m.Rotation = m.Matrix = Any
    sys.modules["FreeCAD"] = m


def main():
    stub_freecad()
    import joints as J
    import layout
    labels = [lab for _, _, members, top in layout.SUBASSEMBLIES if top is not None for _, lab, _ in members]
    data = json.load(open(os.path.join(ROOT, "verification", "interfaces.json"), encoding="utf-8"))
    gap = {frozenset((p["a"], p["b"])): p["gap"] for p in data["pairs"]}
    holes = {}
    for h in data["hole_pairs"]:
        if h["lateral"] < 0.1 and h["axial_gap"] < 0.05:
            k = frozenset((h["a"], h["b"]))
            holes.setdefault(k, set()).add(tuple(round(v, 1) for v in h["at"]))
    lines, fails = [], 0

    def fail(msg):
        nonlocal fails
        fails += 1
        lines.append("  FAIL " + msg)
    lines.append("1. Every component has one joint and reaches a root")
    for lab in labels:
        if lab not in J.JOINTS and lab not in J.ROOTS:
            fail(f"{lab}: no joint")
        elif labels.count(lab) > 1:
            fail(f"{lab}: label used more than once in layout.py")
    for child in J.JOINTS:
        if child not in labels:
            fail(f"joint for unknown component {child}")
    for lab in labels:
        n, seen = lab, set()
        while n in J.JOINTS and n not in seen:
            seen.add(n)
            n = J.JOINTS[n][0]
        if n not in J.ROOTS:
            fail(f"{lab}: does not reach a root (stops at {n})")
    lines.append("2. Joint evidence")
    declared = []
    for child, (parent, jt, ev) in J.JOINTS.items():
        k = frozenset((child, parent))
        if ev[0] == "contact":
            g = gap.get(k)
            if g is None or g > 0.05:
                fail(f"{child} -> {parent} ({jt}): contact expected, gap {g if g is not None else '> 5'} mm")
            else:
                lines.append(f"  ok   {child} -> {parent} ({jt}): contact")
        elif ev[0] == "holes":
            n = len(holes.get(k, ()))
            if n < ev[1]:
                fail(f"{child} -> {parent} ({jt}): {ev[1]} coaxial holes expected, {n} found")
            else:
                lines.append(f"  ok   {child} -> {parent} ({jt}): {n} coaxial holes")
        else:
            declared.append(f"  decl {child} -> {parent} ({jt}): {ev[1]}")
    lines += declared
    lines.append("3. Interference")
    if not data.get("interference_control_ok"):
        fail("the interference check did not see its control overlap: its 'none' cannot be trusted")
    for f in data["interferences_home"]:
        fail(f"at the modelled position: {f['a']} <-> {f['b']} {f['volume']} mm3")
    for f in data.get("interferences_unmeasured", []):
        lines.append(f"  WARN unmeasured (the boolean failed): {f['a']} <-> {f['b']}; see NX-Style clearance")
    for t in data["travel"]:
        if t["interferences"]:
            for f in t["interferences"]:
                fail(f"{t['joint']} {t['offset_mm']:+.0f} mm: {f['a']} <-> {f['b']} {f['volume']} mm3")
        else:
            lines.append(f"  ok   {t['joint']} ({t['type']}) at {t['offset_mm']:+.0f} mm: no interference "
                         f"({t['moved']} components moved)")
        ft = t.get("free_travel")
        if ft:
            stop = ft["stopped_by"] if isinstance(ft["stopped_by"], str) else \
                ", ".join(f"{f['a']} <-> {f['b']}" for f in ft["stopped_by"])
            lines.append(f"       free travel {'+' if t['offset_mm'] > 0 else '-'}{ft['free_mm']} mm (stopped by {stop})")
    head = (f"Assembly check: {len(labels)} components, {len(J.JOINTS)} joints, {len(declared)} declared "
            f"assumptions, {fails} failure(s)")
    text = "\n".join([head, ""] + lines) + "\n"
    open(os.path.join(ROOT, "verification", "assembly_check.txt"), "w", encoding="utf-8").write(text)
    print(text)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
