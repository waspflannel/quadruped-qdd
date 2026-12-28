# Full 12-DOF Quadruped Assembly, Calibration & Trot Bring-Up

Step-by-step guide to assemble all 4 legs onto the 16 mm carbon-fiber chassis, integrate the Raspberry Pi 5 + Teensy 4.1 + BNO086 electronics bay, calibrate all 12 joint zeros, and perform the first tethered stand and trot bring-up.

> **Prerequisite**: Complete [PHASE1_SINGLE_LEG.md](PHASE1_SINGLE_LEG.md) and review [WIRING.md](../electronics/WIRING.md) before starting full-robot assembly.

---

## 1. Carbon-Fiber Chassis Frame Assembly

### Target Geometry (Matches `software/quadruped/config.py`)
- Overall envelope: **~580 × 300 × 380 mm** (standing)
- Longitudinal hip-to-hip span (`2 × HIP_X`): **`400.0 mm`** (`HIP_X = 200.0 mm`)
- Lateral abduction-to-abduction span (`2 × HIP_Y`): **`180.0 mm`** (`HIP_Y = 90.0 mm`)
- Lateral hip-to-foot-plane offset (`HIP_OFFSET`): **`55.0 mm`** per side
- Thigh / Shin lengths (`L_THIGH`, `L_SHIN`): **`210.0 mm` / `210.0 mm`**

### Cutting & Bonding the 16 mm CF Tubes
1. **Safety first**: Carbon-fiber dust is conductive and hazardous to lungs. Always cut 16 mm OD (14 mm ID, 1 mm wall) 3K roll-wrapped CF tubes **wet** (submerged in a shallow water tray or sprayed continuously) using a fine-tooth hacksaw/diamond wheel while wearing an **N95/P100 respirator** and safety glasses. Seal cut ends with thin CA glue.
2. **Dry-fit the chassis rails**: Insert the two main 16 mm CF longitudinal rails through the printed Front Hip Bulkhead, Center Electronics Tray clamps, and Rear Hip Bulkhead.
3. **Square the frame**:
   - Set front-to-rear hip pitch axis spacing to exactly **`400.0 mm ± 0.5 mm`** on both left and right rails.
   - Measure both diagonals across the four hip mounts — adjust until diagonals match within **`≤ 1.0 mm`**.
   - Tighten the M3 split-clamp pinch bolts evenly to ~1.0 Nm (do not crush the CF tube walls; use printed internal plug inserts if clamping near tube ends).

---

## 2. Mounting All 4 Legs & Harness Routing

1. **Mirror check before bolting**:
   - Build **2 Left legs (`FL`, `RL`)** and **2 Right legs (`FR`, `RR`)** as mirror pairs so all four knees point **backward** in the mammal/dog stance (`q1 > 0`, `q2 < 0`).
   - Verify every actuator's CAN Node ID label matches the map below:
     - **CAN1 (Front Bus)**: `FL = 0, 1, 2` | `FR = 3, 4, 5` (120 Ω terminator on Node 5)
     - **CAN2 (Rear Bus)**: `RL = 6, 7, 8` | `RR = 9, 10, 11` (120 Ω terminator on Node 11)
2. **Fastener locking**: Use **blue Loctite 243** on every metal-to-metal screw (especially motor rotor hubs, sun gear retention, pulley grub screws, and hip shaft bolts). Never use liquid threadlocker on bare polycarbonate/ABS plastics (it causes stress cracking); use nylon locknuts or brass heat-set inserts instead.
3. **Cable routing**:
   - Route each leg's 3× `XT30` 16 AWG power cables and 1× CAN daisy-chain cable cleanly along the inner hip bracket with generous service loops across the abduction hinge.
   - Cycle each abduction joint manually from `-0.65 rad` to `+0.65 rad` to confirm zero wire pinching, tension, or chaffing against carbon-fiber edges (line tube cutouts with rubber grommets or split loom).

---

## 3. Electronics Bay Integration

