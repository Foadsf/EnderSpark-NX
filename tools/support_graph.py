# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Load-path check of the machine assembly: every component should touch something that leads back to the
frame. Reads the touching pairs of the component clearance report (verification/clearance_components.txt) and
the component list of src/layout.py; prints the groups that are not connected to the frame (floating) and the
components that touch nothing. Pure Python.  usage: python tools/support_graph.py [--json]"""
import json
import os
import re
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))


def stub_freecad():
    """layout.py builds placements with FreeCAD types; stand-ins are enough to read its component lists."""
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
    import layout
    comps = []
    for sname, _, members, _ in layout.SUBASSEMBLIES:
        comps += [(label, sname) for _, label, _ in members]
    labels = [c[0] for c in comps]
    rows = open(os.path.join(ROOT, "verification", "clearance_components.txt"), encoding="utf-8").read().splitlines()
    pairs = []
    for line in rows:
        m = re.match(r"^(.{48}\S*?)\s{1,}(.+?)\s+(touching|soft|hard)\s", line)
        if not m:
            continue
        a, b, kind = line[:49].strip(), line[49:98].strip(), m.group(3)
        if kind in ("touching", "hard"):
            pairs.append((a, b))
    adj = {lab: set() for lab in labels}
    for a, b in pairs:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    frame = {lab for lab, s in comps if s == "ES_AS_900_Ender3V2Frame"}
    seen, todo = set(frame), list(frame)
    while todo:
        n = todo.pop()
        for k in adj.get(n, ()):
            if k not in seen:
                seen.add(k)
                todo.append(k)
    loose = [lab for lab in labels if lab not in seen]
    groups, done = [], set()
    for lab in loose:
        if lab in done:
            continue
        g, st = set(), [lab]
        while st:
            n = st.pop()
            if n in g:
                continue
            g.add(n)
            st += [k for k in adj.get(n, ()) if k not in g]
        done |= g
        groups.append(sorted(g))
    out = {"components": len(labels), "on_the_frame": len(seen & set(labels)),
           "floating_groups": [g for g in groups if len(g) > 1], "touching_nothing": [g[0] for g in groups if len(g) == 1]}
    if "--json" in sys.argv:
        print(json.dumps(out, indent=1))
        return
    print(f"{out['on_the_frame']} of {out['components']} components connect to the frame through contacts")
    for g in out["floating_groups"]:
        print("  floating group:", ", ".join(g))
    for lab in out["touching_nothing"]:
        print("  touches nothing:", lab)


if __name__ == "__main__":
    main()
