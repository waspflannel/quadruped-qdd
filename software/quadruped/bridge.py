"""COBS-framed binary USB serial bridge to the Teensy 4.1 real-time controller.

Wire format matches `firmware/include/config.h` & `firmware/src/main.cpp` byte-for-byte:
    HostCmdPacket   (246 bytes): <BBH + 12*(5f) + H(crc16)
    TelemetryPacket (162 bytes): <BBHIHHf + 12*(3f) + H(crc16)
Framed with COBS and terminated by a single 0x00 delimiter byte.
"""

from __future__ import annotations

import struct
import time
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional, Sequence

import numpy as np

from .config import (
    CMD_FLAG_CLEAR_ERRORS,
    CMD_FLAG_ENABLE_MOTORS,
    CMD_FLAG_POS_MODE,
    CMD_FLAG_SOFT_DAMPING,
    CMD_FLAG_SW_ESTOP,
    DEFAULT_KD,
    DEFAULT_KP,
    MSG_TYPE_CMD,
    MSG_TYPE_STATE,
)

CMD_STRUCT = struct.Struct("<BBH" + "5f" * 12 + "H")
STATE_STRUCT = struct.Struct("<BBHIHHf" + "3f" * 12 + "H")

assert CMD_STRUCT.size == 246, f"Unexpected HostCmdPacket size: {CMD_STRUCT.size}"
assert STATE_STRUCT.size == 162, f"Unexpected TelemetryPacket size: {STATE_STRUCT.size}"


class SafetyState(IntEnum):
    """Mirrors SafetyState enum in firmware/include/safety.h."""

    DISARMED = 0
    ARMED = 1
    SOFT_DAMPING = 2
    LIMP_FAULT = 3
    ESTOP = 4


@dataclass
class RobotTelemetry:
    """Decoded 12-DOF state received from Teensy 4.1."""

    safety_state: SafetyState = SafetyState.DISARMED
    seq_ack: int = 0
    timestamp_us: int = 0
    active_mask: int = 0
    fault_mask: int = 0
    bus_voltage: float = 0.0
    pos_rad: np.ndarray = field(default_factory=lambda: np.zeros(12, dtype=np.float64))
    vel_rads: np.ndarray = field(default_factory=lambda: np.zeros(12, dtype=np.float64))
    tau_est: np.ndarray = field(default_factory=lambda: np.zeros(12, dtype=np.float64))
    rx_time: float = 0.0


