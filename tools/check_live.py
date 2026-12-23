# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Check the virtual twin of the machine (live/enderspark.fmu) with the demonstration cut. Python 3.9+, nothing else.

    python tools/check_live.py          writes verification/live_check.txt, ends with 1 if a check fails

It commands the two stepper motors as the panel in live/ does: the contour of src/contour.py at a feed in mm/s, turned
into microsteps with a number of steps per mm. The simulation is stepped, not timed, so a slow computer changes nothing.
Half of the cases are wrong on purpose: they must show an error, or the good results would say nothing."""
import json
import math
import os
import random
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import contour  # noqa: E402

FMU = os.path.join(ROOT, "live", "enderspark.fmu")
TICK = 0.01                                 # s between two commands, as the panel's Board element has it
RIGHT, PUBLISHED = 4800, 4000               # microsteps per mm: from belt, screw and motor; in upstream's firmware
FEED = 4                                    # mm/s, as the panel starts with
HURRY = 1.2                                 # the drivers may go this much faster than the feed, to keep up with it


class Twin:
    """The machine file as a program of its own, stepped from here."""

    def __enter__(self):
        self.process = subprocess.Popen([sys.executable, FMU, "--port", "0", "--paused", "--exit-with-stdin"],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.socket = socket.create_connection(("127.0.0.1", json.loads(self.process.stdout.readline())["port"]), 30)
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.lines = self.socket.makefile("rb")
        self.ask(op="hello", protocol="board-link", version="1.0")
        self.ask(op="exchange", set={"enable": False})
        self.power(True)
        return self

    def __exit__(self, *_error):
        self.lines.close()
        self.socket.close()
        self.process.stdin.close()
        self.process.wait(20)

    def ask(self, **message):
        self.socket.sendall((json.dumps(message) + "\n").encode())
        answer = json.loads(self.lines.readline())
        if not answer.get("ok", True) or "error" in answer:
            raise RuntimeError(answer)
        return answer

    def power(self, on):
        self.ask(op="exchange", set={"enable": on})

    def limit(self, speed):
        """The largest speed of both drivers, microsteps/s."""
        self.ask(op="exchange", set={"XMotor.rate": speed, "YMotor.rate": speed})

    def go(self, x, y, seconds=TICK):
        """Command the slides (microsteps), let time pass, and read where they are."""
        self.ask(op="exchange", set={"XMotor.target": round(x), "YMotor.target": round(y)})
        self.ask(op="control", action="step", duration_s=seconds)
        return self.ask(op="exchange")["values"]


def follow(points, feed, late=None):
    """(x, y, time until the next one) of the set points, like the element Taught_Positions: the axis with the longer way
    has the feed, and every corner is a set point of its own. ``late``: a random.Random, for commands that come up to
    0.12 s late now and then, as from a busy desktop computer; the next set point is then further away."""
    x, y = points[0]
    passed = TICK
    for gx, gy in points[1:]:
        while (x, y) != (gx, gy):
            far, most = max(abs(gx - x), abs(gy - y)), feed * passed
            part = 1.0 if far <= most else most / far
            x, y = (gx, gy) if part == 1.0 else (x + (gx - x) * part, y + (gy - y) * part)
            passed = TICK * (late.choice((2, 3, 5, 8, 12)) if late and late.random() < 0.2 else 1)
            yield x, y, passed


def cut(steps_per_mm, feed, late=None):
    """The whole contour. All numbers in mm: size of the gear that is cut, largest distance from the drawn line, and
    the largest distance between where the slides are and where the drivers have counted them."""
    goal, wire, lost = contour.path(), [], 0.0
    with Twin() as twin:
        twin.limit(HURRY * feed * steps_per_mm)
        for x, y, seconds in follow(goal, feed, late):
            v = twin.go(x * steps_per_mm, -y * steps_per_mm, seconds)
            wire.append((v["XAxis.position"], -v["YAxis.position"], y))
            lost = max(lost, math.hypot(v["XAxis.position"] - v["XMotor.steps"] / RIGHT,
                                        v["YAxis.position"] - v["YMotor.steps"] / RIGHT))
    around = [p for p in wire if p[2] >= contour.CENTRE[1] - contour.TIP]              # without the way in and out
    return {"width": max(p[0] for p in around) - min(p[0] for p in around),
            "off": max(contour.distance(p, goal) for p in wire), "lost": lost}

def move(x, speed=None):
    """One move of the head, at a speed in mm/s or as fast as the driver counts."""
    with Twin() as twin:
        if speed:
            twin.limit(HURRY * speed * RIGHT)
        for a, *_ in follow([(0.0, 0.0), (x, 0.0)], speed) if speed else [(x, 0.0)]:
            twin.go(a * RIGHT, 0)
        v = twin.go(x * RIGHT, 0, 3.0)
        return v["XAxis.position"], v["XMotor.steps"] / RIGHT


def stop():
    """STOP in the middle of a move; the counted and the true position must both stay."""
    with Twin() as twin:
        for a, *_ in follow([(0.0, 0.0), (10.0, 0.0)], 5.0):
            twin.go(a * RIGHT, 0)
        twin.power(False)
        first = twin.go(40 * RIGHT, 0, 0.5)
        last = twin.go(40 * RIGHT, 0, 1.0)
        return first["XAxis.position"], last["XAxis.position"], last["drives_on"]


def main():
    feeds = [2, 3, 4, 5, 6, 8, 10, 15]
    with ThreadPoolExecutor(6) as pool:
        good = {f: pool.submit(cut, RIGHT, f) for f in feeds}
        published, busy = pool.submit(cut, PUBLISHED, FEED), [pool.submit(cut, RIGHT, FEED, random.Random(seed)) for seed in (1, 2, 3)]
        homing, wall, near, halt = pool.submit(move, -40.0), pool.submit(move, 70.0, 5.0), pool.submit(move, 50.0, 5.0), pool.submit(stop)
        good = {f: r.result() for f, r in good.items()}
        busy = [r.result() for r in busy]
        published, homing, wall, near, halt = (r.result() for r in (published, homing, wall, near, halt))
    lines, failed = [], 0

    def check(ok, text):
        nonlocal failed
        failed += not ok
        lines.append(("PASS " if ok else "FAIL ") + text)

    size = contour.SIZE
    r = good[FEED]
    check(abs(r["width"] - size) < 0.03 and r["off"] < 0.03 and r["lost"] < 0.05,
          f"cut at {FEED} mm/s with {RIGHT} steps/mm: {r['width']:.3f} mm wide ({size:g} drawn), at most {r['off']:.3f} mm beside the line")
    worst = max(busy, key=lambda b: b["off"])
    check(max(b["lost"] for b in busy) < 0.1 and worst["off"] < 0.3,
          f"the same with commands that come late, three runs: no step lost, but X and Y do not arrive together,"
          f" at most {worst['off']:.3f} mm beside the line")
    share = size * PUBLISHED / RIGHT
    check(abs(published["width"] - share) < 0.03,
          f"the same with the {PUBLISHED} steps/mm of the published firmware: {published['width']:.3f} mm wide, "
          f"calculated {share:.3f}")
    lines += ["", "Feed        width     beside the line   away from the driver's count"]
    lines += [f"{f:4g} mm/s  {r['width']:7.3f} mm  {r['off']:7.3f} mm        {r['lost']:7.3f} mm" for f, r in good.items()]
    lines.append("")
    kept = [f for f in feeds if good[f]["off"] < 0.1]
    check(bool(kept) and kept == feeds[:len(kept)] and len(kept) < len(feeds),
          f"the motors keep up to {max(kept, default=0):g} mm/s, and lose steps at the next one tried")
    check(abs(homing[0] - homing[1]) > 1, f"40 mm at the firmware's homing speed of 50 mm/s: the driver has counted to "
          f"{homing[1]:.2f} mm, the head is at {homing[0]:.2f} mm")
    check(abs(near[0] - 50) < 0.01, f"head to 50 mm: it is at {near[0]:.3f} mm")
    check(abs(wall[0] - 60.3) < 0.5 and wall[1] > 69.9,
          f"head to 70 mm, into the tank's wall: the driver has counted to {wall[1]:.2f} mm, the head is at {wall[0]:.2f} mm")
    check(not halt[2] and abs(halt[1] - halt[0]) < 0.01 and abs(halt[1] - 10) < 0.1,
          f"STOP at 10 mm: power {'on' if halt[2] else 'off'}, the head stays at {halt[1]:.3f} mm")
    lines += ["", "Motor torque, its fall with speed and the drag of the slides are assumed (src/live_machine.py), so the feed at",
              "which steps are lost is an estimate. The other numbers follow from the drive's ratio and the measured travel."]
    text = "\n".join(lines) + "\n"
    print(text)
    with open(os.path.join(ROOT, "verification", "live_check.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
