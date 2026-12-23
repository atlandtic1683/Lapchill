#!/usr/bin/env python3
"""
Phase 2: 3D-print-ready modular Lapchill G14 cooling stand CAD generator.

Generates 8 support-free FDM printable parts sized for a 220 x 220 mm build
plate (all parts <= 215 x 215 x 200 mm, pre-oriented flat at min_z == 0.0),
colored full STEP assembly, watertight concatenated assembly STL, PRINT_GUIDE.md,
README.md, LICENSE.txt, strict trimesh bed-fit/watertight audit, and 2 preview
sheets (03_3d_print_assembled.png and 04_3d_print_bed_layout.png).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

import cadquery as cq
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import trimesh
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import Patch, Rectangle
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection

# =============================================================================
# LOCKED FUNCTIONAL GEOMETRY & 3D-PRINT PARAMETERS (ALL MILLIMETERS)
# =============================================================================

# Assembled outer frame envelope (matches Phase 1)
FRAME_W = 315.0  # X: 0 .. 315.0
FRAME_D = 275.0  # Y: 0 .. 275.0
FRAME_H = 90.0   # Z: 0 .. 90.0
BEAM_SECTION = 45.0

HALF_W = FRAME_W / 2.0  # 157.5 mm (X symmetry split)
HALF_D = FRAME_D / 2.0  # 137.5 mm (Y front/rear split)
INNER_CLEAR_W = FRAME_W - 2.0 * BEAM_SECTION  # 225.0 mm

# Wall thicknesses & FDM clearances
WALL_MIN = 4.0      # >= 3.2 mm minimum wall/rib thickness
WALL_OUTER = 4.5    # Solid cosmetic outer/top/bottom walls
RUNNER_FLOOR_T = 7.0  # Solid floor on upper runners for fan deck M4 nut pockets
REAR_BAFFLE_WALL_T = 6.0  # Solid front wall on rear crossbar for baffle M4 bolts
JOINT_CLR = 0.25    # Mating clearance for all interlocking joints
LAP_LEN = 20.0      # Stepped half-lap overlap length (+/- 10 mm across split)
CHAMFER_BOTTOM = 0.5  # Elephant-foot relief chamfer on build-plate face

# M4 fastener geometry (standard DIN 912 SHCS + DIN 934 hex nut)
M4_HOLE_DIA = 4.4
M4_CBORE_DIA = 8.0
M4_CBORE_DEPTH_FRAME = 5.0   # Flush head recess on 45 mm beams (M4x40 bolts)
M4_CBORE_DEPTH_PLATE = 3.5   # Flush head recess on 7.5 mm plates (M4x16 bolts)
M4_NUT_AF = 7.2              # 7.2 mm across flats (fits 7.0 mm DIN 934 M4 nut)
M4_NUT_DEPTH = 3.5           # 3.5 mm deep nut pocket (fits 3.2 mm M4 nut)

# Air-separation baffle + integrated 5 mm rear retention lip
# Seated at Phase 1 rear baffle plane Y = 222.5..230.0, X = 45..270 (0.25 mm side fit)
BAFFLE_T = 7.5
BAFFLE_Y0 = FRAME_D - BEAM_SECTION - BAFFLE_T  # 222.5 mm
BAFFLE_Y1 = FRAME_D - BEAM_SECTION             # 230.0 mm
BAFFLE_H = FRAME_H                             # 90.0 mm
LIP_RISE = 5.0                                 # 5.0 mm integrated lip (max Z = 95.0)
LIP_T = 3.0                                    # 3.0 mm thick PETG lip (Y = 227..230)
BAFFLE_TOTAL_H = BAFFLE_H + LIP_RISE           # 95.0 mm
BAFFLE_X0 = BEAM_SECTION + JOINT_CLR           # 45.25 mm
BAFFLE_X1 = FRAME_W - BEAM_SECTION - JOINT_CLR # 269.75 mm

# Baffle center clamping boss (projects forward into empty plenum, Y = 214.5..222.5)
BAFFLE_BOSS_DEPTH = 8.0
BAFFLE_BOSS_HALF_X = 6.0
BAFFLE_BOSS_Z0 = 50.0
BAFFLE_BOSS_Z1 = 66.0
BAFFLE_CLAMP_Y = BAFFLE_Y0 - BAFFLE_BOSS_DEPTH / 2.0  # 218.5 mm
BAFFLE_CLAMP_Z = (BAFFLE_BOSS_Z0 + BAFFLE_BOSS_Z1) / 2.0  # 58.0 mm

# Baffle-to-rear-crossbar M4 mounting X positions (2 per baffle half)
BAFFLE_MOUNT_XS_LEFT = [75.0, 128.0]
BAFFLE_MOUNT_XS_RIGHT = [187.0, 240.0]
BAFFLE_MOUNT_Z = 22.5

# Baffle vertical U-slot cleats on rear frame inner walls
CLEAT_T = 3.5
CLEAT_PROTRUDE = 6.0

# Fan mounting deck (315 x 133 x 7.5 mm, top face flush at Z = 45.0)
FAN_DECK_W = FRAME_W
FAN_DECK_D = 133.0
FAN_DECK_H = 7.5
FAN_DECK_Y0 = BAFFLE_Y0 - FAN_DECK_D  # 89.5 mm
FAN_DECK_Y1 = BAFFLE_Y0               # 222.5 mm
FAN_DECK_Z0 = BEAM_SECTION - FAN_DECK_H  # 37.5 mm
FAN_DECK_Z1 = BEAM_SECTION               # 45.0 mm

# Dual 80 mm fan cutouts (locked Phase 1 airflow coordinates)
FAN_LEFT_CX = 90.0
FAN_RIGHT_CX = 225.0
FAN_CY = 160.0
FAN_BORE_DIA = 76.0
FAN_HOLE_PITCH = 71.5

# Fan deck mounting holes into upper runners (3 per side = 6 total)
DECK_MOUNT_LEFT_X = BEAM_SECTION / 2.0             # 22.5 mm
DECK_MOUNT_RIGHT_X = FRAME_W - BEAM_SECTION / 2.0  # 292.5 mm
DECK_MOUNT_YS = [105.0, 175.0, 208.0]

# Dovetail interlocking tab geometry (shared by fan deck and baffle center seams)
DT_LEN = 10.0
DT_NECK = 14.0
DT_TIP = 20.0
DECK_DT_YS = [112.0, 200.0]
BAFFLE_DT_ZS = [22.0, 76.0]

# Frame quadrant stepped lap joint M4 bolt coordinates
CROSSBAR_BOLT_OFFSETS_Y = [-11.0, 11.0]
RUNNER_BOLT_OFFSETS_X = [-10.5, 10.5]

# Print bed limits & material density
BED_SIZE = 220.0
BED_SAFE_XY = 215.0
BED_SAFE_Z = 200.0
PETG_DENSITY_G_CM3 = 1.27
PETG_EFFECTIVE_FILL = 0.72  # Effective fill at 4 perimeters + 20% gyroid infill

# Export tessellation parameters
STL_TOLERANCE = 0.05
STL_ANGULAR_TOLERANCE = 0.1

# Output directories
SCRIPT_DIR = Path(__file__).resolve().parent
OUT_ROOT_DIR = SCRIPT_DIR / "output"
OUT_PRINT_DIR = OUT_ROOT_DIR / "02_3d_print_ready"
OUT_PREVIEWS_DIR = OUT_ROOT_DIR / "previews"


# =============================================================================
# LOW-LEVEL CADQUERY PRIMITIVE HELPERS
# =============================================================================


def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> cq.Workplane:
    """Create an axis-aligned solid box from explicit coordinate bounds."""
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=(False, False, False))
        .translate((x0, y0, z0))
    )


def make_cylinder(
    axis: str,
    center_2d: Tuple[float, float],
    dia: float,
    start: float,
    end: float,
) -> cq.Workplane:
    """Create a cylinder aligned to 'X', 'Y', or 'Z' spanning [start, end]."""
    length = end - start
    cyl = cq.Workplane("XY").circle(dia / 2.0).extrude(length)
    u, v = center_2d
    if axis == "Z":
        return cyl.translate((u, v, start))
    if axis == "X":
        # Rotate +90 deg about Y: +Z -> +X, local X -> -Z, local Y -> +Y
        return cyl.rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0).translate((start, u, v))
    if axis == "Y":
        # Rotate -90 deg about X: +Z -> +Y, local X -> +X, local Y -> +Z
        return cyl.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), -90.0).translate((u, start, v))
    raise ValueError(f"Unsupported axis: {axis}")


def make_hex_prism(
    axis: str,
    center_2d: Tuple[float, float],
    across_flats: float,
    start: float,
    end: float,
) -> cq.Workplane:
    """Create a hexagonal prism (M4 nut pocket) aligned to 'X', 'Y', or 'Z'."""
    length = end - start
    circum_dia = 2.0 * across_flats / math.sqrt(3.0)
    hex_wp = cq.Workplane("XY").polygon(6, circum_dia).extrude(length)
    u, v = center_2d
    if axis == "Z":
        return hex_wp.translate((u, v, start))
    if axis == "X":
        return hex_wp.rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0).translate((start, u, v))
    if axis == "Y":
        return hex_wp.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), -90.0).translate((u, start, v))
    raise ValueError(f"Unsupported axis: {axis}")


def make_dovetail_xy(
    x_seam: float,
    y_center: float,
    z0: float,
    z1: float,
    length: float,
    neck_w: float,
    tip_w: float,
    clearance: float = 0.0,
) -> cq.Workplane:
    """Create a trapezoidal dovetail prism in XY extruded along Z."""
    # Extend 2 mm behind x_seam so union/cut overlaps solidly with zero coplanar slivers
    x_back = x_seam - 2.0
    x_tip = x_seam + length + clearance
    hn = neck_w / 2.0 + clearance
    ht = tip_w / 2.0 + clearance
    pts = [
        (x_back, y_center - hn),
        (x_seam, y_center - hn),
        (x_tip, y_center - ht),
        (x_tip, y_center + ht),
        (x_seam, y_center + hn),
        (x_back, y_center + hn),
    ]
    return cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0.0, 0.0, z0))


def make_dovetail_xz(
    x_seam: float,
    z_center: float,
    y0: float,
    y1: float,
    length: float,
    neck_w: float,
    tip_w: float,
    clearance: float = 0.0,
) -> cq.Workplane:
    """Create a trapezoidal dovetail prism in XZ extruded along Y."""
    x_back = x_seam - 2.0
    x_tip = x_seam + length + clearance
    hn = neck_w / 2.0 + clearance
    ht = tip_w / 2.0 + clearance
    pts = [
        (x_back, z_center - hn),
        (x_seam, z_center - hn),
        (x_tip, z_center - ht),
        (x_tip, z_center + ht),
        (x_seam, z_center + hn),
        (x_back, z_center + hn),
    ]
    # Rotate +90 deg about X: (x, y, z) -> (x, -z, +y), then shift Y by +y1
    wp = cq.Workplane("XY").polyline(pts).close().extrude(y1 - y0)
    return wp.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0).translate((0.0, y1, 0.0))


def safe_bottom_chamfer(wp: cq.Workplane, dist: float = CHAMFER_BOTTOM) -> cq.Workplane:
    """Apply a clean 0.5 mm chamfer to the flat build-plate face (Z == 0.0)."""
    try:
        candidate = wp.faces("<Z").edges().chamfer(dist)
        if candidate.val().isValid():
            return candidate
    except Exception:
        pass
    try:
        outer_wire = wp.faces("<Z").wires().val()
        outer_edges = outer_wire.Edges()
        candidate = wp.newObject(outer_edges).chamfer(dist)
        if candidate.val().isValid():
            return candidate
    except Exception:
        pass
    return wp


# =============================================================================
# PART BUILDERS IN ASSEMBLED COORDINATES
# =============================================================================


def build_frame_quadrant(side_x: str, side_y: str) -> cq.Workplane:
    """
    Build one interlocking corner frame quadrant in assembled coordinates.

    side_x: 'left' (X = 0..157.5) or 'right' (X = 157.5..315.0)
    side_y: 'front' (Y = 0..137.5) or 'rear' (Y = 137.5..275.0)
    """
    is_left = side_x == "left"
    is_front = side_y == "front"

    x_lap_lo = HALF_W - LAP_LEN / 2.0  # 147.5 mm
    x_lap_hi = HALF_W + LAP_LEN / 2.0  # 167.5 mm
    y_lap_lo = HALF_D - LAP_LEN / 2.0  # 127.5 mm
    y_lap_hi = HALF_D + LAP_LEN / 2.0  # 147.5 mm

    cb_y0 = 0.0 if is_front else FRAME_D - BEAM_SECTION
    cb_y1 = BEAM_SECTION if is_front else FRAME_D
    cb_yc = (cb_y0 + cb_y1) / 2.0

    run_x0 = 0.0 if is_left else FRAME_W - BEAM_SECTION
    run_x1 = BEAM_SECTION if is_left else FRAME_W
    run_xc = (run_x0 + run_x1) / 2.0

    # 1. Lower crossbar main body + stepped half-lap tongue at X = 157.5
    if is_left:
        solid = make_box(0.0, x_lap_lo, cb_y0, cb_y1, 0.0, BEAM_SECTION)
        cb_tongue = make_box(
            x_lap_lo - 1.0,
            x_lap_hi - JOINT_CLR,
            cb_y0,
            cb_y1,
            0.0,
            BEAM_SECTION / 2.0 - JOINT_CLR / 2.0,
        )
    else:
        solid = make_box(x_lap_hi, FRAME_W, cb_y0, cb_y1, 0.0, BEAM_SECTION)
        cb_tongue = make_box(
            x_lap_lo + JOINT_CLR,
            x_lap_hi + 1.0,
            cb_y0,
            cb_y1,
            BEAM_SECTION / 2.0 + JOINT_CLR / 2.0,
            BEAM_SECTION,
        )
    solid = solid.union(cb_tongue)

    # 2. Upper longitudinal runner main body + stepped half-lap tongue at Y = 137.5
    if is_front:
        runner_main = make_box(run_x0, run_x1, 0.0, y_lap_lo, BEAM_SECTION - 1.0, FRAME_H)
        run_tongue = make_box(
            run_x0,
            run_x1,
            y_lap_lo - 1.0,
            y_lap_hi - JOINT_CLR,
            BEAM_SECTION,
            BEAM_SECTION + BEAM_SECTION / 2.0 - JOINT_CLR / 2.0,
        )
    else:
        runner_main = make_box(run_x0, run_x1, y_lap_hi, FRAME_D, BEAM_SECTION - 1.0, FRAME_H)
        run_tongue = make_box(
            run_x0,
            run_x1,
            y_lap_lo + JOINT_CLR,
            y_lap_hi + 1.0,
            BEAM_SECTION + BEAM_SECTION / 2.0 + JOINT_CLR / 2.0,
            FRAME_H,
        )
    solid = solid.union(runner_main).union(run_tongue)

    # 3. Seat features: front fan-deck locator lip & rear baffle vertical U-slot cleats
    if is_front:
        # 4.0 mm thick x 7.5 mm tall front locator lip flush ahead of fan deck (Y = 89.5)
        lip_y1 = FAN_DECK_Y0 - JOINT_CLR
        lip_y0 = lip_y1 - WALL_MIN
        locator_lip = make_box(run_x0, run_x1, lip_y0, lip_y1, FAN_DECK_Z0, BEAM_SECTION + 1.0)
        solid = solid.union(locator_lip)
    else:
        # Pair of inward vertical cleats forming an 8.0 mm U-slot around baffle (Y = 222.5..230)
        cleat_x0 = BEAM_SECTION - 1.0 if is_left else FRAME_W - BEAM_SECTION - CLEAT_PROTRUDE
        cleat_x1 = BEAM_SECTION + CLEAT_PROTRUDE if is_left else FRAME_W - BEAM_SECTION + 1.0
        front_cleat = make_box(
            cleat_x0,
            cleat_x1,
            BAFFLE_Y0 - JOINT_CLR - CLEAT_T,
            BAFFLE_Y0 - JOINT_CLR,
            BEAM_SECTION,
            FRAME_H,
        )
        rear_cleat = make_box(
            cleat_x0,
            cleat_x1,
            BAFFLE_Y1 + JOINT_CLR,
            BAFFLE_Y1 + JOINT_CLR + CLEAT_T,
            BEAM_SECTION,
            FRAME_H,
        )
        solid = solid.union(front_cleat).union(rear_cleat)

    # 4. Hollow / ribbed weight-reduction pockets (all walls >= 4.0 mm, zero supports)
    # 4a. Upper runner inner pockets (open to inner X face so printing on X_outer has 0 overhang)
    px0 = WALL_OUTER if is_left else FRAME_W - BEAM_SECTION - 2.0
    px1 = BEAM_SECTION + 2.0 if is_left else FRAME_W - WALL_OUTER
    pz0 = BEAM_SECTION + RUNNER_FLOOR_T  # 52.0 mm (7.0 mm floor for M4 fan deck nut pockets)
    pz1 = FRAME_H - WALL_OUTER           # 85.5 mm (4.5 mm solid laptop support roof)

    if is_front:
        runner_bays = [
            (6.0, 41.0),    # Upper corner bay (4 mm rib at Y = 41..45)
            (45.0, 81.0),   # Front mid bay (4 mm rib at Y = 81..85)
            (85.0, 123.5),  # Fan-deck front mount bay (M4 nut at Y = 105.0)
        ]
    else:
        runner_bays = [
            (151.5, 190.0),  # Fan-deck mid mount bay (M4 nut at Y = 175.0)
            (194.0, 224.0),  # Fan-deck rear mount bay (M4 nut at Y = 208.0; rib at 190..194)
            (234.0, 269.0),  # Rear corner bay (solid 10 mm column at 224..234 behind cleats)
        ]

    for by0, by1 in runner_bays:
        solid = solid.cut(make_box(px0, px1, by0, by1, pz0, pz1))

    # 4b. Lower crossbar ribbed pockets
    cb_px0 = BEAM_SECTION if is_left else x_lap_hi + WALL_MIN
    cb_px1 = x_lap_lo - WALL_MIN if is_left else FRAME_W - BEAM_SECTION

    if is_front:
        # Front crossbar pockets open toward interior (+Y = 45) with 4 mm center web at Z = 20.5..24.5
        solid = solid.cut(
            make_box(cb_px0, cb_px1, WALL_OUTER, BEAM_SECTION + 2.0, WALL_OUTER, 20.5)
        )
        solid = solid.cut(
            make_box(cb_px0, cb_px1, WALL_OUTER, BEAM_SECTION + 2.0, 24.5, BEAM_SECTION - WALL_OUTER)
        )
    else:
        # Rear crossbar pockets open downward (-Z = 0) leaving solid 6 mm front wall (Y = 230..236)
        # for baffle bolts, solid 4.5 mm rear cosmetic wall (Y = 270.5..275), and 4 mm center web.
        solid = solid.cut(
            make_box(
                cb_px0,
                cb_px1,
                BAFFLE_Y1 + REAR_BAFFLE_WALL_T,
                251.0,
                -2.0,
                BEAM_SECTION - WALL_OUTER,
            )
        )
        solid = solid.cut(
            make_box(
                cb_px0,
                cb_px1,
                255.0,
                FRAME_D - WALL_OUTER,
                -2.0,
                BEAM_SECTION - WALL_OUTER,
            )
        )

    # 5. Crossbar stepped lap joint M4 holes, counterbores, and hex nut pockets (2 bolts)
    for dy in CROSSBAR_BOLT_OFFSETS_Y:
        by = cb_yc + dy
        solid = solid.cut(make_cylinder("Z", (HALF_W, by), M4_HOLE_DIA, -2.0, BEAM_SECTION + 2.0))
        if is_left:
            # Flush bottom counterbore on lower tongue (Z = 0..5.0)
            solid = solid.cut(
                make_cylinder("Z", (HALF_W, by), M4_CBORE_DIA, -1.0, M4_CBORE_DEPTH_FRAME)
            )
        else:
            # Recessed M4 hex nut pocket on top of upper tongue (Z = 41.5..45.0)
            solid = solid.cut(
                make_hex_prism(
                    "Z",
                    (HALF_W, by),
                    M4_NUT_AF,
                    BEAM_SECTION - M4_NUT_DEPTH,
                    BEAM_SECTION + 1.0,
                )
            )

    # 6. Runner stepped lap joint M4 holes, counterbores, and hex nut pockets (2 bolts)
    for dx in RUNNER_BOLT_OFFSETS_X:
        bx = run_xc + dx
        solid = solid.cut(make_cylinder("Z", (bx, HALF_D), M4_HOLE_DIA, BEAM_SECTION - 2.0, FRAME_H + 2.0))
        if is_front:
            # Recessed M4 hex nut pocket on bottom of lower tongue (Z = 45.0..48.5)
            solid = solid.cut(
                make_hex_prism(
                    "Z",
                    (bx, HALF_D),
                    M4_NUT_AF,
                    BEAM_SECTION - 1.0,
                    BEAM_SECTION + M4_NUT_DEPTH,
                )
            )
        else:
            # Flush top counterbore on upper tongue (Z = 85.0..90.0)
            solid = solid.cut(
                make_cylinder(
                    "Z",
                    (bx, HALF_D),
                    M4_CBORE_DIA,
                    FRAME_H - M4_CBORE_DEPTH_FRAME,
                    FRAME_H + 1.0,
                )
            )

    # 7. Fan-deck mounting holes + hex nut pockets inside runner floor (Z = 45..52)
    mount_ys = [DECK_MOUNT_YS[0]] if is_front else DECK_MOUNT_YS[1:]
    for my in mount_ys:
        solid = solid.cut(
            make_cylinder(
                "Z", (run_xc, my), M4_HOLE_DIA, BEAM_SECTION - 2.0, BEAM_SECTION + RUNNER_FLOOR_T + 2.0
            )
        )
        solid = solid.cut(
            make_hex_prism(
                "Z",
                (run_xc, my),
                M4_NUT_AF,
                BEAM_SECTION + RUNNER_FLOOR_T - M4_NUT_DEPTH,
                BEAM_SECTION + RUNNER_FLOOR_T + 1.0,
            )
        )

    # 8. Rear crossbar M4 mounting holes + hex nut pockets for air-separation baffle (2 per half)
    if not is_front:
        baffle_xs = BAFFLE_MOUNT_XS_LEFT if is_left else BAFFLE_MOUNT_XS_RIGHT
        for bx in baffle_xs:
            solid = solid.cut(
                make_cylinder(
                    "Y",
                    (bx, BAFFLE_MOUNT_Z),
                    M4_HOLE_DIA,
                    BAFFLE_Y1 - 2.0,
                    BAFFLE_Y1 + REAR_BAFFLE_WALL_T + 2.0,
                )
            )
            solid = solid.cut(
                make_hex_prism(
                    "Y",
                    (bx, BAFFLE_MOUNT_Z),
                    M4_NUT_AF,
                    BAFFLE_Y1 + REAR_BAFFLE_WALL_T - M4_NUT_DEPTH,
                    BAFFLE_Y1 + REAR_BAFFLE_WALL_T + 1.0,
                )
            )

    return solid


def build_fan_deck_half(side_x: str) -> cq.Workplane:
    """Build fan_deck_left or fan_deck_right in assembled coordinates."""
    is_left = side_x == "left"
    half_clr = JOINT_CLR / 2.0

    if is_left:
        x0, x1 = 0.0, HALF_W - half_clr
        fan_cx = FAN_LEFT_CX
        mount_x = DECK_MOUNT_LEFT_X
    else:
        x0, x1 = HALF_W + half_clr, FRAME_W
        fan_cx = FAN_RIGHT_CX
        mount_x = DECK_MOUNT_RIGHT_X

    deck = make_box(x0, x1, FAN_DECK_Y0, FAN_DECK_Y1, FAN_DECK_Z0, FAN_DECK_Z1)

    # Center interlocking dovetail tabs (left) or matching clearance pockets (right)
    for dt_y in DECK_DT_YS:
        if is_left:
            tab = make_dovetail_xy(
                HALF_W - half_clr,
                dt_y,
                FAN_DECK_Z0,
                FAN_DECK_Z1,
                DT_LEN - JOINT_CLR,
                DT_NECK,
                DT_TIP,
                clearance=0.0,
            )
            deck = deck.union(tab)
        else:
            pocket = make_dovetail_xy(
                HALF_W + half_clr,
                dt_y,
                FAN_DECK_Z0 - 2.0,
                FAN_DECK_Z1 + 2.0,
                DT_LEN,
                DT_NECK,
                DT_TIP,
                clearance=JOINT_CLR,
            )
            deck = deck.cut(pocket)

    # 76 mm circular fan bore + 4x M4 holes + bottom M4 hex nut pockets
    deck = deck.cut(
        make_cylinder("Z", (fan_cx, FAN_CY), FAN_BORE_DIA, FAN_DECK_Z0 - 2.0, FAN_DECK_Z1 + 2.0)
    )
    half_pitch = FAN_HOLE_PITCH / 2.0
    for sx in (-half_pitch, half_pitch):
        for sy in (-half_pitch, half_pitch):
            hx = fan_cx + sx
            hy = FAN_CY + sy
            deck = deck.cut(
                make_cylinder("Z", (hx, hy), M4_HOLE_DIA, FAN_DECK_Z0 - 2.0, FAN_DECK_Z1 + 2.0)
            )
            deck = deck.cut(
                make_hex_prism("Z", (hx, hy), M4_NUT_AF, FAN_DECK_Z0 - 1.0, FAN_DECK_Z0 + M4_NUT_DEPTH)
            )

    # 3x M4 frame-rail mounting holes with flush bottom counterbores
    for my in DECK_MOUNT_YS:
        deck = deck.cut(
            make_cylinder("Z", (mount_x, my), M4_HOLE_DIA, FAN_DECK_Z0 - 2.0, FAN_DECK_Z1 + 2.0)
        )
        deck = deck.cut(
            make_cylinder(
                "Z", (mount_x, my), M4_CBORE_DIA, FAN_DECK_Z0 - 1.0, FAN_DECK_Z0 + M4_CBORE_DEPTH_PLATE
            )
        )

    return deck


def build_baffle_half(side_x: str) -> cq.Workplane:
    """Build baffle_left or baffle_right with integrated 5 mm retention lip."""
    is_left = side_x == "left"
    half_clr = JOINT_CLR / 2.0

    if is_left:
        x0, x1 = BAFFLE_X0, HALF_W - half_clr
        mount_xs = BAFFLE_MOUNT_XS_LEFT
        boss_x0, boss_x1 = HALF_W - half_clr - BAFFLE_BOSS_HALF_X, HALF_W - half_clr
    else:
        x0, x1 = HALF_W + half_clr, BAFFLE_X1
        mount_xs = BAFFLE_MOUNT_XS_RIGHT
        boss_x0, boss_x1 = HALF_W + half_clr, HALF_W + half_clr + BAFFLE_BOSS_HALF_X

    # Main 7.5 mm vertical baffle wall (Z = 0..90) + integrated 5 mm rear retention lip (Z = 90..95)
    baffle = make_box(x0, x1, BAFFLE_Y0, BAFFLE_Y1, 0.0, BAFFLE_H)
    lip = make_box(x0, x1, BAFFLE_Y1 - LIP_T, BAFFLE_Y1, BAFFLE_H - 1.0, BAFFLE_TOTAL_H)
    baffle = baffle.union(lip)

    # Forward center clamping boss (projects into plenum Y = 214.5..222.5, Z = 50..66)
    boss = make_box(
        boss_x0,
        boss_x1,
        BAFFLE_Y0 - BAFFLE_BOSS_DEPTH,
        BAFFLE_Y0 + 1.0,
        BAFFLE_BOSS_Z0,
        BAFFLE_BOSS_Z1,
    )
    baffle = baffle.union(boss)

    # Center interlocking dovetail alignment tabs (left) or clearance pockets (right)
    for dt_z in BAFFLE_DT_ZS:
        if is_left:
            tab = make_dovetail_xz(
                HALF_W - half_clr,
                dt_z,
                BAFFLE_Y0,
                BAFFLE_Y1,
                DT_LEN - JOINT_CLR,
                DT_NECK,
                DT_TIP,
                clearance=0.0,
            )
            baffle = baffle.union(tab)
        else:
            pocket = make_dovetail_xz(
                HALF_W + half_clr,
                dt_z,
                BAFFLE_Y0 - 2.0,
                BAFFLE_Y1 + 2.0,
                DT_LEN,
                DT_NECK,
                DT_TIP,
                clearance=JOINT_CLR,
            )
            baffle = baffle.cut(pocket)

    # Center clamping boss M4 cross-bolt hole along X (+ nut pocket on right boss)
    baffle = baffle.cut(
        make_cylinder(
            "X",
            (BAFFLE_CLAMP_Y, BAFFLE_CLAMP_Z),
            M4_HOLE_DIA,
            boss_x0 - 2.0,
            boss_x1 + 2.0,
        )
    )
    if not is_left:
        baffle = baffle.cut(
            make_hex_prism(
                "X",
                (BAFFLE_CLAMP_Y, BAFFLE_CLAMP_Z),
                M4_NUT_AF,
                boss_x1 - M4_NUT_DEPTH,
                boss_x1 + 1.0,
            )
        )

    # 2x M4 mounting holes + front counterbores into rear crossbar
    for mx in mount_xs:
        baffle = baffle.cut(
            make_cylinder("Y", (mx, BAFFLE_MOUNT_Z), M4_HOLE_DIA, BAFFLE_Y0 - 2.0, BAFFLE_Y1 + 2.0)
        )
        baffle = baffle.cut(
            make_cylinder(
                "Y",
                (mx, BAFFLE_MOUNT_Z),
                M4_CBORE_DIA,
                BAFFLE_Y0 - 1.0,
                BAFFLE_Y0 + M4_CBORE_DEPTH_PLATE,
            )
        )

    return baffle


# =============================================================================
# RIGID TRANSFORMS: ASSEMBLED <-> PRINT BED ORIENTATION
# =============================================================================


def orient_for_print(
    wp: cq.Workplane,
    mode: str,
) -> Tuple[cq.Workplane, np.ndarray]:
    """
    Reorient an assembled CadQuery solid flat onto the build plate (min_z == 0.0,
    min_x == 0.0, min_y == 0.0) and return (print_wp, T_print_to_assy_4x4).

    Modes:
      - 'outer_x_left':  X = 0 face down (rotate -90 deg about Y)
      - 'outer_x_right': X = 315 face down (rotate +90 deg about Y)
      - 'flat_z':        Z bottom face down (identity rotation)
      - 'rear_y':        Y = 230 face down (rotate -90 deg about X)
    """
    if mode == "outer_x_left":
        rotated = wp.rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), -90.0)
        R = np.array([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]])
    elif mode == "outer_x_right":
        rotated = wp.rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
        R = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])
    elif mode == "flat_z":
        rotated = wp
        R = np.eye(3)
    elif mode == "rear_y":
        rotated = wp.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), -90.0)
        R = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])
    else:
        raise ValueError(f"Unknown orientation mode: {mode}")

    bb = rotated.val().BoundingBox()
    shift = np.array([-bb.xmin, -bb.ymin, -bb.zmin], dtype=float)
    print_wp = rotated.translate((float(shift[0]), float(shift[1]), float(shift[2])))

    # Add 0.5 mm elephant-foot relief chamfer on the flat build-plate face
    print_wp = safe_bottom_chamfer(print_wp, CHAMFER_BOTTOM)

    # Build exact 4x4 homogeneous transform T_assy_to_print and its inverse
    T_assy_to_print = np.eye(4, dtype=float)
    T_assy_to_print[:3, :3] = R
    T_assy_to_print[:3, 3] = shift
    T_print_to_assy = np.linalg.inv(T_assy_to_print)
    return print_wp, T_print_to_assy


# =============================================================================
# EXPORT & AUDIT HELPERS
# =============================================================================


def clean_stale_exports(out_dir: Path) -> None:
    """Remove any stale STL or STEP files in 02_3d_print_ready/ before export."""
    for ext in ("*.stl", "*.step"):
        for path in out_dir.glob(ext):
            path.unlink()


def export_part(shape: cq.Workplane, out_dir: Path, stem: str) -> Tuple[Path, Path]:
    """Export a print-oriented CadQuery Workplane to STEP and STL."""
    step_path = out_dir / f"{stem}.step"
    stl_path = out_dir / f"{stem}.stl"
    cq.exporters.export(shape, str(step_path), exportType="STEP")
    cq.exporters.export(
        shape,
        str(stl_path),
        exportType="STL",
        tolerance=STL_TOLERANCE,
        angularTolerance=STL_ANGULAR_TOLERANCE,
    )
    return step_path, stl_path


def run_strict_audit(
    part_stls: List[Tuple[str, Path]],
    assy_stl: Path,
) -> Dict[str, Dict[str, object]]:
    """
    Run strict trimesh bed-fit and watertightness audit on every STL.
    Raises AssertionError if any watertight or 215 x 215 x 200 mm check fails.
    """
    header = (
        f"{'Filename':<38} | {'Print BBox (X x Y x Z mm)':<26} | "
        f"{'Vol (cm^3)':>10} | {'PETG (g)':>8} | {'Watertight':<10} | {'Bed Fit':<7}"
    )
    sep = "-" * len(header)
    print("\n" + sep)
    print("PHASE 2 TRIMESH BED-FIT & WATERTIGHT AUDIT (LIMIT: 215 x 215 x 200 mm)")
    print(sep)
    print(header)
    print(sep)

    stats: Dict[str, Dict[str, object]] = {}
    total_vol = 0.0
    total_mass = 0.0

    for name, path in part_stls:
        mesh = trimesh.load_mesh(str(path), force="mesh")
        ext = mesh.extents
        min_z = float(mesh.bounds[0][2])
        vol_cm3 = abs(float(mesh.volume)) / 1000.0
        mass_g = vol_cm3 * PETG_DENSITY_G_CM3 * PETG_EFFECTIVE_FILL
        watertight = bool(mesh.is_watertight)
        bed_ok = (
            ext[0] <= BED_SAFE_XY + 1e-6
            and ext[1] <= BED_SAFE_XY + 1e-6
            and ext[2] <= BED_SAFE_Z + 1e-6
            and abs(min_z) <= 0.05
        )
        total_vol += vol_cm3
        total_mass += mass_g
        stats[name] = {
            "extents": ext,
            "min_z": min_z,
            "vol_cm3": vol_cm3,
            "mass_g": mass_g,
            "watertight": watertight,
            "bed_ok": bed_ok,
        }
        bbox_str = f"{ext[0]:6.2f} x {ext[1]:6.2f} x {ext[2]:6.2f}"
        print(
            f"{path.name:<38} | {bbox_str:<26} | "
            f"{vol_cm3:>10.2f} | {mass_g:>8.1f} | {str(watertight):<10} | "
            f"{'PASS' if bed_ok else 'FAIL':<7}"
        )
        assert watertight, f"{path.name} failed watertight check!"
        if "assembly" not in path.name.lower():
            assert int(mesh.body_count) == 1, f"{path.name} has {mesh.body_count} disconnected bodies"
        assert ext[0] <= BED_SAFE_XY + 1e-6, f"{path.name} X={ext[0]:.2f} exceeds {BED_SAFE_XY} mm!"
        assert ext[1] <= BED_SAFE_XY + 1e-6, f"{path.name} Y={ext[1]:.2f} exceeds {BED_SAFE_XY} mm!"
        assert ext[2] <= BED_SAFE_Z + 1e-6, f"{path.name} Z={ext[2]:.2f} exceeds {BED_SAFE_Z} mm!"
        assert abs(min_z) <= 0.05, f"{path.name} min_z={min_z:.3f} is not flat on build plate!"

    # Audit full assembled STL
    assy_mesh = trimesh.load_mesh(str(assy_stl), force="mesh")
    a_ext = assy_mesh.extents
    a_vol = abs(float(assy_mesh.volume)) / 1000.0
    a_mass = a_vol * PETG_DENSITY_G_CM3 * PETG_EFFECTIVE_FILL
    a_wt = bool(assy_mesh.is_watertight)
    a_bbox = f"{a_ext[0]:6.2f} x {a_ext[1]:6.2f} x {a_ext[2]:6.2f}"
    print(sep)
    print(
        f"{assy_stl.name:<38} | {a_bbox:<26} | "
        f"{a_vol:>10.2f} | {a_mass:>8.1f} | {str(a_wt):<10} | {'ASSY':<7}"
    )
    print(sep)
    print(
        f"TOTAL PRINTABLE PARTS (8 parts): Solid Vol = {total_vol:.1f} cm^3 | "
        f"Est. PETG = {total_mass:.0f} g | ALL CHECKS PASSED"
    )
    print(sep + "\n")
    assert a_wt, f"{assy_stl.name} failed watertight check!"

    stats["__total__"] = {"vol_cm3": total_vol, "mass_g": total_mass, "assy_extents": a_ext}
    return stats


# =============================================================================
# DOCUMENTATION GENERATORS (ZERO EM DASHES)
# =============================================================================


def write_print_guide(path: Path, stats: Dict[str, Dict[str, object]]) -> None:
    """Write ./cad/output/02_3d_print_ready/PRINT_GUIDE.md with exact BOM."""
    total_mass = float(stats["__total__"]["mass_g"])
    total_vol = float(stats["__total__"]["vol_cm3"])

    def fmt_part(name: str) -> str:
        s = stats[name]
        e = s["extents"]
        return f"`{e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm` | {s['vol_cm3']:.1f} cm^3 | ~{s['mass_g']:.0f} g"

    content = f"""# Lapchill G14 3D-Print Guide (Phase 2 Modular Edition)

