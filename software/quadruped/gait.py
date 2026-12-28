"""Smooth cycloid / Bézier trot gait generator and stand/sit state machine.

Diagonal Trot Pairing:
    Pair A (phase offset 0.0): FL + RR
    Pair B (phase offset 0.5): FR + RL

Swing trajectory uses a cycloid horizontal progression paired with a smooth
cubic Bézier / raised-cosine vertical lift profile to eliminate touchdown
velocity spikes and reduce QDD gear impact loads.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Tuple

import numpy as np

from .config import (
    DEFAULT_SIT_HEIGHT,
    DEFAULT_STAND_HEIGHT,
    LEG_NAMES,
    MAX_BODY_HEIGHT,
    MIN_BODY_HEIGHT,
    RobotConfig,
)


class RobotMode(Enum):
    """High-level locomotion modes."""

    IDLE = "IDLE"
    SIT = "SIT"
    STAND = "STAND"
    TROT = "TROT"


@dataclass
class GaitParams:
    """Tunable parameters for the diagonal trot gait."""

    step_frequency_hz: float = 2.2   # Full gait cycle frequency [Hz] (period ~0.45 s)
    duty_factor: float = 0.55        # Fraction of cycle each foot is on the ground (0.5..0.7)
    step_height_m: float = 0.055     # Peak swing foot clearance [m]
    stance_push_m: float = 0.004     # Subtle downward compliance during mid-stance [m]
    max_vx: float = 0.65             # Max forward/backward speed [m/s]
    max_vy: float = 0.30             # Max lateral strafe speed [m/s]
    max_wz: float = 1.20             # Max yaw rate [rad/s]
    transition_sec: float = 0.85     # Smooth stand <-> sit transition duration [s]
    use_bezier_swing: bool = True    # True = smooth Bézier lift, False = pure cycloid


# Diagonal trot phase offsets (0..1)
TROT_PHASE_OFFSET: Dict[str, float] = {
    "FL": 0.0,
    "RR": 0.0,
    "FR": 0.5,
    "RL": 0.5,
}


def _minimum_jerk(s: float) -> float:
    """Minimum-jerk polynomial 10s^3 - 15s^4 + 6s^5 mapping [0, 1] -> [0, 1]."""
    s = max(0.0, min(1.0, s))
    return s * s * s * (10.0 + s * (-15.0 + 6.0 * s))


def _cubic_bezier_1d(p0: float, p1: float, p2: float, p3: float, u: float) -> float:
    """Evaluate 1D cubic Bézier curve at parameter u in [0, 1]."""
    v = 1.0 - u
    return (v * v * v) * p0 + 3.0 * (v * v) * u * p1 + 3.0 * v * (u * u) * p2 + (u * u * u) * p3


def _swing_profile(u: float, step_height: float, use_bezier: bool) -> Tuple[float, float]:
    """Return normalized horizontal progress [0..1] and vertical clearance [m] for swing u in [0, 1]."""
    u = max(0.0, min(1.0, u))
    # Horizontal: cycloid has zero velocity at liftoff (u=0) and touchdown (u=1)
    horiz = u - math.sin(2.0 * math.pi * u) / (2.0 * math.pi)

    if use_bezier:
        # Two-half cubic Bézier bell curve: sharp clean liftoff, flat apex, gentle vertical landing
        if u < 0.5:
            t = 2.0 * u
            z = _cubic_bezier_1d(0.0, 0.0, step_height * 1.15, step_height, t)
        else:
            t = 2.0 * (u - 0.5)
            z = _cubic_bezier_1d(step_height, step_height * 1.15, 0.0, 0.0, t)
    else:
        # Classic cycloid vertical arch
        z = step_height * 0.5 * (1.0 - math.cos(2.0 * math.pi * u))

    return horiz, z


class GaitController:
    """Generates world/body-frame foot trajectories for SIT, STAND, and TROT modes."""

    def __init__(self, cfg: RobotConfig | None = None, params: GaitParams | None = None) -> None:
        self.cfg = cfg or RobotConfig()
        self.params = params or GaitParams()

        self.mode: RobotMode = RobotMode.SIT
        self.phase: float = 0.0
        self.current_height: float = DEFAULT_SIT_HEIGHT
        self.target_stand_height: float = DEFAULT_STAND_HEIGHT

        # Smooth height transition state
        self._trans_start_height: float = DEFAULT_SIT_HEIGHT
        self._trans_target_height: float = DEFAULT_SIT_HEIGHT
        self._trans_elapsed: float = self.params.transition_sec

        # Smoothed body velocity commands
        self._vx_filt: float = 0.0
        self._vy_filt: float = 0.0
        self._wz_filt: float = 0.0

    def set_mode(self, new_mode: RobotMode) -> None:
        """Request transition to IDLE, SIT, STAND, or TROT."""
        if new_mode == self.mode:
            return
        self.mode = new_mode
        if new_mode == RobotMode.SIT:
            self._start_height_transition(self.cfg.sit_height)
        elif new_mode in (RobotMode.STAND, RobotMode.TROT):
            self._start_height_transition(self.target_stand_height)

    def adjust_stand_height(self, delta_m: float) -> float:
        """Incrementally raise or lower target standing height within safe limits."""
        self.target_stand_height = max(
            MIN_BODY_HEIGHT, min(MAX_BODY_HEIGHT, self.target_stand_height + delta_m)
        )
        if self.mode in (RobotMode.STAND, RobotMode.TROT):
            self._start_height_transition(self.target_stand_height, duration=0.25)
        return self.target_stand_height

    def _start_height_transition(self, target_h: float, duration: float | None = None) -> None:
        self._trans_start_height = self.current_height
        self._trans_target_height = target_h
        self._trans_elapsed = 0.0
        self._trans_duration = self.params.transition_sec if duration is None else max(0.05, duration)

    def step(
        self,
        dt: float,
        vx: float = 0.0,
        vy: float = 0.0,
        wz: float = 0.0,
    ) -> Tuple[Dict[str, np.ndarray], Dict[str, bool]]:
        """Advance gait by dt seconds and compute 4 target foot positions.

        Args:
            dt: Time step [s].
            vx: Desired forward velocity [m/s].
            vy: Desired lateral velocity [m/s] (+ left).
            wz: Desired yaw rate [rad/s] (+ CCW).

        Returns:
            (foot_positions, contact_states) where foot_positions maps leg name ->
            np.ndarray([x, y, z]) in the stance frame (body center at z=0), and
            contact_states maps leg name -> True if leg is in stance.
        """
        dt = max(0.0, min(0.1, float(dt)))

        # 1. Update smooth stand/sit height interpolation
        if self._trans_elapsed < getattr(self, "_trans_duration", self.params.transition_sec):
            dur = getattr(self, "_trans_duration", self.params.transition_sec)
            self._trans_elapsed = min(dur, self._trans_elapsed + dt)
            alpha = _minimum_jerk(self._trans_elapsed / dur)
            self.current_height = (
                self._trans_start_height + (self._trans_target_height - self._trans_start_height) * alpha
            )
        else:
            self.current_height = self._trans_target_height

        # 2. Clamp and low-pass filter velocity commands so foot targets don't jump
        vx_cmd = max(-self.params.max_vx, min(self.params.max_vx, float(vx)))
        vy_cmd = max(-self.params.max_vy, min(self.params.max_vy, float(vy)))
        wz_cmd = max(-self.params.max_wz, min(self.params.max_wz, float(wz)))

        if self.mode != RobotMode.TROT:
            vx_cmd = vy_cmd = wz_cmd = 0.0

        alpha_v = min(1.0, dt * 8.0)
        self._vx_filt += alpha_v * (vx_cmd - self._vx_filt)
        self._vy_filt += alpha_v * (vy_cmd - self._vy_filt)
        self._wz_filt += alpha_v * (wz_cmd - self._wz_filt)

        feet: Dict[str, np.ndarray] = {}
        contacts: Dict[str, bool] = {}

        # Non-trotting modes: hold all four feet solidly on ground at current_height
        if self.mode != RobotMode.TROT:
            for leg in LEG_NAMES:
                feet[leg] = np.array(self.cfg.nominal_foot_body(leg, self.current_height), dtype=np.float64)
                contacts[leg] = True
            return feet, contacts

        # 3. Advance global trot phase
        self.phase = (self.phase + dt * self.params.step_frequency_hz) % 1.0
        t_cycle = 1.0 / self.params.step_frequency_hz
        t_stance = self.params.duty_factor * t_cycle

        # Scale lift slightly down if standing completely in place vs moving (keeps marching gentle)
        speed_norm = math.hypot(self._vx_filt, self._vy_filt) + abs(self._wz_filt) * 0.25
        lift_height = self.params.step_height_m * (0.75 if speed_norm < 0.03 else 1.0)

        for leg in LEG_NAMES:
            nom = np.array(self.cfg.nominal_foot_body(leg, self.current_height), dtype=np.float64)

            # Linear foot velocity induced by body translation + yaw rotation (wz x r_foot)
            v_foot_x = self._vx_filt - self._wz_filt * nom[1]
            v_foot_y = self._vy_filt + self._wz_filt * nom[0]

            # Half-stride displacement (Raibert neutral point)
            half_dx = 0.5 * v_foot_x * t_stance
            half_dy = 0.5 * v_foot_y * t_stance

            leg_phase = (self.phase + TROT_PHASE_OFFSET[leg]) % 1.0
            if leg_phase < self.params.duty_factor:
                # Stance phase: foot sweeps backward relative to body from +half to -half
                u_st = leg_phase / self.params.duty_factor
                dx = half_dx * (1.0 - 2.0 * u_st)
                dy = half_dy * (1.0 - 2.0 * u_st)
                dz = -self.params.stance_push_m * math.sin(math.pi * u_st)
                contacts[leg] = True
            else:
                # Swing phase: lift foot smoothly from -half to +half
                u_sw = (leg_phase - self.params.duty_factor) / (1.0 - self.params.duty_factor)
                horiz, lift_z = _swing_profile(u_sw, lift_height, self.params.use_bezier_swing)
                dx = half_dx * (-1.0 + 2.0 * horiz)
                dy = half_dy * (-1.0 + 2.0 * horiz)
                dz = lift_z
                contacts[leg] = False

            feet[leg] = nom + np.array([dx, dy, dz], dtype=np.float64)

        return feet, contacts
