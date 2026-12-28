"""Keyboard and optional gamepad teleoperation CLI for the Lean DIY QDD Quadruped.

Usage:
    python -m quadruped.teleop --mock
    python -m quadruped.teleop --port /dev/ttyACM0 --rate 200
    python -m quadruped.teleop --mock --gamepad
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from typing import Optional

import numpy as np

from .bridge import SafetyState, create_bridge
from .config import DEFAULT_KD, DEFAULT_KP, RobotConfig
from .gait import GaitController, GaitParams, RobotMode
from .imu import BodyStabilizer, ImuReader
from .kinematics import body_ik


class NonBlockingKeyboard:
    """Cross-platform (Windows + POSIX) single-keypress non-blocking terminal reader."""

    def __init__(self) -> None:
        self._is_win = os.name == "nt"
        self._posix_fd: Optional[int] = None
        self._posix_old = None

    def __enter__(self) -> "NonBlockingKeyboard":
        if not self._is_win and sys.stdin.isatty():
            import termios
            import tty

            self._posix_fd = sys.stdin.fileno()
            self._posix_old = termios.tcgetattr(self._posix_fd)
            tty.setcbreak(self._posix_fd)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if not self._is_win and self._posix_fd is not None and self._posix_old is not None:
            import termios

            termios.tcsetattr(self._posix_fd, termios.TCSADRAIN, self._posix_old)

    def poll_key(self) -> Optional[str]:
        if self._is_win:
            import msvcrt

            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                return ch
            return None

        if self._posix_fd is None:
            return None
        import select

        ready, _, _ = select.select([sys.stdin], [], [], 0.0)
        if ready:
            return sys.stdin.read(1)
        return None


class OptionalGamepad:
    """Optional pygame joystick reader (Xbox / DualSense / Logitech F710 layout)."""

    def __init__(self, enabled: bool) -> None:
        self.active = False
        self._joy = None
        if not enabled:
            return
        try:
            import pygame  # type: ignore

            pygame.init()
            pygame.joystick.init()
            if pygame.joystick.get_count() > 0:
                self._joy = pygame.joystick.Joystick(0)
                self._joy.init()
                self._pygame = pygame
                self.active = True
        except Exception:
            self.active = False

    def read(self, params: GaitParams) -> Optional[tuple[float, float, float, bool, bool]]:
        """Return (vx, vy, wz, estop_pressed, trot_toggle_pressed) or None if inactive."""
        if not self.active or self._joy is None:
            return None
        self._pygame.event.pump()

        def _deadzone(v: float, dz: float = 0.08) -> float:
            return 0.0 if abs(v) < dz else v

        # Standard gamepad: Left stick Y = forward, Left stick X = strafe, Right stick X = yaw
        vx = -_deadzone(self._joy.get_axis(1)) * params.max_vx
        vy = -_deadzone(self._joy.get_axis(0)) * params.max_vy
        wz = -_deadzone(self._joy.get_axis(2 if self._joy.get_numaxes() > 2 else 0)) * params.max_wz
        estop = bool(self._joy.get_button(1))  # B / Circle button
        trot_btn = bool(self._joy.get_button(0))  # A / Cross button
        return vx, vy, wz, estop, trot_btn


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Lean DIY QDD 12-DOF Quadruped Teleop")
    p.add_argument("--mock", action="store_true", help="Run with mock Teensy + mock IMU (no hardware required)")
    p.add_argument("--port", default="/dev/ttyACM0", help="Teensy 4.1 USB serial port (default: /dev/ttyACM0)")
    p.add_argument("--rate", type=float, default=100.0, help="Control loop rate in Hz (default: 100)")
    p.add_argument("--gamepad", action="store_true", help="Enable optional pygame gamepad input")
    p.add_argument("--no-imu", action="store_true", help="Disable IMU body leveling stabilizer")
    p.add_argument("--duration", type=float, default=0.0, help="Optional auto-exit duration in seconds (0 = infinite)")
    return p


def print_help_banner(mock: bool, port: str, rate: float) -> None:
    print("=" * 72)
    print(f"  Lean DIY QDD 12-DOF Quadruped Teleop  |  {'MOCK MODE' if mock else port}  |  {rate:.0f} Hz")
    print("=" * 72)
    print("  [e] Arm/Disarm   [1] Sit   [2] Stand   [3] Trot   [Space] E-STOP   [c] Clear faults")
    print("  [w/s] +/- Vx     [a/d] +/- Vy    [j/l] +/- Yaw    [x] Zero velocity")
    print("  [r/f] +/- Height [i] Toggle IMU leveling          [q] Quit safely")
    print("-" * 72)


def run_teleop(args: argparse.Namespace) -> int:
    cfg = RobotConfig(control_hz=args.rate, serial_port=args.port)
    params = GaitParams()
    gait = GaitController(cfg=cfg, params=params)
    imu = ImuReader(mock=(args.mock or args.no_imu))
    stabilizer = BodyStabilizer()
    stabilizer.enabled = not args.no_imu
    bridge = create_bridge(mock=args.mock, port=args.port)
    gamepad = OptionalGamepad(enabled=args.gamepad)

    armed = False
    sw_estop = False
    clear_err_pulse = False
    vx, vy, wz = 0.0, 0.0, 0.0
    kp_vec = np.tile(DEFAULT_KP, 4)
    kd_vec = np.tile(DEFAULT_KD, 4)

    print_help_banner(args.mock, args.port, args.rate)
    if args.gamepad and not gamepad.active:
        print("[WARN] --gamepad requested, but no pygame joystick found; using keyboard.")

    period = 1.0 / max(10.0, args.rate)
    t_start = time.monotonic()
    last_t = t_start
    last_hud_t = 0.0
    prev_joy_trot = False

    try:
        with NonBlockingKeyboard() as kb:
            while True:
                now = time.monotonic()
                dt = now - last_t
                last_t = now

                if args.duration > 0.0 and (now - t_start) >= args.duration:
                    break

                # --- Keyboard input ---
                key = kb.poll_key()
                if key is not None:
                    k = key.lower()
                    if k == "q":
                        break
                    elif k == " ":
                        sw_estop = True
                        armed = False
                        vx = vy = wz = 0.0
                        gait.set_mode(RobotMode.SIT)
                    elif k == "c":
                        sw_estop = False
                        clear_err_pulse = True
                    elif k == "e":
                        if not sw_estop:
                            armed = not armed
                            if not armed:
                                vx = vy = wz = 0.0
                    elif k == "1":
                        vx = vy = wz = 0.0
                        gait.set_mode(RobotMode.SIT)
                    elif k == "2":
                        vx = vy = wz = 0.0
                        gait.set_mode(RobotMode.STAND)
                    elif k == "3":
                        gait.set_mode(RobotMode.TROT)
                    elif k == "w":
                        vx = min(params.max_vx, vx + 0.10)
                    elif k == "s":
                        vx = max(-params.max_vx, vx - 0.10)
                    elif k == "a":
                        vy = min(params.max_vy, vy + 0.08)
                    elif k == "d":
                        vy = max(-params.max_vy, vy - 0.08)
                    elif k == "j":
                        wz = min(params.max_wz, wz + 0.25)
                    elif k == "l":
                        wz = max(-params.max_wz, wz - 0.25)
                    elif k == "x":
                        vx = vy = wz = 0.0
                    elif k == "r":
                        gait.adjust_stand_height(+0.015)
                    elif k == "f":
                        gait.adjust_stand_height(-0.015)
                    elif k == "i":
                        stabilizer.enabled = not stabilizer.enabled
                        stabilizer.reset()

                # --- Optional gamepad override ---
                joy_state = gamepad.read(params)
                if joy_state is not None:
                    j_vx, j_vy, j_wz, j_estop, j_trot = joy_state
                    if j_estop:
                        sw_estop = True
                        armed = False
                    if j_trot and not prev_joy_trot:
                        gait.set_mode(RobotMode.STAND if gait.mode == RobotMode.TROT else RobotMode.TROT)
                    prev_joy_trot = j_trot
                    vx, vy, wz = j_vx, j_vy, j_wz

                # --- IMU + Body leveling ---
                imu_sample = imu.read()
                roll_cmd, pitch_cmd = stabilizer.compute(imu_sample)

                # --- Gait + 12-DOF Body IK ---
                feet, _ = gait.step(dt, vx=vx, vy=vy, wz=wz)
                q_des = body_ik(
                    feet,
                    body_pos=(0.0, 0.0, 0.0),
                    body_rpy=(roll_cmd, pitch_cmd, 0.0),
                    cfg=cfg,
                )

                # --- Teensy 4.1 Bridge ---
                tel = bridge.send_command(
                    q_des=q_des,
                    kp=kp_vec,
                    kd=kd_vec,
                    enable=(armed and not sw_estop),
                    clear_errors=clear_err_pulse,
                    sw_estop=sw_estop,
                )
                clear_err_pulse = False

                # --- 5 Hz live status HUD ---
                if (now - last_hud_t) >= 0.20:
                    last_hud_t = now
                    fl_deg = np.degrees(q_des[:3])
                    sys.stdout.write(
                        f"\r[{tel.safety_state.name:12s}] Mode:{gait.mode.value:5s} "
                        f"H:{gait.current_height:.2f}m "
                        f"v=({vx:+.2f},{vy:+.2f},{wz:+.2f}) "
                        f"Vbus:{tel.bus_voltage:4.1f}V "
                        f"IMU:{'ON ' if stabilizer.enabled else 'OFF'} "
                        f"FL=[{fl_deg[0]:+5.1f},{fl_deg[1]:+5.1f},{fl_deg[2]:+5.1f}]deg   "
                    )
                    sys.stdout.flush()

                sleep_t = period - (time.monotonic() - now)
                if sleep_t > 0.0:
                    time.sleep(sleep_t)
    except KeyboardInterrupt:
        pass
    finally:
        # Clean shutdown: send a brief soft-damping pulse before disarming
        q_hold = bridge.telemetry.pos_rad
        for _ in range(5):
            bridge.send_command(q_des=q_hold, enable=False, soft_damping=True)
            time.sleep(0.01)
        bridge.close()
        print("\n[INFO] Disarmed and closed Teensy bridge cleanly.")

    return 0


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()
    raise SystemExit(run_teleop(args))


if __name__ == "__main__":
    main()
