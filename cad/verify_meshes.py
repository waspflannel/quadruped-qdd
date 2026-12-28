"""Verify every exported STL mesh in cad/stl/ for watertightness, manifoldness,
bounding boxes, single-body integrity, and Phase 1 vs. Full Robot filament mass.

Works out-of-the-box with either standard Python + NumPy OR cad/.venv (with trimesh).

Usage:
    python cad/verify_meshes.py
    cad/.venv/Scripts/python.exe cad/verify_meshes.py
"""

from __future__ import annotations
import struct
import sys
from collections import Counter
from pathlib import Path
import numpy as np

CAD_DIR = Path(__file__).resolve().parent
STL_DIR = CAD_DIR / "stl"
STEP_DIR = CAD_DIR / "step"
sys.path.insert(0, str(CAD_DIR / "src"))

from params import (
    PARTS_MANIFEST,
    Z_SUN,
    Z_PLANET,
    Z_RING,
    N_PLANETS,
    GEAR_MODULE,
    D_PITCH_RING,
    PLANET_ORBIT_R,
    THIGH_LENGTH,
    SHIN_LENGTH,
    HIP_SPACING_X,
    HIP_SPACING_Y,
    CF_TUBE_OD,
    CF_TUBE_SPACING_Y,
)

try:
    import trimesh  # type: ignore
    HAS_TRIMESH = True
except ImportError:
    HAS_TRIMESH = False


