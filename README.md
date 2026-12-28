# Lean DIY QDD 12-DOF Quadruped Robot

An open, self-contained **Quasi-Direct Drive (QDD) 12-DOF quadruped robot** engineered for a **$1,200–$1,600** total build budget using commodity 5008 brushless motors, MKS XDrive Mini FOC drivers over dual 1 Mbps CAN buses, 3D-printed 9:1 planetary gearboxes, 16 mm carbon-fiber chassis tubes, and a Raspberry Pi 5 + Teensy 4.1 real-time control architecture.

---

## Target Specifications

| Parameter | Specification |
| :--- | :--- |
| **Target BOM Budget** | **~$1,200 – $1,600** (Phase 1 single-leg gate: ~$300–$380) |
| **Degrees of Freedom** | 12-DOF (3 per leg: Abduction, Hip Pitch, belt-driven Knee Pitch) |
| **Actuators (×12)** | 5008 BLDC (~150 KV) + MKS XDrive Mini FOC + 9:1 single-stage planetary QDD |
| **Peak Joint Torque** | ~11.5 Nm peak / ~5.5 Nm continuous (25 A motor phase current @ 24V) |
| **Chassis Structure** | 16 mm OD carbon-fiber tubes + PETG-CF / PA-CF 3D-printed bulkheads |
| **Dimensions (Standing)** | ~580 × 300 × 380 mm (`HIP_X = 200 mm`, `HIP_Y = 90 mm`, `HIP_OFFSET = 55 mm`) |
| **Leg Geometry** | `L_THIGH = 210 mm`, `L_SHIN = 210 mm` (knee-backward mammal stance) |
| **High-Level Compute** | Raspberry Pi 5 (Python IK, cycloid/Bézier trot gait, IMU leveling, teleop) |
| **Real-Time Bridge** | Teensy 4.1 (500 Hz dual 1 Mbps CANSimple + COBS USB serial + hardware E-stop) |
| **IMU** | Bosch BNO086 9-DOF IMU over I2C1 (Game Rotation Vector + Gyro) |
| **Power System** | 6S LiPo (22.2 V nom / 25.2 V max) → 60 A fuse → E-Stop → 24V PDB + 5V/5A UBEC |

---

## Repository Structure

```text
quadruped-qdd/
├── bom/                         # Complete bill of materials & sourcing links
├── cad/                         # Parametric CAD & printable STL/STEP files
├── sim/                         # MuJoCo / PyBullet physics simulation & URDF
├── firmware/                    # Teensy 4.1 PlatformIO C++ dual-CAN real-time firmware
│   ├── platformio.ini           # 3 build envs: single_actuator_test, phase1_single_leg, full_12dof_bridge
│   ├── include/config.h         # Shared geometry, CAN Node IDs 0..11, COBS wire structs
│   ├── include/can_foc.h        # ODrive / MKS XDrive Mini CANSimple driver interface
│   ├── include/safety.h         # Hardware E-stop + 100 ms watchdog -> soft damping -> limp
│   └── src/{can_foc,main}.cpp   # 500 Hz control loop & binary COBS serial bridge
├── software/                    # Raspberry Pi 5 Python control stack
│   ├── pyproject.toml           # Package metadata & optional [pi,gamepad] extras
│   ├── requirements.txt         # Core Python dependencies
│   └── quadruped/
│       ├── config.py            # Exact shared geometry & joint limits
│       ├── kinematics.py        # 3-DOF analytical leg FK/IK + 12-DOF body pose IK/FK
│       ├── gait.py              # Diagonal cycloid/Bézier trot gait + stand/sit transitions
│       ├── imu.py               # BNO085/BNO086 I2C reader + PD body-leveling stabilizer
│       ├── bridge.py            # COBS/CRC16 serial bridge to Teensy 4.1 + --mock simulator
│       └── teleop.py            # Keyboard & gamepad teleop CLI
├── electronics/
│   └── WIRING.md                # 24V PDB diagram, dual CAN topology, pinouts & smoke-test checklist
└── docs/
    ├── PHASE1_SINGLE_LEG.md     # Motor rewinding, 9:1 QDD assembly & Phase 1 bench bring-up
    └── ASSEMBLY.md              # Full 4-leg chassis build, 12-DOF calibration & trot bring-up
```

