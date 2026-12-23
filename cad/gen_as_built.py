#!/usr/bin/env python3
"""
Phase 1: As-built Lapchill wood and floorboard cooling stand CAD generator.

Generates STEP and STL files for all individual parts, colored STEP assemblies,
a watertight concatenated assembly STL, a cut_list.csv, a trimesh geometry
audit, and two crisp multi-angle matplotlib preview sheets.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, Tuple

import cadquery as cq
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import trimesh
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection

# =============================================================================
# LOCKED SPECIFICATIONS & PARAMETRIC CONSTANTS (ALL MILLIMETERS)
# =============================================================================

# Overall wooden frame envelope (W x D x H)
FRAME_W = 315.0  # X-axis: left-to-right width
FRAME_D = 275.0  # Y-axis: front (0) to rear (275) depth
FRAME_H = 90.0   # Z-axis: desk (0) to top of runners (90)

# Wooden beams (recycled table legs, 45 x 45 mm cross-section)
BEAM_SECTION = 45.0
BEAM_CROSSBAR_W = FRAME_W  # 315 mm along X (lower layer: Z = 0..45)
BEAM_CROSSBAR_D = BEAM_SECTION
BEAM_CROSSBAR_H = BEAM_SECTION

BEAM_RUNNER_W = BEAM_SECTION
BEAM_RUNNER_D = FRAME_D    # 275 mm along Y (upper layer: Z = 45..90)
BEAM_RUNNER_H = BEAM_SECTION

INNER_CLEAR_W = FRAME_W - 2.0 * BEAM_SECTION  # 225.0 mm between runners

# Air-separation / hot-air block plate (recycled 7.5 mm floorboard)
# Spans between left/right runners (X = 45..270), full frame height (Z = 0..90),
# seated directly against the inner face of the rear crossbar (Y = 222.5..230.0).
AIR_PLATE_W = INNER_CLEAR_W  # 225.0 mm (X)
AIR_PLATE_T = 7.5            # 7.5 mm thickness (Y)
AIR_PLATE_H = FRAME_H        # 90.0 mm height (Z)
AIR_PLATE_X = BEAM_SECTION
AIR_PLATE_Y = FRAME_D - BEAM_SECTION - AIR_PLATE_T  # 222.5 mm
AIR_PLATE_Z = 0.0

# Fan mounting plate (recycled 7.5 mm floorboard)
# Full width (315 mm) tucked directly beneath the upper longitudinal runners
# (Z = 37.5..45.0, leaving 37.5 mm intake clearance below), rear edge flush
# against the front face of the air-separation plate (Y = 89.5..222.5).
FAN_PLATE_W = FRAME_W  # 315.0 mm (X)
FAN_PLATE_D = 133.0    # 133.0 mm (Y)
FAN_PLATE_H = 7.5      # 7.5 mm thickness (Z)
FAN_PLATE_X = 0.0
FAN_PLATE_Y = AIR_PLATE_Y - FAN_PLATE_D   # 89.5 mm
FAN_PLATE_Z = BEAM_SECTION - FAN_PLATE_H  # 37.5 mm

# 2x 80 mm fan cutouts and mounting pattern
FAN_BODY_W = 80.0
FAN_BODY_D = 80.0
FAN_BODY_H = 25.0
FAN_BORE_DIA = 76.0
FAN_M4_HOLE_DIA = 4.5
FAN_HOLE_PITCH = 71.5

# Fan X/Y centers (global coordinates) matched to build photos:
# - 5 mm clearance between each fan frame and adjacent wooden runner
# - 10 mm clearance between fan rear edge and air-separation plate
FAN_SIDE_CLEARANCE = 5.0
FAN_REAR_CLEARANCE = 10.0
FAN_LEFT_CX = BEAM_SECTION + FAN_SIDE_CLEARANCE + FAN_BODY_W / 2.0             # 90.0 mm
FAN_RIGHT_CX = FRAME_W - BEAM_SECTION - FAN_SIDE_CLEARANCE - FAN_BODY_W / 2.0  # 225.0 mm
FAN_CY = AIR_PLATE_Y - FAN_REAR_CLEARANCE - FAN_BODY_D / 2.0                   # 172.5 mm
FAN_Z = BEAM_SECTION                                                           # 45.0 mm

# Local fan centers on the fan mounting plate (X: 0..315, Y: 0..133)
FAN_CENTERS_LOCAL: List[Tuple[float, float]] = [
    (FAN_LEFT_CX - FAN_PLATE_X, FAN_CY - FAN_PLATE_Y),
    (FAN_RIGHT_CX - FAN_PLATE_X, FAN_CY - FAN_PLATE_Y),
]

# Aluminum L-channel retention lip (strictly flush on top of air-separation plate)
# Zero overhang in X (45.0..270.0) and Y (222.5..230.0); rises 5.0 mm above the
# 90.0 mm frame top (Z = 90.0..95.0) with 1.5 mm wall thickness.
L_CHAN_L = INNER_CLEAR_W     # 225.0 mm (X)
L_CHAN_BASE_Y = AIR_PLATE_T  # 7.5 mm (Y)
L_CHAN_LIP_Z = 5.0           # 5.0 mm (Z)
L_CHAN_WALL_T = 1.5          # 1.5 mm wall thickness
L_CHAN_X = AIR_PLATE_X       # 45.0 mm
L_CHAN_Y = AIR_PLATE_Y       # 222.5 mm
L_CHAN_Z = FRAME_H           # 90.0 mm

# Reference-only ASUS ROG Zephyrus G14 GA403 block (NEVER fused into stand)
# Centered in X (2.0..313.0), rear edge seated cleanly against the inner face
# of the 5.0 mm retention lip at Y = 228.5 mm (Y = 8.5..228.5), and bottom at
# Z = 91.5 mm (1.5 mm foot clearance matching the L-channel base flange).
LAPTOP_W = 311.0
LAPTOP_D = 220.0
LAPTOP_H = 16.0
LAPTOP_X = (FRAME_W - LAPTOP_W) / 2.0                             # 2.0 mm
LAPTOP_Y = (L_CHAN_Y + L_CHAN_BASE_Y - L_CHAN_WALL_T) - LAPTOP_D  # 8.5 mm
LAPTOP_Z = FRAME_H + L_CHAN_WALL_T                                # 91.5 mm

# Export tessellation parameters
STL_TOLERANCE = 0.05
STL_ANGULAR_TOLERANCE = 0.1

# Part stems
PART_RUNNER_STEM = "beam_longitudinal_45x45x275"
PART_CROSSBAR_STEM = "beam_crossbar_45x45x315"
PART_FAN_PLATE_STEM = "plate_fan_mount_315x133x7.5mm"
PART_AIR_PLATE_STEM = "plate_air_separation_90x225x7.5mm"
PART_L_CHANNEL_STEM = "aluminum_l_channel"

# Output paths
SCRIPT_DIR = Path(__file__).resolve().parent
OUT_PARTS_DIR = SCRIPT_DIR / "output" / "01_as_built_wood_and_floorboard"
OUT_PREVIEWS_DIR = SCRIPT_DIR / "output" / "previews"


# =============================================================================
# PART BUILDERS (ORIGIN-ALIGNED LOCAL COORDINATES)
# =============================================================================


def build_beam_longitudinal() -> cq.Workplane:
    """45 x 45 x 275 mm longitudinal runner (45 in X, 275 in Y, 45 in Z)."""
    return cq.Workplane("XY").box(
        BEAM_RUNNER_W, BEAM_RUNNER_D, BEAM_RUNNER_H, centered=(False, False, False)
    )


def build_beam_crossbar() -> cq.Workplane:
    """45 x 45 x 315 mm front/rear crossbar (315 in X, 45 in Y, 45 in Z)."""
    return cq.Workplane("XY").box(
        BEAM_CROSSBAR_W, BEAM_CROSSBAR_D, BEAM_CROSSBAR_H, centered=(False, False, False)
    )


def build_plate_fan_mount() -> cq.Workplane:
    """315 x 133 x 7.5 mm floorboard fan plate with dual 80 mm fan cutouts."""
    plate = cq.Workplane("XY").box(
        FAN_PLATE_W, FAN_PLATE_D, FAN_PLATE_H, centered=(False, False, False)
    )
    half_pitch = FAN_HOLE_PITCH / 2.0
    cut_height = FAN_PLATE_H + 4.0

    for cx, cy in FAN_CENTERS_LOCAL:
        bore = (
            cq.Workplane("XY")
            .transformed(offset=(cx, cy, -2.0))
            .circle(FAN_BORE_DIA / 2.0)
            .extrude(cut_height)
        )
        plate = plate.cut(bore)

        for sx in (-half_pitch, half_pitch):
            for sy in (-half_pitch, half_pitch):
                m4_hole = (
                    cq.Workplane("XY")
                    .transformed(offset=(cx + sx, cy + sy, -2.0))
                    .circle(FAN_M4_HOLE_DIA / 2.0)
                    .extrude(cut_height)
                )
                plate = plate.cut(m4_hole)

    return plate


def build_plate_air_separation() -> cq.Workplane:
    """90 x 225 x 7.5 mm vertical air-separation plate (225 X, 7.5 Y, 90 Z)."""
    return cq.Workplane("XY").box(
        AIR_PLATE_W, AIR_PLATE_T, AIR_PLATE_H, centered=(False, False, False)
    )


def build_aluminum_l_channel() -> cq.Workplane:
    """225 mm extruded aluminum L-channel retention lip (7.5 x 5.0 x 1.5 mm)."""
    profile_yz = [
        (0.0, 0.0),
        (L_CHAN_BASE_Y, 0.0),
        (L_CHAN_BASE_Y, L_CHAN_LIP_Z),
        (L_CHAN_BASE_Y - L_CHAN_WALL_T, L_CHAN_LIP_Z),
        (L_CHAN_BASE_Y - L_CHAN_WALL_T, L_CHAN_WALL_T),
        (0.0, L_CHAN_WALL_T),
    ]
    return cq.Workplane("YZ").polyline(profile_yz).close().extrude(L_CHAN_L)


def build_reference_fan_80mm() -> cq.Workplane:
    """Reference-only generic 80 x 80 x 25 mm fan body with 76 mm bore and M4 holes."""
    fan = cq.Workplane("XY").box(
        FAN_BODY_W, FAN_BODY_D, FAN_BODY_H, centered=(False, False, False)
    )
    cx = FAN_BODY_W / 2.0
    cy = FAN_BODY_D / 2.0
    cut_h = FAN_BODY_H + 4.0

    bore = (
        cq.Workplane("XY")
        .transformed(offset=(cx, cy, -2.0))
        .circle(FAN_BORE_DIA / 2.0)
        .extrude(cut_h)
    )
    fan = fan.cut(bore)

    half_pitch = FAN_HOLE_PITCH / 2.0
    for sx in (-half_pitch, half_pitch):
        for sy in (-half_pitch, half_pitch):
            hole = (
                cq.Workplane("XY")
                .transformed(offset=(cx + sx, cy + sy, -2.0))
                .circle(FAN_M4_HOLE_DIA / 2.0)
                .extrude(cut_h)
            )
            fan = fan.cut(hole)

    return fan


def build_reference_laptop_g14() -> cq.Workplane:
    """Reference-only 311 x 220 x 16 mm ASUS ROG Zephyrus G14 GA403 block."""
    return (
        cq.Workplane("XY")
        .box(LAPTOP_W, LAPTOP_D, LAPTOP_H, centered=(False, False, False))
        .edges("|Z")
        .fillet(4.0)
    )


# =============================================================================
# EXPORT HELPERS
# =============================================================================


def remove_stale_files(out_dir: Path) -> None:
    """Remove stale 20 mm floorboard STL and STEP files before exporting."""
    for pattern in ("*x20.stl", "*x20.step"):
        for stale_path in out_dir.glob(pattern):
            stale_path.unlink()


def export_part(shape: cq.Workplane, out_dir: Path, stem: str) -> Tuple[Path, Path]:
    """Export a CadQuery Workplane to both STEP and STL."""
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


def write_cut_list(csv_path: Path) -> None:
    """Write cut_list.csv with exact dimensions and no em dashes."""
    rows = [
        [
            PART_RUNNER_STEM,
            "Frame - Upper Runner",
            "Recycled wood table leg",
            2,
            f"{BEAM_RUNNER_W:.1f}",
            f"{BEAM_RUNNER_D:.1f}",
            f"{BEAM_RUNNER_H:.1f}",
            "Upper layer (Z = 45.0 to 90.0 mm), left (X = 0..45) and right (X = 270..315)",
        ],
        [
            PART_CROSSBAR_STEM,
            "Frame - Lower Crossbar",
            "Recycled wood table leg",
            2,
            f"{BEAM_CROSSBAR_W:.1f}",
            f"{BEAM_CROSSBAR_D:.1f}",
            f"{BEAM_CROSSBAR_H:.1f}",
            "Lower layer (Z = 0.0 to 45.0 mm), front (Y = 0..45) and rear (Y = 230..275)",
        ],
        [
            PART_FAN_PLATE_STEM,
            "Cooling Plate",
            "Recycled 7.5 mm floorboard plank",
            1,
            f"{FAN_PLATE_W:.1f}",
            f"{FAN_PLATE_D:.1f}",
            f"{FAN_PLATE_H:.1f}",
            "Mounted at Y = 89.5..222.5, Z = 37.5..45.0 mm; 2x 76 mm bores + 8x 4.5 mm M4 holes (71.5 mm pitch)",
        ],
        [
            PART_AIR_PLATE_STEM,
            "Thermal Baffle",
            "Recycled 7.5 mm floorboard plank",
            1,
            f"{AIR_PLATE_W:.1f}",
            f"{AIR_PLATE_T:.1f}",
            f"{AIR_PLATE_H:.1f}",
            "Vertical hot-air block at X = 45.0..270.0, Y = 222.5..230.0, Z = 0.0..90.0 mm",
        ],
        [
            PART_L_CHANNEL_STEM,
            "Retention Hardware",
            "Extruded aluminum angle (7.5 x 5.0 x 1.5 mm)",
            1,
            f"{L_CHAN_L:.1f}",
            f"{L_CHAN_BASE_Y:.1f}",
            f"{L_CHAN_LIP_Z:.1f}",
            "Flush on top of air-separation plate at X = 45.0..270.0, Y = 222.5..230.0, Z = 90.0..95.0 mm",
        ],
        [
            "TOTAL_FRAME_ENVELOPE",
            "Summary",
            "As-built wooden stand frame",
            1,
            f"{FRAME_W:.1f}",
            f"{FRAME_D:.1f}",
            f"{FRAME_H:.1f}",
            "Finished wooden frame envelope: 315 x 275 x 90 mm (excludes 5.0 mm L-channel stop lip)",
        ],
    ]

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "Part_Name",
                "Category",
                "Material",
                "Qty",
                "Width_X_mm",
                "Depth_Y_mm",
                "Height_Z_mm",
                "Notes",
            ]
        )
        writer.writerows(rows)


# =============================================================================
# TRIMESH AUDIT
# =============================================================================


def audit_stls(stl_paths: List[Path]) -> None:
    """Audit bounding box, volume (cm^3), and watertightness for every STL."""
    header = (
        f"{'Filename':<42} | {'Bounding Box (X x Y x Z mm)':<28} | "
        f"{'Volume (cm^3)':>13} | {'Watertight':<10}"
    )
    sep = "-" * len(header)
    print("\n" + sep)
    print("TRIMESH GEOMETRY AUDIT")
    print(sep)
    print(header)
    print(sep)

    all_ok = True
    for path in stl_paths:
        mesh = trimesh.load_mesh(str(path), force="mesh")
        extents = mesh.extents
        vol_cm3 = abs(float(mesh.volume)) / 1000.0
        watertight = bool(mesh.is_watertight)
        if not watertight:
            all_ok = False
        bbox_str = f"{extents[0]:6.2f} x {extents[1]:6.2f} x {extents[2]:6.2f}"
        print(
            f"{path.name:<42} | {bbox_str:<28} | "
            f"{vol_cm3:>13.2f} | {str(watertight):<10}"
        )

    print(sep)
    status = "PASS (all meshes watertight)" if all_ok else "WARNING (check non-watertight mesh)"
    print(f"AUDIT STATUS: {status}")
    print(sep + "\n")


# =============================================================================
# SHADING & FEATURE EDGE HELPERS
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
    intensity = np.clip(0.40 + 0.48 * ndotk + 0.20 * ndotf, 0.28, 1.0)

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
    angle_deg: float = 25.0,
) -> np.ndarray:
    """Return sharp feature edges with at least one adjacent face toward camera."""
    adj_faces = mesh.face_adjacency
    adj_edges = mesh.face_adjacency_edges
    adj_angles = mesh.face_adjacency_angles
    if len(adj_edges) == 0:
        return np.empty((0, 2, 3), dtype=float)

    sharp_mask = adj_angles > np.deg2rad(angle_deg)
    f0_vis = (mesh.face_normals[adj_faces[:, 0]] @ view_dir) > 0.02
    f1_vis = (mesh.face_normals[adj_faces[:, 1]] @ view_dir) > 0.02
    keep = sharp_mask & (f0_vis | f1_vis)
    edges = adj_edges[keep]
    if len(edges) == 0:
        return np.empty((0, 2, 3), dtype=float)
    return mesh.vertices[edges]


def add_combined_shaded_3d(
    ax: plt.Axes,
    items: List[Tuple[str, trimesh.Trimesh, Tuple[float, float, float], float]],
    elev: float,
    azim: float,
) -> None:
    """Render opaque parts in one depth-sorted Poly3DCollection with subtle dark edges."""
    opaque_tris: List[np.ndarray] = []
    opaque_cols: List[np.ndarray] = []
    edge_segments: List[np.ndarray] = []
    translucent_items: List[Tuple[trimesh.Trimesh, Tuple[float, float, float], float]] = []

    view_dir = camera_view_vector(elev, azim)

    for _, mesh, rgb, alpha in items:
        if alpha >= 0.99:
            opaque_tris.append(mesh.triangles)
            opaque_cols.append(shade_triangles(mesh.face_normals, rgb, alpha=1.0))
            segs = extract_visible_feature_edges(mesh, view_dir, angle_deg=25.0)
            if len(segs) > 0:
                edge_segments.append(segs)
        else:
            translucent_items.append((mesh, rgb, alpha))

    if opaque_tris:
        all_tris = np.concatenate(opaque_tris, axis=0)
        all_cols = np.concatenate(opaque_cols, axis=0)
        poly = Poly3DCollection(
            all_tris,
            facecolors=all_cols,
            edgecolors="none",
            linewidths=0.0,
            shade=False,
            zorder=2,
        )
        ax.add_collection3d(poly)

    if edge_segments:
        all_segs = np.concatenate(edge_segments, axis=0)
        lines = Line3DCollection(
            all_segs,
            colors=(0.08, 0.10, 0.14, 0.45),
            linewidths=0.65,
            zorder=3,
        )
        ax.add_collection3d(lines)

    for mesh, rgb, alpha in translucent_items:
        cols = shade_triangles(mesh.face_normals, rgb, alpha=alpha)
        poly = Poly3DCollection(
            mesh.triangles,
            facecolors=cols,
            edgecolors="none",
            linewidths=0.0,
            shade=False,
            zorder=4,
        )
        ax.add_collection3d(poly)


def draw_box_wireframe(
    ax: plt.Axes,
    bounds: np.ndarray,
    color: str = "#1D4ED8",
    linewidth: float = 1.35,
) -> None:
    """Draw a crisp 12-edge bounding-box wireframe around a translucent part."""
    x0, y0, z0 = bounds[0]
    x1, y1, z1 = bounds[1]
    corners = np.array(
        [
            [x0, y0, z0],
            [x1, y0, z0],
            [x1, y1, z0],
            [x0, y1, z0],
            [x0, y0, z1],
            [x1, y0, z1],
            [x1, y1, z1],
            [x0, y1, z1],
        ]
    )
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    for i, j in edges:
        ax.plot(
            [corners[i, 0], corners[j, 0]],
            [corners[i, 1], corners[j, 1]],
            [corners[i, 2], corners[j, 2]],
            color=color,
            linewidth=linewidth,
            alpha=0.88,
            zorder=5,
        )


def configure_3d_axis(
    ax: plt.Axes,
    bounds_min: np.ndarray,
    bounds_max: np.ndarray,
    title: str,
    elev: float,
    azim: float,
) -> None:
    """Apply equal aspect ratio, labels, ticks, and view angle to a 3D axes."""
    pad = 12.0
    x0, y0, z0 = bounds_min - pad
    x1, y1, z1 = bounds_max + pad
    z_min_lim = max(0.0, z0)

    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_zlim(z_min_lim, z1)
    ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z_min_lim))
    ax.view_init(elev=elev, azim=azim)

    ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
    ax.set_xlabel("X (mm)", fontsize=9, labelpad=6)
    ax.set_ylabel("Y (mm)", fontsize=9, labelpad=6)
    ax.set_zlabel("Z (mm)", fontsize=9, labelpad=6)
    ax.tick_params(labelsize=8)
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.grid(True, linestyle=":", alpha=0.45)


def render_2d_ortho_projection(
    ax: plt.Axes,
    ordered_items: List[Tuple[str, trimesh.Trimesh, Tuple[float, float, float], float]],
    u_idx: int,
    v_idx: int,
    view_dir: np.ndarray,
    title: str,
    xlabel: str,
    ylabel: str,
    u_bounds: Tuple[float, float],
    v_bounds: Tuple[float, float],
) -> None:
    """Render a clean 2D orthographic CAD projection with back-to-front depth sorting."""
    ax.set_facecolor("#FFFFFF")
    z_order = 2

    for _, mesh, rgb, alpha in ordered_items:
        # Select faces pointing toward the orthographic camera
        ndotv = mesh.face_normals @ view_dir
        front_mask = ndotv > 0.05
        if np.any(front_mask):
            tris_2d = mesh.triangles[front_mask][:, :, [u_idx, v_idx]]
            shaded = shade_triangles(mesh.face_normals[front_mask], rgb, alpha=alpha)
            poly2d = PolyCollection(
                tris_2d,
                facecolors=shaded,
                edgecolors="none",
                linewidths=0.0,
                zorder=z_order,
            )
            ax.add_collection(poly2d)

        # Draw crisp dark feature outlines for this part at the same depth layer
        adj_faces = mesh.face_adjacency
        adj_edges = mesh.face_adjacency_edges
        adj_angles = mesh.face_adjacency_angles
        if len(adj_edges) > 0:
            sharp = adj_angles > np.deg2rad(25.0)
            f0_front = (mesh.face_normals[adj_faces[:, 0]] @ view_dir) > 0.05
            f1_front = (mesh.face_normals[adj_faces[:, 1]] @ view_dir) > 0.05
            keep = sharp & (f0_front | f1_front)
            if np.any(keep):
                segs_2d = mesh.vertices[adj_edges[keep]][:, :, [u_idx, v_idx]]
                line2d = LineCollection(
                    segs_2d,
                    colors="#111827",
                    linewidths=0.95,
                    alpha=0.9,
                    zorder=z_order + 0.5,
                )
                ax.add_collection(line2d)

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


def render_as_built_views(
    items_by_name: Dict[str, Tuple[str, trimesh.Trimesh, Tuple[float, float, float], float]],
    legend_entries: List[Tuple[str, Tuple[float, float, float], float]],
    out_path: Path,
) -> None:
    """Render 01_as_built_views.png: 2x2 Isometric + clean 2D Top, Front, Side views."""
    all_items = list(items_by_name.values())
    all_bounds = np.array([m.bounds for _, m, _, _ in all_items])
    bmin = all_bounds[:, 0, :].min(axis=0)
    bmax = all_bounds[:, 1, :].max(axis=0)

    fig = plt.figure(figsize=(15.5, 11.8), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    fig.suptitle(
        "Lapchill Phase 1 As-Built Wood and 7.5 mm Floorboard Stand (315 x 275 x 90 mm Frame)",
        fontsize=14,
        fontweight="bold",
        y=0.97,
    )

    # 1. Isometric 3D view (top-left)
    ax_iso = fig.add_subplot(2, 2, 1, projection="3d")
    add_combined_shaded_3d(ax_iso, all_items, elev=26, azim=-52)
    configure_3d_axis(ax_iso, bmin, bmax, "Isometric View", elev=26, azim=-52)

    # 2. Top View - XY Plan (top-right, looking from +Z down)
    top_order = [
        "beam_crossbar_front",
        "beam_crossbar_rear",
        "plate_fan_mount",
        "beam_longitudinal_left",
        "beam_longitudinal_right",
        "plate_air_separation",
        "aluminum_l_channel",
    ]
    ax_top = fig.add_subplot(2, 2, 2)
    render_2d_ortho_projection(
        ax_top,
        [items_by_name[k] for k in top_order],
        u_idx=0,
        v_idx=1,
        view_dir=np.array([0.0, 0.0, 1.0]),
        title="Top View (XY Plan)",
        xlabel="X (mm)",
        ylabel="Y (mm)",
        u_bounds=(bmin[0], bmax[0]),
        v_bounds=(bmin[1], bmax[1]),
    )

    # 3. Front View - XZ Elevation (bottom-left, looking from -Y toward +Y)
    front_order = [
        "beam_crossbar_rear",
        "plate_air_separation",
        "aluminum_l_channel",
        "plate_fan_mount",
        "beam_longitudinal_left",
        "beam_longitudinal_right",
        "beam_crossbar_front",
    ]
    ax_front = fig.add_subplot(2, 2, 3)
    render_2d_ortho_projection(
        ax_front,
        [items_by_name[k] for k in front_order],
        u_idx=0,
        v_idx=2,
        view_dir=np.array([0.0, -1.0, 0.0]),
        title="Front View (XZ Elevation)",
        xlabel="X (mm)",
        ylabel="Z (mm)",
        u_bounds=(bmin[0], bmax[0]),
        v_bounds=(bmin[2], bmax[2]),
    )

    # 4. Right Side View - YZ Elevation (bottom-right, looking from +X toward -X)
    side_order = [
        "beam_longitudinal_left",
        "plate_air_separation",
        "aluminum_l_channel",
        "plate_fan_mount",
        "beam_crossbar_front",
        "beam_crossbar_rear",
        "beam_longitudinal_right",
    ]
    ax_side = fig.add_subplot(2, 2, 4)
    render_2d_ortho_projection(
        ax_side,
        [items_by_name[k] for k in side_order],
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
        Patch(facecolor=rgb, edgecolor="#111827", alpha=alpha, label=label)
        for label, rgb, alpha in legend_entries
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=3,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=9.5,
        bbox_to_anchor=(0.5, 0.015),
    )

    plt.tight_layout(rect=(0.0, 0.08, 1.0, 0.94))
    fig.savefig(str(out_path), dpi=200)
    plt.close(fig)


def render_fit_check_views(
    render_items: List[Tuple[str, trimesh.Trimesh, Tuple[float, float, float], float]],
    laptop_mesh: trimesh.Trimesh,
    legend_entries: List[Tuple[str, Tuple[float, float, float], float]],
    out_path: Path,
) -> None:
    """Render 02_as_built_fit_check.png: 1x2 Front-Iso and Rear-Iso with fans and G14."""
    all_bounds = np.array([m.bounds for _, m, _, _ in render_items])
    bmin = all_bounds[:, 0, :].min(axis=0)
    bmax = all_bounds[:, 1, :].max(axis=0)

    fig = plt.figure(figsize=(16.0, 7.8), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    fig.suptitle(
        "Lapchill Phase 1 Fit Check: As-Built Stand + 2x 80mm Fans + Zephyrus G14 GA403 Reference",
        fontsize=14,
        fontweight="bold",
        y=0.96,
    )

    views = [
        ("Front-Isometric View (Intake & Fan Alignment)", 24, -55),
        ("Rear-Isometric View (Air-Separation Wall & 5 mm L-Channel Stop)", 26, 128),
    ]

    for idx, (title, elev, azim) in enumerate(views, start=1):
        ax = fig.add_subplot(1, 2, idx, projection="3d")
        add_combined_shaded_3d(ax, render_items, elev=elev, azim=azim)
        draw_box_wireframe(ax, laptop_mesh.bounds, color="#1D4ED8", linewidth=1.35)
        configure_3d_axis(ax, bmin, bmax, title, elev=elev, azim=azim)

    handles = [
        Patch(facecolor=rgb, edgecolor="#111827", alpha=alpha, label=label)
        for label, rgb, alpha in legend_entries
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=4,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=9.2,
        bbox_to_anchor=(0.5, 0.02),
    )

    plt.tight_layout(rect=(0.0, 0.11, 1.0, 0.92))
    fig.savefig(str(out_path), dpi=200)
    plt.close(fig)


# =============================================================================
# MAIN PIPELINE
# =============================================================================


def main() -> None:
    OUT_PARTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    remove_stale_files(OUT_PARTS_DIR)

    # 1. Build individual stand parts (origin-aligned)
    stand_parts: Dict[str, cq.Workplane] = {
        PART_RUNNER_STEM: build_beam_longitudinal(),
        PART_CROSSBAR_STEM: build_beam_crossbar(),
        PART_FAN_PLATE_STEM: build_plate_fan_mount(),
        PART_AIR_PLATE_STEM: build_plate_air_separation(),
        PART_L_CHANNEL_STEM: build_aluminum_l_channel(),
    }

    # Export individual stand parts as STEP and STL
    part_stl_paths: Dict[str, Path] = {}
    for name, shape in stand_parts.items():
        _, stl_path = export_part(shape, OUT_PARTS_DIR, name)
        part_stl_paths[name] = stl_path

    # 2. Build reference-only fit-check parts (kept in memory / fit-check STEP only)
    ref_fan_wp = build_reference_fan_80mm()
    ref_laptop_wp = build_reference_laptop_g14()

    # Load verified watertight individual STL meshes
    base_meshes: Dict[str, trimesh.Trimesh] = {
        name: trimesh.load_mesh(str(path), force="mesh")
        for name, path in part_stl_paths.items()
    }

    def wp_to_trimesh(wp: cq.Workplane) -> trimesh.Trimesh:
        solid = wp.val()
        verts, tris = solid.tessellate(STL_TOLERANCE, STL_ANGULAR_TOLERANCE)
        v_arr = np.array([[v.x, v.y, v.z] for v in verts], dtype=float)
        f_arr = np.array(tris, dtype=int)
        return trimesh.Trimesh(vertices=v_arr, faces=f_arr, process=True)

    ref_fan_mesh = wp_to_trimesh(ref_fan_wp)
    ref_laptop_mesh_base = wp_to_trimesh(ref_laptop_wp)

    # 3. Color palette (RGB 0..1)
    col_crossbar = (0.36, 0.21, 0.11)   # Deep walnut (lower crossbars)
    col_runner = (0.54, 0.34, 0.18)     # Warm oak/walnut (upper runners)
    col_fan_plate = (0.46, 0.50, 0.54)  # Slate grey 7.5 mm floorboard
    col_air_plate = (0.20, 0.22, 0.26)  # Matte charcoal 7.5 mm floorboard
    col_l_channel = (0.78, 0.83, 0.88)  # Brushed aluminum silver
    col_ref_fan = (0.62, 0.67, 0.72)    # Grey 80 mm fan housing
    col_ref_laptop = (0.23, 0.52, 0.98) # Translucent blue G14 reference block

    # Exact stand placements: (instance_name, part_key, (x, y, z), color_rgb)
    stand_placements: List[Tuple[str, str, Tuple[float, float, float], Tuple[float, float, float]]] = [
        ("beam_crossbar_front", PART_CROSSBAR_STEM, (0.0, 0.0, 0.0), col_crossbar),
        (
            "beam_crossbar_rear",
            PART_CROSSBAR_STEM,
            (0.0, FRAME_D - BEAM_SECTION, 0.0),
            col_crossbar,
        ),
        (
            "beam_longitudinal_left",
            PART_RUNNER_STEM,
            (0.0, 0.0, BEAM_SECTION),
            col_runner,
        ),
        (
            "beam_longitudinal_right",
            PART_RUNNER_STEM,
            (FRAME_W - BEAM_SECTION, 0.0, BEAM_SECTION),
            col_runner,
        ),
        (
            "plate_fan_mount",
            PART_FAN_PLATE_STEM,
            (FAN_PLATE_X, FAN_PLATE_Y, FAN_PLATE_Z),
            col_fan_plate,
        ),
        (
            "plate_air_separation",
            PART_AIR_PLATE_STEM,
            (AIR_PLATE_X, AIR_PLATE_Y, AIR_PLATE_Z),
            col_air_plate,
        ),
        (
            "aluminum_l_channel",
            PART_L_CHANNEL_STEM,
            (L_CHAN_X, L_CHAN_Y, L_CHAN_Z),
            col_l_channel,
        ),
    ]

    # Microscopic 2-micron Z-seam separation used ONLY when concatenating the
    # assembly STL so trimesh.load_mesh does not weld coincident vertices/edges
    # across contacting faces of distinct shells (keeps is_watertight == True).
    stl_z_seam_offset: Dict[str, float] = {
        "beam_crossbar_front": 0.0,
        "beam_crossbar_rear": 0.0,
        "plate_fan_mount": 0.0,
        "plate_air_separation": 0.0,
        "beam_longitudinal_left": 0.002,
        "beam_longitudinal_right": 0.002,
        "aluminum_l_channel": 0.004,
    }

    # 4. Build and export colored as-built STEP assembly and watertight STL
    as_built_assy = cq.Assembly(name="lapchill_as_built_assembly")
    stl_concat_meshes: List[trimesh.Trimesh] = []
    stand_items_by_name: Dict[str, Tuple[str, trimesh.Trimesh, Tuple[float, float, float], float]] = {}

    for inst_name, part_key, pos, rgb in stand_placements:
        as_built_assy.add(
            stand_parts[part_key],
            name=inst_name,
            loc=cq.Location(cq.Vector(*pos)),
            color=cq.Color(rgb[0], rgb[1], rgb[2], 1.0),
        )

        # Exact-position mesh for rendering
        m_exact = base_meshes[part_key].copy()
        m_exact.apply_translation(pos)
        stand_items_by_name[inst_name] = (inst_name, m_exact, rgb, 1.0)

        # Seam-isolated mesh for watertight STL concatenation
        m_stl = base_meshes[part_key].copy()
        dz = stl_z_seam_offset[inst_name]
        m_stl.apply_translation((pos[0], pos[1], pos[2] + dz))
        stl_concat_meshes.append(m_stl)

    as_built_step_path = OUT_PARTS_DIR / "lapchill_as_built_assembly.step"
    as_built_assy.export(str(as_built_step_path))

    as_built_stl_path = OUT_PARTS_DIR / "lapchill_as_built_assembly.stl"
    concat_mesh = trimesh.util.concatenate(stl_concat_meshes)
    concat_mesh.export(str(as_built_stl_path))

    # 5. Build and export colored fit-check STEP assembly (stand + 2x fans + G14 reference)
    fit_check_assy = cq.Assembly(name="lapchill_fit_check_assembly")
    for inst_name, part_key, pos, rgb in stand_placements:
        fit_check_assy.add(
            stand_parts[part_key],
            name=inst_name,
            loc=cq.Location(cq.Vector(*pos)),
            color=cq.Color(rgb[0], rgb[1], rgb[2], 1.0),
        )

    fan_left_pos = (FAN_LEFT_CX - FAN_BODY_W / 2.0, FAN_CY - FAN_BODY_D / 2.0, FAN_Z)
    fan_right_pos = (FAN_RIGHT_CX - FAN_BODY_W / 2.0, FAN_CY - FAN_BODY_D / 2.0, FAN_Z)
    laptop_pos = (LAPTOP_X, LAPTOP_Y, LAPTOP_Z)

    fit_check_assy.add(
        ref_fan_wp,
        name="ref_fan_80mm_left",
        loc=cq.Location(cq.Vector(*fan_left_pos)),
        color=cq.Color(col_ref_fan[0], col_ref_fan[1], col_ref_fan[2], 1.0),
    )
    fit_check_assy.add(
        ref_fan_wp,
        name="ref_fan_80mm_right",
        loc=cq.Location(cq.Vector(*fan_right_pos)),
        color=cq.Color(col_ref_fan[0], col_ref_fan[1], col_ref_fan[2], 1.0),
    )
    fit_check_assy.add(
        ref_laptop_wp,
        name="ref_laptop_zephyrus_g14_ga403",
        loc=cq.Location(cq.Vector(*laptop_pos)),
        color=cq.Color(col_ref_laptop[0], col_ref_laptop[1], col_ref_laptop[2], 0.35),
    )

    fit_check_step_path = OUT_PARTS_DIR / "lapchill_fit_check_assembly.step"
    fit_check_assy.export(str(fit_check_step_path))

    # 6. Export cut_list.csv
    cut_list_path = OUT_PARTS_DIR / "cut_list.csv"
    write_cut_list(cut_list_path)

    # 7. Run trimesh audit on every individual STL + assembly STL
    audit_list = list(part_stl_paths.values()) + [as_built_stl_path]
    audit_stls(audit_list)

    # 8. Render matplotlib preview sheets
    as_built_legend = [
        ("Lower Crossbars (45 x 45 x 315 mm)", col_crossbar, 1.0),
        ("Upper Longitudinal Runners (45 x 45 x 275 mm)", col_runner, 1.0),
        ("Fan Mounting Plate (315 x 133 x 7.5 mm)", col_fan_plate, 1.0),
        ("Air-Separation Plate (90 x 225 x 7.5 mm)", col_air_plate, 1.0),
        ("Aluminum L-Channel Stop Lip (225 x 7.5 x 5.0 mm)", col_l_channel, 1.0),
    ]
    preview_1_path = OUT_PREVIEWS_DIR / "01_as_built_views.png"
    render_as_built_views(stand_items_by_name, as_built_legend, preview_1_path)

    fan_left_mesh = ref_fan_mesh.copy()
    fan_left_mesh.apply_translation(fan_left_pos)
    fan_right_mesh = ref_fan_mesh.copy()
    fan_right_mesh.apply_translation(fan_right_pos)
    laptop_mesh = ref_laptop_mesh_base.copy()
    laptop_mesh.apply_translation(laptop_pos)

    fit_render_items = list(stand_items_by_name.values()) + [
        ("ref_fan_80mm_left", fan_left_mesh, col_ref_fan, 1.0),
        ("ref_fan_80mm_right", fan_right_mesh, col_ref_fan, 1.0),
        ("ref_laptop_zephyrus_g14_ga403", laptop_mesh, col_ref_laptop, 0.26),
    ]
    fit_legend = as_built_legend + [
        ("Ref: 2x 80 x 80 x 25 mm Fans", col_ref_fan, 1.0),
        ("Ref: Zephyrus G14 GA403 (311 x 220 x 16 mm)", col_ref_laptop, 0.35),
    ]
    preview_2_path = OUT_PREVIEWS_DIR / "02_as_built_fit_check.png"
    render_fit_check_views(fit_render_items, laptop_mesh, fit_legend, preview_2_path)

    print("Generated outputs:")
    print(f"  Parts & Assemblies: {OUT_PARTS_DIR}")
    print(f"  Cut List CSV:       {cut_list_path}")
    print(f"  Preview Sheet 1:    {preview_1_path}")
    print(f"  Preview Sheet 2:    {preview_2_path}")


if __name__ == "__main__":
    main()