def load_stl_triangles(path: Path) -> np.ndarray:
    """Load binary or ASCII STL into (N, 3, 3) float64 triangle array."""
    raw = path.read_bytes()
    if len(raw) < 84:
        raise ValueError(f"File too small to be a valid STL: {len(raw)} bytes")

    tri_count = struct.unpack_from("<I", raw, 80)[0]
    expected_bin_size = 84 + tri_count * 50
    if expected_bin_size == len(raw) and tri_count > 0:
        dt = np.dtype([("normal", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
        data = np.frombuffer(raw, dtype=dt, offset=84, count=tri_count)
        return data["v"].astype(np.float64)

    # Fallback: ASCII STL
    verts = []
    for line in raw.decode("utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("vertex "):
            parts = s.split()
            verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
    if not verts or len(verts) % 3 != 0:
        raise ValueError("Failed to parse STL as binary or ASCII")
    return np.asarray(verts, dtype=np.float64).reshape(-1, 3, 3)


def analyze_mesh_numpy(tris: np.ndarray) -> dict:
    """Pure-NumPy topological watertightness, winding, volume, and bbox analysis."""
    n_tris = len(tris)
    pts = tris.reshape(-1, 3)
    bb_min = pts.min(axis=0)
    bb_max = pts.max(axis=0)
    dims = bb_max - bb_min

    # Signed volume via sum of tetrahedra: v0 . (v1 x v2) / 6
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    cross = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    degenerate = int(np.sum(areas < 1e-12))
    signed_vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0)

    # Quantize vertices to 1e-4 mm (0.1 micron) to weld shared vertices exactly
    q = np.round(pts * 1e4).astype(np.int64)
    # Map unique quantized vertices to integer IDs
    _, inv = np.unique(q, axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)

    # Check half-edges & undirected edges
    e01 = faces[:, [0, 1]]
    e12 = faces[:, [1, 2]]
    e20 = faces[:, [2, 0]]
    half_edges = np.vstack([e01, e12, e20])

    # Sort each edge to get undirected edge key
    undir = np.ascontiguousarray(np.sort(half_edges, axis=1))
    # Pack two int64 vertex IDs into structured array for fast counting
    edge_view = undir.view(np.dtype([("a", np.int64), ("b", np.int64)])).ravel()
    _, counts = np.unique(edge_view, return_counts=True)
    boundary_edges = int(np.sum(counts == 1))
    nonmanifold_edges = int(np.sum(counts > 2))

    # Orientation consistency: every directed half-edge (u, v) should appear once,
    # matching its opposite (v, u)
    dir_edges = np.ascontiguousarray(half_edges)
    dir_view = dir_edges.view(np.dtype([("a", np.int64), ("b", np.int64)])).ravel()
    _, dir_counts = np.unique(dir_view, return_counts=True)
    winding_errors = int(np.sum(dir_counts != 1))

    watertight = (boundary_edges == 0) and (nonmanifold_edges == 0) and (winding_errors == 0) and (signed_vol > 0)

    return {
        "triangles": n_tris,
        "dims": dims,
        "volume_mm3": signed_vol,
        "degenerate": degenerate,
        "boundary_edges": boundary_edges,
        "nonmanifold_edges": nonmanifold_edges,
        "winding_errors": winding_errors,
        "watertight": watertight,
    }


def main() -> int:
    print("=" * 108)
    print("JADEN'S LEAN DIY QDD 12-DOF QUADRUPED — PARAMETRIC CAD MESH VERIFICATION")
    print("=" * 108)
    print(
        f"Shared Specs: Hip spacing {HIP_SPACING_X:.0f}x{HIP_SPACING_Y:.0f} mm | "
        f"Leg links {THIGH_LENGTH:.0f}+{SHIN_LENGTH:.0f} mm | "
        f"CF tubes Ø{CF_TUBE_OD:.0f} mm @ {CF_TUBE_SPACING_Y:.0f} mm c-c"
    )
    print(
        f"9:1 Planetary: Zs={Z_SUN}, Zp={Z_PLANET}, Zr={Z_RING} (N={N_PLANETS}, "
        f"m={GEAR_MODULE} mm, ring pitch Ø{D_PITCH_RING:.1f} mm, orbit R={PLANET_ORBIT_R:.2f} mm)"
    )
    print(f"Verifier backend: NumPy topology check" + (" + trimesh" if HAS_TRIMESH else ""))
    print("-" * 108)

    header = (
        f"{'Part':<25} {'Status':<8} {'STEP':<5} {'Tris':>8} "
        f"{'BBox (X x Y x Z mm)':<26} {'Vol(cm3)':>8} {'Unit(g)':>8} {'Ph1':>4} {'Full':>4}"
    )
    print(header)
    print("-" * 108)

    all_ok = True
    phase1_mass_g = 0.0
    full_robot_mass_g = 0.0
    phase1_by_mat: Counter[str] = Counter()
    full_by_mat: Counter[str] = Counter()

    for stem, _display, material, density, eff_fill, qty_p1, qty_full in PARTS_MANIFEST:
        stl_path = STL_DIR / f"{stem}.stl"
        step_path = STEP_DIR / f"{stem}.step"
        has_step = step_path.exists() and step_path.stat().st_size > 0

        if not stl_path.exists() or stl_path.stat().st_size == 0:
            print(f"{stem:<25} {'MISSING':<8} {'YES' if has_step else 'NO':<5}")
            all_ok = False
            continue

        tris = load_stl_triangles(stl_path)
        info = analyze_mesh_numpy(tris)

        tm_ok = True
        tm_bodies = 1
        if HAS_TRIMESH:
            mesh = trimesh.load(str(stl_path), force="mesh")
            tm_ok = bool(mesh.is_watertight and mesh.is_volume and mesh.volume > 0)
            tm_bodies = int(mesh.body_count)

        ok = bool(info["watertight"] and tm_ok and info["volume_mm3"] > 0 and tm_bodies == 1)
        if not ok:
            all_ok = False

        vol_cm3 = info["volume_mm3"] / 1000.0
        unit_mass_g = info["volume_mm3"] * density * eff_fill
        phase1_mass_g += unit_mass_g * qty_p1
        full_robot_mass_g += unit_mass_g * qty_full
        phase1_by_mat[material] += unit_mass_g * qty_p1
        full_by_mat[material] += unit_mass_g * qty_full

        d = info["dims"]
        bbox_str = f"{d[0]:6.2f} x {d[1]:6.2f} x {d[2]:6.2f}"
        status = "PASS" if ok else "FAIL"
        print(
            f"{stem:<25} {status:<8} {'YES' if has_step else 'NO':<5} "
            f"{info['triangles']:>8d} {bbox_str:<26} {vol_cm3:>8.2f} "
            f"{unit_mass_g:>8.1f} {qty_p1:>4d} {qty_full:>4d}"
        )
        if not ok:
            print(
                f"   -> DETAIL: boundary={info['boundary_edges']} nonmanifold={info['nonmanifold_edges']} "
                f"winding={info['winding_errors']} bodies={tm_bodies} tm_ok={tm_ok}"
            )

    print("-" * 108)
    print(f"Estimated Printed Filament Mass — Phase 1 (1x 3-DOF Leg + Test Stand) : {phase1_mass_g:7.1f} g ({phase1_mass_g/1000:.2f} kg)")
    for mat, grams in sorted(phase1_by_mat.items()):
        if grams > 0:
            print(f"    {mat:<20}: {grams:7.1f} g")
    print(f"Estimated Printed Filament Mass — Full 12-DOF Robot (excl. test stand): {full_robot_mass_g:7.1f} g ({full_robot_mass_g/1000:.2f} kg)")
    for mat, grams in sorted(full_by_mat.items()):
        if grams > 0:
            print(f"    {mat:<20}: {grams:7.1f} g")
    print("=" * 108)

    if all_ok:
        print("RESULT: ALL 13 STL MESHES VERIFIED WATERTIGHT, MANIFOLD, AND READY TO SLICE.")
        return 0
    print("RESULT: ONE OR MORE MESHES FAILED VERIFICATION!", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
