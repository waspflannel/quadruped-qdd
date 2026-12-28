"""Exact 3-DOF analytical leg kinematics and 12-DOF body pose IK/FK.

Joint angle convention for every leg (pure right-hand rule):
    q0 (abduction) : Rotation about +X. At q0=0, leg plane sits at y = s * HIP_OFFSET
                     where s = +1 for Left (FL, RL) and s = -1 for Right (FR, RR).
    q1 (hip pitch) : Rotation about +Y. At q1=0, thigh points straight down (-Z).
                     Positive q1 swings thigh backward (-X).
    q2 (knee pitch): Rotation about +Y relative to thigh. Negative q2 bends the shin
                     forward (+X), giving the standard knee-backward mammal stance
                     (e.g., q1 ≈ +0.70 rad, q2 ≈ -1.40 rad when standing straight).
"""

from __future__ import annotations

import math
from typing import Dict, Sequence, Tuple

import numpy as np

from .config import (
    HIP_OFFSET,
    HIP_X,
    HIP_Y,
    JOINT_LIMITS,
    L_SHIN,
    L_THIGH,
    LEG_NAMES,
    LEG_SIGNS,
    RobotConfig,
)


def _clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else (hi if val > hi else val)


def rotation_matrix_zyx(roll: float, pitch: float, yaw: float) -> np.ndarray:
    """Compute 3x3 body-to-world rotation matrix R = Rz(yaw) @ Ry(pitch) @ Rx(roll)."""
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)

    return np.array(
        [
            [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr],
        ],
        dtype=np.float64,
    )


def leg_fk(
    q: Sequence[float],
    is_left: bool,
    hip_offset: float = HIP_OFFSET,
    l_thigh: float = L_THIGH,
    l_shin: float = L_SHIN,
) -> np.ndarray:
    """Forward kinematics for a single 3-DOF leg in its hip-abduction frame.

    Args:
        q: Joint angles (q0_abd, q1_hip, q2_knee) in radians.
        is_left: True for FL/RL, False for FR/RR.
        hip_offset: Lateral hip offset [m].
        l_thigh: Thigh link length [m].
        l_shin: Shin link length [m].

    Returns:
        np.ndarray of shape (3,) giving foot position [x, y, z] in hip frame [m].
    """
    q0, q1, q2 = float(q[0]), float(q[1]), float(q[2])
    d = hip_offset if is_left else -hip_offset

    # Position in sagittal plane before abduction rotation
    x_leg = -l_thigh * math.sin(q1) - l_shin * math.sin(q1 + q2)
    z_leg = -l_thigh * math.cos(q1) - l_shin * math.cos(q1 + q2)

    # Rotate (x_leg, d, z_leg) by Rx(q0)
    c0, s0 = math.cos(q0), math.sin(q0)
    x = x_leg
    y = d * c0 - z_leg * s0
    z = d * s0 + z_leg * c0
    return np.array([x, y, z], dtype=np.float64)


def leg_ik(
    foot_hip: Sequence[float],
    is_left: bool,
    hip_offset: float = HIP_OFFSET,
    l_thigh: float = L_THIGH,
    l_shin: float = L_SHIN,
    clamp_limits: bool = True,
) -> np.ndarray:
    """Analytical inverse kinematics for a single 3-DOF leg in its hip-abduction frame.

    Solves the knee-backward configuration (q2 <= 0) with exact workspace clamping
    so out-of-reach targets degrade smoothly without domain errors.

    Args:
        foot_hip: Target foot position (x, y, z) in the hip-abduction frame [m].
        is_left: True for FL/RL, False for FR/RR.
        hip_offset: Lateral hip offset [m].
        l_thigh: Thigh link length [m].
        l_shin: Shin link length [m].
        clamp_limits: If True, clamp output to JOINT_LIMITS.

    Returns:
        np.ndarray of shape (3,) containing (q0_abd, q1_hip, q2_knee) in radians.
    """
    x, y, z = float(foot_hip[0]), float(foot_hip[1]), float(foot_hip[2])
    d = hip_offset if is_left else -hip_offset

    # 1. Solve abduction angle q0 in the Y-Z plane
    yz_sq = y * y + z * z
    d_sq = d * d
    if yz_sq <= d_sq + 1e-9:
        # Target lies inside the lateral offset cylinder; project outward
        h = 1e-4
    else:
        h = math.sqrt(yz_sq - d_sq)

    # Exact closed-form solution for:
    #   d*cos(q0) + h*sin(q0) = y
    #   d*sin(q0) - h*cos(q0) = z
    q0 = math.atan2(h * y + d * z, d * y - h * z)

    # 2. Solve planar 2-link IK in sagittal plane (x_leg = x, z_leg = -h)
    r_raw = math.hypot(x, h)
    r_min = abs(l_thigh - l_shin) + 1e-3
    r_max = (l_thigh + l_shin) - 1e-3
    r = _clamp(r_raw, r_min, r_max)

    # Scale (x, h) proportionally if target was clamped to workspace sphere
    if r_raw > 1e-9 and abs(r - r_raw) > 1e-12:
        scale = r / r_raw
        x *= scale
        h *= scale

    cos_q2 = _clamp((r * r - l_thigh * l_thigh - l_shin * l_shin) / (2.0 * l_thigh * l_shin), -1.0, 1.0)
    # Knee-backward solution: q2 in [-pi, 0]
    q2 = -math.acos(cos_q2)

    a = l_thigh + l_shin * math.cos(q2)
    b = l_shin * math.sin(q2)
    q1 = math.atan2(-a * x - b * h, a * h - b * x)

    if clamp_limits:
        q0 = _clamp(q0, JOINT_LIMITS[0][0], JOINT_LIMITS[0][1])
        q1 = _clamp(q1, JOINT_LIMITS[1][0], JOINT_LIMITS[1][1])
        q2 = _clamp(q2, JOINT_LIMITS[2][0], JOINT_LIMITS[2][1])

    return np.array([q0, q1, q2], dtype=np.float64)


