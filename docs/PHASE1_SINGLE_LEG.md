# Phase 1: Single-Leg Build & Bench Bring-Up Guide

Before purchasing parts for all 12 actuators (~$1,200–$1,600 total), build and validate **one complete Front-Left (FL) 3-DOF leg (Nodes 0, 1, 2)** plus the Teensy 4.1 + 1× SN65HVD230 CAN bench rig (~$300–$380). Passing Phase 1 proves your 3D-printed planetary tolerances, motor winding/KV, FOC tuning, knee belt transmission, and thermal headroom before scaling ×4.

---

## 1. 5008 BLDC Motor Rewinding (Optional — Target ~130–170 KV)

Most inexpensive 5008 drone motors ship around `335 KV` or `340 KV` (too fast / too low torque constant `Kt` for a 24V 9:1 QDD). You have two paths:
- **Path A (Recommended for speed)**: Buy pre-wound **150–170 KV** 5008/5010 motors (`Kt ≈ 0.049–0.055 Nm/A`). Skip directly to Step 2.
- **Path B (Lowest cost / custom KV)**: Rewind surplus 335 KV 5008 stators (12N14P, 12 stator teeth, 14 rotor poles) to ~150 KV using **0.50 mm (24 AWG) Class-H (200°C) enameled copper wire**.

### Rewinding Procedure (12N14P, dLRK Pattern)
1. **Disassemble & strip**: Remove the rotor C-clip/retaining screw, pull the bell straight off (watch your fingers — strong N52 magnets), and carefully unwind the factory copper while counting original turns per tooth (`N_orig`).
2. **Calculate target turns**:
   $$N_{\text{new}} \approx N_{\text{orig}} \times \frac{\text{KV}_{\text{orig}}}{\text{KV}_{\text{target}}}$$
   For example, going from 335 KV to ~150 KV roughly doubles turns per tooth (typically ~20–24 turns of 0.50 mm single-strand wire per tooth depending on slot fill). Keep the stator insulator slot liners intact!
3. **Wind in standard 12N14P `AabBCcAabBCc` pattern** (uppercase = clockwise, lowercase = counter-clockwise looking radially inward toward the stator hub):
   - **Phase A**: Tooth 1 (`CW`), Tooth 2 (`CCW`), cross over, Tooth 7 (`CCW`), Tooth 8 (`CW`)
   - **Phase B**: Tooth 3 (`CCW`), Tooth 4 (`CW`), cross over, Tooth 9 (`CW`), Tooth 10 (`CCW`)
   - **Phase C**: Tooth 5 (`CW`), Tooth 6 (`CCW`), cross over, Tooth 11 (`CCW`), Tooth 12 (`CW`)
   - Keep coils tight against the slot bottom and count turns identically on every tooth.
4. **Terminate in Star (Wye / Y)**:
   - Scrape/burn enamel cleanly off the 3 finish leads (`A_end`, `B_end`, `C_end`), twist and solder them together as the star neutral point, and insulate with Kapton tape + heat shrink.
   - Terminate `A_start`, `B_start`, `C_start` to 16–18 AWG silicone phase leads.
5. **Mandatory Electrical Verification BEFORE Reassembly**:
   - **Stator short check**: Multimeter continuity between any phase lead and the bare aluminum stator core must be **OPEN (`OL`, > 10 MΩ)**. Even a tiny nicked enamel short will destroy an MKS XDrive Mini!
   - **Phase resistance balance**: Measure `R_AB`, `R_BC`, `R_CA` with a low-ohm meter (or 1 A constant-current drop test). All three must match within **±3%** (typically ~0.25–0.45 Ω phase-to-phase for ~150 KV 5008).
   - **KV check**: Reinstall rotor, spin shaft with a hand drill while measuring peak-to-peak AC voltage across `A–B` on an oscilloscope or AC voltmeter at known RPM (`KV = RPM / V_rms_LL`).
   - **Secure windings**: Brush high-temp thin epoxy or motor varnish onto end-turns and cure thoroughly so wires cannot vibrate and abrade insulation.

---

## 2. 9:1 Planetary QDD Actuator Assembly (Build 3 Units for Phase 1)

### Print Settings (Critical for Gearbox Life)
- **Material**: `PETG-CF`, `PA6-CF` (Nylon-CF), or `ASA` for structural housings, carriers, and ring gear. `POM` / `PA12` / `PA6-CF` for sun and planet gears (or hardened Module 0.8/1.0 steel gears if using the hybrid metal gearset).
- **Perimeters / Infill**: 5 walls, 40–50% gyroid infill, 0.16 mm layer height for gear teeth, **dry filament** (`< 15% RH`).
- **Dimensional calibration**: Print a 20 mm bearing test block first so bearing pockets achieve a snug light press fit (`0.00 to -0.05 mm` interference).

### Step-by-Step Actuator Build
1. **Heat-set brass inserts**:
   - Set soldering iron to `235°C` (PETG-CF/ASA) or `265°C` (PA-CF).
   - Press M3×4 mm and M3×5 mm knurled brass inserts straight down until flush with the housing face; avoid melting excess plastic into the bottom bore. Let cool 30 seconds before threading screws.