---

## Step-by-Step Quickstart

### 0. Dry-Run the Control Stack (No Hardware Needed)
Test the 12-DOF analytical IK, cycloid/Bézier trot gait, IMU stabilizer, and COBS bridge right now on any PC or Raspberry Pi:
```bash
cd software
pip install -e .
python -m quadruped.teleop --mock
```
Keys: `[e]` Arm/Disarm · `[1]` Sit · `[2]` Stand · `[3]` Trot · `[w/s/a/d/j/l]` Move/Turn · `[r/f]` Height · `[Space]` E-STOP · `[q]` Quit.

### 1. Phase 1 — Single-Leg Buy, Print & Bench Test (~$300–$380)
Follow **[docs/PHASE1_SINGLE_LEG.md](docs/PHASE1_SINGLE_LEG.md)** before ordering all 12 actuators:
1. Source 3× 5008 BLDC (~150 KV or rewind), 3× MKS XDrive Mini FOC drivers, bearings, magnets, belt, and 1× Teensy 4.1 + SN65HVD230 transceiver.
2. Print and assemble 3× 9:1 planetary QDD actuators (`Nodes 0, 1, 2`) and calibrate each over USB-C via `odrivetool`.
3. Bench-test a single actuator (`pio run -e single_actuator_test -t upload`), then assemble the full Front-Left 3-DOF leg and run the squat thermal soak (`pio run -e phase1_single_leg -t upload`).

### 2. Full 4-Leg Build & Wiring
Once Phase 1 passes all Go/No-Go checks, scale up to all 12 actuators:
1. Wire the 24V PDB, 60 A fuse, dual-channel E-Stop, 5V/5A UBEC, BNO086 IMU, and dual 1 Mbps CAN buses (CAN1 Front: Nodes `0..5`, CAN2 Rear: Nodes `6..11`, `60 Ω` end-to-end termination on each bus) following **[electronics/WIRING.md](electronics/WIRING.md)**.
2. Complete the **Pre-Power Smoke-Test Checklist** before plugging in the 6S LiPo battery.
3. Assemble the 16 mm carbon-fiber chassis and mount all 4 mirrored legs following **[docs/ASSEMBLY.md](docs/ASSEMBLY.md)**.

### 3. Flash Teensy 4.1 & Trot Bring-Up
1. Flash the 500 Hz binary bridge firmware to Teensy 4.1:
   ```bash
   cd firmware
   pio run -e full_12dof_bridge -t upload
   ```
2. Install the Pi 5 control stack with IMU + gamepad extras:
   ```bash
   cd software
   pip install -e ".[pi,gamepad]"
   ```
3. Verify joint signs and zero offsets on a calibration stand, then follow the 5-stage tethered Stand → IMU Level → In-Place Trot → Forward Trot bring-up in **[docs/ASSEMBLY.md](docs/ASSEMBLY.md#5-progressive-stand--trot-bring-up-protocol)**:
   ```bash
   python -m quadruped.teleop --port /dev/ttyACM0
   ```

---

## Safety Architecture

- **Hardware E-Stop**: Latching NC mushroom switch cuts main motor contactor power *and* signals Teensy 4.1 `Pin 2` (`ESTOP_NC_LOGIC = true`), immediately sending CAN `ESTOP (0x002)` to all 12 FOC drives.
- **Host Watchdog → Soft Damping → Limp**: If Raspberry Pi 5 packets stall for `> 100 ms` (crash, cable unplug, or Ctrl+C), Teensy 4.1 automatically transitions from `ARMED` → `SOFT_DAMPING` (`tau = -0.80 * dq` for `1.5 s` so the robot settles gently instead of slamming) → `LIMP_FAULT` (all motors `IDLE`).
- **Software Joint Walls & Torque Clamps**: Every joint command is clamped to mechanical limits with a virtual spring-damper wall and hard `±11.5 Nm` output torque limit directly in Teensy firmware.
