# 3D Print Settings & Mechanical Assembly Guide

Complete slicing parameters, heat-set insert counts, bearing press-fit notes, and Phase 1 vs. Full 12-DOF build filament budgets for **Jaden's Lean DIY QDD 12-DOF Quadruped Robot**.

All 13 exported meshes in `cad/stl/` (and B-Rep CAD files in `cad/step/`) are verified watertight, single-body, and manifold via `python cad/verify_meshes.py`.

---

## 1. Complete Slicing Table (All 13 Parts)

> **Baseline printer setup:** 0.4 mm hardened steel nozzle (required for CF filaments), Arachne perimeter generator enabled (crucial for crisp `m = 0.7 mm` involute gear tips), outer-wall-first (`Outer/Inner`) for gear & bearing dimensional accuracy, gyroid infill for isotropic strength.

| Part STL | Ph 1 Qty | Full Qty | BBox (mm) | Est. Mass (ea) | Material | Layer (mm) | Walls | Infill | Supports | Print Orientation |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :--- | :--- |
| `qdd_sun_gear.stl` | 3 | 12 | 28.0 × 28.0 × 12.5 | 2.0 g | PA6-CF / PETG-CF | **0.12** | 5 | 100% | None | Flat on Ø28 mm flange (`Z=0`), teeth pointing up |
| `qdd_planet_gear.stl` | 9 | 36 | 30.5 × 30.4 × 10.0 | 5.0 g | PA6-CF / PETG-CF | **0.12** | 5 | 100% | None | Flat on gear face (`Z=0`) |
| `qdd_ring_housing.stl` | 3 | 12 | 84.0 × 84.0 × 42.0 | 112.3 g | PETG-CF / PA6-CF | **0.16** | 5 | 40% Gyroid | None | Flat on rear motor-plate face (`Z=0`), 6808 bearing seat facing up |
| `qdd_planet_carrier.stl` | 3 | 12 | 47.4 × 47.4 × 23.5 | 19.7 g | PA6-CF / PETG-CF | **0.16** | 6 | 100% | None | Flat on output hub face (`Z=0`), 3 planet posts pointing up |
| `qdd_motor_backplate.stl` | 3 | 12 | 84.0 × 84.0 × 6.9 | 22.7 g | PETG-CF | 0.20 | 4 | 35% Gyroid | None | Flat on rear XDrive face (`Z=0`), centering spigot facing up |
| `hip_abad_bracket.stl` | 1 | 4 | 97.5 × 87.0 × 75.0 | 58.8 g | PETG-CF | 0.20 | 5 | 40% Gyroid | None | Flat on Ø87 mm Hip Pitch flange (`Z=0`), gussets rising up |
| `hip_pitch_yoke.stl` | 1 | 4 | 73.0 × 48.0 × 41.8 | 44.3 g | PETG-CF | 0.20 | 5 | 45% Gyroid | Tree (buildplate only, under upper clevis ear) | Flat on Ø46 mm carrier neck (`Z=0`) |
| `thigh_link_210mm.stl` | 1 | 4 | 268.5 × 87.0 × 22.0 | 118.1 g | PETG-CF | 0.20 | 5 | 35% Gyroid | None | Flat on `Z=0` face (*place at 45° diagonal on 235–256 mm beds*) |
| `shin_link_210mm.stl` | 1 | 4 | 234.0 × 48.0 × 22.5 | 72.6 g | PETG-CF | 0.20 | 5 | 35% Gyroid | None | Flat on `Z=0` strut face, Ø46 mm knee neck pointing up (*45° diagonal on 220–235 mm beds*) |
| `foot_pad_tpu.stl` | 1 | 4 | 36.0 × 35.8 × 40.0 | 15.8 g | **TPU 95A** | 0.20 | 4 | 25% Gyroid | None | Flat on ankle collar (`Z=0`), spherical dome facing up |
| `chassis_tube_clamp.stl` | 0 | 4\* | 87.0 × 121.0 × 38.0 | 56.1 g | PETG-CF | 0.20 | 5 | 40% Gyroid | None | Flat on Ø87 mm Ab/Ad flange (`Z=0`); **\*print 2 normal + 2 X-mirrored** |
| `electronics_battery_tray.stl` | 0 | 1 | 200.0 × 156.0 × 56.0 | 281.8 g | PETG | 0.24 | 4 | 25% Gyroid | None | Upright on battery floor (`Z=0`), 45° wings self-supporting |
| `phase1_test_bench_stand.stl` | 1 | 0 | 132.0 × 206.0 × 92.0 | 414.3 g | PETG / PLA+ | 0.24 | 5 | 35% Gyroid | None | Flat on side (`Z=0` = gusset side face) for continuous cantilever grain |

