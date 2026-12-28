"""BNO085 / BNO086 9-DOF IMU reader and PD body-leveling stabilizer.

On Raspberry Pi 5, connects over I2C (`/dev/i2c-1`, address `0x4A` or `0x4B`)
using `adafruit-circuitpython-bno08x` Game Rotation Vector + Gyroscope reports.
When `mock=True` (or when hardware libraries are absent), provides a clean
synthetic zero-drift IMU stream for dry-run testing.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Tuple


@dataclass
class ImuSample:
    """Orientation (body frame RPY) and angular velocity snapshot."""

    roll: float = 0.0       # [rad] + right side down
    pitch: float = 0.0      # [rad] + nose down
    yaw: float = 0.0        # [rad] + CCW from above
    gyro_x: float = 0.0     # [rad/s] roll rate
    gyro_y: float = 0.0     # [rad/s] pitch rate
    gyro_z: float = 0.0     # [rad/s] yaw rate
    timestamp: float = 0.0
    valid: bool = True


def quat_to_euler_zyx(qx: float, qy: float, qz: float, qw: float) -> Tuple[float, float, float]:
    """Convert unit quaternion (x, y, z, w) to intrinsic ZYX Euler angles (roll, pitch, yaw)."""
    # Roll (X-axis rotation)
    sinr_cosp = 2.0 * (qw * qx + qy * qz)
    cosr_cosp = 1.0 - 2.0 * (qx * qx + qy * qy)
    roll = math.atan2(sinr_cosp, cosr_cosp)

    # Pitch (Y-axis rotation)
    sinp = 2.0 * (qw * qy - qz * qx)
    sinp = max(-1.0, min(1.0, sinp))
    pitch = math.asin(sinp)

    # Yaw (Z-axis rotation)
    siny_cosp = 2.0 * (qw * qz + qx * qy)
    cosy_cosp = 1.0 - 2.0 * (qy * qy + qz * qz)
    yaw = math.atan2(siny_cosp, cosy_cosp)

    return roll, pitch, yaw


class ImuReader:
    """Hardware or mock interface to a Bosch BNO085/BNO086 IMU."""

    def __init__(self, mock: bool = False, i2c_address: int = 0x4A) -> None:
        self.mock = mock
        self.i2c_address = i2c_address
        self._bno = None
        self._roll_offset = 0.0
        self._pitch_offset = 0.0
        self._last_sample = ImuSample(timestamp=time.monotonic(), valid=True)

        if not self.mock:
            self._init_hardware()

    def _init_hardware(self) -> None:
        try:
            import board  # type: ignore
            import busio  # type: ignore
            from adafruit_bno08x import (  # type: ignore
                BNO_REPORT_GAME_ROTATION_VECTOR,
                BNO_REPORT_GYROSCOPE,
            )
            from adafruit_bno08x.i2c import BNO08X_I2C  # type: ignore

            i2c = busio.I2C(board.SCL, board.SDA, frequency=400_000)
            self._bno = BNO08X_I2C(i2c, address=self.i2c_address)
            # Game Rotation Vector avoids magnetic distortion near 12 BLDC motors
            self._bno.enable_feature(BNO_REPORT_GAME_ROTATION_VECTOR)
            self._bno.enable_feature(BNO_REPORT_GYROSCOPE)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to initialize BNO085/BNO086 at I2C 0x{self.i2c_address:02X}: {exc}. "
                "Verify I2C is enabled (`raspi-config`) or run with `--mock`."
            ) from exc

    def tare_level(self) -> None:
        """Zero out small mounting tilt offsets while the robot sits on a flat floor."""
        sample = self.read()
        self._roll_offset += sample.roll
        self._pitch_offset += sample.pitch

    def read(self) -> ImuSample:
        """Read latest IMU orientation and angular rates."""
        now = time.monotonic()
        if self.mock or self._bno is None:
            self._last_sample = ImuSample(timestamp=now, valid=True)
            return self._last_sample

        try:
            qx, qy, qz, qw = self._bno.game_quaternion
            gx, gy, gz = self._bno.gyro
            roll, pitch, yaw = quat_to_euler_zyx(qx, qy, qz, qw)
            self._last_sample = ImuSample(
                roll=roll - self._roll_offset,
                pitch=pitch - self._pitch_offset,
                yaw=yaw,
                gyro_x=float(gx),
                gyro_y=float(gy),
                gyro_z=float(gz),
                timestamp=now,
                valid=True,
            )
        except OSError:
            # Transient I2C clock-stretch glitch -> retain last valid sample
            self._last_sample = ImuSample(
                roll=self._last_sample.roll,
                pitch=self._last_sample.pitch,
                yaw=self._last_sample.yaw,
                gyro_x=self._last_sample.gyro_x,
                gyro_y=self._last_sample.gyro_y,
                gyro_z=self._last_sample.gyro_z,
                timestamp=self._last_sample.timestamp,
                valid=False,
            )
        return self._last_sample


class BodyStabilizer:
    """PD body-leveling controller outputting roll/pitch compensation for body IK."""

    def __init__(
        self,
        kp_roll: float = 0.55,
        kd_roll: float = 0.08,
        kp_pitch: float = 0.55,
        kd_pitch: float = 0.08,
        max_corr_rad: float = 0.22,
        deadband_rad: float = 0.012,
        lpf_alpha: float = 0.35,
    ) -> None:
        self.kp_roll = kp_roll
        self.kd_roll = kd_roll
        self.kp_pitch = kp_pitch
        self.kd_pitch = kd_pitch
        self.max_corr_rad = max_corr_rad
        self.deadband_rad = deadband_rad
        self.lpf_alpha = lpf_alpha
        self.enabled: bool = True

        self._roll_corr: float = 0.0
        self._pitch_corr: float = 0.0

    def reset(self) -> None:
        self._roll_corr = 0.0
        self._pitch_corr = 0.0

    def compute(
        self,
        imu: ImuSample,
        target_roll: float = 0.0,
        target_pitch: float = 0.0,
    ) -> Tuple[float, float]:
        """Compute filtered (roll_cmd, pitch_cmd) offsets to level the torso."""
        if not self.enabled or not imu.valid:
            return target_roll, target_pitch

        err_r = target_roll - imu.roll
        err_p = target_pitch - imu.pitch

        if abs(err_r) < self.deadband_rad:
            err_r = 0.0
        if abs(err_p) < self.deadband_rad:
            err_p = 0.0

        raw_r = self.kp_roll * err_r - self.kd_roll * imu.gyro_x
        raw_p = self.kp_pitch * err_p - self.kd_pitch * imu.gyro_y

        raw_r = max(-self.max_corr_rad, min(self.max_corr_rad, raw_r))
        raw_p = max(-self.max_corr_rad, min(self.max_corr_rad, raw_p))

        self._roll_corr += self.lpf_alpha * (raw_r - self._roll_corr)
        self._pitch_corr += self.lpf_alpha * (raw_p - self._pitch_corr)

        return target_roll + self._roll_corr, target_pitch + self._pitch_corr
