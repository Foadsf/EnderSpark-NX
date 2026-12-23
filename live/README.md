# The machine, live: cut a gear before anything is built

The CAD model of this repository runs as a *virtual twin*, with a control panel in front of it. [FreeCAD NX-Style](https://github.com/Foadsf/freecad-nxstyle) turns the assembly into a machine with motors, [MyLibreLab](https://github.com/MyLibreLab/MyLibreLab) is the panel and the controller. The slides, their travel, the masses and the drives are those of the model and of upstream's published data.

![The panel and the machine during the same cut](../docs/img/live/cut.gif)

*Left: the panel in MyLibreLab. Right: the machine at the positions recorded in the same run, drawn afterwards from the meshes of the CAD model (`export/urdf`). Blue is the water in the tank, red is the cut so far.*

## What it found

| Try | What happens on the panel | Meaning |
|---|---|---|
| Press START, then CUT | The gear is cut 40.000 mm wide, at most 0.01 mm beside the line. | Belt 1:3, screw 2 mm, 16 microsteps: **4800 steps per mm**. |
| Set *Microsteps per mm* to 4000, the value in [upstream's firmware](https://github.com/Almostcompletedprojects/EnderSpark/blob/main/Firmware/Ender3V2/Configuration.h) | The controller counts a perfect gear, the wire cuts one of **33.33 mm** instead of 40. | The published firmware and the published drive do not belong together. Check one of them on the machine before the first part. |
| Set *Feed* to 10 mm/s | The motors stall at once. The controller goes on counting as if nothing had happened. | Steppers without encoders do not notice. Upstream's homing speed is 50 mm/s, 4500 turns per minute at the motor: the twin moves 0.2 mm instead of 40. |
| *Go to X* 70 | The head stops at 60.3 mm, where the nozzle meets the tank's wall. *POSITION WRONG* comes on. | Upstream's start-up commands switch the software end stops off (`M211 S0`), so nothing else prevents this. |
| STOP during the cut, then START | The power is gone at once. After START the wire goes back to the start, and is a few hundredths of a millimetre off. | The motors ran out a little when they lost their power. A machine has to be homed again after an emergency stop. |

![4000 microsteps per mm: grey is what the drivers have counted, red is where the wire is](../docs/img/live/wrong_steps.png)

## Run it yourself

You need 64 bit Windows, Python 3.9 or newer on the `PATH`, and MyLibreLab with the mechanism interface ([MyLibreLab#111](https://github.com/MyLibreLab/MyLibreLab/pull/111)). FreeCAD is not needed for this.

1. Open `live/Main.vlogic` in MyLibreLab and start it. *Connected* comes on after a few seconds.
2. START gives the motors power. CUT cuts the gear, which takes about 50 seconds.
3. Change a setting and cut again. After lost steps, stop and start the diagram: that puts the machine back to its beginning.

The model in FreeCAD should be able to follow the panel. This way has been tested with other machines, but not yet with this one: open `assy/ES_AS_002_LiveMachine.FCStd` in FreeCAD NX-Style ([freecad-nxstyle#97](https://github.com/Foadsf/freecad-nxstyle/pull/97)), start the diagram, and choose *Application > Motion > Machine > Watch Machine* with the port 19110.

Without MyLibreLab, `python tools/check_live.py` makes the same cuts and compares them with the drawn contour. Its result is in [`verification/live_check.txt`](../verification/live_check.txt).

## How the panel works

![The diagram behind the panel](../docs/img/live/diagram.png)

- *PID_Limited*, used only as an integrator, adds up the feed over the machine's time. That is the way along the contour. It stands still without power, so nothing jumps at START.
- *Taught_Positions* holds the corners of the path and moves both axes so that they arrive together. When it isn't cutting it follows *Go to X, Y*.
- The positions times *Microsteps per mm* are the targets of the two stepper drivers. The drivers may go 1.2 times as fast as the feed and no faster.
- The plot shows both the counted and the true position. The true one is known only in a twin; a real machine needs a scale or a dial gauge for it.
- Along Y the tank moves and not the wire, so the sign of Y is turned round.

## What is measured, published and assumed

![The machine during the cut](../docs/img/live/machine.png)

| From | Values |
|---|---|
| this repository | travel of the slides before something hits (`verification/assembly_check.txt`), masses from the solids and their densities: 0.83 kg on X, 5.6 kg on Y with water and workpiece |
| upstream | belt 1:3, T8 screw with 2 mm lead, NEMA 17, 16 microsteps, 500 mm/s², homing at 50 mm/s, tank of about 4 kg |
| **assumed** | motor: 0.2 N m holding torque, half of it left at 2500 steps/s, rotor 54 g cm², damping; 30 N drag on each slide; catalogue masses of motors and rail block; 50 mm of water |

So the feed at which steps are lost, between 6 and 8 mm/s here, is an estimate until a motor is measured. The size of the gear, the 33.33 mm and the end of the travel do not depend on the assumptions. Real cutting is far slower: upstream gives 3 mm per *minute* for 10 mm of aluminium.

**Not simulated:** the spark, the gap and its control, the wire's tension and bending, flushing, moving water, play and elasticity. The lead screws, pulleys and guide bearings stand still in the model; their inertia is in the motor's. The workpiece, its stand and the wire (drawn thicker than its 0.25 mm) were added for this demonstration.

**It is not a controller for the real machine.** A panel on a desktop computer sends its points unevenly. In the check with late points no step is lost, but the wire is up to 0.23 mm beside the line. In a real machine the contour belongs in the firmware, and the emergency stop in hardware. Nothing here was tried on a real EnderSpark.

## Files

| File | Content |
|---|---|
| `live/Main.vlogic` | the panel and its diagram |
| `live/enderspark.fmu` | the exported machine for Windows; `python live/enderspark.fmu --describe` lists its signals |
| `assy/ES_AS_002_LiveMachine.FCStd` | the assembly with joints, motors, sensors and masses |
| `src/contour.py` | the gear; `python src/contour.py` prints it for *Taught_Positions* |
| `src/live_machine.py` | builds the assembly from `src/layout.py` and `src/joints.py`, checks it and exports the machine |
| `tools/live_pictures.py` | draws the machine at recorded positions, without FreeCAD and without a graphics card |
| `tools/check_live.py` | the cuts by script, with cases that must fail |

Build it again with `python tools/fcrun.py nx --gb 6 --timeout 1500 src/live_machine.py`, which needs NX-Style and JModelica.

An `*.fmu` file is a program: open only files from people you trust. This one was made by FreeCAD NX-Style (LGPL-2.1-or-later) with [JModelica](https://github.com/JModelica/JModelica), whose run-time library is in it (GPL-3.0, the libraries in it have licences of their own). The machine and the panel are under this repository's CERN-OHL-S-2.0.