> **Bed-size note for `thigh_link_210mm.stl` (268.5 mm long):** Fits straight on ≥280 mm beds and comfortably at 45° diagonal on 256×256 mm (Bambu X1C/P1S/A1) and 235×235 mm (Ender-3) beds (`(268.5 + 44)/√2 ≈ 221 mm`).

---

## 2. Estimated Filament Budget (Phase 1 vs. Full 12-DOF Robot)

Values calculated directly from exact B-Rep solid volumes in `cad/verify_meshes.py` (add ~10–15% for purge/brims/calibration test prints):

### Phase 1 — Single 3-DOF Leg + Desk Test Bench Stand (**1.24 kg** total)
- **PA6-CF / PETG-CF** (3× sun, 9× planet, 3× carrier): **~110 g**
- **PETG-CF / PA6-CF** (3× ring housings): **~337 g**
- **PETG-CF** (3× backplates, 1× Ab/Ad bracket, 1× pitch yoke, 1× thigh, 1× shin): **~362 g**
- **TPU 95A** (1× foot pad): **~16 g**
- **PETG / PLA+** (1× desk-clamp test stand): **~414 g**
- **Phase 1 shopping list:** 1× 1 kg spool PETG-CF (or 0.5 kg PA6-CF + 1 kg PETG-CF), 1× 1 kg PETG/PLA+ (test stand + tray), 1× 0.25 kg TPU 95A.

### Full 12-DOF Quadruped — 4 Legs + Chassis (excl. test stand) (**3.80 kg** total)
- **PA6-CF / PETG-CF** (12× sun, 36× planet, 12× carrier): **~439 g**
- **PETG-CF / PA6-CF** (12× ring housings): **~1,348 g**
- **PETG-CF** (12× backplates, 4× Ab/Ad brackets, 4× yokes, 4× thighs, 4× shins, 4× tube clamps): **~1,672 g**
- **PETG** (1× electronics & battery tray): **~282 g**
- **TPU 95A** (4× foot pads): **~63 g**
- **Full robot shopping list:** 1× 1 kg PA6-CF (gears + carriers), 3–4× 1 kg PETG-CF (housings + legs + clamps), 1× 1 kg PETG, 1× 0.25 kg TPU 95A.

---

## 3. Heat-Set Brass Insert Schedule & Installation Tips

All structural threaded joints use **standard M3 × 5.7 mm (OD 4.6–5.0 mm) heat-set brass inserts** (`Ø4.2 mm` printed pilot holes, `6.2–7.2 mm` deep). Raspberry Pi 5 standoffs use **M2.5 × 4.0 mm** inserts (`Ø3.6 mm` pilot holes).

