# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Run a FreeCAD job bounded: NX-Style's own run_on_hidden_desktop (job object, memory ceiling,
kill-on-close, one run at a time, timeout). Two modes:

  python tools/fcrun.py cmd  [--gb 4] [--timeout 900] [--env K=V] script.py   freecadcmd, plain FreeCAD
  python tools/fcrun.py nx   [--gb 4] [--timeout 900] [--env K=V] script.py   FreeCAD GUI with NX-Style
                                                                              (and its bundled add-ons),
                                                                              hidden desktop, script run as a macro

The script must end FreeCAD itself in nx mode (FreeCADGui.getMainWindow().close() or os._exit).
NXSTYLE_DIR: the freecad-nxstyle checkout (https://github.com/Foadsf/freecad-nxstyle); default: a
freecad-nxstyle folder next to this repository.
"""
import argparse
import os
import sys
import tempfile

NX = os.environ.get("NXSTYLE_DIR") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "freecad-nxstyle")
if not os.path.isfile(os.path.join(NX, "launch_nx.py")):
    sys.exit(f"fcrun: NX-Style not found at {NX}; set NXSTYLE_DIR to your freecad-nxstyle checkout")
sys.path.insert(0, NX)
import launch_nx as L  # noqa: E402

FC = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "FreeCAD 1.1", "bin")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["cmd", "nx"])
    ap.add_argument("--gb", type=float, default=4.0)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--visible", action="store_true")
    ap.add_argument("--wait", type=int, default=3600, help="seconds to wait for another run's lock")
    ap.add_argument("--profile", default=os.path.join(os.environ["LOCALAPPDATA"], "FreeCAD-NXStyle", "profile-enderspark"))
    ap.add_argument("script")
    a = ap.parse_args()
    script = os.path.abspath(a.script)
    extra = dict(kv.split("=", 1) for kv in a.env)
    if a.mode == "cmd":
        cmd = [os.path.join(FC, "freecadcmd.exe"), script]
        env = dict(os.environ)
        env.update(extra)
    else:
        install = next(i for i in L.discover() if str(i.exe).lower().startswith(FC.lower()))
        prof = L.Path(a.profile)
        modules = []
        for finder in (L.find_strata, L.find_sheetmetal, L.find_lcinterlocking):
            m, _ = finder(prof.resolve(), disabled=False)
            if m:
                modules.append(m)
        dfm, _ = L.find_dfm(prof.resolve(), install, disabled=False)
        cmd = L.build_command(install, [], [script], tuple(modules) + tuple(dfm))
        paths = L.prepare_profile(prof, reset=False)
        L.seed_user_cfg(paths, install.version)
        env = L.build_env(paths, {"NXSTYLE_CARBON": "0", **extra})
    stats = {}
    print("fcrun:", " ".join(str(c) for c in cmd), flush=True)
    import time
    t0 = time.time()
    while True:                       # the lock is shared with NX-Style's own harness runs: wait for it
        try:
            code = L.run_on_hidden_desktop(cmd, env, timeout_s=a.timeout, max_memory_gb=a.gb, hidden=not a.visible,
                                           stats=stats)
            break
        except L.HarnessBusy:
            if time.time() - t0 > a.wait:
                print(f"fcrun: another run held the lock for {a.wait} s; giving up", flush=True)
                sys.exit(5)
            print("fcrun: another FreeCAD harness run is active; waiting", flush=True)
            time.sleep(20)
    print(f"fcrun: exit {code}, peak {stats.get('peak_mb', 0)} MB of {stats.get('limit_mb', 0)} MB", flush=True)
    sys.exit(3 if code is None else (code if isinstance(code, int) and 0 <= code < 256 else 4))


main()
