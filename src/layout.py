# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Assembly layout of EnderSpark-NX. Upstream ships no assembly file: positions come from the parts'
shared hole patterns where they exist (steel frame / feeder frame share coordinates; the Y holders' screws
sit in the 4040 slots) and otherwise from the upstream photos (Photos/V2.jpg, CAD.jpg, wirefeeder.png).

Machine axes: X along the X beam (right +), Y along the Y rail (back +), Z up. Origin: the Y rail's
centre line, at the floor under it. Each entry: (part document name, component label, placement)."""
import FreeCAD as App

V, R, P = App.Vector, App.Rotation, App.Placement


def rot(*steps):
    """Compose rotations given as (axis letter, degrees), applied in order."""
    r = R()
    for ax, deg in steps:
        r = R({"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[ax], deg).multiply(r)
    return r


# ---- head, in the feeder frame's own coordinates (the steel frame shares them)
HEAD = [
    ("ES_HD_102_FeederFrame", "Feeder frame", P()),
    ("ES_HD_101_SteelFrame", "Steel frame", P(V(0, 0, 4), R())),          # on the feeder frame's 4 mm lap
    ("ES_HD_107_WaterNozzle", "Water nozzle", P(V(108, 90, 16), rot(("z", 180)))),
    ("ES_HD_108_WireGuide", "Wire guide (left arm)", P(V(0.5, 72.75, 8), rot(("z", -90)))),
    ("ES_HD_108_WireGuide", "Wire guide (bottom arm)", P(V(54.4, -0.5, 8), R())),
    ("ES_PP_909_Bearing625Ceramic", "Ceramic bearing (bottom left)", P(V(6, 5.5, 8), R())),
    ("ES_PP_909_Bearing625Ceramic", "Ceramic bearing (bottom right, lower wire guide)", P(V(101.9, 5, 8), R())),
    ("ES_HD_109_Spacer", "Spacer (behind the bottom-left bearing)", P(V(6, 5.5, -12), R())),
    ("ES_PP_904_Nema17", "Extruder motor", P(V(22.5, 149, 0), R())),
    ("ES_PP_904_Nema17", "Tensioner motor", P(V(98, 149, 0), R())),
    ("ES_HD_103_XCarriage", "X carriage", P(V(35, 92, -16), rot(("x", 90)))),
]
# the head sub-assembly in the machine: frame plane vertical (XZ), in front of the X beam
HEAD_IN_MACHINE = P(V(-60, -39, 141), rot(("x", 90)))

# ---- X axis drive (approximate: upstream gives no assembly; checked for clearance)
XDRIVE = [
    ("ES_PP_902_MGN12Rail", "MGN12 rail", P(V(-150, -10, 250), rot(("x", 90)))),
    ("ES_PP_903_MGN12HBlock", "MGN12H block", P(V(0, -10, 250), rot(("x", 90)))),
    ("ES_HD_104_XMotorSupport", "X motor support (on top of the X beam)", P(V(-110, 45, 264), R(App.Matrix(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0)))),
    ("ES_HD_105_XBearingHolderL", "X bearing holder left", P(V(-156, 20, 240), R(App.Matrix(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0)))),
    ("ES_HD_106_XBearingHolderR", "X bearing holder right", P(V(150, 20, 240), R(App.Matrix(0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0)))),
    ("ES_PP_905_LeadScrewX", "X lead screw (behind the beam)", P(V(-150, 30, 250), rot(("y", 90)))),
    ("ES_PP_901_Tr8AntiBacklashNut", "X nut", P(V(-10, 30, 250), rot(("y", 90)))),
]

# ---- Y axis at the front end of the 4040 rail (rail ends at Y -190 / +190)
YAXIS = [
    ("ES_YA_204_YBearingMotorHolderAlu", "Y bearing + motor holder (aluminium)", P(V(-20, -190, 40), rot(("x", 90)))),
    ("ES_PP_907_Bearing698", "Y front bearing 698", P(V(0, -190, 74), rot(("x", 90)))),
    ("ES_PP_904_Nema17", "Y motor", P(V(55.035, -190, 40), rot(("x", 90)))),
    ("ES_PP_910_PulleyGT2_60T", "Y pulley 60T (lead screw)", P(V(0, -200, 74), rot(("x", 90)))),
    ("ES_PP_911_PulleyGT2_20T", "Y pulley 20T (motor)", P(V(55.035, -200, 40), rot(("x", 90)))),
    ("ES_PP_906_LeadScrewY", "Y lead screw", P(V(0, -205, 74), rot(("x", -90)))),   # y -205 .. 195: pulley, front and rear 698
    ("ES_PP_901_Tr8AntiBacklashNut", "Y nut", P(V(0, -20, 74), rot(("x", -90)))),
    ("ES_YA_201_YBearingHolder", "Y rear bearing holder", P(V(20, 191, 40), rot(("x", 90), ("z", 180)))),
    ("ES_PP_907_Bearing698", "Y rear bearing 698", P(V(0, 191, 74), rot(("x", -90)))),
]

# ---- tank on the Y bed, the head's lower arm inside it
TANK = [
    ("ES_TK_410_WaterTank", "Water tank (acrylic, laser cut)", P()),
    # plate (local x -6..226, y -206..26) centred in the 244 mm tank's 234 mm interior: 1 mm to each wall
    ("ES_TK_401_FixturePlate", "Fixture plate", P(V(12, 212, 5), R())),
    # outside corner braces: their 2 mm walls hug the tank corners, the cap rests on the wall tops
    ("ES_TK_403_CornerBrace", "Corner brace (front left)", P(V(-2, -2, -5), R())),
    ("ES_TK_403_CornerBrace", "Corner brace (front right)", P(V(246, -2, -5), rot(("z", 90)))),
    ("ES_TK_403_CornerBrace", "Corner brace (back right)", P(V(246, 246, -5), rot(("z", 180)))),
    ("ES_TK_403_CornerBrace", "Corner brace (back left)", P(V(-2, 246, -5), rot(("z", 270)))),
]
TANK_IN_MACHINE = P(V(-122, -122, 120), R())   # centred on the bed; fixture plate top at Z 130, 4 mm under the lower guide

# ---- electronics box panel, beside the machine
EBOX = [
    ("ES_EB_501_FrontPanel", "Front panel", P()),
    ("ES_EB_502_LabelInlay", "Label inlay", P()),
    ("ES_EB_503_RJ45Plug", "RJ45 plug", P(V(-40, 60, 0), R())),
]
EBOX_IN_MACHINE = P(V(300, -150, 80), rot(("x", 90)))

# ---- Ender-3 V2 frame (nominal)
FRAME = [
    ("ES_FR_921_Ext4040_YRail", "Y rail 4040", P(V(0, -190, 20), rot(("z", 90)))),
    ("ES_FR_922_Ext2040_Cross", "Base crossbar front", P(V(-175, -120, 0), R())),
    ("ES_FR_922_Ext2040_Cross", "Base crossbar rear", P(V(-175, 120, 0), R())),
    ("ES_FR_923_Ext2040_Upright", "Z upright left", P(V(-165, 0, 20), rot(("y", -90)))),
    ("ES_FR_923_Ext2040_Upright", "Z upright right", P(V(185, 0, 20), rot(("y", -90)))),
    ("ES_FR_924_Ext2020_Top", "Top bar", P(V(-175, 0, 440), R())),
    ("ES_FR_925_Ext2020_XBeam", "X beam", P(V(-165, 0, 240), R())),
]

SUBASSEMBLIES = [
    ("ES_AS_100_Head", "Wire feeder head", HEAD, HEAD_IN_MACHINE),
    ("ES_AS_200_YAxis", "Y axis drive", YAXIS, P()),
    ("ES_AS_300_XDrive", "X axis drive", XDRIVE, P()),
    ("ES_AS_400_Tank", "Water tank", TANK, TANK_IN_MACHINE),
    ("ES_AS_500_EBox", "Electronics box panel", EBOX, EBOX_IN_MACHINE),
    ("ES_AS_900_Ender3V2Frame", "Ender-3 V2 frame (nominal)", FRAME, P()),
]