| Part | Insert Spec | Qty / Part | Phase 1 Total | Full Robot Total | Locations |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `qdd_ring_housing` | M3 × 5.7 mm | 15 | 45 | 180 | 6× rear (backplate), 6× front (chassis/bracket), 3× front bearing retainer (Ø58.5 PCD) |
| `qdd_planet_carrier` | M3 × 5.7 mm | 6 | 18 | 72 | 6× output face on Ø30.0 mm PCD |
| `qdd_motor_backplate` | M3 × 4.0 mm | 4 | 12 | 48 | 4× rear MKS XDrive Mini pattern (55 × 50 mm) |
| `hip_pitch_yoke` | M3 × 5.7 mm | 4 | 4 | 16 | 4× lower clevis ear (clamping thigh tongue) |
| `chassis_tube_clamp` | M3 × 5.7 mm | 2 | 0 | 8 | 2× split-clamp pinch ear |
| `electronics_battery_tray` | M3 × 5.7 mm | 16 | 0 | 16 | 4× PDB (45 × 45 mm) + 12× CF tube strap bosses |
| `electronics_battery_tray` | M2.5 × 4.0 mm | 4 | 0 | 4 | 4× Raspberry Pi 5 standoffs (58 × 49 mm) |
| `phase1_test_bench_stand` | M3 × 5.7 mm | 10 | 10 | 0 | 6× Ab/Ad flange (Ø76.5 PCD) + 4× XDrive test deck |
| **Total M3 Inserts** | **M3** | — | **89** | **340** | Order a 400-pc pack of M3×5.7 mm (+ 50-pc M3×4 mm for backplates) |
| **Total M2.5 Inserts** | **M2.5** | — | **0** | **4** | Order a 10-pc+ pack of M2.5×4 mm |

### Heat-Set Insert Installation Tips
1. **Soldering iron temp:** Set to **235 °C for PETG / PETG-CF** or **275–285 °C for PA6-CF**. Use a dedicated brass heat-set tip so the flange never scorches the surrounding boss.
2. **Perpendicularity:** Let the iron's own weight push the insert 90% of the way in, then immediately press the hot part flat against a cold aluminum plate / steel ruler for 3 seconds to seat the insert **dead flush** (critical on `qdd_ring_housing` and `qdd_planet_carrier` mating faces!).
3. **Clear the threads:** Keep a spare M3×10 screw handy to chase any tiny plastic curl out of blind holes before bolting mating hardware.

---

## 4. Bearing Press-Fit & Gear Meshing Tips

### Bearing Specifications & Designed Clearances
- **Main Output Bearing (`6808-2RS`, 40 × 52 × 7 mm)** — 1 per actuator (3 for Phase 1, 12 for Full Robot):
  - Housing outer seat bore: **Ø52.15 mm** (`+0.15 mm` FDM diametral compensation).
  - Carrier inner journal OD: **Ø39.85 mm** (`-0.15 mm` FDM diametral compensation).
  - **Press-fit check:** The bearing should push in firmly by hand/arbor press without cracking the housing. If your printer runs tight/loose, adjust slicer **XY Hole Compensation** (`±0.05 mm` steps) using a 5-mm-tall slice test of the top of `qdd_ring_housing` and bottom of `qdd_planet_carrier` before printing all 12!
  - **Axial retention:** Press the `6808-2RS` firmly down against the internal Ø48.6 mm shoulder, then install 3× M3×6 screws with wide M3 washers (`Ø9 mm` fender washers) into the Ø58.5 mm PCD inserts on the front face of `qdd_ring_housing` so the washers overlap the bearing outer race by ~1.5 mm.
- **Planet Bearings (`688-2RS`, 8 × 16 × 5 mm)** — 2 stacked per planet gear = 6 per actuator (18 for Phase 1, 72 for Full Robot):
  - Planet gear bore: **Ø16.15 mm** × 10.0 mm wide (holds two stacked `688-2RS` bearings flush!).
  - Carrier planet posts: **Ø7.88 mm** at exact orbit radius `R = 18.90 mm`, with a coaxial **Ø2.9 mm** core hole — drive an **M3 × 16 mm steel screw** down the center of each printed planet post to reinforce shear strength against impact loads!