## 1. Filament Selection (Heat Resistance Required)

- **Recommended:** PETG, ASA, or ABS.
- **Avoid PLA:** The 2024 ASUS ROG Zephyrus G14 GA403UU exhausts hot air at 60 to 85 C along its rear hinge directly beside the air-separation baffle and rear frame rails. Standard PLA softens around 55 C and will creep or warp under load.
- **Estimated Total Filament:** ~{total_mass:.0f} g of PETG ({total_vol:.1f} cm^3 solid model volume at 4 perimeters and 20% gyroid infill; fits comfortably on a single 1 kg spool).

## 2. Slicer Settings

All 8 STL files are pre-oriented flat on the build plate (`min_z = 0.0 mm`) with a 0.5 mm bottom elephant-foot relief chamfer and require **no supports**.

| Parameter | Recommended Setting |
| :--- | :--- |
| Nozzle Diameter | 0.4 mm |
| Layer Height | 0.20 mm |
| Wall Loops / Perimeters | 4 perimeters (minimum 1.6 mm shell on 4.0+ mm walls) |
| Top / Bottom Shell Layers | 5 top / 5 bottom layers |
| Infill Pattern & Density | 20% Gyroid |
| Supports | None required (support-free orientation baked into STLs) |
| Bed Adhesion | Skirt (or 4 mm outer brim on tall frame quadrants if printing ABS/ASA) |
| Build Plate Requirement | 220 x 220 mm minimum (all parts <= 215 x 215 x 200 mm) |