1. **Battery tray**: Mount the 6S LiPo pack low and centered beneath the chassis rails using two wide Velcro cinch straps + non-slip silicone pad so the center of mass sits close to `(x=0, y=0)`!
2. **Power stack**: Mount the 24V PDB, 60A fuse holder, bulk capacitors, and 5V/5A UBEC in the rear/lower bay, keeping high-current 10 AWG/16 AWG motor power leads away from CAN and I2C signal bundles.
3. **E-Stop mushroom switch**: Bolt the latching NC E-stop switch prominently on the top rear deck where you can slap it instantly from behind or beside the robot.
4. **Compute & IMU deck**:
   - Mount the **Raspberry Pi 5** (with active heatsink/fan) and **Teensy 4.1 + dual SN65HVD230 carrier** on M2.5/M3 nylon standoffs in the upper bay. Connect them with a short, locking/strain-relieved USB cable.
   - Mount the **BNO086 IMU** rigidly at the center of the upper deck aligned strictly to the body frame (`+X` forward, `+Y` left, `+Z` up). Avoid placing it directly on top of the 24V PDB or high-current battery wires.
5. **Run the complete Pre-Power Smoke-Test Checklist** in [electronics/WIRING.md](../electronics/WIRING.md#5-pre-power-smoke-test-checklist) before connecting the 6S LiPo!

---

## 4. Firmware Flash & 12-DOF Joint Sign/Zero Calibration

Place the robot securely on a **padded calibration stand** with all 4 legs hanging completely clear of the floor!

### Step 4.1 — Flash Teensy 4.1 (`FULL_12DOF_BRIDGE`)
```bash
cd firmware
pio run -e full_12dof_bridge -t upload
```

### Step 4.2 — Install Python Control Stack on Raspberry Pi 5
```bash
cd software
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[pi,gamepad]"
```
Verify the stack runs cleanly in dry-run mode first:
```bash
python -m quadruped.teleop --mock
```

### Step 4.3 — Audit All 12 CAN Nodes & Joint Signs
1. Power on the robot (E-stop released, motors **DISARMED**).
2. Start a quick telemetry readout on Pi 5 (or start `python -m quadruped.teleop --port /dev/ttyACM0` without pressing `e`) and verify:
   - `active_mask == 0x0FFF` (all 12 actuators sending heartbeats)
   - `fault_mask == 0x0000`
   - `bus_voltage` matches multimeter battery voltage (`22.0–25.2 V`)
3. While disarmed, move each of the 12 joints by hand and verify the telemetry sign matches our right-hand-rule convention:
   - **Abduction (`q0`)**: Rotating leg toward `+Y` (leftward) increases `q0` (i.e., Left legs swing *outward* for `+q0`, Right legs swing *inward* for `+q0`).
   - **Hip Pitch (`q1`)**: Swinging thigh *backward* (`-X`) increases `q1` (`+`).
   - **Knee Pitch (`q2`)**: Bending shin *forward / tucking closer to thigh* makes `q2` more negative (`-`).
4. Update any inverted signs in `JOINT_CFG[i].dir` inside [firmware/include/config.h](../firmware/include/config.h).

### Step 4.4 — Calibrate Mechanical Zero Offsets (`zero_turns`)
Because MKS XDrive Mini magnetic encoders report absolute shaft angle within 1 motor revolution (40° at the output after 9:1 reduction), you must establish a repeatable mechanical home pose at startup (or save mechanical zero offsets if using absolute multi-turn/homing stops):
1. Place the robot flat on its belly in the **Crouched Home Jig** (or rest every leg against its repeatable mechanical home stop where `q_ref = [0.0, +0.70, -1.40] rad` or tucked `[0.0, +1.35, -2.55] rad`).
2. Record each motor's raw `motor_turns` reading and enter `zero_turns = motor_turns - dir * q_ref * (9.0 / (2*pi))` in [firmware/include/config.h](../firmware/include/config.h), or trigger Teensy's `setZeroOffsetFromCurrent()` homing routine at startup while seated in the home pose.
3. Re-flash Teensy 4.1 and confirm all 4 legs report identical angles (`±0.02 rad`) in the reference pose.

### Step 4.5 — Verify BNO086 IMU Orientation
Tilt the robot chassis gently by hand while watching `ImuReader.read()`:
- Tilt **right side down** → `roll > 0`
- Tilt **nose down** → `pitch > 0`
- Rotate **counter-clockwise** (viewed from above) → `yaw` increases
- Level the robot on a flat table and call `imu.tare_level()`.

---

## 5. Progressive Stand & Trot Bring-Up Protocol

Never jump straight to full gains on the floor. Follow this exact 5-stage bring-up with a **spotter holding a loose overhead safety tether** (paracord loop under the chassis center) and one hand hovering over the E-stop:

1. **Stage 1 — Air Test on Stand (Low Gains)**:
   - Temporarily start with half gains (`DEFAULT_KP = (16, 18, 18)`, `DEFAULT_KD = (0.7, 0.8, 0.8)`).
   - Launch `python -m quadruped.teleop --port /dev/ttyACM0 --no-imu`.
   - Press `1` (Sit) → `e` (Arm). Confirm all 4 legs smoothly move to sit pose without oscillations.
   - Press `2` (Stand) → confirm all 4 legs extend smoothly in sync.
   - Press `3` (Trot) → verify diagonal pairing (`FL+RR` lift together, then `FR+RL` lift together) with clean smooth cycloid/Bézier foot arcs. Press `1` → `e` to disarm.
2. **Stage 2 — First Ground Stand (Soft Mat / Carpet)**:
   - Place robot on a high-traction rubber gym mat or short carpet (avoid slippery hardwood for first tests).
   - Increase gains to nominal (`DEFAULT_KP = (32, 35, 35)`, `DEFAULT_KD = (1.1, 1.2, 1.2)`).
   - Start in `SIT`, press `e` (Arm), then press `2` (Stand). Watch current draw (~4–8 A total standing) and verify body height settles near `0.30 m`.
   - Gently push down and sideways on the torso: it should feel springy and return smoothly without ringing.
3. **Stage 3 — IMU Leveling Test**:
   - Enable IMU leveling (`i` key in teleop, or omit `--no-imu`).
   - Lift one edge of the mat or place a 20 mm block under the front feet — confirm the torso smoothly levels itself. If it tilts *further* instead of leveling, check your IMU roll/pitch signs!
4. **Stage 4 — In-Place Trot (`vx = 0, vy = 0, wz = 0`)**:
   - From `STAND`, press `3` (Trot) with zero velocity command and loose safety tether.
   - Observe foot touchdown rhythm and chassis bounce. If the chassis pitches excessively, check battery CG balance (`x ≈ 0`) and adjust `stance_x_offset` in `software/quadruped/config.py` by `±0.010 m`.
5. **Stage 5 — Walking & Turning**:
   - Tap `w` once (`vx = +0.10 m/s`), then test `a/d` (strafe) and `j/l` (yaw).
   - Gradually step up speed toward `0.5–0.65 m/s` while monitoring motor and FOC driver temperatures every 2–3 minutes.

---

## 6. Pre-Flight & Maintenance Checklist

Before every walking session:
- [ ] **Battery**: 6S LiPo cell voltages balanced (`3.85–4.20 V/cell`, pack `≥ 22.8 V`).
- [ ] **E-Stop test**: Verify physical mushroom switch clicks cleanly and cuts motor power.
- [ ] **Mechanical**: Squeeze all 4 knee belts (no slack/fraying); check hip pinch bolts and foot pads for looseness.
- [ ] **Zero pose**: Set robot in crouched home pose before powering/arming.
- [ ] **Watchdog test**: Confirm killing the Pi 5 teleop script smoothly soft-damps the robot to the floor over 1.5 s instead of slamming hard.