def body_ik(
    foot_positions_world: Dict[str, Sequence[float]] | np.ndarray,
    body_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    body_rpy: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    cfg: RobotConfig | None = None,
    clamp_limits: bool = True,
) -> np.ndarray:
    """Compute all 12 joint angles for a desired body pose and 4 foot targets.

    Args:
        foot_positions_world: Either a dict mapping leg name ('FL','FR','RL','RR') -> (x,y,z),
            or a (4, 3) numpy array ordered (FL, FR, RL, RR), in the stance/world frame
            where nominal standing body center is at (0, 0, 0) and feet are at z = -height.
        body_pos: Body center translation (dx, dy, dz) in stance frame [m].
            Positive dz raises the body (extends legs).
        body_rpy: Body orientation (roll, pitch, yaw) in radians.
        cfg: Optional RobotConfig (defaults to standard Lean QDD geometry).
        clamp_limits: Clamp each joint to software limits.

    Returns:
        np.ndarray of shape (12,) ordered [FL(0..2), FR(3..5), RL(6..8), RR(9..11)].
    """
    hip_x = HIP_X if cfg is None else cfg.hip_x
    hip_y = HIP_Y if cfg is None else cfg.hip_y
    hip_offset = HIP_OFFSET if cfg is None else cfg.hip_offset
    l_thigh = L_THIGH if cfg is None else cfg.l_thigh
    l_shin = L_SHIN if cfg is None else cfg.l_shin

    p_body = np.asarray(body_pos, dtype=np.float64)
    r_wb = rotation_matrix_zyx(body_rpy[0], body_rpy[1], body_rpy[2])
    r_bw = r_wb.T

    q_all = np.zeros(12, dtype=np.float64)
    for idx, leg in enumerate(LEG_NAMES):
        if isinstance(foot_positions_world, dict):
            p_foot_w = np.asarray(foot_positions_world[leg], dtype=np.float64)
        else:
            p_foot_w = np.asarray(foot_positions_world[idx], dtype=np.float64)

        sx, sy = LEG_SIGNS[leg]
        p_hip_body = np.array([sx * hip_x, sy * hip_y, 0.0], dtype=np.float64)

        # Transform world foot position into the rotated leg hip-abduction frame
        p_foot_hip = r_bw @ (p_foot_w - p_body) - p_hip_body

        q_leg = leg_ik(
            p_foot_hip,
            is_left=(sy > 0.0),
            hip_offset=hip_offset,
            l_thigh=l_thigh,
            l_shin=l_shin,
            clamp_limits=clamp_limits,
        )
        q_all[3 * idx : 3 * idx + 3] = q_leg

    return q_all


def body_fk(
    q_all: Sequence[float],
    body_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    body_rpy: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    cfg: RobotConfig | None = None,
) -> Dict[str, np.ndarray]:
    """Compute world-frame foot positions for all 4 legs given 12 joint angles and body pose."""
    hip_x = HIP_X if cfg is None else cfg.hip_x
    hip_y = HIP_Y if cfg is None else cfg.hip_y
    hip_offset = HIP_OFFSET if cfg is None else cfg.hip_offset
    l_thigh = L_THIGH if cfg is None else cfg.l_thigh
    l_shin = L_SHIN if cfg is None else cfg.l_shin

    p_body = np.asarray(body_pos, dtype=np.float64)
    r_wb = rotation_matrix_zyx(body_rpy[0], body_rpy[1], body_rpy[2])

    feet: Dict[str, np.ndarray] = {}
    for idx, leg in enumerate(LEG_NAMES):
        sx, sy = LEG_SIGNS[leg]
        p_hip_body = np.array([sx * hip_x, sy * hip_y, 0.0], dtype=np.float64)
        q_leg = q_all[3 * idx : 3 * idx + 3]
        p_foot_hip = leg_fk(
            q_leg,
            is_left=(sy > 0.0),
            hip_offset=hip_offset,
            l_thigh=l_thigh,
            l_shin=l_shin,
        )
        feet[leg] = p_body + r_wb @ (p_hip_body + p_foot_hip)
    return feet