## 3. Build-Plate Layout (220 x 220 mm Bed, 5 Plates)

| Plate | Parts Included | Print Footprint (X x Y x Z) / Volume / Est. PETG |
| :--- | :--- | :--- |
| **Plate 1** | `frame_front_left.stl` | {fmt_part("frame_front_left")} |
| **Plate 1** | `frame_front_right.stl` | {fmt_part("frame_front_right")} |
| **Plate 2** | `frame_rear_left.stl` | {fmt_part("frame_rear_left")} |
| **Plate 2** | `frame_rear_right.stl` | {fmt_part("frame_rear_right")} |
| **Plate 3** | `fan_deck_left.stl` | {fmt_part("fan_deck_left")} |
| **Plate 4** | `fan_deck_right.stl` | {fmt_part("fan_deck_right")} |
| **Plate 5** | `baffle_left.stl` | {fmt_part("baffle_left")} |
| **Plate 5** | `baffle_right.stl` | {fmt_part("baffle_right")} |

## 4. Hardware Fastener BOM (100% Matched to Modeled Holes)

All through-holes are 4.4 mm diameter with recessed 7.2 mm across-flats (3.5 mm deep) hex nut pockets for standard DIN 934 M4 hex nuts.

| Item | Specification | Qty | Location |
| :--- | :--- | :---: | :--- |
| M4 x 40 mm Bolt | DIN 912 Socket Head Cap Screw | 8 | 4 frame quadrant stepped lap joints (2 per joint) |
| M4 x 16 mm Bolt | DIN 912 Socket Head Cap Screw | 11 | Fan deck to runners (6), baffle to rear crossbar (4), baffle center boss (1) |
| M4 x 35 mm Bolt | DIN 912 Socket Head Cap Screw | 8 | Dual 80 x 80 x 25 mm cooling fans to fan deck (4 per fan) |
| M4 Hex Nut | DIN 934 (7.0 mm across flats) | 27 | Seated inside all 27 modeled recessed hex nut pockets |
| Cooling Fans | 80 x 80 x 25 mm PWM/5V/12V axial fans | 2 | Mounted on top of fan deck blowing upward toward laptop intake |

