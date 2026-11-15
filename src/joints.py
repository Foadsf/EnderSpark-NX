# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Joint graph of the EnderSpark-NX machine: every component has one parent, a joint type, and the evidence
that must hold in the assembled geometry (tools/check_assembly.py checks it against tools/interfaces.py).

Joint types: fixed (bolted/pressed/resting), prismatic_x / prismatic_y (linear guides, with travel), revolute
(a shaft in its bearing). Evidence:
  ("contact",)            the two components touch (gap < 0.05 mm)
  ("holes", n)            at least n holes of the two are coaxial within 0.1 mm (fasteners, axles)
  ("declared", reason)    an assumption that the geometry cannot show (a bracket upstream does not supply,
                          the Ender-3 V2 base that is not modelled); listed as such in the report
Labels are the component labels of src/layout.py."""

ROOTS = {
    "Y rail 4040": "machine frame (Ender-3 V2 base)",
}
# The electronics box (front panel, label inlay, RJ45 plug) is a separate unit with its own sub-assembly,
# not part of the machine (src/layout.py: EBOX_IN_MACHINE = None).

# travel each way from the modelled position that the axes must reach without interference (mm): X is the head's
# swept volume claim (xtravel_half); Y is an assumption (upstream states no work area). The probe also finds
# how far each axis can actually go (tools/interfaces.py), which the URDF uses as its joint limits.
TRAVEL = {"prismatic_x": 50.0, "prismatic_y": 60.0}

# child: (parent, joint type, evidence)
JOINTS = {
    # ---- frame (nominal Ender-3 V2)
    "Base crossbar front": ("Y rail 4040", "fixed", ("contact",)),
    "Base crossbar rear": ("Y rail 4040", "fixed", ("contact",)),
    "Z upright left": ("Base crossbar front", "fixed", ("declared", "Ender-3 V2 upright bolted to the base frame; "
                                                         "the base's side profiles are not modelled")),
    "Z upright right": ("Base crossbar front", "fixed", ("declared", "Ender-3 V2 upright bolted to the base frame; "
                                                          "the base's side profiles are not modelled")),
    "Top bar": ("Z upright left", "fixed", ("contact",)),
    "X beam": ("Z upright left", "fixed", ("contact",)),
    # ---- X axis
    "MGN12 rail": ("X beam", "fixed", ("contact",)),
    "MGN12H block": ("MGN12 rail", "prismatic_x", ("contact",)),
    "X bearing holder left": ("Z upright left", "fixed", ("contact",)),
    "X bearing holder right": ("Z upright right", "fixed", ("contact",)),
    "X motor support (on top of the X beam)": ("X bearing holder left", "fixed", ("contact",)),
    "X motor": ("X motor support (on top of the X beam)", "fixed", ("contact",)),
    "X pulley 20T (motor)": ("X motor", "fixed", ("holes", 1)),
    "X lead screw (behind the beam)": ("X bearing holder right", "revolute", ("holes", 1)),
    "X pulley 60T (lead screw)": ("X lead screw (behind the beam)", "fixed", ("holes", 1)),
    "X nut": ("MGN12H block", "fixed", ("declared", "nut-to-block bracket not in upstream's files")),
    # ---- head, on the MGN12H block
    "Feeder frame": ("MGN12H block", "fixed", ("holes", 4)),
    "Steel frame": ("Feeder frame", "fixed", ("holes", 3)),
    "Water nozzle": ("Feeder frame", "fixed", ("contact",)),
    "Wire guide (left arm)": ("Steel frame", "fixed", ("contact",)),
    "Wire guide (bottom arm)": ("Steel frame", "fixed", ("contact",)),
    "Ceramic bearing (bottom left)": ("Steel frame", "revolute", ("holes", 1)),
    "Ceramic bearing (bottom right, lower wire guide)": ("Steel frame", "revolute", ("holes", 1)),
    "Spacer (behind the bottom-left bearing)": ("Steel frame", "fixed", ("contact",)),
    "Extruder motor": ("Feeder frame", "fixed", ("holes", 4)),
    "Tensioner motor": ("Feeder frame", "fixed", ("holes", 4)),
    # ---- Y axis
    "Y bearing + motor holder (aluminium)": ("Y rail 4040", "fixed", ("holes", 2)),
    "Y rear bearing holder": ("Y rail 4040", "fixed", ("holes", 2)),
    "Y front bearing 698": ("Y bearing + motor holder (aluminium)", "fixed", ("contact",)),
    "Y rear bearing 698": ("Y rear bearing holder", "fixed", ("holes", 1)),
    "Y motor": ("Y bearing + motor holder (aluminium)", "fixed", ("contact",)),
    "Y pulley 20T (motor)": ("Y motor", "fixed", ("holes", 1)),
    "Y lead screw": ("Y front bearing 698", "revolute", ("holes", 1)),
    "Y pulley 60T (lead screw)": ("Y lead screw", "fixed", ("holes", 1)),
    "Y carriage (simplified)": ("Y rail 4040", "prismatic_y", ("contact",)),
    "Y nut": ("Y carriage (simplified)", "fixed", ("declared", "nut bracket of the simplified carriage; the "
                                                              "nut's own flange holes are not modelled")),
    # ---- tank, on the Y carriage
    "Corner brace (front left)": ("Y carriage (simplified)", "fixed", ("contact",)),
    "Corner brace (front right)": ("Y carriage (simplified)", "fixed", ("contact",)),
    "Corner brace (back right)": ("Y carriage (simplified)", "fixed", ("contact",)),
    "Corner brace (back left)": ("Y carriage (simplified)", "fixed", ("contact",)),
    "Water tank (acrylic, laser cut)": ("Corner brace (front left)", "fixed", ("contact",)),
    "Fixture plate": ("Water tank (acrylic, laser cut)", "fixed", ("contact",)),
}

# pairs that overlap by design (excluded from interference checks)
DESIGNED_OVERLAPS = [
    ("Y lead screw", "Y nut"), ("X lead screw (behind the beam)", "X nut"),
]