2. **Bearing press-fits**:
   - Clean bearing outer races with isopropyl alcohol.
   - Press the main output cross-roller / thin-section bearing (e.g., `6808-2RS` / `6810-2RS`) and planet carrier bearings squarely using a bench vise with flat parallel jaws (never press through the inner race when seating an outer race!).
   - If a bearing pocket is slightly loose by ~0.05 mm, apply a thin coat of **Loctite 609** retaining compound on the outer race only — keep away from the bearing seals.
3. **Sun gear & diametrically magnetized encoder magnet**:
   - Bond or press the sun gear onto the 5008 rotor adapter shaft with **Loctite 648** (allow 24 h cure or use activator) and verify runout `< 0.1 mm`.
   - Glue the **6×2.5 mm diametrically magnetized N35/N52 magnet** (must be *diametrically* magnetized, NOT axial!) squarely into the rear motor shaft magnet holder.
   - Verify concentricity (`≤ 0.2 mm` radial offset) and axial air gap (**1.0–1.5 mm**) to the MKS XDrive Mini magnetic encoder chip when the driver standoffs are installed.
4. **Planet assembly & lubrication**:
   - Assemble the 3 or 4 planet gears onto the carrier pins with needle/ball bearings and thin shim washers so gears do not rub against the carrier cheeks.
   - Coat gear teeth lightly with **PTFE synthetic grease** (Super Lube 21030 or Mobilgrease 28) — do not overpack (excess grease adds viscous drag and hurts QDD backdrivability).
5. **Backdrivability sanity check**:
   - Close the actuator housing and tighten all M3 housing bolts in a star pattern to ~0.8 Nm (blue Loctite 243 on metal-to-metal threads).
   - Rotate the output flange by hand (with motor phase wires disconnected): it should spin smoothly through 360° with **zero binding spots** and low backdrive torque (~0.15–0.30 Nm). If any tight spot exists, lap the printed gears lightly with toothpaste/grit-free grease or check ring-gear eccentricity before powering up.

---

## 3. MKS XDrive Mini FOC Calibration (Per Actuator)

Configure each of the 3 Phase 1 actuators **individually over USB-C** (with 24V bench PSU set to `24.0 V, 5.0 A` limit and output flange **free to spin**):

1. Connect via `odrivetool` (or MKS XDrive configurator) and set base motor/encoder parameters:
   ```python
   # Motor parameters (5008 12N14P ~150 KV)
   odrv0.axis0.motor.config.pole_pairs = 7
   odrv0.axis0.motor.config.current_lim = 25.0
   odrv0.axis0.motor.config.calibration_current = 8.0
   odrv0.axis0.motor.config.resistance_calib_max_voltage = 4.0
   odrv0.axis0.motor.config.torque_constant = 0.055  # 8.27 / 150 KV

   # Limits & safety
   odrv0.axis0.controller.config.vel_limit = 35.0    # turns/s
   odrv0.config.dc_bus_undervoltage_trip_level = 19.0
   odrv0.config.dc_bus_overvoltage_trip_level = 28.0

   # CANSimple bus setup (1 Mbps)
   odrv0.can.config.baud_rate = 1000000
   odrv0.axis0.config.can.node_id = 0                # Set 0 (FL_ABD), 1 (FL_HIP), 2 (FL_KNEE)
   odrv0.axis0.config.can.heartbeat_rate_ms = 10     # 100 Hz heartbeat
   odrv0.axis0.config.can.encoder_rate_ms = 2        # 500 Hz cyclic encoder feedback
   odrv0.axis0.config.can.iq_rate_ms = 10            # 100 Hz torque current feedback
   ```
2. Run motor + encoder offset calibration:
   ```python
   odrv0.axis0.requested_state = 3  # FULL_CALIBRATION_SEQUENCE
   # Motor will beep, rotate slowly in both directions, and return to IDLE (state 1).
   dump_errors(odrv0)               # Must show zero errors!
   ```
3. Mark pre-calibrated and save to flash so the robot does NOT need to spin its legs at boot:
   ```python
   odrv0.axis0.motor.config.pre_calibrated = True
   odrv0.axis0.encoder.config.pre_calibrated = True
   odrv0.save_configuration()
   ```
4. Label each actuator boldly with tape (`0: FL_ABD`, `1: FL_HIP`, `2: FL_KNEE`) and disable the 120 Ω CAN termination jumper on Nodes 0 and 1 (keep a 120 Ω terminator on Node 2 for the Phase 1 bench rig!).

---

## 4. Single-Actuator Bench Test (`SINGLE_ACTUATOR_TEST`)

Before bolting the actuators into the leg frame, test Node 0 alone through the Teensy 4.1:
1. Wire Teensy 4.1 (`Pin 22/23`) → SN65HVD230 → Actuator `Node 0` (`CANH/CANL/GND`, 60 Ω verified power-off). Wire a temporary NC jumper or E-stop switch between Teensy `Pin 2` and `GND`.
2. Flash the single-actuator test mode from `firmware/`:
   ```bash
   pio run -e single_actuator_test -t upload
   pio device monitor -b 115200
   ```
