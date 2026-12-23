# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The demonstration cut: a small gear with 12 straight teeth, 40 mm over the tooth tips. Pure Python.

Coordinates are those of the workpiece in mm, as the wire sees it: (0, 0) is where the wire stands when the machine is
in its drawn position, just outside the plate. The head carries the wire along +X, but along Y the *tank* moves, so the
machine's Y slide goes the other way: y_slide = -y_workpiece.

usage: python src/contour.py      prints the positions for the MyLibreLab element Taught_Positions (X and Y slide)"""
import math

TEETH, TIP, ROOT, CENTRE = 12, 20.0, 15.0, (0.0, 30.0)
TIP_SHARE, ROOT_SHARE = 0.36, 0.34          # of the tooth pitch: tip flat and root flat, the rest is the two flanks
SIZE = 2 * TIP                              # between opposite tip flats, in X and in Y


def gear():
    """The closed outline, first point = last point, from the middle of the tooth tip next to the wire's start."""
    pitch = 2 * math.pi / TEETH
    half_tip, half_root = TIP_SHARE * pitch / 2, ROOT_SHARE * pitch / 2
    tip, root = TIP / math.cos(half_tip), ROOT / math.cos(half_root)      # the flats lie at the radii TIP and ROOT
    points = [(0.0, -TIP)]
    for k in range(TEETH):
        a = -math.pi / 2 + k * pitch
        points.append((tip * math.cos(a + half_tip), tip * math.sin(a + half_tip)))
        b = a + pitch / 2
        points += [(root * math.cos(b - half_root), root * math.sin(b - half_root)),
                   (root * math.cos(b + half_root), root * math.sin(b + half_root)),
                   (tip * math.cos(a + pitch - half_tip), tip * math.sin(a + pitch - half_tip))]
    points.append(points[0])
    return [(CENTRE[0] + x, CENTRE[1] + y) for x, y in points]


def path():
    """What the wire does: into the plate, around the gear, out again."""
    return [(0.0, 0.0), *gear(), (0.0, 0.0)]


def length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def distance(point, points):
    """How far a point is from a line through points."""
    best = math.inf
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        size = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((point[0] - ax) * dx + (point[1] - ay) * dy) / size)) if size else 0.0
        best = min(best, math.hypot(point[0] - ax - t * dx, point[1] - ay - t * dy))
    return best


def taught():
    """The path as the slides' positions, for the MyLibreLab element Taught_Positions."""
    return " ".join(f"{x + 0.0:.3f} {0.0 - y:.3f};" for x, y in path()).replace("-0.000", "0.000")


if __name__ == "__main__":
    print(taught())
