# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Pictures of the machine at positions that a run on the panel has recorded. Needs numpy and Pillow, and neither
FreeCAD nor a graphics card: it draws the component meshes of export/urdf with the processor.

    python tools/live_pictures.py record.txt outdir [--view cut|machine] [--size 900 900] [--only 20]

``record.txt`` has a line "t x y" for each picture: time in s, position of the wire on the workpiece in mm. The parts on
the X slide are moved by x and those on the Y slide by -y, because along Y the tank moves. What the demonstration adds
(src/live_machine.py: water, workpiece on its stand, wire) is drawn as well; the red line is the way of the wire so far.

The projection is parallel, so each group of parts is drawn once and then only moved in the picture."""
import argparse
import math
import os
import re
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import contour  # noqa: E402
import joints as J  # noqa: E402

MESHES = os.path.join(ROOT, "export", "urdf", "meshes")
VIEWS = {"cut": ((22, -20, 172), (0.45, -1.0, 0.85), 215), "machine": ((0, 0, 225), (0.62, -1.0, 0.55), 600)}
FINE = 2                                                     # pixels drawn per pixel of the picture, in each direction
WIRE, TOP = (50.5, -33.5), 171.0                             # as in src/live_machine.py: the wire, top of the workpiece

BLACK, BLUE, GREEN, STEEL, DARK = (.16, .16, .17), (.12, .45, .85), (.22, .58, .36), (.64, .66, .70), (.24, .24, .26)
COLOURS = (("steel_frame", (.76, .08, .10)), ("feeder_frame", (.80, .44, .23)), ("water_nozzle", BLACK), ("wire_guide", (.86, .66, .26)),
           ("ceramic", (.30, .30, .32)), ("spacer", BLUE), ("x_nut", (.93, .90, .82)), ("y_nut", (.93, .90, .82)),
           ("aluminium", (.80, .82, .85)), ("bearing_holder", BLUE), ("motor_support", BLUE), ("pulley", (.82, .82, .84)),
           ("lead_screw", (.76, .77, .79)), ("bearing_698", STEEL), ("mgn12", STEEL), ("fixture_plate", GREEN), ("corner_brace", GREEN),
           ("y_carriage", (.72, .74, .78)), ("motor", (.20, .20, .21)), ("", DARK))
LIGHTS = ((np.array((.35, -.65, .68)), .62), (np.array((-.8, -.45, .4)), .28))


def slug(label):
    return re.sub(r"[^a-z0-9]", "_", label.lower()).strip("_")


def slide(label):
    """"x", "y" or "" for what stands still, from the joint graph."""
    while label in J.JOINTS:
        holder, kind = J.JOINTS[label][:2]
        if kind.startswith("prismatic"):
            return kind[-1]
        label = holder
    return ""


def read_stl(path):
    """(n, 3, 3) corners in mm of a binary STL."""
    with open(path, "rb") as f:
        data = f.read()
    kind = np.dtype([("normal", "<f4", 3), ("corners", "<f4", (3, 3)), ("rest", "<u2")])
    count = int.from_bytes(data[80:84], "little")
    if len(data) != 84 + 50 * count:
        raise ValueError(f"{path} is not a binary STL")
    return np.frombuffer(data, kind, count, 84)["corners"].astype(float)


def box(x, y, z, dx, dy, dz):
    p = np.array([(x + i * dx, y + j * dy, z + k * dz) for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    return np.array([p[list(t)] for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])


def scene():
    """{(slide, transparency layer): [(triangles, colour)]}; layer 0 is solid."""
    out = {}
    for label in [*J.ROOTS, *J.JOINTS]:
        path = os.path.join(MESHES, slug(label) + ".stl")
        if not os.path.isfile(path):
            raise FileNotFoundError(f"{label}: {path}")
        name, tank = slug(label), label.startswith("Water tank")
        colour = (.62, .82, .96) if tank else next(c for word, c in COLOURS if word in name)
        out.setdefault((slide(label), 1 if tank else 0), []).append((read_stl(path), colour))
    x, y = WIRE
    out["y", 0] += [(box(x - 28, y + 4, TOP - 6, 56, 80, 6), (.86, .87, .89)), (box(x - 20, y + 66, 130, 40, 18, TOP - 136), (.80, .81, .84))]
    out["y", 2] = [(box(-117, -117, 125, 234, 234, 50), (.35, .65, .95))]
    out["x", 0].append((box(x - .4, y - .4, 146, .8, .8, 62), (.98, .80, .15)))
    return out


class View:
    def __init__(self, name, size):
        at, towards, height = VIEWS[name]
        z = np.array(towards) / np.linalg.norm(towards)
        x = np.cross((0, 0, 1), z)
        x /= np.linalg.norm(x)
        self.axes = np.array((x, np.cross(z, x), z))         # right, up, towards the eye
        self.size, self.scale = (size[0] * FINE, size[1] * FINE), size[1] * FINE / height
        self.at, self.margin = np.array(at, float), int(100 * self.scale)       # the slides move by up to 90 mm

    def project(self, points):
        """Pixel right, pixel down, depth in mm (larger is nearer), in the picture without its margin."""
        p = (np.asarray(points, float) - self.at) @ self.axes.T
        return np.stack((self.size[0] / 2 + p[..., 0] * self.scale, self.size[1] / 2 - p[..., 1] * self.scale, p[..., 2]), -1)

    def draw(self, parts):
        """(colour, depth) of parts, with a margin all around."""
        w, h = self.size[0] + 2 * self.margin, self.size[1] + 2 * self.margin
        depth, colour = np.full((h, w), -np.inf, np.float32), np.zeros((h, w, 3), np.float32)
        for triangles, base in parts:
            normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
            length = np.linalg.norm(normal, axis=1)
            keep = length > 1e-9
            normal = normal[keep] / length[keep, None]
            facing = normal @ self.axes[2]
            normal *= np.sign(facing)[:, None]
            light = .30 + sum(power * np.clip(normal @ (way / np.linalg.norm(way)), 0, 1) for way, power in LIGHTS)
            screen = self.project(triangles[keep]) + (self.margin, self.margin, 0)
            for (a, b, c), shine, turned in zip(screen, light, facing):
                if abs(turned) < 1e-4:
                    continue
                x0, x1 = max(0, math.ceil(min(a[0], b[0], c[0]))), min(w - 1, math.floor(max(a[0], b[0], c[0])))
                y0, y1 = max(0, math.ceil(min(a[1], b[1], c[1]))), min(h - 1, math.floor(max(a[1], b[1], c[1])))
                if x0 > x1 or y0 > y1:
                    continue
                area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
                if abs(area) < 1e-9:
                    continue
                px, py = np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)[:, None]
                v = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) / area
                u = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) / area
                d = a[2] + v * (b[2] - a[2]) + u * (c[2] - a[2])
                part = depth[y0:y1 + 1, x0:x1 + 1]
                seen = (v >= -1e-6) & (u >= -1e-6) & (u + v <= 1 + 1e-6) & (d > part)
                part[seen] = d[seen]
                colour[y0:y1 + 1, x0:x1 + 1][seen] = np.array(base) * shine
        return colour, depth

    def moved(self, layer, move):
        """The part of a layer that is in the picture after its parts have moved by ``move`` mm."""
        right, up, near = self.axes @ np.array(move, float)
        x, y = self.margin - round(right * self.scale), self.margin + round(up * self.scale)
        colour, depth = layer
        area = np.s_[y:y + self.size[1], x:x + self.size[0]]
        return colour[area], depth[area] + np.float32(near)


def line(points, step=.12):
    """Points close together on a line through points (x, y on the workpiece), just above the plate."""
    out = []
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        n = max(1, math.ceil(math.dist((ax, ay), (bx, by)) / step))
        out += [(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n + 1)]
    return np.array([(WIRE[0] + x, WIRE[1] + y, TOP + .05) for x, y in out])


def picture(view, layers, x, y, way):
    moves = {"": (0, 0, 0), "x": (x, 0, 0), "y": (0, -y, 0)}
    colour, depth = np.ones((*view.size[::-1], 3), np.float32), np.full(view.size[::-1], -1e6, np.float32)
    for (group, layer), drawn in layers.items():
        if layer == 0:
            c, d = view.moved(drawn, moves[group])
            near = d > depth
            colour[near], depth[near] = c[near], d[near]
    # dark lines where the depth jumps or bends: the edges of the parts
    known = np.maximum(depth, -2000)
    bend = np.zeros_like(depth)
    bend[1:-1] = np.abs(known[2:] + known[:-2] - 2 * known[1:-1])
    bend[:, 1:-1] = np.maximum(bend[:, 1:-1], np.abs(known[:, 2:] + known[:, :-2] - 2 * known[:, 1:-1]))
    colour *= (1 - .6 * np.clip((bend - 1.2) / 2, 0, 1))[..., None]
    for points, tint, thick in ((contour.gear(), (.25, .25, .27), 1), (way, (.90, .10, .10), 2)):
        if len(points) > 1:
            p = view.project(line(points) + moves["y"])
            for i in range(-thick, thick + 1):
                for j in range(-thick, thick + 1):
                    u, v = np.rint(p[:, 0]).astype(int) + i, np.rint(p[:, 1]).astype(int) + j
                    ok = (u >= 0) & (u < view.size[0]) & (v >= 0) & (v < view.size[1])
                    u, v, d = u[ok], v[ok], p[ok, 2]
                    ok = d > depth[v, u] - 1.0
                    colour[v[ok], u[ok]] = tint
    for (group, layer), drawn in sorted(layers.items(), key=lambda item: -item[0][1]):      # water, then the acrylic
        if layer:
            c, d = view.moved(drawn, moves[group])
            near = d > depth
            share = .22 if layer == 1 else .25
            colour[near] = colour[near] * (1 - share) + c[near] * share
    image = Image.fromarray((np.clip(colour, 0, 1) * 255).astype(np.uint8))
    return image.resize((view.size[0] // FINE, view.size[1] // FINE), Image.LANCZOS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("record")
    parser.add_argument("out")
    parser.add_argument("--view", choices=VIEWS, default="cut")
    parser.add_argument("--size", type=int, nargs=2, default=(900, 900))
    parser.add_argument("--only", type=int, help="number of one picture")
    a = parser.parse_args()
    with open(a.record, encoding="utf-8") as f:
        rows = [[float(w) for w in text.split()] for text in f if text[:1].isdigit()]
    view = View(a.view, a.size)
    layers = {key: view.draw(parts) for key, parts in scene().items()}
    os.makedirs(a.out, exist_ok=True)
    for k, (_t, x, y) in enumerate(rows):
        if a.only in (None, k):
            picture(view, layers, x, y, [(0.0, 0.0), *[(r[1], r[2]) for r in rows[:k + 1]]]).save(os.path.join(a.out, f"{a.view}_{k:03d}.png"))


if __name__ == "__main__":
    main()