## 5. Step-by-Step Assembly Instructions

1. **Test-fit joints:** Clear any stray brim material from the 0.25 mm clearance stepped lap joints and dovetail tabs.
2. **Pre-load recessed M4 hex nuts:** Press M4 hex nuts into all recessed nut pockets on the 4 frame quadrants, fan deck halves, and `baffle_right` clamping boss.
3. **Assemble the front and rear crossbars:** Mate `frame_front_left` to `frame_front_right` at the front stepped lap joint and fasten with 2x M4 x 40 mm bolts from the bottom counterbores into the top nut pockets. Repeat for `frame_rear_left` and `frame_rear_right`.
4. **Join front and rear halves:** Mate the left and right longitudinal runner stepped lap joints. Insert 2x M4 x 40 mm bolts per side from the top runner counterbores down into the lower nut pockets (4x M4 x 40 mm total) and tighten evenly on a flat table so the 315 x 275 x 90 mm frame sits square.
5. **Assemble and mount the fan deck:** Slide `fan_deck_left` and `fan_deck_right` together at the dual dovetail center seam. Seat the combined deck up against the underside of the upper rails (`Z = 45.0 mm`), registering its front edge behind the front locator lips. Fasten with 6x M4 x 16 mm bolts from the bottom counterbores into the 6 runner floor nut pockets.
6. **Mount the dual 80 mm cooling fans:** Seat both 80 x 80 x 25 mm fans on top of the fan deck with airflow oriented upward (exhaust struts facing up toward the laptop). Fasten with 8x M4 x 35 mm bolts down into the captive M4 nuts on the underside of the fan deck.
7. **Install the air-separation baffle:** Slide `baffle_left` and `baffle_right` together at the center dovetail tabs and clamp the forward center boss with 1x M4 x 16 mm bolt and M4 hex nut. Slide the assembled baffle down into the vertical U-slot cleats on the rear frame quadrants until seated flush against the rear crossbar, then fasten with 4x M4 x 16 mm bolts into the rear crossbar nut pockets.
8. **Seat laptop:** Place the ASUS ROG Zephyrus G14 on top of the upper rails with its rear edge resting cleanly against the integrated 5 mm retention lip. Route fan cables out the open front intake gap.
"""
    path.write_text(content, encoding="utf-8")


def write_readme(path: Path) -> None:
    """Write ./cad/output/README.md summarizing Phase 1, Phase 2, and previews."""
    content = """# Lapchill G14 Cooling Stand CAD Package

