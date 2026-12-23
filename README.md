<h1 align="center">EnderSpark-NX</h1>

<p align="center"><b>A Creality Ender-3 V2 turned into a wire-EDM machine, rebuilt as fully parametric open-source hardware in FreeCAD.</b></p>

<p align="center">
  <a href="LICENSE"><img alt="Licence: CERN-OHL-S-2.0" src="https://img.shields.io/badge/licence-CERN--OHL--S--2.0-2a78d6"></a>
  <img alt="FreeCAD 1.1" src="https://img.shields.io/badge/FreeCAD-1.1.4-c0392b">
  <a href="https://github.com/Foadsf/freecad-nxstyle"><img alt="Built with NX-Style" src="https://img.shields.io/badge/built%20with-NX--Style-eb6834"></a>
  <a href="docs/mapping.md"><img alt="22 of 22 parts verified against upstream" src="https://img.shields.io/badge/parts%20vs%20upstream-22%2F22%20pass-1baf7a"></a>
  <a href="verification/assembly_check.txt"><img alt="Assembly gate: 0 failures" src="https://img.shields.io/badge/assembly%20gate-0%20failures-1baf7a"></a>
</p>

<p align="center"><img src="docs/img/readme/hero_machine.png" alt="The EnderSpark-NX machine: Ender-3 V2 frame, wire-feeder head on the X rail, acrylic water tank on the Y carriage" width="620"></p>

