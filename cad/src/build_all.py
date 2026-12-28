"""Master build script: generates and exports all 13 quadruped CAD parts to STL & STEP.

Usage:
    cad/.venv/Scripts/python.exe cad/src/build_all.py [--only part1,part2]
"""

from __future__ import annotations
import argparse
import os
import sys
import time
from pathlib import Path
import cadquery as cq

# Ensure cad/src is on sys.path
SRC_DIR = Path(__file__).resolve().parent
CAD_DIR = SRC_DIR.parent
STL_DIR = CAD_DIR / "stl"
STEP_DIR = CAD_DIR / "step"
sys.path.insert(0, str(SRC_DIR))

from build_qdd import (
    build_qdd_sun_gear,
    build_qdd_planet_gear,
    build_qdd_ring_housing,
    build_qdd_planet_carrier,
    build_qdd_motor_backplate,
)
from build_leg import (
    build_hip_abad_bracket,
    build_hip_pitch_yoke,
    build_thigh_link_210mm,
    build_shin_link_210mm,
    build_foot_pad_tpu,
)
from build_chassis import (
    build_chassis_tube_clamp,
    build_electronics_battery_tray,
    build_phase1_test_bench_stand,
)

BUILDERS = {
    "qdd_sun_gear": (build_qdd_sun_gear, 0.02, 0.05),
    "qdd_planet_gear": (build_qdd_planet_gear, 0.02, 0.05),
    "qdd_ring_housing": (build_qdd_ring_housing, 0.03, 0.08),
    "qdd_planet_carrier": (build_qdd_planet_carrier, 0.03, 0.08),
    "qdd_motor_backplate": (build_qdd_motor_backplate, 0.04, 0.1),
    "hip_abad_bracket": (build_hip_abad_bracket, 0.05, 0.1),
    "hip_pitch_yoke": (build_hip_pitch_yoke, 0.05, 0.1),
    "thigh_link_210mm": (build_thigh_link_210mm, 0.05, 0.1),
    "shin_link_210mm": (build_shin_link_210mm, 0.05, 0.1),
    "foot_pad_tpu": (build_foot_pad_tpu, 0.04, 0.1),
    "chassis_tube_clamp": (build_chassis_tube_clamp, 0.05, 0.1),
    "electronics_battery_tray": (build_electronics_battery_tray, 0.05, 0.1),
    "phase1_test_bench_stand": (build_phase1_test_bench_stand, 0.05, 0.1),
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & export all QDD quadruped CAD parts.")
    parser.add_argument(
        "--only",
        type=str,
        default="",
        help="Comma-separated list of part stems to build (default: all 13 parts).",
    )
    args = parser.parse_args()

    STL_DIR.mkdir(parents=True, exist_ok=True)
    STEP_DIR.mkdir(parents=True, exist_ok=True)

    selected = (
        [s.strip() for s in args.only.split(",") if s.strip()]
        if args.only
        else list(BUILDERS.keys())
    )

    t0 = time.perf_counter()
    for name in selected:
        if name not in BUILDERS:
            print(f"[ERROR] Unknown part: {name}", file=sys.stderr)
            return 1
        fn, tol, ang_tol = BUILDERS[name]
        tp = time.perf_counter()
        print(f"Building {name} ...", flush=True)
        solid = fn()

        stl_path = STL_DIR / f"{name}.stl"
        step_path = STEP_DIR / f"{name}.step"

        cq.exporters.export(
            solid,
            str(stl_path),
            exportType="STL",
            tolerance=tol,
            angularTolerance=ang_tol,
        )
        cq.exporters.export(solid, str(step_path), exportType="STEP")

        bb = solid.val().BoundingBox()
        dt = time.perf_counter() - tp
        print(
            f"  -> {stl_path.name} ({stl_path.stat().st_size/1024:.1f} KB), "
            f"{step_path.name} ({step_path.stat().st_size/1024:.1f} KB) | "
            f"BBox: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm | {dt:.2f}s",
            flush=True,
        )

    print(f"\nDone! Built {len(selected)} parts in {time.perf_counter() - t0:.2f}s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
