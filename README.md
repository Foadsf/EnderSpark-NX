# EnderSpark-NX

A fully parametric, FLOSS rebuild of **[EnderSpark](https://github.com/Almostcompletedprojects/EnderSpark)**, the conversion of a Creality Ender-3 V2 printer into a wire-EDM machine, in **FreeCAD 1.1** with **[NX-Style](https://github.com/Foadsf/freecad-nxstyle)** (its PMI/MBD, tolerance stack-up, assembly clearance, volume claims, Strata PLM and the bundled SheetMetal, LCInterlocking and DFM add-ons).

Upstream ships its mechanical CAD only as dumb STEP files exported from Fusion 360. Here every part is a native parametric model: PartDesign or SheetMetal features on fully constrained sketches, with every driving dimension taken from one master parameter sheet. The STEP files were used only as dimensional references, and every rebuilt part is checked against its STEP (volume, bounding box, hole diameters).

**Licence:** CERN Open Hardware Licence Version 2 – Strongly Reciprocal (CERN-OHL-S-2.0), the same as upstream (`LICENSE`). Original design © Almostcompletedprojects (EnderSpark); this rebuild is a modified version under the same licence. Fonts: DejaVu Sans Bold (`fonts/LICENSE_DEJAVU.txt`).

> **Safety (from upstream):** the arc generator runs above SELV in a wet environment and emits strong EMF. Treat it as a lethal risk. Read the upstream README before building.

## What is here

| Folder | Content |
|---|---|
| `params/` | `EnderSpark_Params.FCStd`: the master spreadsheet (alias per driving dimension); `parameters.csv`, the same as a table |
| `parts/` | The part documents (`.FCStd`) by module: `head/`, `yaxis/`, `tank/`, `ebox/`, `std/` (purchased, simplified), `frame/` (Ender-3 V2 extrusions, nominal) |
| `assy/` | Assemblies: `ES_AS_000_Machine` (top level), sub-assemblies `ES_AS_100…900`, `ES_AS_001_MachineComponents` (flattened, for component-level analysis) |
| `drawings/` | Drawings of the documented parts, PDF and DXF, with the PMI inherited |
| `flat/` | Flat patterns and cutting files: steel frame and aluminium holder (DXF), tank panels (DXF, SVG) |
| `export/step/`, `export/step_ap242/` | STEP of every part and the assemblies; STEP AP242 with semantic PMI of the documented parts |
| `packages/` | Strata release packages (checksummed manifests, zips) |
| `bom/` | Bill of materials (`BOM.csv`, `BOM.md`) |
| `verification/` | Per-part comparison with upstream, clearance and volume-claim reports, inspection plans, stack-up report, DFM results |
| `reference/upstream/` | Measurements and three-view plots of every upstream STEP |
| `src/`, `tools/` | The build: headless part build, GUI stages run inside FreeCAD with NX-Style, measurement and report tools |
| `dfm/` | DFM process definitions added to the DFM add-on's process library (FDM printing, CNC profile cutting) |

<!-- SECTIONS BELOW ARE FILLED AT THE END OF THE BUILD -->