### 9:1 Involute Gear Print & Break-In Procedure
- **Exact math:** `Z_sun = 12, Z_planet = 42, Z_ring = 96`, `m = 0.7 mm`, `α = 20°`, profile shifts `x_sun = +0.15, x_planet = -0.15, x_ring = -0.15`, `0.18 mm` print backlash, `>0.32 mm` radial tip-to-root clearance.
- **Elephant's foot:** Enable **0.15–0.20 mm Elephant Foot Compensation** in your slicer for `qdd_sun_gear`, `qdd_planet_gear`, and `qdd_ring_housing` so first-layer squish never binds the involute flanks.
- **Seam placement:** Set Z-seam to **Aligned / Nearest (Not Random)** or **Scarf Joint** and trim any tiny stringing blobs on the ring gear inner teeth with a brass wire brush.
- **Lubrication & break-in:** Apply a light coat of **PTFE dry lube or synthetic silicone/Super Lube grease** (never petroleum lithium grease on nylon/PETG!). Spin the assembled actuator at 100–200 RPM with a drill or low-current open-loop FOC spin for 2 minutes in each direction until backdrive resistance drops to silky-smooth QDD transparency.

---

## 5. QDD Actuator Assembly Order (Zero Captured Parts)

1. Install all brass heat-set inserts into `qdd_ring_housing` (15×), `qdd_planet_carrier` (6×), and `qdd_motor_backplate` (4×).
2. Drive 3× M3×16 steel reinforcement screws into the coaxial cores of `qdd_planet_carrier`'s 3 planet posts (from the post tip side, leaving screw heads flush or slightly proud by <1 mm inside the 1.0 mm clearance pocket).
3. Press 2× `688-2RS` bearings into each of the 3 `qdd_planet_gear`s (6 bearings total per actuator).
4. Slide `qdd_planet_carrier` into `qdd_ring_housing` **from the rear (motor side)** until its Ø47.4 mm web stops inside the housing.
5. Press the `6808-2RS` bearing **from the front** simultaneously into the Ø52.15 mm housing seat and onto the Ø39.85 mm carrier hub. Lock the outer race with 3× M3×6 screws + M3 washers on the Ø58.5 mm PCD.
6. Flip housing over (rear facing up) and drop the 3× bearing-equipped `qdd_planet_gear`s onto the 3 carrier posts, meshing them cleanly into the 96T internal ring teeth (all 3 drop in simultaneously because `(12+96)/3 = 36` integer symmetry).
7. Bolt `qdd_sun_gear` to the front rotor face of the **5008 BLDC** using 4× M3×6 screws (Ø19 mm or Ø16 mm PCD — use Loctite 243).
8. Bolt the **5008 BLDC** stator rear to `qdd_motor_backplate` using 4× M3×8 SHCS (Ø25 mm or Ø30 mm PCD) and glue the diametrically magnetized encoder magnet onto the rear rotor shaft (accessible through the Ø16 mm center window).
9. Route the 3 motor phase wires through the bottom wire slot, insert the motor + sun gear assembly into the rear of `qdd_ring_housing` (gently twisting the rotor to mesh the 12T sun with the 3 planets), and fasten 6× M3×12 SHCS around the Ø76.5 mm perimeter.
10. Mount the **MKS XDrive Mini** to the 4× M3 rear inserts on `qdd_motor_backplate` using 4× M3×6 nylon/aluminum standoffs so the onboard magnetic encoder IC sits ~1.5–2.0 mm over the rotor magnet.

---

## 6. Phase 1 Desk-Clamp Test Stand Setup

- Slide `phase1_test_bench_stand.stl` onto any workbench edge **10–45 mm thick**.
- Drop 2× **M8 hex nuts** into the recessed hex pockets on the lower jaw and tighten 2× **M8 × 60 mm bolts** (with a small scrap wood/TPU pad on the bolt tip to protect your desk) until rock-solid — or bolt permanently through the 2× M6 upper deck holes.
- Bolt the Phase 1 **Ab/Ad QDD actuator** directly to the cantilevered front flange (6× M3×12 SHCS on Ø76.5 mm PCD).
- Assemble `hip_abad_bracket` → **Hip Pitch QDD** → `hip_pitch_yoke` → `thigh_link_210mm` → **Knee QDD** → `shin_link_210mm` → `foot_pad_tpu` (secured with 1× M3×22 cross-bolt + locknut).
- The entire 3-DOF leg hangs completely free past the desk edge for safe PID tuning, gravity compensation, and single-leg virtual-spring impedance tests!