def crc16_ccitt(data: bytes) -> int:
    """CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF), identical to Teensy firmware."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def cobs_encode(data: bytes) -> bytes:
    """Consistent Overhead Byte Stuffing (COBS) encoder."""
    out = bytearray()
    code_idx = 0
    out.append(0)
    code = 1
    for b in data:
        if b == 0:
            out[code_idx] = code
            code_idx = len(out)
            out.append(0)
            code = 1
        else:
            out.append(b)
            code += 1
            if code == 0xFF:
                out[code_idx] = code
                code_idx = len(out)
                out.append(0)
                code = 1
    out[code_idx] = code
    return bytes(out)


def cobs_decode(frame: bytes) -> Optional[bytes]:
    """Decode a single COBS frame (without the trailing 0x00 delimiter)."""
    out = bytearray()
    idx = 0
    n = len(frame)
    while idx < n:
        code = frame[idx]
        if code == 0 or (idx + code) > (n + 1):
            return None
        idx += 1
        out.extend(frame[idx : idx + code - 1])
        idx += code - 1
        if code < 0xFF and idx < n:
            out.append(0)
    return bytes(out)


def pack_command(
    q_des: Sequence[float],
    dq_des: Optional[Sequence[float]] = None,
    kp: Optional[Sequence[float]] = None,
    kd: Optional[Sequence[float]] = None,
    tau_ff: Optional[Sequence[float]] = None,
    enable: bool = False,
    clear_errors: bool = False,
    soft_damping: bool = False,
    sw_estop: bool = False,
    pos_mode: bool = False,
    seq: int = 0,
) -> bytes:
    """Pack and COBS-frame a 12-DOF command packet for the Teensy 4.1."""
    flags = 0
    if enable:
        flags |= CMD_FLAG_ENABLE_MOTORS
    if clear_errors:
        flags |= CMD_FLAG_CLEAR_ERRORS
    if soft_damping:
        flags |= CMD_FLAG_SOFT_DAMPING
    if sw_estop:
        flags |= CMD_FLAG_SW_ESTOP
    if pos_mode:
        flags |= CMD_FLAG_POS_MODE

    dq = np.zeros(12) if dq_des is None else dq_des
    kp_arr = np.tile(DEFAULT_KP, 4) if kp is None else kp
    kd_arr = np.tile(DEFAULT_KD, 4) if kd is None else kd
    tau = np.zeros(12) if tau_ff is None else tau_ff

    fields = [MSG_TYPE_CMD, flags, seq & 0xFFFF]
    for i in range(12):
        fields.extend((float(q_des[i]), float(dq[i]), float(kp_arr[i]), float(kd_arr[i]), float(tau[i])))
    fields.append(0)  # placeholder CRC

    raw = bytearray(CMD_STRUCT.pack(*fields))
    crc = crc16_ccitt(bytes(raw[:-2]))
    struct.pack_into("<H", raw, len(raw) - 2, crc)
    return cobs_encode(bytes(raw)) + b"\x00"


def unpack_telemetry(cobs_frame: bytes) -> Optional[RobotTelemetry]:
    """Decode and CRC-verify a COBS telemetry frame from Teensy 4.1."""
    decoded = cobs_decode(cobs_frame)
    if decoded is None or len(decoded) != STATE_STRUCT.size:
        return None

    rx_crc = struct.unpack_from("<H", decoded, len(decoded) - 2)[0]
    if rx_crc != crc16_ccitt(decoded[:-2]):
        return None

    vals = STATE_STRUCT.unpack(decoded)
    if vals[0] != MSG_TYPE_STATE:
        return None

    pos = np.zeros(12, dtype=np.float64)
    vel = np.zeros(12, dtype=np.float64)
    tau = np.zeros(12, dtype=np.float64)
    offset = 7
    for i in range(12):
        pos[i] = vals[offset + 3 * i]
        vel[i] = vals[offset + 3 * i + 1]
        tau[i] = vals[offset + 3 * i + 2]

    return RobotTelemetry(
        safety_state=SafetyState(vals[1]),
        seq_ack=vals[2],
        timestamp_us=vals[3],
        active_mask=vals[4],
        fault_mask=vals[5],
        bus_voltage=vals[6],
        pos_rad=pos,
        vel_rads=vel,
        tau_est=tau,
        rx_time=time.monotonic(),
    )


class TeensyBridge:
    """Real USB CDC serial bridge to Teensy 4.1."""

    def __init__(self, port: str = "/dev/ttyACM0", baudrate: int = 2_000_000, timeout: float = 0.0) -> None:
        import serial  # type: ignore

        self.port = port
        self._ser = serial.Serial(port=port, baudrate=baudrate, timeout=timeout)
        self._rx_buf = bytearray()
        self._seq: int = 0
        self.telemetry = RobotTelemetry()

    def send_command(
        self,
        q_des: Sequence[float],
        dq_des: Optional[Sequence[float]] = None,
        kp: Optional[Sequence[float]] = None,
        kd: Optional[Sequence[float]] = None,
        tau_ff: Optional[Sequence[float]] = None,
        enable: bool = False,
        clear_errors: bool = False,
        soft_damping: bool = False,
        sw_estop: bool = False,
        pos_mode: bool = False,
    ) -> RobotTelemetry:
        self._seq = (self._seq + 1) & 0xFFFF
        frame = pack_command(
            q_des=q_des,
            dq_des=dq_des,
            kp=kp,
            kd=kd,
            tau_ff=tau_ff,
            enable=enable,
            clear_errors=clear_errors,
            soft_damping=soft_damping,
            sw_estop=sw_estop,
            pos_mode=pos_mode,
            seq=self._seq,
        )
        self._ser.write(frame)
        return self.poll_telemetry()

    def poll_telemetry(self) -> RobotTelemetry:
        waiting = self._ser.in_waiting
        if waiting > 0:
            self._rx_buf.extend(self._ser.read(waiting))
            while b"\x00" in self._rx_buf:
                idx = self._rx_buf.index(0)
                raw_frame = bytes(self._rx_buf[:idx])
                del self._rx_buf[: idx + 1]
                if raw_frame:
                    parsed = unpack_telemetry(raw_frame)
                    if parsed is not None:
                        self.telemetry = parsed
        return self.telemetry

    def close(self) -> None:
        if self._ser and self._ser.is_open:
            self._ser.close()


class MockTeensyBridge:
    """In-memory Teensy 4.1 + 12-DOF QDD simulator for `--mock` dry runs."""

    def __init__(self) -> None:
        self._seq: int = 0
        self._t0 = time.monotonic()
        self._last_t = self._t0
        self._q = np.zeros(12, dtype=np.float64)
        self._dq = np.zeros(12, dtype=np.float64)
        self.telemetry = RobotTelemetry(
            safety_state=SafetyState.DISARMED,
            active_mask=0x0FFF,
            fault_mask=0,
            bus_voltage=24.2,
        )

    def send_command(
        self,
        q_des: Sequence[float],
        dq_des: Optional[Sequence[float]] = None,
        kp: Optional[Sequence[float]] = None,
        kd: Optional[Sequence[float]] = None,
        tau_ff: Optional[Sequence[float]] = None,
        enable: bool = False,
        clear_errors: bool = False,
        soft_damping: bool = False,
        sw_estop: bool = False,
        pos_mode: bool = False,
    ) -> RobotTelemetry:
        # Exercise real packing + COBS + CRC path so serialization regressions surface in mock mode
        self._seq = (self._seq + 1) & 0xFFFF
        _ = pack_command(
            q_des=q_des,
            dq_des=dq_des,
            kp=kp,
            kd=kd,
            tau_ff=tau_ff,
            enable=enable,
            clear_errors=clear_errors,
            soft_damping=soft_damping,
            sw_estop=sw_estop,
            pos_mode=pos_mode,
            seq=self._seq,
        )

        now = time.monotonic()
        dt = max(1e-4, min(0.05, now - self._last_t))
        self._last_t = now

        st = self.telemetry.safety_state
        if sw_estop:
            st = SafetyState.ESTOP
        elif clear_errors and st in (SafetyState.ESTOP, SafetyState.LIMP_FAULT):
            st = SafetyState.DISARMED
        elif enable and st == SafetyState.DISARMED:
            st = SafetyState.ARMED
        elif soft_damping and st == SafetyState.ARMED:
            st = SafetyState.SOFT_DAMPING
        elif not enable and st in (SafetyState.ARMED, SafetyState.SOFT_DAMPING):
            st = SafetyState.DISARMED

        q_target = np.asarray(q_des, dtype=np.float64)
        if st == SafetyState.ARMED:
            prev_q = self._q.copy()
            # Smooth first-order actuator tracking (~25 Hz closed-loop bandwidth)
            alpha = min(1.0, dt * 30.0)
            self._q += alpha * (q_target - self._q)
            self._dq = (self._q - prev_q) / dt
        elif st == SafetyState.SOFT_DAMPING:
            self._dq *= max(0.0, 1.0 - 8.0 * dt)
            self._q += self._dq * dt
        else:
            self._dq[:] = 0.0

        kp_arr = np.tile(DEFAULT_KP, 4) if kp is None else np.asarray(kp, dtype=np.float64)
        kd_arr = np.tile(DEFAULT_KD, 4) if kd is None else np.asarray(kd, dtype=np.float64)
        tau_est = (
            np.clip(kp_arr * (q_target - self._q) - kd_arr * self._dq, -11.5, 11.5)
            if st == SafetyState.ARMED
            else np.zeros(12)
        )

        self.telemetry = RobotTelemetry(
            safety_state=st,
            seq_ack=self._seq,
            timestamp_us=int((now - self._t0) * 1_000_000) & 0xFFFFFFFF,
            active_mask=0x0FFF,
            fault_mask=0,
            bus_voltage=24.2,
            pos_rad=self._q.copy(),
            vel_rads=self._dq.copy(),
            tau_est=tau_est,
            rx_time=now,
        )
        return self.telemetry

    def poll_telemetry(self) -> RobotTelemetry:
        return self.telemetry

    def close(self) -> None:
        pass


def create_bridge(mock: bool = False, port: str = "/dev/ttyACM0", baudrate: int = 2_000_000):
    """Factory returning either MockTeensyBridge or hardware TeensyBridge."""
    if mock:
        return MockTeensyBridge()
    return TeensyBridge(port=port, baudrate=baudrate)