Parametric CadQuery mechanical CAD package for the Lapchill high-airflow cooling stand, engineered specifically for the **2024 ASUS ROG Zephyrus G14 GA403UU** (311 x 220 x 16 mm chassis).

## Package Structure

- `01_as_built_wood_and_floorboard/`
  - Phase 1 digital twin of the physical recycled table-leg and 7.5 mm floorboard prototype.
  - Includes individual `.step` and `.stl` parts, `lapchill_as_built_assembly.step`, `lapchill_as_built_assembly.stl`, `lapchill_fit_check_assembly.step` (with dual 80 mm fan and G14 reference blocks), and `cut_list.csv`.
- `02_3d_print_ready/`
  - Phase 2 modular, support-free FDM 3D-printable redesign split into 8 interlocking parts that fit on any standard 220 x 220 mm build plate (`<= 215 x 215 x 200 mm`).
  - Includes individual pre-oriented `.stl` and `.step` files, `lapchill_3d_print_full_assembly.step`, `lapchill_3d_print_full_assembly.stl`, and `PRINT_GUIDE.md` with complete slicer settings and M4 hardware BOM.
- `previews/`
  - `01_as_built_views.png`: Phase 1 isometric and 2D orthographic engineering views.
  - `02_as_built_fit_check.png`: Phase 1 fit check with dual 80 mm fans and translucent Zephyrus G14 reference chassis.
  - `03_3d_print_assembled.png`: Phase 2 3D-printable stand assembled views.
  - `04_3d_print_bed_layout.png`: Phase 2 220 x 220 mm build-plate packing plan across 5 plates.