This is a rebuild of **[EnderSpark](https://github.com/Almostcompletedprojects/EnderSpark)**, Almostcompletedprojects' wire-EDM conversion of the Ender-3 V2, in **FreeCAD 1.1** with **[NX-Style](https://github.com/Foadsf/freecad-nxstyle)**. Upstream ships its mechanical CAD only as STEP files exported from Fusion 360. Here every part is a native parametric model: PartDesign or SheetMetal features on fully constrained sketches, every driving dimension on one master parameter sheet, each part checked against upstream's STEP.

**Licence:** CERN Open Hardware Licence Version 2 – Strongly Reciprocal (CERN-OHL-S-2.0), the same as upstream (`LICENSE`). Original design © Almostcompletedprojects (EnderSpark); this rebuild is a modified version under the same licence. Fonts: DejaVu Sans Bold (`fonts/LICENSE_DEJAVU.txt`).

> **Safety (from upstream):** the arc generator runs above SELV in a wet environment and emits strong EMF. Treat it as a lethal risk. Read the upstream README before building.

## At a glance

| | |
|---|---|
| **Parts** | 23 upstream STEP parts rebuilt parametrically; all 22 with a measurable reference pass against it ([mapping](docs/mapping.md)). 293 named parameters drive them. |
| **Manufacturing** | Sheet-metal flat patterns, laser-cut tank panels, DFM on every part, checked against upstream's own STEP |
| **Tolerancing** | ISO GPS PMI on six functional parts, STEP AP242 with semantic PMI, A3 drawings that inherit it, and a wire-alignment stack-up |
| **Release** | Strata versions V1–V3, release packages with checksummed manifests, and two ECOs (ES-YA-204 rev C) |
| **Assembly** | A joint graph with measured evidence: 43 components, 0 failures, 0 hard interferences; a URDF with the slides' travel |
| **Live** | A virtual twin of the X and Y drives with a MyLibreLab panel that cuts a gear, checked by script ([live](live/README.md)) |
| **Findings about upstream** | Y lead screw out of level, wire alignment outside ±0.1 mm, thin printed walls, a fixture plate that doesn't fit the tank, and steps per mm that don't fit the drive; details [below](#findings-about-upstreams-design) |

## Live: cut a gear on the virtual machine

<p align="center"><a href="live/README.md"><img src="docs/img/live/cut.gif" alt="The MyLibreLab panel cuts a gear while the machine moves" width="900"></a></p>

The model also runs. NX-Style puts stepper motors on the X and Y slides of the assembly and exports it as one file, a *virtual twin*; [MyLibreLab](https://github.com/MyLibreLab/MyLibreLab) is its control panel. With the published belt and screw the panel cuts a 40 mm gear to 40.000 mm. With the 4000 steps/mm of upstream's published firmware the same gear comes out at **33.33 mm**, and at the firmware's homing speed the simulated motors stall. Both are cheaper to find here than in the water. [Try it, and see what is simulated and what isn't](live/README.md).

## Gallery

<table>
  <tr>
    <td align="center"><img src="docs/img/readme/head_front.png" alt="Wire-feeder head, front view" width="300"><br><sub><b>Wire-feeder head</b>: red steel C-frame, copper feeder frame, brass lower wire guides, ceramic guide bearings, cooling nozzle</sub></td>
    <td align="center"><img src="docs/img/readme/head_iso.png" alt="Wire-feeder head, isometric" width="380"><br><sub><b>Head, isometric</b>: extruder and tensioner motors behind the feeder frame</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/readme/xdrive.png" alt="X drive" width="340"><br><sub><b>X drive</b>: MGN12 rail and block, T8 lead screw in printed bearing holders, NEMA 17 with a 1:3 GT2 belt reduction</sub></td>
    <td align="center"><img src="docs/img/readme/yaxis.png" alt="Y axis" width="340"><br><sub><b>Y axis</b>: 6 mm aluminium bearing and motor holder (rev C), 1:3 belt reduction, 400 mm T8 screw</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/readme/tank.png" alt="Water tank" width="340"><br><sub><b>Water tank</b>: five 5 mm acrylic panels with tab joints, printed corner braces and an 11 × 11 nut-trap fixture plate, on the Y carriage</sub></td>
    <td align="center"><img src="docs/img/readme/ebox.png" alt="Electronics box front panel" width="260"><br><sub><b>Electronics box panel</b>: engraved front panel with a two-colour label inlay. The RJ45 plug shown beside it mounts in the aluminium enclosure, which upstream doesn't supply (separate unit, not in the machine)</sub></td>
  </tr>
</table>

### Parts

<table>
  <tr>
    <td align="center"><img src="docs/img/readme/part_steel_frame.png" width="230" alt="Steel frame"><br><sub>Steel frame, 4 mm S235 (sheet metal)</sub></td>
    <td align="center"><img src="docs/img/readme/part_feeder_frame.png" width="230" alt="Feeder frame"><br><sub>Feeder frame (printed)</sub></td>
    <td align="center"><img src="docs/img/readme/part_alu_holder.png" width="230" alt="Aluminium Y holder"><br><sub>Y bearing + motor holder, 6 mm 6082, rev C</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/readme/part_water_nozzle.png" width="170" alt="Water nozzle"><br><sub>Cooling water nozzle (printed)</sub></td>
    <td align="center"><img src="docs/img/readme/part_wire_guide.png" width="200" alt="Wire guide"><br><sub>Lower wire guide (brass)</sub></td>
    <td align="center"><img src="docs/img/readme/part_fixture_plate.png" width="230" alt="Fixture plate"><br><sub>Fixture plate, 11 × 11 M4 nut traps</sub></td>
  </tr>
</table>

### Drawings, cutting files and tolerancing

<table>
  <tr>
    <td align="center" colspan="2"><img src="docs/img/readme/drawing_alu_holder.png" width="760" alt="Drawing of the aluminium holder, rev C"><br><sub><b>ES-YA-204 rev C</b>: A3 ISO drawing with the PMI inherited from the model (Ø19 H7 Ⓔ, positions, perpendicularity, flatness), stamped with its released revision</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/img/readme/flat_steel_frame.png" width="330" alt="Steel frame cutting outline"><br><sub>Steel frame flat pattern for laser cutting</sub></td>
    <td align="center"><img src="docs/img/readme/flat_tank.png" width="260" alt="Tank panels"><br><sub>Tank panels with tab joints (LCInterlocking)</sub></td>
  </tr>
  <tr>
    <td align="center" colspan="2"><img src="docs/img/readme/stackup.png" width="620" alt="Wire alignment stack-up chart"><br><sub>As designed, the upper ruby guide cannot hold ±0.1 mm. Doweling its holder to the steel frame brings the statistical result inside the requirement.</sub></td>
  </tr>
</table>

## What is here

| Folder | Content |
|---|---|
| `params/` | `EnderSpark_Params.FCStd`: the master spreadsheet (alias per driving dimension); `parameters.csv`, the same as a table |
| `parts/` | The part documents (`.FCStd`) by module: `head/`, `yaxis/`, `tank/`, `ebox/`, `std/` (purchased, simplified), `frame/` (Ender-3 V2 extrusions, nominal) |
| `assy/` | Assemblies: `ES_AS_000_Machine` (top level), sub-assemblies `ES_AS_100…900`, `ES_AS_001_MachineComponents` (flattened, for component-level analysis) |
| `live/` | The virtual twin and its control panel, with a guide; `assy/ES_AS_002_LiveMachine` is the assembly behind it |
| `drawings/` | Drawings of the documented parts, PDF and DXF, with the PMI inherited |
| `flat/` | Flat patterns and cutting files: steel frame and aluminium holder (DXF), tank panels (DXF, SVG) |
| `export/step/`, `export/step_ap242/`, `export/urdf/` | STEP of every part and the assemblies; STEP AP242 with semantic PMI of the documented parts; URDF of the machine's joint graph with one mesh per component |
| `packages/` | Strata release packages (checksummed manifests, zips) |
| `bom/` | Bill of materials (`BOM.csv`, `BOM.md`) |
| `verification/` | Per-part comparison with upstream, clearance and volume-claim reports, inspection plans, stack-up report, DFM results |
| `reference/upstream/` | Measurements and three-view plots of every upstream STEP |
| `src/`, `tools/` | The build: headless part build, GUI stages run inside FreeCAD with NX-Style, measurement and report tools |
| `dfm/` | DFM process definitions added to the DFM add-on's process library (FDM printing, CNC profile cutting) |

## Upstream STEP → parametric part

Every upstream STEP file has a parametric replacement, rebuilt from scratch and then compared with the STEP after the part document was saved, reopened and recomputed (`verification/<part>.json`). Tolerance is ±2 % volume and 0.05 mm bounding box unless the note says otherwise. The full table with notes is [`docs/mapping.md`](docs/mapping.md) (generated by `tools/mapping_table.py`).

| Result | Parts |
|---|---|
| Exact (Δ volume < 0.01 %, Δ bbox ≤ 0.001 mm) | feeder frame, X carriage, X motor support, X bearing holders L/R, spacer, Y bearing holders (both printed variants and the motor holder), fixture plate, nut-trap coupon, corner braces (3 types) |
| Exact volume, Δ bbox 0.036 mm | steel frame (SheetMetal base wall) |
| Within 1 % | wire guide −0.30 %, RJ45 plug −0.21 %, front panel −0.06 %, aluminium Y holder −0.75 % (slit-end and tongue blends simplified) |
| Documented approximations | water nozzle +3.40 % (helical ridge as five annular ridges; rounds left out); Tr8 nut +1.16 % (purchased part, no thread form) |
| Different by design | label inlay +12.9 %: same strings, sizes and baselines in DejaVu Sans Bold, because upstream's font is unknown |

Every sketch is fully constrained (the solver reports 0 degrees of freedom), and every dimension is an expression on the master sheet `params/EnderSpark_Params.FCStd` (293 named parameters, listed in `params/parameters.csv`). Purchased parts (MGN12 rail and block, NEMA 17, lead screws, bearings, pulleys) and the Ender-3 V2 extrusions are simplified models at catalogue dimensions; they have no upstream STEP to compare with.

## How it was built

- **Part build** (`src/build.py`, headless FreeCAD): one Python module per machine module (`src/parts_*.py`) writes the master sheet, then each part as a PartDesign Body. `src/esbuild.py` holds the sketch helpers (constrained profiles, slots, polygons, hole patterns) and `finish()`, which checks every sketch, saves, reopens, recomputes and writes the comparison with the upstream STEP.
- **GUI stages** (`src/gui_stage.py`, run inside FreeCAD with NX-Style on a hidden desktop under a memory ceiling, `tools/fcrun.py nx`): sheet metal, laser cut, assemblies, PMI and drawings, DFM, Strata PLM and exports. Each stage calls the same Python entry points as the NX-Style ribbon commands and writes `verification/gui_<stage>.json`.

## Sheet metal and laser cutting

- **Steel frame** (ES-HD-101, 4 mm S235) and **aluminium Y bearing + motor holder** (ES-YA-204, 6 mm 6082): SheetMetal *Base Wall* features made through NX-Style's sheet-metal application, then NX-Style *Flat Pattern*. The cutting outlines are in `flat/*_flat.dxf`. Both are flat parts, so the flat pattern equals the part outline; the check is that it reproduces the upstream outline (steel frame: exact).
- **Water tank** (ES-TK-410, 244 × 244 × 100 mm, 5 mm acrylic; upstream 240 × 240, widened so the fixture plate fits, see finding 4): five panels joined with LCInterlocking (*Laser Cut* application) tab joints, 4 tabs per edge; `flat/ES_TK_410_WaterTank_panels.dxf` / `.svg`. Continuous joints were tried first and split the floor (reported, see below).

## Assemblies

`assy/ES_AS_000_Machine.FCStd` places five sub-assemblies on the Ender-3 V2 frame: head (100), Y axis (200), X drive (300), tank (400) and frame (900). The electronics box (500) is a separate unit cabled to the machine. Upstream supplies only its front-panel parts, not the aluminium enclosure, so it has its own sub-assembly and is not placed in the machine. Each is a FreeCAD Assembly of App::Link components with grounded joints at the positions in `src/layout.py`. `ES_AS_001_MachineComponents` is the same machine flattened to components, because NX-Style's Clearance and Volume Claims do not descend into linked sub-assemblies (reported).

**How the assembly is validated.** Upstream gives no assembly, so positions are set in `src/layout.py` from the parts' own mating features and upstream's photos. Nothing collides, but that alone doesn't show that every part sits on what holds it, so three more layers check it:

1. **Joint graph** (`src/joints.py`): every component has one parent, a joint type (fixed, revolute, X or Y slide) and the evidence that must hold. That evidence is *contact*, or *n coaxial holes*, or a *declared* assumption with its reason.
2. **Interface probe** (`tools/interfaces.py`, headless FreeCAD): places every part where the layout puts it and measures gaps, coaxial holes across parts, interference at home, and interference with each slide at both ends of its travel. It also finds how far each slide can move before something hits. A built-in control (a part against a shifted copy of itself) must register as an overlap, or its "no interference" is not trusted. A boolean that fails is reported as unmeasured, never as a pass. NX-Style's clearance on the same assembly is the second instrument; it caught a clash the first version of the probe missed. `tools/pair_holes.py` finds the move that lines up two parts' hole patterns.
3. **Gate** (`tools/check_assembly.py`, `verification/assembly_check.txt`): fails on a component without a joint, a joint whose evidence does not hold, or any interference.

Result: **43 components, 42 joints, 0 failures, 4 declared assumptions.** The assumptions are the Ender-3 V2 base's side profiles for the two uprights (not modelled) and the X and Y nut brackets (not in upstream's files). NX-Style's clearance on the same machine: 0 hard interferences, 51 touching, 7 under 1 mm. One pair (tank against one corner brace) cannot be measured by the probe's boolean; NX-Style's clearance measures it as touching. The head is coaxial with the MGN12H block on all four holes (the 20 × 20 square on the feeder frame's tab, photo V1), and with the steel frame on six. Free travel, and what stops it:

| Axis | − direction | + direction |
|---|---|---|
| X (head) | 51.9 mm, wire guide reaches the tank wall | 60.3 mm, nozzle reaches the tank wall |
| Y (carriage and tank) | 90 mm, carriage reaches the front holder | 70 mm, tank's front wall reaches the nozzle |

The URDF (`export/urdf/enderspark_nx.urdf`, one mesh per component) has the same joints, with these travels as its limits, for viewing and motion checks in robotics tools.

Fixes the checks forced, against the first layout:
- The head was mounted 1 mm off an X carriage it doesn't use. It now sits on the block.
- The right X holder was 9.5 mm from its upright, the X motor support 1 mm off, and the spacer 4 mm off.
- The tank floated with nothing under it; the Ender-3 V2 Y carriage was missing.
- The X drive had no motor or pulleys.
- The 300 mm X screw did not reach its bearings; it is now 350 mm.

Added as purchased or simplified parts: the X motor with its 20T and 60T GT2 pulleys (upstream's 1:3 belt reduction) and a simplified Y carriage (ES-FR-926). **Not placed:** the X carriage (ES-HD-103, an L-bracket), whose holes match nothing on the block, rail or head; no photo shows where it goes.

Colours follow upstream's photos and the materials: red powder-coated steel frame, copper feeder frame, black printed head parts, blue printed axis parts, brass wire guide, transparent acrylic tank, black anodised extrusions.

**Clearance** (`verification/clearance_*.txt`, 1 mm clearance zone): on the flattened machine: 0 hard interferences and 0 containments; 41 touching contacts (all designed: bearing seats, rail on beam, tank braces on panels, plate on floor, screw in bearing); and 8 soft (under 1 mm), four of them the fixture plate's 1 mm clearance to the tank walls. At upstream's 240 mm tank the same check found 4 hard interferences, the plate against the four walls (1 mm deep, 1 150–1 160 mm³ each; finding 4). Three hard interferences found by the first run were fixed in the models: the MGN12H block channel depth, the aluminium holder's clamp tongue (0.6 mm into the Ø19 bore) and the X motor support position. The tank's own panel pairs and the lead screws in their nuts are excluded with pair rules, as designed press fits. The tab joints overlap by 64.5 mm³ per panel pair, which is the tabs' press-fit allowance (measured by the NX-Style maintainer on the full tank). The fixture plate is checked. At upstream's 240 mm tank it was a **real clash** with the four walls (finding 4 below), and the tank is now 244 mm.

**Volume claims** (`verification/volume_claims.txt`, image `docs/img/ES_AS_001_MachineComponents_claims.png`). Each module claims the union of its parts' bounding boxes. The head's claim is swept ±50 mm along X (`xtravel_half`), and a 1 × 2 × 50 mm keep-out runs along the wire from its tangent on the lower ceramic bearing. Result:

- No part enters the wire keep-out. The keep-out overlaps the head's claim by 9 mm³, because the wire runs through the head.
- The tank and electronics claims are clean.
- The other overlaps are where modules meet by design. The head's travel envelope covers the MGN12 rail it rides on (9 345 mm³). The Y holders' boxes overlap the 4040 rail they bolt to, and the X holder's overlaps the Z upright it clamps.

Box envelopes cannot separate an interface from a collision. The solid-geometry clearance above can, and with the 244 mm tank it finds no clash.

## PMI, drawings and tolerance stack-up

Six functional parts carry semantic PMI (NX-Style PMI, ISO GPS, ISO 8015 independency, ISO 2768-mK general tolerances): the aluminium and printed Y holders, the X bearing holder, the water nozzle, the wire guide and the steel frame. Each part has:

- datums, ISO 286 fits on the bearing seats with the envelope requirement Ⓔ where they must mate (ISO 14405), and position, perpendicularity, flatness and concentricity frames;
- NX-Style's PMI check, with no invalid annotation;
- an inspection plan (`verification/*_inspection_plan.txt`);
- STEP AP242 with the PMI as semantic data (`export/step_ap242/`);
- an A3 ISO 5457 / ISO 7200 drawing (`drawings/*.pdf`, `.dxf`) whose dimensions and frames are inherited from the PMI. The sheet notes say that dimensions not shown are defined by the model (ISO 16792).

**Wire alignment stack-up** (`verification/stackup_wire_alignment*.txt`). The requirement: the wire is vertical within ±0.1 mm in X between the lower guide (ceramic 625 bearing on the steel frame) and the upper ruby guide.

| | Worst case | Adjusted RSS | Monte Carlo (100 000) | Verdict |
|---|---|---|---|---|
| As designed: ruby-guide holder on the printed feeder frame | ±0.294 | ±0.216 | 36 760 ppm out | fails |
| Proposal: holder doweled to the steel frame | ±0.118 | ±0.091 | 0 ppm out | passes statistically, worst case just over |

The two largest contributors as designed are the printed feeder frame's hole position (FDM, ±0.1) and the M4 screws floating in the lap joint between the steel and printed frames (±0.075). Doweling the guide holder to the laser-cut steel frame takes both out of the loop. Upstream does not model the ruby-guide holder, so its offset is a stated assumption.

## Design for manufacture

DFM add-on (bundled with NX-Style), with two process definitions added in `dfm/`: FDM printing (0.8 mm minimum wall, 55–60° overhang) and CNC profile cutting. Every part is checked twice with the same rules: on upstream's STEP and on the rebuild, which share coordinates. That separates upstream's design from the rebuild's modelling (`verification/dfm_compare.json`; the rebuild alone in `verification/dfm_results.json`).

| Part | Upstream STEP | Rebuild | Whose |
|---|---|---|---|
| Water nozzle | 43 wall errors (down to 0.14 mm), 17 overhang errors | 10 wall errors (0.58 mm), 9 overhang errors | upstream's design; the rebuild is thicker (it rounds less) |
| X motor support | 5 overhang errors (79°) | the same | upstream: print orientation |
| X bearing holder L | 9 overhang errors, 1 bridge | 7 overhang errors, 1 bridge | upstream |
| X carriage | 3 overhang errors, 0.9 mm walls | the same | upstream |
| Feeder frame, Y holders | wall warnings (0.9–1.0 mm) | the same or fewer | upstream |
| Nut-trap coupon, corner brace | one 90° overhang each | the same | upstream: nut-trap roof, brace web |
| Wire guide | 3 thin walls (0.40 mm), 16 sharp corners | 2 thin walls (0.37 mm), 28 sharp corners | upstream: a turned/milled brass part, so these are tool-radius notes |
| Aluminium holder | **no findings** | rev A/B: 2 thin-web errors (0.20 mm, 0.12 mm after ECO-001) and 2 sharp internal corners; rev C: **no findings** | **the rebuild's**: fixed by ECO-002 ([`docs/ECO-002.md`](docs/ECO-002.md)) |
| Steel frame | none | none | |

The fixture plate was analysed through one cell (the nut-trap coupon is the identical cell): the 121-cell plate took over 20 minutes. The front panel is not analysed: its engraved lettering has thousands of faces and the analysis did not finish in 35 minutes.

## Version control, releases and change (Strata)

The repository is a Strata project. `step_plm` in `src/gui_stage.py` does the following:

1. **V1:** records every document and makes version V1 (the verified rebuild).
2. **Rev A:** releases the six documented parts with part numbers: ES-YA-204, ES-YA-201, ES-HD-105, ES-HD-107, ES-HD-108 and ES-HD-101.
3. **Packages:** publishes a release package for each part in `packages/<part>_<rev>/` with a zip and a checksummed manifest. Each holds the released FCStd, a STEP AP242 with semantic PMI, the drawing PDF, the inspection plan, the PMI checks and mass properties; the steel frame's also holds the wire-alignment stack-ups. NX-Style re-reads each package and checks every file against its manifest ("all files match").
4. **ECO-001** ([`docs/ECO-001.md`](docs/ECO-001.md)): changes `yal_by` on the master sheet from 34.5 to 34.0 mm. The aluminium holder, its PMI and its drawing follow through the expressions. A gate requires the changed part to recompute to one valid solid, and then the flat-pattern DXF and the drawing are re-exported.
5. **V2 and rev B:** makes version V2, compares V1 with V2 (the master sheet cell and the holder's geometry changed), releases ES-YA-204 rev B on V2, sets rev A to *Obsolete*, and publishes rev B (`packages/ES-YA-204_B`) and the obsolete rev A again (`packages/reissued/ES-YA-204_A`).

6. **ECO-002 and rev C** ([`docs/ECO-002.md`](docs/ECO-002.md)): rebuilds the aluminium holder's bearing clamp from corrected source, removing a 0.20 mm web that DFM flagged and upstream does not have. The gates are one valid solid and fewer DFM thin-web errors. Then V3, ES-YA-204 rev C, rev B set to *Obsolete* and reissued.

Release register: ES-HD-101 A, ES-HD-105 A, ES-HD-107 A, ES-HD-108 A, ES-YA-201 A (Released, V1); ES-YA-204 A (Obsolete, V1), B (Obsolete, V2), C (Released, V3).

Each part's drawing is stamped with the revision being released ("Revision A/B/C, Released", issue date) before Strata records the version. The released copy, and every package made from it, therefore states its own revision. All ten package drawings were checked: the five rev A parts read A, and ES-YA-204's packages read A, B and C, including the reissued obsolete A and B. The rev A history starts from the holder as it was first released (`ES_ALU_LEGACY=1` rebuilds it with the defect that ECO-002 removes).

The Strata store (`.strata/`) is local and not in git. The packages are in git, and `step_plm` rebuilds the history from scratch.

## Bill of materials

`bom/BOM.md` and `bom/BOM.csv` (`tools/bom.py`): the parts the assembly places, with part number, make/buy, material, process and mass from the verified volume, plus the two F688 bearings of the X lead screw, which the model does not place. The upstream alternatives that are rebuilt but not in this build's assembly are not counted. They are the printed variants of the Y motor holder (ES-YA-203) and the B-type rear holder (ES-YA-202), the nut-trap test coupon (ES-TK-402), and the inner and 60° corner braces (ES-TK-404, ES-TK-405).

## Findings about upstream's design

1. **Y lead-screw misalignment (ECO-001).** The aluminium Y holder's bearing axis is 34.5 mm above its base, while the rear holder's is 34.0 mm, so the Y lead screw runs 0.5 mm out of level over its length. Fixed in rev B ([`docs/ECO-001.md`](docs/ECO-001.md)).
2. **Wire alignment.** As designed, the upper guide is located through a printed part and a screwed lap joint, which cannot hold ±0.1 mm (stack-up above).
3. **Printability.** The water nozzle has walls below 0.8 mm, and three head parts have unsupported overhangs in any flat orientation (DFM above).
4. **The fixture plate does not fit in the tank.** Upstream's plate (`Plate.STEP`) is 232 × 232 mm. Upstream's tank (`Water_container.svg`, Makercase) is 240 mm outside, panels included, with 5 mm tabs, so 5 mm sheet and 230 × 230 mm inside. Laid on the floor, the plate overlaps every wall by 1 mm (clearance found 4 hard interferences of 1 150–1 160 mm³). **Fixed in this rebuild** by a parameter change: `tb_w` and `tb_d` are 244 mm, giving a 234 mm interior and 1 mm clearance on each side of the plate. The plate stays at upstream's size; the tank's cutting files are the 244 mm version.
5. **Steps per mm.** Upstream's README gives a 1:3 belt and a screw with 2 mm lead. With 200 steps and 16 microsteps that is 4800 steps/mm, but `DEFAULT_AXIS_STEPS_PER_UNIT` in the published `Configuration.h` is 4000 for X and Y, which would cut everything to 83.3 % of its size. One of the two must be out of date (4000 would fit a 1:2.5 belt). Shown on the virtual twin ([live](live/README.md)); not checked on a real machine.

## NX-Style issues found and reported

Reported to the NX-Style maintainer with repro steps, versions and logs:

1. LCInterlocking *Continuous* joints split an open box's floor into five solids (fixed on a branch, Foadsf/LCInterlocking#1).
2. `launch_nx.py` had no memory-capped way to run a user macro (fixed on branch `feat/launcher-run`).
3. Clearance and Volume Claims do not descend into linked sub-assemblies (worked around with a flattened assembly).
4. Clearance on the 121-pocket fixture plate against the slotted tank floor took over 20 minutes (one pair: 1 417 s in `distToShape`, 2.8 GB); fixed (#73), so the final run checks the plate.
5. Volume Claims counts a claim's *Source* object as a layout part (worked around with a hidden host object that consumes the sources).
6. Inherited tolerances rendered in micrometres ("± 50" for ±0.05, "+21" next to an H7), whatever the unit schema; Inherit PMI now writes the tolerance text in mm.
7. *Inherit PMI* ran before TechDraw had delivered a view's edges, so the X bearing holder's seats were not found; the build now waits for the edges (the maintainer's diagnosis).
8. The DFM add-on did not finish on the engraved front panel (>35 min), and has no machining process with tool-radius rules.
9. Release packages and AP242 exports of the sheet-metal parts contained the flat pattern instead of the formed part, which showed up as a "critical loss" on ES-YA-204's split hole (the maintainer found the cause; worked around in `gui_stage.py` until the fix merges).
10. `titleblock_ui.apply()` did not take the keys that `info()` returns (fixed upstream after this build).

11. A release package could carry a drawing whose title block names another revision, and still verify; packages now refuse that (#76). This build stamps each sheet before the version is recorded.

All eleven were fixed in NX-Style main during the build; item 8 by bundling a DFM fork with a "CNC Milling (3-axis)" process and a deadline the analysis honours (#75). NX-Style versions: main 2095ec3 for the part, sheet-metal, laser-cut and first DFM stages; 4068f75 for the drawings, Strata and assembly runs at the first commit; and, for the final release replay (ECO-002, display re-save, exports), the shared checkout as it moved to d13e197 (all fixes). That run started at 18:28 and d13e197 was committed at 18:35, so the NX-Style modules it loaded at start may be from the preceding main; the DFM add-on, loaded later, was the fork.

## Deliberate deviations from upstream

- Water tank 244 × 244 mm outside instead of 240 × 240, so the fixture plate fits (finding 4).
- Aluminium Y holder bearing axis 34.0 mm instead of 34.5, so the Y lead screw is level (ECO-001, rev B).
- Y lead screw 400 mm long: upstream gives no length, and it has to reach both bearings, which sit 381 mm apart.
- X lead screw 350 mm long: upstream gives no length, and it has to reach both X holders' bearings.

## Limitations

- **Assembly: checked, not surveyed.** Every joint is now backed by measured contact or coaxial holes, except 4 declared assumptions (see "How the assembly is validated"). Where upstream gives no evidence the arrangement is still a judgement: the X motor's side of the support, the Y carriage's shape, the base's side profiles and the X carriage, which is left out. The FreeCAD assemblies place components with grounded joints at the validated positions. The joint graph with its slides lives in `src/joints.py` and the URDF; of FreeCAD's own joints only the X and Y sliders are built, in `assy/ES_AS_002_LiveMachine`.
- The label inlay's font differs from upstream's.
- On three drawings an automatically placed callout overlaps a dimension: datum A on the wire guide's Ø2 H7, and the control frames on the steel frame's and X holder's seat diameters. The PMI is complete in the model and in the STEP AP242; only the sheet layout needs a manual touch.
- Purchased parts are simplified envelopes at catalogue dimensions.
- No FEM or thermal analysis; no electrical design (upstream's generator and electronics are outside this rebuild).

## How to rebuild

Windows, FreeCAD 1.1.4 and an NX-Style checkout (its launcher finds FreeCAD and the bundled add-ons). Set `NXSTYLE_DIR` to the checkout, or put it in a `freecad-nxstyle` folder next to this repository:

```powershell
python tools/fcrun.py cmd src/build.py                     # master sheet + all parts, verified against reference/upstream
python tools/fcrun.py nx --env ES_STEPS=sheetmetal,tank,assemblies,pmi,dfm,plm,exports src/gui_stage.py
python tools/bom.py; python tools/mapping_table.py > docs/mapping.md
```

`ES_ONLY=<part>` rebuilds one part. The upstream STEP files are measured by `tools/measure_step.py` into `reference/upstream/`; the build compares against those measurements, so the upstream repository is only needed to re-measure.
