# SPDX-License-Identifier: CERN-OHL-S-2.0
"""README images (pure Python): crops the FreeCAD renders of step readme_shots (docs/img/readme), renders the
rev C drawing and the cutting DXFs, and charts the wire-alignment stack-up.  usage: python tools/readme_images.py"""
import os
import re

import fitz
import matplotlib
from PIL import Image, ImageChops

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "img", "readme")
BLUE, ORANGE, INK, INK2, SURFACE = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#fcfcfb"


def crop(path, margin=28):
    """Trim the white border of a render, keeping a margin."""
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).getbbox()
    if box:
        l, t, r, b = box
        im = im.crop((max(l - margin, 0), max(t - margin, 0), min(r + margin, im.width), min(b + margin, im.height)))
    im.save(path, optimize=True)
    return im.size


def drawing(pdf, name, width=1600):
    page = fitz.open(os.path.join(ROOT, pdf))[0]
    zoom = width / page.rect.width
    page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(os.path.join(OUT, name + ".png"))


def dxf(path, name, colour, title):
    import ezdxf
    from ezdxf import bbox
    doc = ezdxf.readfile(os.path.join(ROOT, path))
    msp = doc.modelspace()
    ext = bbox.extents(msp)
    fig, ax = plt.subplots(figsize=(8, 8 * ext.size.y / max(ext.size.x, 1)), dpi=160)
    for e in msp:
        t = e.dxftype()
        try:
            if t == "LINE":
                ax.plot([e.dxf.start.x, e.dxf.end.x], [e.dxf.start.y, e.dxf.end.y], color=colour, lw=1.0)
            elif t in ("ARC", "CIRCLE", "LWPOLYLINE", "POLYLINE", "SPLINE", "ELLIPSE"):
                pts = list(e.flattening(0.05)) if hasattr(e, "flattening") else []
                if not pts and t == "LWPOLYLINE":
                    pts = [(p[0], p[1]) for p in e.get_points()]
                if pts:
                    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=colour, lw=1.0)
        except Exception:
            continue
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    fig.savefig(os.path.join(OUT, name + ".png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def stackup_chart():
    def read(fname):
        t = open(os.path.join(ROOT, "verification", fname), encoding="utf-8").read()
        wc = float(re.search(r"worst case\s+([\d.]+)", t).group(1))
        ars = float(re.search(r"adjusted RSS \(1\.5 x RSS\)\s+([\d.]+)", t).group(1))
        ppm = float(re.search(r"out of spec:.*\(([\d.]+) ppm\)", t).group(1))
        return wc, ars, ppm
    a, p = read("stackup_wire_alignment.txt"), read("stackup_wire_alignment_proposal.txt")
    methods = ["Worst case", "Adjusted RSS (1.5 × RSS)"]
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=170)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    x = range(len(methods))
    w = 0.36
    for i, (vals, colour, lab) in enumerate(((a, BLUE, f"As designed (Monte Carlo: {a[2]:,.0f} ppm out)"),
                                             (p, ORANGE, f"Proposal, holder doweled (Monte Carlo: {p[2]:,.0f} ppm out)"))):
        xs = [k + (i - 0.5) * (w + 0.02) for k in x]
        bars = ax.bar(xs, vals[:2], width=w, color=colour, label=lab, zorder=3)
        for b, v in zip(bars, vals[:2]):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.006, f"±{v:.3f}", ha="center", va="bottom", fontsize=9,
                    color=INK)
    ax.axhline(0.1, color=INK2, lw=1.2, ls=(0, (4, 3)), zorder=4)
    ax.set_xlim(-0.6, 2.05)                     # room right of the bars for the requirement label
    ax.text(2.03, 0.104, "requirement\n±0.100 mm", ha="right", va="bottom", fontsize=8.5, color=INK2)
    ax.set_xticks(list(x))
    ax.set_xticklabels(methods, color=INK, fontsize=9.5)
    ax.set_ylabel("wire alignment in X, ± mm", color=INK2, fontsize=9)
    ax.tick_params(axis="y", colors=INK2, labelsize=8.5)
    ax.set_ylim(0, max(a[0], p[0]) * 1.22)
    ax.grid(axis="y", color="#e4e3df", lw=0.8, zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bdbcb6")
    ax.set_title("Wire alignment stack-up: lower guide to upper ruby guide", loc="left", fontsize=11, color=INK)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right", labelcolor=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "stackup.png"), facecolor=SURFACE)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    sizes = {}
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".png") and not f.startswith(("drawing_", "flat_", "stackup")):
            sizes[f] = crop(os.path.join(OUT, f))
    drawing("drawings/ES_YA_204_YBearingMotorHolderAlu.pdf", "drawing_alu_holder")
    drawing("drawings/ES_HD_107_WaterNozzle.pdf", "drawing_water_nozzle")
    dxf("flat/ES_HD_101_SteelFrame_flat.dxf", "flat_steel_frame", "#b5121b", "Steel frame, 4 mm S235: laser-cutting outline")
    dxf("flat/ES_YA_204_YBearingMotorHolderAlu_flat.dxf", "flat_alu_holder", "#3c3f44",
        "Y bearing + motor holder, 6 mm 6082: cutting outline (rev C)")
    dxf("flat/ES_TK_410_WaterTank_panels.dxf", "flat_tank", "#1c6aa8", "Water tank: five 5 mm acrylic panels, tab joints")
    stackup_chart()
    for k, v in sizes.items():
        print(f"{k}: {v[0]} x {v[1]}")


if __name__ == "__main__":
    main()