- `LICENSE.txt`
  - CERN Open Hardware Licence Version 2 - Permissive (CERN-OHL-P v2).

## Locked Functional Dimensions

| Specification | Value |
| :--- | :--- |
| Finished Frame Envelope (W x D x H) | 315.0 x 275.0 x 90.0 mm |
| Rear Laptop Retention Lip | 5.0 mm integrated rise (max Z = 95.0 mm, zero rear overhang) |
| Fan Mounting Deck | 315.0 x 133.0 x 7.5 mm (top face at Z = 45.0 mm) |
| Air-Separation Baffle | 225.0 x 7.5 x 90.0 mm seated at Y = 222.5 to 230.0 mm |
| Dual 80 mm Fan Centers | X = 90.0 mm and X = 225.0 mm, Y = 160.0 mm |
| Fan Cutouts | 76.0 mm circular bores + 71.5 x 71.5 mm pattern of 4.4 mm M4 holes |
| Target Hardware | 2024 ASUS ROG Zephyrus G14 GA403UU (311 x 220 x 16 mm) |

## Thermal Architecture

The stand elevates the laptop 90 mm above the desk surface and uses a full-height vertical air-separation baffle directly beneath the rear hinge exhaust zone (`Y = 222.5 to 230.0 mm`). This prevents hot exhaust air from recirculating into the dual 80 mm high-static-pressure intake fans (`Y = 160.0 mm`) feeding cool ambient air directly into the G14 bottom intake vents.

## License

Released under the **CERN Open Hardware Licence Version 2 - Permissive (CERN-OHL-P v2)**. See `LICENSE.txt` for details.
"""
    path.write_text(content, encoding="utf-8")


def write_license(path: Path) -> None:
    """Write ./cad/output/LICENSE.txt with CERN-OHL-P v2 notice."""
    content = """CERN Open Hardware Licence Version 2 - Permissive (CERN-OHL-P v2)

Copyright (c) 2026 Lapchill Contributors

This hardware design, including all parametric CAD scripts, STEP models, STL
meshes, assembly documentation, and preview renders in this package, is
licensed under the CERN Open Hardware Licence Version 2 - Permissive
(CERN-OHL-P v2).

You may redistribute and modify this documentation and make products using it
under the terms of the CERN-OHL-P v2 licence.

This documentation and any products made using it are distributed WITHOUT ANY
EXPRESS OR IMPLIED WARRANTY, INCLUDING OF MERCHANTABILITY, SATISFACTORY
QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-P v2
licence text for full conditions, disclaimers, and attribution requirements.

