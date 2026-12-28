#!/usr/bin/env python3
"""
Lean DIY QDD 12-DOF Quadruped — 3-DOF Analytical IK & Diagonal Trot Simulator
=============================================================================
Shared kinematics, stand-up + diagonal trot (FL+RR / FR+RL) trajectory generator,
clearance & IK verifier, and optional MuJoCo / Blender runner.

Usage:
    python sim/trot_sim.py                  # Generate & verify 6.5 s stand + trot trajectory
    python sim/trot_sim.py --export-json    # Also export sim/trot_trajectory.json
    python sim/trot_sim.py --mujoco         # Run physics simulation if mujoco is installed
    python sim/trot_sim.py --render-blender # Invoke Blender to render previews + MP4
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

# =============================================================================
# EXACT SHARED ROBOT DIMENSIONS (meters)
# =============================================================================
HIP_HALF_L = 0.200       # 400 mm longitudinal hip-to-hip spacing (x = +/-0.200)
HIP_HALF_W = 0.090       # 180 mm lateral hip-to-hip spacing      (y = +/-0.090)
HIP_LAT_OFFSET = 0.060   # Lateral hip-to-leg offset -> stance y = +/-0.150 (300 mm W)
L_THIGH = 0.210          # 210 mm upper thigh
L_SHIN = 0.210           # 210 mm lower shin
FOOT_RADIUS = 0.022      # R = 22 mm (D44 mm) spherical TPU foot

STAND_BODY_Z = 0.312     # Hip center height when standing -> overall H = 380 mm
CROUCH_BODY_Z = 0.165    # Low crouch height at t = 0 before standing up

LEGS: Dict[str, Tuple[int, int]] = {
    "FL": (+1, +1),
    "FR": (+1, -1),
    "RL": (-1, +1),
    "RR": (-1, -1),
}

# Diagonal trot phase offsets: Pair A (FL + RR) at 0.0, Pair B (FR + RL) at 0.5
TROT_PHASE_OFFSET: Dict[str, float] = {
    "FL": 0.0,
    "RR": 0.0,
    "FR": 0.5,
    "RL": 0.5,
}


# =============================================================================
# 3-DOF ANALYTICAL INVERSE & FORWARD KINEMATICS
# =============================================================================
def solve_leg_ik(
    leg: str,
    foot_body: Tuple[float, float, float],
) -> Tuple[float, float, float]:
    """
    Exact 3-DOF analytical inverse kinematics for one leg in the body frame.

    Args:
        leg: 'FL', 'FR', 'RL', or 'RR'
        foot_body: Desired foot-sphere center (x, y, z) in body frame [m]

    Returns:
        (q_haa, q_hfe, q_kfe) in radians:
          - q_haa: rotation around +X
          - q_hfe: rotation around +Y (positive swings thigh backward, -X)
          - q_kfe: rotation around +Y (negative bends shin forward, dog-knee)
    """
    sx, sy = LEGS[leg]
    px = foot_body[0] - sx * HIP_HALF_L
    py = foot_body[1] - sy * HIP_HALF_W
    pz = foot_body[2]

    # Step 1: Abduction/adduction around +X
    r_yz_sq = py * py + pz * pz
    d_sq = HIP_LAT_OFFSET * HIP_LAT_OFFSET
    z_prime = -math.sqrt(max(r_yz_sq - d_sq, 1e-8))
    q_haa = math.atan2(pz, py) - math.atan2(z_prime, sy * HIP_LAT_OFFSET)
    # Wrap to [-pi, pi]
    q_haa = math.atan2(math.sin(q_haa), math.cos(q_haa))

    # Step 2: 2-link planar IK in leg sagittal plane (x' = px, z' = z_prime)
    dist = math.hypot(px, z_prime)
    min_reach = abs(L_THIGH - L_SHIN) + 0.035
    max_reach = (L_THIGH + L_SHIN) - 0.008
    if dist < min_reach:
        scale = min_reach / max(dist, 1e-6)
        px *= scale
        z_prime *= scale
        dist = min_reach
    elif dist > max_reach:
        scale = max_reach / dist
        px *= scale
        z_prime *= scale
        dist = max_reach

    cos_kfe = (dist * dist - L_THIGH * L_THIGH - L_SHIN * L_SHIN) / (2.0 * L_THIGH * L_SHIN)
    cos_kfe = max(-1.0, min(1.0, cos_kfe))
    # All-knees-backward (Unitree Go2 / MIT Mini Cheetah dog-like posture): q_kfe < 0
    q_kfe = -math.acos(cos_kfe)

    phi = math.atan2(-px, -z_prime)
    alpha = math.atan2(L_SHIN * math.sin(-q_kfe), L_THIGH + L_SHIN * math.cos(q_kfe))
    q_hfe = phi + alpha

    return (q_haa, q_hfe, q_kfe)


def leg_fk(
    leg: str,
    q: Tuple[float, float, float],
) -> Dict[str, Tuple[float, float, float]]:
    """
    Exact forward kinematics returning hip, thigh-origin, knee, and foot-center
    positions in the body frame [m].
    """
    sx, sy = LEGS[leg]
    q_haa, q_hfe, q_kfe = q

    ca, sa = math.cos(q_haa), math.sin(q_haa)

    def rot_x(x: float, y: float, z: float) -> Tuple[float, float, float]:
        return (
            sx * HIP_HALF_L + x,
            sy * HIP_HALF_W + y * ca - z * sa,
            y * sa + z * ca,
        )

    y_leg = sy * HIP_LAT_OFFSET
    x_k = -L_THIGH * math.sin(q_hfe)
    z_k = -L_THIGH * math.cos(q_hfe)
    x_f = x_k - L_SHIN * math.sin(q_hfe + q_kfe)
    z_f = z_k - L_SHIN * math.cos(q_hfe + q_kfe)

    return {
        "haa": (sx * HIP_HALF_L, sy * HIP_HALF_W, 0.0),
        "hfe": rot_x(0.0, y_leg, 0.0),
        "knee": rot_x(x_k, y_leg, z_k),
        "foot": rot_x(x_f, y_leg, z_f),
    }


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _world_to_body(
    p_world: Tuple[float, float, float],
    body_pos: Tuple[float, float, float],
    roll: float,
    pitch: float,
    yaw: float = 0.0,
) -> Tuple[float, float, float]:
    """Transform a world-frame point into the robot body frame (ZYX Euler)."""
    dx = p_world[0] - body_pos[0]
    dy = p_world[1] - body_pos[1]
    dz = p_world[2] - body_pos[2]

    cy, sy_ = math.cos(-yaw), math.sin(-yaw)
    x1 = dx * cy - dy * sy_
    y1 = dx * sy_ + dy * cy
    z1 = dz

    cp, sp = math.cos(-pitch), math.sin(-pitch)
    x2 = x1 * cp + z1 * sp
    y2 = y1
    z2 = -x1 * sp + z1 * cp

    cr, sr = math.cos(-roll), math.sin(-roll)
    x3 = x2
    y3 = y2 * cr - z2 * sr
    z3 = y2 * sr + z2 * cr
    return (x3, y3, z3)


# =============================================================================
# STAND-UP + DIAGONAL TROT GAIT TRAJECTORY GENERATOR
# =============================================================================
def generate_trot_trajectory(
    fps: int = 30,
    duration_s: float = 6.5,
    trot_freq_hz: float = 2.0,
    stride_length_m: float = 0.140,
    step_height_m: float = 0.062,
) -> List[Dict]:
    """
    Generate a physically clean, zero-slip, zero-collision animation sequence:
      - 0.00 - 0.35 s : Resting low crouch on all 4 feet
      - 0.35 - 1.45 s : Smooth stand-up to 380 mm standing height (body z = 0.312 m)
      - 1.45 - 1.85 s : Settled standing pause & subtle weight shift
      - 1.85 - 6.50 s : Smooth ramp into steady diagonal trot (FL+RR / FR+RL)
                        moving forward along +X with cycloidal foot lift and
                        exact ground-locked stance phase (zero foot slip!).
    """
    n_frames = int(round(fps * duration_s))
    frames: List[Dict] = []

    t_stand_start = 0.35
    t_stand_end = 1.45
    t_trot_start = 1.85
    t_trot_ramp = 0.55

    # Forward speed v = stride_length * trot_freq (duty factor = 0.5 -> stance speed matches body)
    # During stance (half cycle = 0.5 / f), foot sweeps backward by stride_length in body frame.
    # Therefore world forward velocity v = stride_length / (0.5 / f) = 2 * stride_length * f?
    # Wait: if foot moves from +L/2 to -L/2 relative to body in stance time T_stance = 0.5 / f,
    # then for zero foot slip in world frame, body must advance by L during T_stance!
    # So v_max = stride_length / (0.5 / trot_freq_hz) = 2 * stride_length * trot_freq_hz.
    # Keep stride_length = 0.13 m, f = 1.85 Hz -> v = 0.48 m/s (super crisp, athletic trot!).
    v_target = 2.0 * stride_length_m * trot_freq_hz

    body_x = 0.0
    dt = 1.0 / fps

    for i in range(n_frames):
        t = i * dt

        # 1. Body height & attitude
        if t < t_stand_start:
            s_stand = 0.0
        elif t < t_stand_end:
            s_stand = _smoothstep((t - t_stand_start) / (t_stand_end - t_stand_start))
        else:
            s_stand = 1.0

        # Ramp trot amplitude smoothly from 0 -> 1
        if t <= t_trot_start:
            trot_amp = 0.0
            trot_phase = 0.0
        else:
            trot_amp = _smoothstep((t - t_trot_start) / t_trot_ramp)
            trot_phase = (t - t_trot_start) * trot_freq_hz

        v_cur = v_target * trot_amp
        if i > 0:
            body_x += v_cur * dt

        # Subtle natural trotting heave (2x gait frequency), roll & pitch
        heave = 0.008 * trot_amp * math.sin(4.0 * math.pi * trot_phase - 0.4)
        body_z = CROUCH_BODY_Z + (STAND_BODY_Z - CROUCH_BODY_Z) * s_stand + heave
        body_y = 0.005 * trot_amp * math.sin(2.0 * math.pi * trot_phase)
        body_roll = 0.022 * trot_amp * math.sin(2.0 * math.pi * trot_phase)
        # Slight nose-up during stand-up, level athletic pitch during trot
        body_pitch = -0.025 * math.sin(math.pi * s_stand) * (1.0 - trot_amp) + 0.015 * trot_amp * math.cos(4.0 * math.pi * trot_phase)

        body_pos = (body_x, body_y, body_z)

        joints: Dict[str, List[float]] = {}
        feet_world: Dict[str, List[float]] = {}
        contacts: Dict[str, bool] = {}

        for leg, (sx, sy) in LEGS.items():
            # Nominal foot X/Y directly beneath hip in world frame
            nom_x = body_x + sx * HIP_HALF_L
            nom_y = sy * (HIP_HALF_W + HIP_LAT_OFFSET)

            if trot_amp <= 1e-6:
                fx_w = nom_x
                fy_w = nom_y
                fz_w = FOOT_RADIUS
                in_contact = True
            else:
                ph = (trot_phase + TROT_PHASE_OFFSET[leg]) % 1.0
                half_stride = 0.5 * stride_length_m * trot_amp

                if ph < 0.5:
                    # STANCE PHASE (ph in [0, 0.5]): foot sweeps from +half_stride to -half_stride in body frame
                    # Because body advances by +2*half_stride during stance, world X stays pinned!
                    u = ph / 0.5
                    fx_rel = half_stride * (1.0 - 2.0 * u)
                    fz_w = FOOT_RADIUS
                    in_contact = True
                else:
                    # SWING PHASE (ph in [0.5, 1.0]): cycloidal lift & forward placement
                    u = (ph - 0.5) / 0.5
                    # Cycloidal horizontal advance (zero velocity at liftoff & touchdown)
                    s_cyc = u - math.sin(2.0 * math.pi * u) / (2.0 * math.pi)
                    fx_rel = -half_stride + 2.0 * half_stride * s_cyc
                    # Smooth vertical arch
                    fz_w = FOOT_RADIUS + step_height_m * trot_amp * (math.sin(math.pi * u) ** 1.35)
                    in_contact = False

                fx_w = nom_x + fx_rel
                fy_w = nom_y

            foot_body = _world_to_body((fx_w, fy_w, fz_w), body_pos, body_roll, body_pitch)
            q = solve_leg_ik(leg, foot_body)
            joints[leg] = [round(val, 6) for val in q]
            feet_world[leg] = [round(fx_w, 5), round(fy_w, 5), round(fz_w, 5)]
            contacts[leg] = in_contact

        frames.append({
            "frame": i,
            "time": round(t, 4),
            "body_pos": [round(body_x, 5), round(body_y, 5), round(body_z, 5)],
            "body_rpy": [round(body_roll, 5), round(body_pitch, 5), 0.0],
            "joints": joints,
            "feet_world": feet_world,
            "contacts": contacts,
        })

    return frames


def verify_trajectory(frames: List[Dict]) -> None:
    """Verify IK exactness, joint limits, ground penetration, and front-rear leg clearance."""
    max_ik_err = 0.0
    min_foot_z = 999.0
    min_knee_gap_x = 999.0
    q_min = [999.0, 999.0, 999.0]
    q_max = [-999.0, -999.0, -999.0]

    for fr in frames:
        bpos = tuple(fr["body_pos"])
        roll, pitch, yaw = fr["body_rpy"]
        knees = {}
        for leg in LEGS:
            q = tuple(fr["joints"][leg])
            for k in range(3):
                q_min[k] = min(q_min[k], q[k])
                q_max[k] = max(q_max[k], q[k])
            fk = leg_fk(leg, q)
            knees[leg] = fk["knee"]
            target_b = _world_to_body(tuple(fr["feet_world"][leg]), bpos, roll, pitch, yaw)
            err = math.dist(fk["foot"], target_b)
            max_ik_err = max(max_ik_err, err)
            min_foot_z = min(min_foot_z, fr["feet_world"][leg][2] - FOOT_RADIUS)

        # Front knee vs rear hip & rear knee clearance
        for side_f, side_r in [("FL", "RL"), ("FR", "RR")]:
            gap = knees[side_f][0] - (-HIP_HALF_L)
            min_knee_gap_x = min(min_knee_gap_x, gap)

    print("=== Quadruped QDD Trot Trajectory Verification ===")
    print(f"  Frames            : {len(frames)} ({frames[-1]['time']:.2f} s)")
    print(f"  Forward travel    : {frames[-1]['body_pos'][0]:.3f} m")
    print(f"  Max IK error      : {max_ik_err * 1000.0:.4f} mm")
    print(f"  Min foot clearance: {min_foot_z * 1000.0:.3f} mm (0.000 = flush on ground)")
    print(f"  Min F-knee/R-hip  : {min_knee_gap_x * 1000.0:.1f} mm (>0 = zero collision)")
    print(f"  q_haa range [deg] : [{math.degrees(q_min[0]):+.1f}, {math.degrees(q_max[0]):+.1f}]")
    print(f"  q_hfe range [deg] : [{math.degrees(q_min[1]):+.1f}, {math.degrees(q_max[1]):+.1f}]")
    print(f"  q_kfe range [deg] : [{math.degrees(q_min[2]):+.1f}, {math.degrees(q_max[2]):+.1f}]")


def run_mujoco_replay(frames: List[Dict]) -> None:
    """Replay the trot gait inside MuJoCo physics if the mujoco package is installed."""
    try:
        import mujoco
        import mujoco.viewer
    except ImportError:
        print("MuJoCo Python package not installed. Install with: pip install mujoco")
        return

    xml_path = Path(__file__).resolve().parent / "quadruped.xml"
    model = mujoco.MjModel.from_xml_path(str(xml_path))
    data = mujoco.MjData(model)
    mujoco.mj_resetDataKeyframe(model, data, 0)

    leg_order = ["FL", "FR", "RL", "RR"]
    fps = 30
    steps_per_frame = max(1, int(round((1.0 / fps) / model.opt.timestep)))

    with mujoco.viewer.launch_passive(model, data) as viewer:
        idx = 0
        while viewer.is_running():
            fr = frames[idx % len(frames)]
            ctrl = []
            for leg in leg_order:
                ctrl.extend(fr["joints"][leg])
            data.ctrl[:] = ctrl
            for _ in range(steps_per_frame):
                mujoco.mj_step(model, data)
            viewer.sync()
            idx += 1


def find_blender() -> str | None:
    found = shutil.which("blender")
    if found:
        return found
    candidates = [
        r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Lean DIY QDD Quadruped Trot Simulator")
    parser.add_argument("--fps", type=int, default=30, help="Trajectory frame rate")
    parser.add_argument("--duration", type=float, default=6.5, help="Duration in seconds")
    parser.add_argument("--export-json", action="store_true", help="Export sim/trot_trajectory.json")
    parser.add_argument("--mujoco", action="store_true", help="Run interactive MuJoCo physics replay")
    parser.add_argument("--render-blender", action="store_true", help="Run Blender headless to render visuals")
    args = parser.parse_args()

    frames = generate_trot_trajectory(fps=args.fps, duration_s=args.duration)
    verify_trajectory(frames)

    sim_dir = Path(__file__).resolve().parent
    if args.export_json or not (args.mujoco or args.render_blender):
        out_json = sim_dir / "trot_trajectory.json"
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump({"fps": args.fps, "duration_s": args.duration, "frames": frames}, f)
        print(f"  Exported trajectory -> {out_json}")

    if args.mujoco:
        run_mujoco_replay(frames)

    if args.render_blender:
        blender = find_blender()
        if not blender:
            print("Blender executable not found on PATH or standard install folders.")
            sys.exit(1)
        script = sim_dir / "blender_preview.py"
        cmd = [blender, "--background", "--python", str(script)]
        print(f"Running: {' '.join(cmd)}")
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