3. Power Node 0 from a 24V bench PSU (`5 A` current limit).
4. In the serial monitor:
   - Press `z` to zero the current angle.
   - Press `e` to arm and run the `±0.5 rad @ 0.5 Hz` compliant sine wave.
   - Gently resist the output flange by hand — you should feel smooth spring-like compliance (`kp = 12 Nm/rad`, `kd = 0.6 Nm·s/rad`) with zero cogging or CAN dropouts.
   - Open the Pin 2 E-stop jumper → verify motor drops immediately to limp (`state=4`, LED rapid strobe).
   - Press `s` to disarm cleanly. Repeat quickly for Nodes 1 and 2 (temporarily changing `node_id` or testing in Step 6).

---

## 5. Knee Belt Transmission & Single-Leg Mechanical Assembly

1. **Mount Abduction (Node 0) to Bench Test Jig**: Clamp the Front-Left hip bracket solidly to a heavy workbench edge with at least 450 mm vertical clearance below the hip pivot.
2. **Mount Hip Pitch (Node 1) & Knee Pitch (Node 2) Coaxially / Side-by-Side**:
   - Bolting the knee actuator at the hip keeps the thigh/shin inertia ultra-low (`L_THIGH = 210 mm`, `L_SHIN = 210 mm`).
   - Install the 1:1 drive pulley on the Node 2 output flange and the matching driven pulley on the knee joint pivot (`HTD3M` 9 mm wide fiberglass-reinforced neoprene belt).
3. **Belt Tensioning**:
   - Slip the closed-loop belt over both pulleys and adjust the eccentric tensioner / slotted idler bearing until mid-span deflection is **1.5–2.0 mm under ~10 N (1 kg) finger push**.
   - Too loose → belt tooth skip under jump/trot impacts. Too tight → excessive radial bearing load and high knee friction.
   - Lock tensioner bolts with blue Loctite 243 and verify smooth manual sweep across the entire knee range (`-2.65 rad` tucked to `-0.45 rad` extended).
4. **Foot Pad**: Press/glue a spherical rubber foot pad (e.g., 25–30 mm Shore 60A lacrosse/squash/furniture hemisphere) onto the shin tip so `L_SHIN` from knee pivot to ground contact center is **`210 mm ± 1 mm`**.
5. **Harness Routing**: Leave a smooth, twist-free service loop across the abduction pivot for Node 1 & Node 2 XT30 + CAN wires. Zip-tie strain reliefs on both sides of the hinge.

---

## 6. Phase 1 Single-Leg Bring-Up (`PHASE1_SINGLE_LEG`)

1. Connect all 3 FL actuators (`Nodes 0, 1, 2`) on CAN1 in a daisy chain (120 Ω at Teensy + 120 Ω at Node 2 → `60 Ω` power-off check).
2. Flash the Phase 1 single-leg firmware:
   ```bash
   pio run -e phase1_single_leg -t upload
   pio device monitor -b 115200
   ```
3. Power up at `24.0 V, 8 A` current limit. Verify serial telemetry shows `active=0x007` (all 3 FL nodes online) and `vbus=24.0V`.
4. **Zeroing**: Hold the leg in the calibration reference pose (`abd = 0.0 rad`, `hip = +0.70 rad` thigh tilted 40° back, `knee = -1.40 rad` shin tilted 40° forward so the foot sits straight below the hip at `z = -0.321 m`) and press `z`.
5. **Verify Joint Directions**:
   - Move each joint slightly by hand while disarmed and watch `q=[q0, q1, q2]` in the serial monitor:
     - Swinging leg **left (outward for FL)** must **increase `q0`** (`+`).
     - Swinging thigh **backward (`-X`)** must **increase `q1`** (`+`).
     - Tucking shin **closer to thigh (more bent)** must make **`q2` more negative** (`-`).
   - If any axis is inverted, flip its `dir` sign (`+1.0f` ↔ `-1.0f`) in `firmware/include/config.h` and re-upload.
6. **Run Squat Cycle & Thermal Soak**:
   - Press `e` to arm and execute the smooth `0.4 Hz` squat trajectory.
   - Let the leg run for **5 minutes** while lightly loading the foot upward by hand (~15–20 N, simulating 1/4 robot weight).
   - Check temperatures with an IR thermometer: 5008 motor stator `< 60°C`, MKS XDrive Mini MOSFETs `< 65°C`, planetary housing `< 45°C`.

---

## 7. Phase 1 Go / No-Go Gate

Do **not** order the remaining 9 actuators until every item below passes cleanly:
- [ ] All 3 actuators show zero CAN drops and zero ODrive errors over a 5-minute run.
- [ ] Knee belt shows zero tooth slip under a 25 N upward foot push.
- [ ] Leg tracks smooth squat with `< 3 mm` backlash at the foot tip.
- [ ] Peak thermal soak remains `< 65°C` on motors and drivers.
- [ ] Hardware E-stop immediately triggers limp mode in `< 10 ms`.