Official Licence Text and Reference:
https://cern-ohl.web.cern.ch/
https://ohwr.org/project/cernohl/wikis/Documents/CERN-OHL-version-2
"""
    path.write_text(content, encoding="utf-8")


# =============================================================================
# MATPLOTLIB PREVIEW RENDERERS (03_3d_print_assembled & 04_3d_print_bed_layout)
# =============================================================================


def shade_triangles(
    normals: np.ndarray,
    base_rgb: Tuple[float, float, float],
    alpha: float = 1.0,
) -> np.ndarray:
    """Compute directional flat-shaded RGBA colors for triangle normals."""
    key_light = np.array([0.45, -0.55, 0.70], dtype=float)
    key_light /= np.linalg.norm(key_light)
    fill_light = np.array([-0.60, 0.50, 0.35], dtype=float)
    fill_light /= np.linalg.norm(fill_light)

    ndotk = np.clip(normals @ key_light, 0.0, 1.0)
    ndotf = np.clip(normals @ fill_light, 0.0, 1.0)
    intensity = np.clip(0.42 + 0.46 * ndotk + 0.20 * ndotf, 0.30, 1.0)

    base_arr = np.array(base_rgb, dtype=float)
    face_colors = np.empty((len(normals), 4), dtype=float)
    face_colors[:, :3] = np.clip(intensity[:, None] * base_arr[None, :], 0.0, 1.0)
    face_colors[:, 3] = alpha
    return face_colors


def camera_view_vector(elev_deg: float, azim_deg: float) -> np.ndarray:
    """Unit vector pointing from origin toward the matplotlib 3D camera."""
    el = np.deg2rad(elev_deg)
    az = np.deg2rad(azim_deg)
    vec = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], dtype=float)
    return vec / np.linalg.norm(vec)


def extract_visible_feature_edges(
    mesh: trimesh.Trimesh,
    view_dir: np.ndarray,
    angle_deg: float = 28.0,
) -> np.ndarray:
    """Return sharp feature edges with at least one adjacent face toward camera."""
    adj_faces = mesh.face_adjacency
    adj_edges = mesh.face_adjacency_edges
    adj_angles = mesh.face_adjacency_angles
    if len(adj_edges) == 0:
        return np.empty((0, 2, 3), dtype=float)

    sharp = adj_angles > np.deg2rad(angle_deg)
    f0_vis = (mesh.face_normals[adj_faces[:, 0]] @ view_dir) > 0.02
    f1_vis = (mesh.face_normals[adj_faces[:, 1]] @ view_dir) > 0.02
    keep = sharp & (f0_vis | f1_vis)
    edges = adj_edges[keep]
    if len(edges) == 0:
        return np.empty((0, 2, 3), dtype=float)
    return mesh.vertices[edges]


def render_2d_ortho(
    ax: plt.Axes,
    ordered_items: List[Tuple[str, trimesh.Trimesh, Tuple[float, float, float]]],
    u_idx: int,
    v_idx: int,
    view_dir: np.ndarray,
    title: str,
    xlabel: str,
    ylabel: str,
    u_bounds: Tuple[float, float],
    v_bounds: Tuple[float, float],
) -> None:
    """Render a clean 2D orthographic CAD projection with back-to-front depth order."""
    ax.set_facecolor("#FFFFFF")
    z_order = 2

    for _, mesh, rgb in ordered_items:
        ndotv = mesh.face_normals @ view_dir
        front_mask = ndotv > 0.05
        if np.any(front_mask):
            tris_2d = mesh.triangles[front_mask][:, :, [u_idx, v_idx]]
            shaded = shade_triangles(mesh.face_normals[front_mask], rgb, alpha=1.0)
            ax.add_collection(
                PolyCollection(
                    tris_2d,
                    facecolors=shaded,
                    edgecolors="none",
                    linewidths=0.0,
                    zorder=z_order,
                )
            )

        adj_faces = mesh.face_adjacency
        adj_edges = mesh.face_adjacency_edges
        adj_angles = mesh.face_adjacency_angles
        if len(adj_edges) > 0:
            sharp = adj_angles > np.deg2rad(28.0)
            f0_f = (mesh.face_normals[adj_faces[:, 0]] @ view_dir) > 0.05
            f1_f = (mesh.face_normals[adj_faces[:, 1]] @ view_dir) > 0.05
            keep = sharp & (f0_f | f1_f)
            if np.any(keep):
                segs_2d = mesh.vertices[adj_edges[keep]][:, :, [u_idx, v_idx]]
                ax.add_collection(
                    LineCollection(
                        segs_2d,
                        colors="#111827",
                        linewidths=0.80,
                        alpha=0.88,
                        zorder=z_order + 0.5,
                    )
                )
        z_order += 2

    pad = 14.0
    ax.set_xlim(u_bounds[0] - pad, u_bounds[1] + pad)
    ax.set_ylim(max(0.0, v_bounds[0] - pad) if v_idx == 2 else v_bounds[0] - pad, v_bounds[1] + pad)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
    ax.set_xlabel(xlabel, fontsize=9.5, labelpad=6)
    ax.set_ylabel(ylabel, fontsize=9.5, labelpad=6)
    ax.tick_params(labelsize=8.5)
    ax.grid(True, linestyle=":", color="#94A3B8", alpha=0.5, zorder=0)
    for spine in ax.spines.values():
        spine.set_color("#CBD5E1")


def render_assembled_preview(
    assy_items: Dict[str, Tuple[str, trimesh.Trimesh, Tuple[float, float, float]]],
    legend_entries: List[Tuple[str, Tuple[float, float, float]]],
    out_path: Path,
) -> None:
    """Render 03_3d_print_assembled.png: 2x2 Iso + clean 2D Top, Front, Right Side."""
    all_items = list(assy_items.values())
    all_bounds = np.array([m.bounds for _, m, _ in all_items])
    bmin = all_bounds[:, 0, :].min(axis=0)
    bmax = all_bounds[:, 1, :].max(axis=0)

    fig = plt.figure(figsize=(15.8, 12.2), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    fig.suptitle(
        "Lapchill Phase 2 3D-Print-Ready Modular Stand (8 Interlocking Parts, 315 x 275 x 95 mm)",
        fontsize=14,
        fontweight="bold",
        y=0.97,
    )

    # 1. Isometric 3D view
    ax_iso = fig.add_subplot(2, 2, 1, projection="3d")
    elev, azim = 26, -52
    vdir = camera_view_vector(elev, azim)
    tris_list = []
    cols_list = []
    edge_list = []
    for _, mesh, rgb in all_items:
        tris_list.append(mesh.triangles)
        cols_list.append(shade_triangles(mesh.face_normals, rgb, alpha=1.0))
        segs = extract_visible_feature_edges(mesh, vdir, angle_deg=28.0)
        if len(segs) > 0:
            edge_list.append(segs)

    ax_iso.add_collection3d(
        Poly3DCollection(
            np.concatenate(tris_list, axis=0),
            facecolors=np.concatenate(cols_list, axis=0),
            edgecolors="none",
            linewidths=0.0,
            shade=False,
            zorder=2,
        )
    )
    if edge_list:
        ax_iso.add_collection3d(
            Line3DCollection(
                np.concatenate(edge_list, axis=0),
                colors=(0.07, 0.09, 0.13, 0.38),
                linewidths=0.55,
                zorder=3,
            )
        )

    pad = 12.0
    x0, y0, z0 = bmin - pad
    x1, y1, z1 = bmax + pad
    z0_clamped = max(0.0, z0)
    ax_iso.set_xlim(x0, x1)
    ax_iso.set_ylim(y0, y1)
    ax_iso.set_zlim(z0_clamped, z1)
    ax_iso.set_box_aspect((x1 - x0, y1 - y0, z1 - z0_clamped))
    ax_iso.view_init(elev=elev, azim=azim)
    ax_iso.set_title("Isometric View (Assembled)", fontsize=11, fontweight="bold", pad=8)
    ax_iso.set_xlabel("X (mm)", fontsize=9, labelpad=6)
    ax_iso.set_ylabel("Y (mm)", fontsize=9, labelpad=6)
    ax_iso.set_zlabel("Z (mm)", fontsize=9, labelpad=6)
    ax_iso.tick_params(labelsize=8)
    ax_iso.xaxis.pane.fill = False
    ax_iso.yaxis.pane.fill = False
    ax_iso.zaxis.pane.fill = False
    ax_iso.grid(True, linestyle=":", alpha=0.45)

    # 2. Top View (XY Plan, +Z looking down)
    top_order = [
        "fan_deck_left",
        "fan_deck_right",
        "frame_front_left",
        "frame_front_right",
        "frame_rear_left",
        "frame_rear_right",
        "baffle_left",
        "baffle_right",
    ]
    ax_top = fig.add_subplot(2, 2, 2)
    render_2d_ortho(
        ax_top,
        [assy_items[k] for k in top_order],
        u_idx=0,
        v_idx=1,
        view_dir=np.array([0.0, 0.0, 1.0]),
        title="Top View (XY Plan)",
        xlabel="X (mm)",
        ylabel="Y (mm)",
        u_bounds=(bmin[0], bmax[0]),
        v_bounds=(bmin[1], bmax[1]),
    )

    # 3. Front View (XZ Elevation, -Y looking toward +Y)
    front_order = [
        "frame_rear_left",
        "frame_rear_right",
        "baffle_left",
        "baffle_right",
        "fan_deck_left",
        "fan_deck_right",
        "frame_front_left",
        "frame_front_right",
    ]
    ax_front = fig.add_subplot(2, 2, 3)
    render_2d_ortho(
        ax_front,
        [assy_items[k] for k in front_order],
        u_idx=0,
        v_idx=2,
        view_dir=np.array([0.0, -1.0, 0.0]),
        title="Front View (XZ Elevation)",
        xlabel="X (mm)",
        ylabel="Z (mm)",
        u_bounds=(bmin[0], bmax[0]),
        v_bounds=(bmin[2], bmax[2]),
    )

    # 4. Right Side View (YZ Elevation, +X looking toward -X)
    side_order = [
        "frame_front_left",
        "frame_rear_left",
        "baffle_left",
        "baffle_right",
        "fan_deck_left",
        "fan_deck_right",
        "frame_front_right",
        "frame_rear_right",
    ]
    ax_side = fig.add_subplot(2, 2, 4)
    render_2d_ortho(
        ax_side,
        [assy_items[k] for k in side_order],
        u_idx=1,
        v_idx=2,
        view_dir=np.array([1.0, 0.0, 0.0]),
        title="Right Side View (YZ Elevation)",
        xlabel="Y (mm)",
        ylabel="Z (mm)",
        u_bounds=(bmin[1], bmax[1]),
        v_bounds=(bmin[2], bmax[2]),
    )

    handles = [
        Patch(facecolor=rgb, edgecolor="#111827", label=label)
        for label, rgb in legend_entries
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=4,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=9.0,
        bbox_to_anchor=(0.5, 0.015),
    )

    plt.tight_layout(rect=(0.0, 0.09, 1.0, 0.94))
    fig.savefig(str(out_path), dpi=200)
    plt.close(fig)


def render_bed_layout_preview(
    print_meshes: Dict[str, trimesh.Trimesh],
    part_colors: Dict[str, Tuple[float, float, float]],
    stats: Dict[str, Dict[str, object]],
    out_path: Path,
) -> None:
    """
    Render 04_3d_print_bed_layout.png: Top-down 2D build-plate packing across
    five 220 x 220 mm print beds (with 215 x 215 mm dashed safe zone).
    """
    plates: List[Tuple[str, List[Tuple[str, float, float]]]] = [
        (
            "Plate 1: Front Frame Quadrants (Z = 167.3 mm)",
            [
                ("frame_front_left", 12.0, 36.0),
                ("frame_front_right", 118.0, 36.0),
            ],
        ),
        (
            "Plate 2: Rear Frame Quadrants (Z = 167.3 mm)",
            [
                ("frame_rear_left", 12.0, 36.0),
                ("frame_rear_right", 118.0, 36.0),
            ],
        ),
        (
            "Plate 3: Fan Deck Left (Z = 7.5 mm)",
            [
                ("fan_deck_left", 26.0, 43.5),
            ],
        ),
        (
            "Plate 4: Fan Deck Right (Z = 7.5 mm)",
            [
                ("fan_deck_right", 31.0, 43.5),
            ],
        ),
        (
            "Plate 5: Air-Separation Baffles (Z = 15.5 mm)",
            [
                ("baffle_left", 49.0, 10.0),
                ("baffle_right", 54.0, 115.0),
            ],
        ),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(16.5, 11.2), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    fig.suptitle(
        "Lapchill Phase 2 Print-Bed Layout (220 x 220 mm Bed, 215 x 215 mm Safe Zone, Support-Free)",
        fontsize=14,
        fontweight="bold",
        y=0.97,
    )

    axes_flat = axes.ravel()
    margin = (BED_SIZE - BED_SAFE_XY) / 2.0  # 2.5 mm border around 215 x 215 safe zone
    top_dir = np.array([0.0, 0.0, 1.0])

    for idx, (plate_title, placements) in enumerate(plates):
        ax = axes_flat[idx]
        ax.set_facecolor("#F8FAFC")

        # 220 x 220 mm outer build plate
        ax.add_patch(
            Rectangle(
                (0.0, 0.0),
                BED_SIZE,
                BED_SIZE,
                facecolor="#FFFFFF",
                edgecolor="#0F172A",
                linewidth=1.6,
                zorder=1,
            )
        )
        # 215 x 215 mm safe margin dashed boundary
        ax.add_patch(
            Rectangle(
                (margin, margin),
                BED_SAFE_XY,
                BED_SAFE_XY,
                facecolor="none",
                edgecolor="#DC2626",
                linestyle="--",
                linewidth=1.1,
                zorder=2,
            )
        )

        for part_name, ox, oy in placements:
            mesh = print_meshes[part_name]
            rgb = part_colors[part_name]
            ext = mesh.extents

            # Project upward-facing triangles (+Z) onto XY at bed offset (ox, oy)
            top_mask = (mesh.face_normals @ top_dir) > 0.05
            if np.any(top_mask):
                tris = mesh.triangles[top_mask][:, :, :2] + np.array([ox, oy])
                shaded = shade_triangles(mesh.face_normals[top_mask], rgb, alpha=0.92)
                ax.add_collection(
                    PolyCollection(
                        tris,
                        facecolors=shaded,
                        edgecolors="none",
                        zorder=4,
                    )
                )

            # Project silhouette & feature edges onto XY
            adj_faces = mesh.face_adjacency
            adj_edges = mesh.face_adjacency_edges
            adj_angles = mesh.face_adjacency_angles
            if len(adj_edges) > 0:
                sharp = adj_angles > np.deg2rad(28.0)
                f0_t = (mesh.face_normals[adj_faces[:, 0]] @ top_dir) > 0.05
                f1_t = (mesh.face_normals[adj_faces[:, 1]] @ top_dir) > 0.05
                keep = sharp & (f0_t | f1_t)
                if np.any(keep):
                    segs = mesh.vertices[adj_edges[keep]][:, :, :2] + np.array([ox, oy])
                    ax.add_collection(
                        LineCollection(
                            segs,
                            colors="#0F172A",
                            linewidths=0.75,
                            alpha=0.88,
                            zorder=5,
                        )
                    )

            # Label part name and print-bed dimensions cleanly above/inside footprint
            cx = ox + ext[0] / 2.0
            cy = oy + ext[1] / 2.0
            label_y = oy + ext[1] + 5.5 if ext[1] < 155.0 else cy
            va = "bottom" if ext[1] < 155.0 else "center"
            if part_name == "baffle_right":
                label_y = oy + ext[1] / 2.0
                va = "center"
            elif part_name == "baffle_left":
                label_y = oy + ext[1] / 2.0
                va = "center"

            ax.text(
                cx,
                label_y,
                f"{part_name}\n{ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm",
                ha="center",
                va=va,
                fontsize=7.6,
                fontweight="bold",
                color="#0F172A",
                bbox=dict(
                    boxstyle="round,pad=0.25",
                    facecolor="#FFFFFF",
                    edgecolor="#94A3B8",
                    alpha=0.90,
                ),
                zorder=7,
            )

        ax.set_xlim(-8.0, BED_SIZE + 8.0)
        ax.set_ylim(-8.0, BED_SIZE + 14.0)
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(plate_title, fontsize=10.2, fontweight="bold", pad=6)
        ax.set_xlabel("Bed X (mm)", fontsize=8.8)
        ax.set_ylabel("Bed Y (mm)", fontsize=8.8)
        ax.tick_params(labelsize=8.0)
        ax.grid(True, linestyle=":", color="#CBD5E1", alpha=0.65, zorder=0)

    # Slot 6: Clean Print Summary & Fastener BOM panel
    ax_info = axes_flat[5]
    ax_info.set_facecolor("#F8FAFC")
    ax_info.set_xticks([])
    ax_info.set_yticks([])
    for spine in ax_info.spines.values():
        spine.set_color("#CBD5E1")
        spine.set_linewidth(1.2)

    total_vol = float(stats["__total__"]["vol_cm3"])
    total_mass = float(stats["__total__"]["mass_g"])
    summary_lines = [
        "PHASE 2 PRINT SUMMARY",
        "--------------------------------------",
        "Build Plate:      220 x 220 mm",
        "Safe Margin:      215 x 215 mm (red dash)",
        "Printable Parts:  8 interlocking pieces",
        "Total Plates:     5 plates (0 supports)",
        f"Total Solid Vol:  {total_vol:.1f} cm^3",
        f"Est. PETG Mass:   ~{total_mass:.0f} g (1 spool)",
        "",
        "RECOMMENDED SLICER SETTINGS",
        "--------------------------------------",
        "Material:         PETG / ASA / ABS",
        "Nozzle / Layer:   0.4 mm / 0.20 mm",
        "Walls / Infill:   4 perimeters / 20% gyroid",
        "Joint Clearance:  0.25 mm all mates",
        "",
        "M4 FASTENER BOM (ALL MODELED)",
        "--------------------------------------",
        "8x   M4 x 40 mm   Frame lap joints",
        "11x  M4 x 16 mm   Deck (6) & baffle (5)",
        "8x   M4 x 35 mm   Dual 80 x 25 mm fans",
        "27x  M4 Hex Nuts  DIN 934 (7.2 mm pocket)",
    ]
    ax_info.text(
        0.06,
        0.94,
        "\n".join(summary_lines),
        transform=ax_info.transAxes,
        va="top",
        ha="left",
        family="monospace",
        fontsize=8.6,
        color="#0F172A",
        linespacing=1.35,
    )

    plt.tight_layout(rect=(0.0, 0.01, 1.0, 0.94))
    fig.savefig(str(out_path), dpi=200)
    plt.close(fig)


# =============================================================================
# MAIN PIPELINE
# =============================================================================


def main() -> None:
    OUT_PRINT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    clean_stale_exports(OUT_PRINT_DIR)

    # 1. Build all 8 modular parts in assembled coordinates + define print orientation
    part_specs: List[Tuple[str, cq.Workplane, str, Tuple[float, float, float], Tuple[float, float, float]]] = [
        # (name, assembled_wp, print_mode, rgb_color, stl_seam_offset_xyz)
        ("frame_front_left", build_frame_quadrant("left", "front"), "outer_x_left", (0.16, 0.44, 0.72), (0.0, 0.0, 0.0)),
        ("frame_front_right", build_frame_quadrant("right", "front"), "outer_x_right", (0.24, 0.56, 0.84), (0.0, 0.0, 0.0)),
        ("frame_rear_left", build_frame_quadrant("left", "rear"), "outer_x_left", (0.12, 0.55, 0.52), (0.0, 0.0, 0.0)),
        ("frame_rear_right", build_frame_quadrant("right", "rear"), "outer_x_right", (0.20, 0.68, 0.62), (0.0, 0.0, 0.0)),
        ("fan_deck_left", build_fan_deck_half("left"), "flat_z", (0.86, 0.52, 0.16), (0.0, -0.002, -0.002)),
        ("fan_deck_right", build_fan_deck_half("right"), "flat_z", (0.93, 0.66, 0.25), (0.0, -0.002, -0.002)),
        ("baffle_left", build_baffle_half("left"), "rear_y", (0.48, 0.34, 0.68), (0.0, -0.001, 0.0)),
        ("baffle_right", build_baffle_half("right"), "rear_y", (0.62, 0.46, 0.80), (0.0, -0.001, 0.0)),
    ]

    part_stls: List[Tuple[str, Path]] = []
    print_meshes: Dict[str, trimesh.Trimesh] = {}
    part_colors: Dict[str, Tuple[float, float, float]] = {}
    assy_items: Dict[str, Tuple[str, trimesh.Trimesh, Tuple[float, float, float]]] = {}
    stl_concat_list: List[trimesh.Trimesh] = []

    full_assy = cq.Assembly(name="lapchill_3d_print_full_assembly")

    for name, assy_wp, print_mode, rgb, seam_offset in part_specs:
        # Orient flat onto build plate (min_z == 0.0) with 0.5 mm bottom chamfer
        print_wp, t_print_to_assy = orient_for_print(assy_wp, print_mode)

        # Export print-oriented individual STEP and STL
        _, stl_path = export_part(print_wp, OUT_PRINT_DIR, name)
        part_stls.append((name, stl_path))
        part_colors[name] = rgb

        # Add exact assembled part to colored STEP assembly
        full_assy.add(
            assy_wp,
            name=name,
            color=cq.Color(rgb[0], rgb[1], rgb[2], 1.0),
        )

        # Load verified individual print-oriented STL and transform back to assembled coords
        m_print = trimesh.load_mesh(str(stl_path), force="mesh")
        print_meshes[name] = m_print

        m_assy = m_print.copy()
        m_assy.apply_transform(t_print_to_assy)
        assy_items[name] = (name, m_assy, rgb)

        # Apply 1-to-2 micron contact seam isolation ONLY for watertight STL concatenation
        m_concat = m_assy.copy()
        m_concat.apply_translation(seam_offset)
        stl_concat_list.append(m_concat)

    # 2. Export colored full STEP assembly (using assembly.export, never deprecated save)
    assy_step_path = OUT_PRINT_DIR / "lapchill_3d_print_full_assembly.step"
    full_assy.export(str(assy_step_path))

    # 3. Export watertight concatenated full assembly STL
    assy_stl_path = OUT_PRINT_DIR / "lapchill_3d_print_full_assembly.stl"
    trimesh.util.concatenate(stl_concat_list).export(str(assy_stl_path))

    # 4. Run strict trimesh bed-fit and watertightness audit (asserts all pass)
    stats = run_strict_audit(part_stls, assy_stl_path)

    # 5. Generate documentation files (zero em dashes)
    print_guide_path = OUT_PRINT_DIR / "PRINT_GUIDE.md"
    readme_path = OUT_ROOT_DIR / "README.md"
    license_path = OUT_ROOT_DIR / "LICENSE.txt"
    write_print_guide(print_guide_path, stats)
    write_readme(readme_path)
    write_license(license_path)

    # 6. Render preview sheets
    legend_entries = [
        ("frame_front_left", part_colors["frame_front_left"]),
        ("frame_front_right", part_colors["frame_front_right"]),
        ("frame_rear_left", part_colors["frame_rear_left"]),
        ("frame_rear_right", part_colors["frame_rear_right"]),
        ("fan_deck_left", part_colors["fan_deck_left"]),
        ("fan_deck_right", part_colors["fan_deck_right"]),
        ("baffle_left", part_colors["baffle_left"]),
        ("baffle_right", part_colors["baffle_right"]),
    ]
    preview_3_path = OUT_PREVIEWS_DIR / "03_3d_print_assembled.png"
    preview_4_path = OUT_PREVIEWS_DIR / "04_3d_print_bed_layout.png"
    render_assembled_preview(assy_items, legend_entries, preview_3_path)
    render_bed_layout_preview(print_meshes, part_colors, stats, preview_4_path)

    print("Generated Phase 2 outputs:")
    print(f"  3D-Print Parts & Assy: {OUT_PRINT_DIR}")
    print(f"  Print Guide:           {print_guide_path}")
    print(f"  Package README:        {readme_path}")
    print(f"  License File:          {license_path}")
    print(f"  Preview Sheet 3:       {preview_3_path}")
    print(f"  Preview Sheet 4:       {preview_4_path}")


if __name__ == "__main__":
    main()
