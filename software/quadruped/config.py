"""Shared physical geometry, actuator limits, and protocol constants.

All dimensions are in SI units (meters, radians, Newton-meters, seconds) and
match `firmware/include/config.h` and the CAD/simulation geometry.

Coordinate Frame (Right-Handed Body Frame, ROS REP-103):
    +X : Forward
    +Y : Left
    +Z : Up
    +Roll  : Right side down (about +X)
    +Pitch : Nose down (about +Y)
    +Yaw   : Turn left / CCW from above (about +Z)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

# ---------------------------------------------------------------------------
# Shared Robot Geometry (meters)
# ---------------------------------------------------------------------------
HIP_X: float = 0.200        # Half-length from body center to hip pitch axis
HIP_Y: float = 0.090        # Half-width from body center to abduction axis
HIP_OFFSET: float = 0.055   # Lateral offset from abduction axis to leg sagittal plane
L_THIGH: float = 0.210      # Upper leg (thigh) length
L_SHIN: float = 0.210       # Lower leg (shin) length

# ---------------------------------------------------------------------------
# Drivetrain & Actuator Limits
# ---------------------------------------------------------------------------
GEAR_RATIO: float = 9.0             # 9:1 single-stage planetary QDD
MOTOR_KT_NM_PER_A: float = 0.055    # 5008 BLDC (~150 KV) motor torque constant
MAX_JOINT_TORQUE_NM: float = 11.5   # Hard torque limit per joint [Nm]
DEFAULT_KP: Tuple[float, float, float] = (32.0, 35.0, 35.0)  # (abd, hip, knee) [Nm/rad]
DEFAULT_KD: Tuple[float, float, float] = (1.1, 1.2, 1.2)     # (abd, hip, knee) [Nm*s/rad]

# ---------------------------------------------------------------------------
# Leg & Joint Indexing (matches Teensy 4.1 CAN1/CAN2 Node IDs 0..11)
# ---------------------------------------------------------------------------
LEG_NAMES: Tuple[str, ...] = ("FL", "FR", "RL", "RR")

JOINT_NAMES: Tuple[str, ...] = (
    "FL_ABD", "FL_HIP", "FL_KNEE",
    "FR_ABD", "FR_HIP", "FR_KNEE",
    "RL_ABD", "RL_HIP", "RL_KNEE",
    "RR_ABD", "RR_HIP", "RR_KNEE",
)

# (x_sign, y_sign) for each leg relative to body center
# x_sign: +1 front, -1 rear | y_sign: +1 left, -1 right
LEG_SIGNS: Dict[str, Tuple[float, float]] = {
    "FL": (+1.0, +1.0),
    "FR": (+1.0, -1.0),
    "RL": (-1.0, +1.0),
    "RR": (-1.0, -1.0),
}

# Software joint limits (radians) matching firmware/include/config.h
JOINT_LIMITS: Tuple[Tuple[float, float], ...] = (
    (-0.65, 0.65),   # Abduction (q0)
    (-1.20, 2.20),   # Hip pitch (q1): positive = thigh swings backward
    (-2.65, -0.45),  # Knee pitch (q2): negative = shin bends forward (knee-back mammal pose)
)

# ---------------------------------------------------------------------------
# Default Stance & Pose Geometry (meters)
# ---------------------------------------------------------------------------
DEFAULT_STAND_HEIGHT: float = 0.300  # Nominal standing body height
DEFAULT_SIT_HEIGHT: float = 0.145    # Crouched / resting body height
MIN_BODY_HEIGHT: float = 0.130
MAX_BODY_HEIGHT: float = 0.360

# ---------------------------------------------------------------------------
# Serial Bridge Protocol Constants (matches firmware/include/config.h)
# ---------------------------------------------------------------------------
MSG_TYPE_CMD: int = 0x01
MSG_TYPE_STATE: int = 0x02

CMD_FLAG_ENABLE_MOTORS: int = 1 << 0
CMD_FLAG_CLEAR_ERRORS: int = 1 << 1
CMD_FLAG_SOFT_DAMPING: int = 1 << 2
CMD_FLAG_SW_ESTOP: int = 1 << 3
CMD_FLAG_POS_MODE: int = 1 << 4


@dataclass(frozen=True)
class RobotConfig:
    """Bundled robot geometry and control parameters."""

    hip_x: float = HIP_X
    hip_y: float = HIP_Y
    hip_offset: float = HIP_OFFSET
    l_thigh: float = L_THIGH
    l_shin: float = L_SHIN
    gear_ratio: float = GEAR_RATIO
    stand_height: float = DEFAULT_STAND_HEIGHT
    sit_height: float = DEFAULT_SIT_HEIGHT
    stance_x_offset: float = 0.000
    stance_y_extra: float = 0.005  # Slight extra lateral stance margin
    kp: Tuple[float, float, float] = DEFAULT_KP
    kd: Tuple[float, float, float] = DEFAULT_KD
    control_hz: float = 200.0      # High-level Pi 5 loop rate (Teensy runs 500 Hz)
    serial_port: str = "/dev/ttyACM0"
    serial_baud: int = 2_000_000

    def hip_position_body(self, leg: str) -> Tuple[float, float, float]:
        """Return (x, y, z) of the leg's abduction pivot in the body frame."""
        sx, sy = LEG_SIGNS[leg]
        return (sx * self.hip_x, sy * self.hip_y, 0.0)

    def nominal_foot_body(self, leg: str, height: float | None = None) -> Tuple[float, float, float]:
        """Return nominal standing foot position (x, y, z) in the body frame."""
        sx, sy = LEG_SIGNS[leg]
        z = -(self.stand_height if height is None else height)
        x = sx * self.hip_x + self.stance_x_offset
        y = sy * (self.hip_y + self.hip_offset + self.stance_y_extra)
        return (x, y, z)
