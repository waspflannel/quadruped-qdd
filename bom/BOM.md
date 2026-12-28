# Bill of Materials — Lean DIY QDD 12-DOF Quadruped Robot

Complete, verified, ready-to-buy Bill of Materials for Jaden's **Lean DIY QDD 12-DOF Quadruped Robot**, aligned 1:1 with the mechanical CAD parameters (`cad/src/params.py`), Teensy 4.1 dual-CAN firmware (`firmware/include/config.h`), and power/wiring architecture (`electronics/WIRING.md`).

> **Scope & Pricing Basis:** All prices are **USD, parts only (before shipping, tax, and import duties)**, verified against live vendor listings. Machine-readable shopping lists are available in [`bom/bom.csv`](bom.csv) (Full 12-DOF) and [`bom/phase1-single-leg.csv`](phase1-single-leg.csv) (Phase 1 Single-Leg Test Bench).

---

## 1. Budget Summary

| Category | Full 12-DOF (USD) | Phase 1 Single-Leg (USD) | Phase 2 Upgrade Delta (USD) | Share of Full |
| :--- | ---: | ---: | ---: | ---: |
| **Actuators & Gearbox** | $853.71 | $223.90 | $629.81 | 56.3% |
| **Mechanical & Structure** | $185.77 | $50.07 | $135.70 | 12.3% |
| **Compute & Sensing** | $249.32 | $36.49 | $212.83 | 16.4% |
| **Power, Safety & Wiring** | $227.13 | $136.24 | $90.89 | 15.0% |
| **GRAND TOTAL** | **$1,515.93** | **$446.70** | **$1,069.23** | **100.0%** |

- **Full 12-DOF Target ($1,200–$1,600):** **$1,515.93** (within target even after late-2026 Raspberry Pi 5 RAM market pricing at $110.00).
- **Phase 1 Single-Leg Target ($350–$450):** **$446.70** — **100% of Phase 1 hardware is reused** in the full 12-DOF robot (`qty_phase1 <= qty_full` on every line item; zero throwaway parts).

---

## 2. Full 12-DOF Bill of Materials

### 2.1 Actuators & 9:1 Planetary Gearbox (`$853.71` Full | `$223.90` Phase 1)

| Item | Specification | Qty Full | Qty P1 | Unit (USD) | Full (USD) | P1 (USD) | Vendor & Live Link | Notes |
| :--- | :--- | :---: | :---: | ---: | ---: | ---: | :--- | :--- |
| **5008 335KV Pancake BLDC Motor** | 12N14P stator, 335KV stock, 4 mm shaft, 25/30 mm M3 mount | 12 | 3 | $21.00 | $252.00 | $63.00 | [AliExpress](https://www.aliexpress.com/w/wholesale-5008-335kv-brushless-motor.html) | Rewind w/ 24 AWG wire to ~90 KV (or ~150 KV); see Section 4 & RobotDigg $29 direct backup below |
| **MKS XDrive Mini FOC Controller** | Single-axis ODrive v3.6 (STM32F405), 8–56 V, 1 Mbps CANSimple, onboard AS5047P + 6×2.5 mm diametric magnet | 12 | 3 | $40.99 | $491.88 | $122.97 | [Makerbase3D](https://makerbase3d.com/product/makerbase-xdrive-mini-high-precision-brushless-servo-motor-controller-based-on-odrive3-6-with-as5047p-on-board/) | Includes diametric encoder magnet; remove 120 Ω CAN term on intermediate nodes (`0–4`, `6–10`) |
| **24 AWG Class-H 200°C Magnet Wire (8 oz)** | Remington `24H200P.5`, Heavy Build Polyamideimide, NEMA MW 35-C, ~395 ft/spool | 2 | 1 | $15.95 | $31.90 | $15.95 | [Remington Industries](https://www.remingtonindustries.com/magnet-wire-200c-24-awg-polyamideimide-8-spool-sizes/) | ~48 ft/motor (~580 ft total for 12 motors); 1 spool covers Phase 1 + spares, 2 spools (~790 ft) cover all 12 |
| **6808-2RS Main Output Bearings (4-Pack)** | 40×52×7 mm thin-section chrome steel (GCr15), double rubber sealed | 3 | 1 | $9.99 | $29.97 | $9.99 | [Amazon](https://www.amazon.com/dp/B0CRLGD5GL) | Select 4-pack option (1/actuator: 3 used + 1 spare in P1; 12 pcs Full); matches `BEARING_MAIN` |
| **688-2RS Planet Bearings (20-Pack)** | 8×16×5 mm chrome steel, double rubber sealed | 4 | 1 | $11.99 | $47.96 | $11.99 | [Amazon (HiPicco)](https://www.amazon.com/dp/B0CH2WXRX9) | **6/actuator** (2 stacked × 3 planets for `GEAR_FACE_WIDTH = 10 mm`): 18 used in P1 (20 pcs), 72 used Full (80 pcs) |
| **Category Subtotal** | | | | | **$853.71** | **$223.90** | | |

---

### 2.2 Mechanical, Chassis, Belts & Hardware (`$185.77` Full | `$50.07` Phase 1)

| Item | Specification | Qty Full | Qty P1 | Unit (USD) | Full (USD) | P1 (USD) | Vendor & Live Link | Notes |
| :--- | :--- | :---: | :---: | ---: | ---: | ---: | :--- | :--- |
| **3K Carbon Fiber Tube (16×14×500 mm)** | 16 mm OD × 14 mm ID × 500 mm matte mandrel-wound 3K twill | 2 | 0 | $9.25 | $18.50 | $0.00 | [Aloft Hobbies](https://alofthobbies.com/products/16-x-14-x-500mm-mw-carbon-tubing-matte-finish) | Cut **wet** to 460 mm (`CF_TUBE_LENGTH`) w/ respirator; seal ends w/ thin CA glue |
| **HTD 3M Timing Belt (`480-3M-09`)** | 480 mm pitch length, 160 teeth, 9 mm wide, fiberglass-reinforced neoprene | 4 | 1 | $4.10 | $16.40 | $4.10 | [MDS of Michigan](https://www.mdsofmi.com/product/3m-htd-timing-belt-480-3m-09/) | Exact 1:1 closed loop for 210 mm thigh + 20T pulleys (`2×210 + 20×3 = 480 mm`) |
| **HTD 3M 20T Aluminum Timing Pulley** | 20T HTD 3M profile, 10 mm tooth width (for 9 mm belt) | 8 | 2 | $2.00 | $16.00 | $4.00 | [RobotDigg](https://www.robotdigg.com/product/1090/20-tooth-HTD3M-pulley-for-9mm-wide-3M-belt) | 2/leg (drive on knee QDD output + driven on knee pivot); lock grub screws w/ Loctite 243 |
| **Elegoo PETG-CF Filament (1 kg)** | 1.75 mm Carbon-Fiber PETG (matte black) | 3 | 1 | $18.99 | $56.97 | $18.99 | [Elegoo US](https://us.elegoo.com/collections/buy-more-save-more-for-materials) | Hardened steel nozzle required; ~0.75 kg prints Phase 1 leg + desk clamp; ~2.7 kg full robot |
| **Elegoo TPU 95A Filament (1 kg)** | 1.75 mm Shore 95A flexible TPU | 1 | 0 | $17.99 | $17.99 | $0.00 | [Elegoo US](https://us.elegoo.com/products/elegoo-tpu-filament-1-75mm-colored-1kg) | Prints 4× 36 mm spherical feet (`FOOT_RADIUS = 18 mm`); drop-in alt: 4× Dunlop squash balls (~$15) |
| **M3 Socket Head Cap Screw Assortment** | Grade 12.9 alloy steel M3×6–M3×30 mm SHCS + nuts/washers (~400+ pcs) | 1 | 1 | $12.99 | $12.99 | $12.99 | [Amazon](https://www.amazon.com/dp/B0D1Y2S6D6) | Primary robot fastener (20+ M3 bolts/actuator + hip/chassis clamps) |
| **M3×5.7 mm Brass Heat-Set Inserts (100-Pk)** | Knurled brass heat-set inserts for 4.2 mm CAD pockets | 3 | 1 | $9.99 | $29.97 | $9.99 | [CNC Kitchen](https://cnckitchen.store/products/heat-set-insert-m3-x-5-7) | Matches `M3_INSERT_D = 4.2 mm` / `M3_INSERT_DEPTH = 6.2 mm` (~55 P1, ~220 Full) |
| **M2.5 Nylon Standoff & Screw Kit (380-pc)** | Black nylon M2.5 screws, nuts & hex standoffs (#3299) | 1 | 0 | $16.95 | $16.95 | $0.00 | [Adafruit](https://www.adafruit.com/product/3299) | Electrically isolates Raspberry Pi 5 (`58×49 mm` M2.5), Teensy 4.1, and BNO086 IMU |
| **Category Subtotal** | | | | | **$185.77** | **$50.07** | | |

---

### 2.3 Compute & Sensing (`$249.32` Full | `$36.49` Phase 1)

| Item | Specification | Qty Full | Qty P1 | Unit (USD) | Full (USD) | P1 (USD) | Vendor & Live Link | Notes |
| :--- | :--- | :---: | :---: | ---: | ---: | ---: | :--- | :--- |
| **Raspberry Pi 5 (4GB RAM)** | BCM2712 quad-core A76, 4 GB LPDDR4X, Wi-Fi, USB-A + I2C1 | 1 | 0 | $110.00 | $110.00 | $0.00 | [PiShop.us](https://www.pishop.us/product/raspberry-pi-5-4gb/) | High-level gait, IK, IMU & teleop; verified late-2026 authorized MSRP (also SparkFun/CanaKit/DigiKey) |
| **Official Raspberry Pi 5 Active Cooler** | Anodized aluminum heatsink + PWM blower (`SC1148`) | 1 | 0 | $12.95 | $12.95 | $0.00 | [PiShop.us](https://www.pishop.us/product/raspberry-pi-active-cooler-sc1148/) | Keeps Pi 5 cool under sustained 500 Hz control + telemetry logging |
| **Kingston Canvas Go! Plus 64GB microSDXC** | 64 GB UHS-I, U3, V30, A2 (`COM-16498`) | 1 | 0 | $19.95 | $19.95 | $0.00 | [SparkFun](https://www.sparkfun.com/products/16498) | Flash 64-bit Raspberry Pi OS Lite; A2 class recommended for responsive I/O |
| **Teensy 4.1 Development Board** | 600 MHz Cortex-M7, 3× CAN (`DEV-16771`) | 1 | 1 | $31.50 | $31.50 | $31.50 | [SparkFun](https://www.sparkfun.com/products/16771) | 500 Hz real-time dual-CAN bridge (`FlexCAN_T4`); powered via Pi 5 USB-A to Micro-USB |
| **Waveshare SN65HVD230 CAN Transceiver** | 3.3 V TI SN65HVD230 module w/ onboard 120 Ω resistor | 2 | 1 | $4.99 | $9.98 | $4.99 | [Waveshare](https://www.waveshare.com/sn65hvd230-can-board.htm) | **3.3 V ONLY** (never 5 V); 1× CAN1 (Pins 22/23) in P1; 2× (CAN1 Front + CAN2 Rear Pins 0/1) in Full |
| **SparkFun VR IMU Breakout — BNO086** | 9-DOF CEVA BNO086 hardware-fused IMU, Qwiic I2C (`SEN-22857`) | 1 | 0 | $34.95 | $34.95 | $0.00 | [SparkFun](https://www.sparkfun.com/products/22857) | 400 kHz I2C (`0x4A/0x4B`) to Pi 5 `I2C1`; [Adafruit BNO085 #4754 ($29.50)](https://www.adafruit.com/product/4754) is a 100% drop-in alt |
| **8BitDo Ultimate 2C Wireless Gamepad** | 2.4 GHz USB dongle + Bluetooth, Hall Effect sticks, 1000 Hz | 1 | 0 | $29.99 | $29.99 | $0.00 | [8BitDo Shop](https://shop.8bitdo.com/products/8bitdo-ultimate-2c-wireless-controller-pc) | Plug-and-play USB dongle on Pi 5 for `software/quadruped/teleop.py` |
| **Category Subtotal** | | | | | **$249.32** | **$36.49** | | |

---

### 2.4 Power, Safety & Wiring (`$227.13` Full | `$136.24` Phase 1)

| Item | Specification | Qty Full | Qty P1 | Unit (USD) | Full (USD) | P1 (USD) | Vendor & Live Link | Notes |
| :--- | :--- | :---: | :---: | ---: | ---: | ---: | :--- | :--- |
| **CNHL Black Series 5000mAh 6S 65C LiPo** | 22.2 V nom / 25.2 V max, 65C cont, XT90 plug | 1 | 1 | $57.99 | $57.99 | $57.99 | [ChinaHobbyLine](https://chinahobbyline.com/products/cnhl-black-series-5000mah-22-2v-6s-65c-lipo-battery-with-xt90-plug) | Fits `158×58×48 mm` CAD battery bay; safely absorbs regen spikes; see Section 6 for Kobalt 24 V trade study |
| **iSDT Q6 Nano 200W 1–6S Smart Charger** | 200 W 8 A 1–6S balance charger, XT60 DC input (10–30 V) | 1 | 1 | $29.99 | $29.99 | $29.99 | [GetFPV](https://www.getfpv.com/isdt-q6-nano-battgo-200w-8a-1-6s-smart-charger.html) | Pair w/ any 12–24 V bench PSU; alt: [SkyRC B6 Neo](https://www.getfpv.com/skyrc-b6-neo-200w-dc-usb-pd-dual-input-smart-charger.html) (~$39) adds 80 W USB-C PD input |
| **Hobbywing UBEC 5A Air (2S–8S)** | 6–36 V input, isolated 5.0 V / 5 A cont (15 A peak) switching BEC | 1 | 0 | $13.99 | $13.99 | $0.00 | [Hobbywing Direct](https://www.hobbywingdirect.com/products/ubec-5a-air-2s-8s) | Dedicated 5 V rail for Raspberry Pi 5; tap upstream of motor relay to keep telemetry alive on E-stop |
| **Adafruit USB Type-C Plug Breakout** | Male USB-C 5 V power plug breakout (`#5978`) | 1 | 0 | $2.95 | $2.95 | $0.00 | [Adafruit](https://www.adafruit.com/product/5978) | Solder 18 AWG UBEC output; verify `5.00–5.15 V` polarity before connecting Pi 5 |
| **MATEKSYS CANPDB (2S–12S PDB + Hub)** | 6–55 V high-current PDB + integrated JST-GH 4-pin CAN hub | 1 | 0 | $20.99 | $20.99 | $0.00 | [GetFPV](https://www.getfpv.com/mateksys-canpdb-w-4a-bec-jst-gh-splitter.html) | Star-wired 24 V motor distribution; solder bulk caps & TVS diode across `24V`/`GND` bus bars |
| **Panasonic 1000 µF 35 V Low-ESR Capacitor** | FC-Series low-ESR electrolytic bulk capacitor | 2 | 0 | $2.49 | $4.98 | $0.00 | [RaceDayQuads](https://racedayquads.com/products/fpvelite-panasonic-1000uf-35v-fc-series-low-esr-capacitor-for-esc-noise-reduction) | 2× across PDB `24V`/`GND` per `electronics/WIRING.md` to damp regen bus ripple |
| **Littelfuse SMBJ28A 28 V TVS Diode** | Unidirectional 28 V standoff / 45.4 V clamp 600 W TVS | 2 | 0 | $0.95 | $1.90 | $0.00 | [DigiKey](https://www.digikey.com/en/products/detail/littelfuse-inc/SMBJ28A/763665) | 1 soldered across PDB `24V`/`GND` (cathode band to `+24V`) + 1 spare |
| **Del City MAXI Inline Fuse Holder (8 AWG)** | Weather-resistant 20–60 A MAXI inline holder (`78517`) | 1 | 1 | $9.96 | $9.96 | $9.96 | [Del City](https://www.delcity.net/store/8-Ga-Weather-Resistant-MAXI%C2%AE-Inline-Fuse-Holder,-20-60-Amp/p_78517.h_321588) | Install right after battery `XT90-S`; accepts 30 A (Phase 1) and 60 A (Full) MAXI blades |
| **Littelfuse 60 A MAXI Blade Fuse** | 60 A 32 V automotive MAXI fuse (`78505` / `0299060`) | 1 | 0 | $2.50 | $2.50 | $0.00 | [Del City](https://www.delcity.net/store/MAXI-Fuses/p_78501) | Main full-robot fuse (handles 12-actuator peak trot surges without nuisance trips) |
| **Littelfuse 30 A MAXI Blade Fuse** | 30 A 32 V automotive MAXI fuse (`78502` / `0299030`) | 1 | 1 | $2.50 | $2.50 | $2.50 | [Del City](https://www.delcity.net/store/MAXI-Fuses/p_78501) | Protects 3-actuator Phase 1 rig; keep as diagnostic/bench fuse in full build |
| **DFRobot 22 mm Mushroom E-Stop Switch** | Latching twist-to-release red mushroom, 1NO+1NC 10 A/660 V (`RB-Dfr-527`) | 1 | 1 | $8.43 | $8.43 | $8.43 | [RobotShop](https://www.robotshop.com/products/emergency-stop-switch) | Phase 1: NC → Teensy `Pin 2` (`ESTOP_NC_LOGIC = true`); Full: cuts 24 V relay coil (add clip-on 2nd NC block for dual-channel sense) |
| **TE Connectivity 24 VDC 70 A SPST-NO Relay** | Heavy-duty 24 VDC coil, 70 A Maxi ISO relay (`1-1393304-1`) | 1 | 0 | $18.20 | $18.20 | $0.00 | [DigiKey](https://www.digikey.com/en/products/detail/te-connectivity-potter-brumfield-relays/1-1393304-1/257321) | High-current motor bus contactor switched by E-stop NC contact so 10 A switch never carries 60 A DC |
| **Amass Anti-Spark XT90-S Connector (2-Pair)** | 90 A anti-spark battery main disconnect (2 pairs) | 1 | 1 | $6.99 | $6.99 | $6.99 | [GetFPV](https://www.getfpv.com/amass-anti-spark-xt90-s-connector-2-pair.html) | Eliminates inrush spark into 12× FOC + 2000 µF PDB capacitors; mates directly w/ CNHL XT90 |
| **Amass XT60H Power Connectors (1 pc)** | 60 A shrouded connectors (order 1 male + 1 female) | 2 | 2 | $0.99 | $1.98 | $1.98 | [RaceDayQuads](https://www.racedayquads.com/products/xt60-connector-1pc-choose-your-version) | Charger DC input & bench PSU adapter lead |
| **GetFPV XT30 Power Connectors (5-Pair)** | 30 A per-FOC 24 V power disconnects | 3 | 1 | $2.99 | $8.97 | $2.99 | [GetFPV](https://www.getfpv.com/xt30-power-connectors-5-pair.html) | 1 pack (5 pairs) in Phase 1; 3 packs (15 pairs = 12 used + 3 spares) in Full for 1-by-1 smoke testing |
| **Silicone Wire Set (1 ft R + 1 ft B)** | Tinned copper silicone wire (`12 AWG`, `16 AWG`, `22 AWG`) | 12 | 3 | $1.49 | $17.88 | $4.47 | [RaceDayQuads](https://www.racedayquads.com/products/silicone-wire-1-ft-red-1-ft-black-choose-your-gauge) | Phase 1: 1×12 AWG + 1×16 AWG + 1×22 AWG; Full: 2×12 AWG + 7×16 AWG + 3×22 AWG |
| **Airbot DIY JST-GH / JST-SH Cable Set** | Pre-crimped JST-GH 4-pin (CAN) & JST-SH 4-pin (Qwiic IMU) silicone leads | 2 | 1 | $5.99 | $11.98 | $5.99 | [RaceDayQuads](https://www.racedayquads.com/products/airbot-diy-silicone-cable-set-jst-sh-jst-gh-molex-picoblade-choose-version-molex-jst-sh-jst-gh-hardware-29735220740209) | Builds daisy-chained CAN1/CAN2 cables (stub `< 50 mm`) + BNO086 I2C Qwiic lead |
| **Multi-Color Heat Shrink Tubing Pack** | 3/32″, 1/8″, 3/16″ polyolefin heat shrink (`#1649`) | 1 | 1 | $4.95 | $4.95 | $4.95 | [Adafruit](https://www.adafruit.com/product/1649) | Insulates motor star neutral points, XT30/XT90 solder cups, and CAN taps |
| **Category Subtotal** | | | | | **$227.13** | **$136.24** | | |

---

## 3. Phase 1 Single-Leg Test Bench (`$446.70` — 100% Reused)

Order [`bom/phase1-single-leg.csv`](phase1-single-leg.csv) first to validate **one complete Front-Left (FL) 3-DOF leg (`Nodes 0, 1, 2`)** before committing the remaining `$1,069.23` for Phase 2. Every single item transfers straight into the final 12-DOF robot:

- **3× 5008 335KV motors + 3× MKS XDrive Mini FOCs + 1× 8 oz 24 AWG magnet wire** (`$201.92`) — proves rewinding workflow, stator insulation test, and `odrivetool` CANSimple calibration.
- **Bearings, knee belt/pulleys, 1 kg PETG-CF filament, M3 screws & 100× M3 heat-set inserts** (`$72.05`) — validates 9:1 planetary print tolerances (`BEARING_MAIN`, dual-stacked `688-2RS` planets), gear backdrivability, and 1:1 `HTD3M-480-9` knee belt tension under 25 N foot loads.
- **Teensy 4.1 + 1× SN65HVD230 CAN transceiver** (`$36.49`) — runs `single_actuator_test` and `phase1_single_leg` firmware at 500 Hz / 1 Mbps CAN1.
- **6S 5000 mAh LiPo + iSDT Q6 Nano charger + 30 A inline fuse + 22 mm NC E-Stop + XT90-S/XT60/XT30 + silicone wire + JST-GH + heat shrink** (`$136.24`) — validates real battery-powered dynamic squatting, regenerative braking stability, and `< 10 ms` hardware E-stop on Teensy `Pin 2`.

*(Note: For the printed desk clamp `phase1_test_bench_stand` in `cad/src/params.py`, use any shop C-clamp or spare M8 bolt + nut on hand—no dedicated bench-only hardware is charged to the BOM.)*

---

## 4. 5008 BLDC Motor Rewinding Notes (335 KV → ~90 KV vs. ~150 KV)

Stock 5008 multirotor motors (`335 KV`, `12N14P`: 12 stator teeth, 14 rotor magnets / `7` pole pairs) spin too fast and have too low a torque constant ($K_t \approx 0.025\text{ Nm/A}$) for a 24 V 9:1 QDD quadruped—they would demand > 45 A phase current to reach 10 Nm joint torque. Rewinding with **24 AWG (0.51 mm) Class-H 200°C enameled copper wire** raises $K_t$ and cuts $I^2 R$ heat dramatically.

### Target KV Trade-Off & Turn Math

$$N_{\text{new}} \approx N_{\text{orig}} \times \frac{\text{KV}_{\text{orig}}}{\text{KV}_{\text{target}}}, \qquad K_t \approx \frac{8.27}{\text{KV}} \;[\text{Nm/A}]$$

| Rewind Target | Turns / Tooth (12N14P, Wye) | Motor $K_t$ | Joint Torque @ 20 A (9:1, 90% eff) | Max Joint Speed @ 22.2 V | Wire / Motor | `firmware/include/config.h` Setting |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **~90 KV (High Torque / Lean Spec)** | ~32–36 turns single-strand 24 AWG | **~0.092 Nm/A** | **~14.9 Nm** (clamped at 11.5 Nm @ ~15.4 A) | ~23.2 rad/s | ~48 ft (~14.7 m) | Set `MOTOR_KT_NM_PER_A = 0.092f` and `torque_constant = 0.092` |
| **~150 KV (Default Firmware / Faster Trot)** | ~20–24 turns single-strand 24 AWG | **~0.055 Nm/A** | **~8.9 Nm** (11.1 Nm @ 25 A peak) | ~38.8 rad/s | ~32 ft (~9.8 m) | Matches default `MOTOR_KT_NM_PER_A = 0.055f` in `config.h` |

### Critical Rewinding Checklist
1. **Winding Pattern (12N14P dLRK):** Wind `AabBCcAabBCc` (uppercase = CW, lowercase = CCW looking radially inward) and terminate in **Star (Wye / Y)**—solder all 3 finish leads together as the insulated neutral point, and bring the 3 start leads out to 16–18 AWG silicone phase wires.
2. **Copper Budget Verification:** Even at the higher-turn **~90 KV** target (~35 turns/tooth × 12 teeth × ~35 mm/turn = ~14.7 m ≈ 48.2 ft/motor), all 12 motors require **~580 ft**. Two 8 oz spools of Remington `24H200P.5` supply **~790 ft** (~36% safety margin for practice/leads).
3. **Mandatory Stator Short Test (Before Power-On!):** Measure resistance from each phase lead to the bare aluminum stator core—it **must read `OL` (> 10 MΩ)**. A single nicked enamel short will instantly destroy an MKS XDrive Mini MOSFET half-bridge. Verify phase-to-phase resistances ($R_{AB}, R_{BC}, R_{CA}$) match within **±3%**, then varnish/epoxy end-turns to prevent vibration chafing.

---

## 5. MKS XDrive Mini FOC & Dual-CAN Firmware Notes

1. **Firmware & Tooling:** MKS XDrive Mini boards ship with Makerbase's ODrive v3.6-compatible firmware (`v0.5.1`, repo: `makerbase-mks/ODrive-MKS`). Use a dedicated Python 3.8–3.10 venv with `odrivetool==0.5.1.post0` (or the community `justlovescience/MKS-XDRIVE-MINI` guide) for initial USB-C configuration.
2. **USB Ground-Loop Warning:** Never plug a mains-grounded laptop into the MKS XDrive Mini USB-C port while powered by a grounded bench PSU without an inline USB isolator—either calibrate on battery power or run the laptop unplugged on its own battery.
3. **Encoder Magnet Alignment:** Glue the supplied **6×2.5 mm diametrically magnetized** magnet concentrically ($\le 0.2\text{ mm}$ runout) into the rear motor shaft cup with a **1.0–1.5 mm axial air gap** to the onboard AS5047P sensor.
4. **Dual 1 Mbps CANSimple Configuration (`firmware/include/can_foc.h`):**
   - Set `odrv0.can.config.baud_rate = 1000000`, `heartbeat_rate_ms = 10` (100 Hz), `encoder_rate_ms = 2` (500 Hz), `iq_rate_ms = 10` (100 Hz).
   - Assign global Node IDs: **CAN1 (Front):** `FL = 0, 1, 2` | `FR = 3, 4, 5`; **CAN2 (Rear):** `RL = 6, 7, 8` | `RR = 9, 10, 11`.
   - **120 Ω Termination Rule:** Keep 120 Ω termination enabled **ONLY** at the two ends of each bus (`SN65HVD230 #1` + `Node 5` on CAN1; `SN65HVD230 #2` + `Node 11` on CAN2). Remove/disable the 120 Ω jumper/resistor on all intermediate nodes (`0–4` and `6–10`). Power-off multimeter check across `CANH–CANL` **must read `60 Ω ± 3 Ω`** on both buses before powering up.
   - Always save `pre_calibrated = True` (`motor` and `encoder`) + `odrv0.save_configuration()` so the robot enters closed-loop control without sweeping legs on boot.

---

## 6. 24V Power Trade Study: 6S LiPo vs. Kobalt 24V Power-Tool Pack

| Parameter | Option A (Baseline BOM): **6S 5000 mAh 65C LiPo + iSDT Q6 Nano** | Option B (Swap-In Alt): **Kobalt 24V 4.0 Ah Pack + Charger + 12 AWG Adapter** |
| :--- | :--- | :--- |
| **Total Power Cost** | **$87.98** (`$57.99` CNHL 6S + `$29.99` iSDT Q6 Nano) | **~$99–$119** (`$79–$99` Lowe's 4.0 Ah starter kit + `~$20` Amazon 12 AWG adapter) |
| **Cost Delta vs. BOM** | Baseline (`$0.00`) | **+$11 to +$31** |
| **Chemistry & Voltage** | 6S LiPo (22.2 V nom, 25.2 V full, 19.5 V cutoff) | 6S 21700/18650 Li-ion (21.6 V nom, 25.2 V full, ~18–19 V BMS cutoff) |
| **Energy & Mass** | **111 Wh**, ~720 g (fits `158×58×48 mm` CAD bay directly) | **86.4 Wh**, ~680 g + ~110 g adapter sled (taller/boxier; requires wider underside tray mod) |
| **Peak Discharge** | **> 150 A** effortless (65C rating) | **~30–45 A** continuous / ~60 A brief before internal BMS over-current trip |
| **Regen Braking Safety** | **Native — raw cells directly absorb regenerative energy** during trot landings and crouch drops | **CAUTION — internal BMS charge/over-voltage MOSFETs can trip open** on regenerative current spikes > 25.5 V, suddenly cutting bus power and causing Vbus spikes on the FOC drivers! |
| **Day-to-Day Convenience** | Requires balance charging & LiPo storage voltage (3.85 V/cell) discipline | Rugged hardshell, snap-in hot-swap, foolproof wall charger, built-in fuel gauge |

**Recommendation:** Use the **6S 5000 mAh LiPo (Option A)** for full 12-DOF dynamic trotting and jumping so regenerative braking energy is absorbed cleanly without tripping a BMS. If you already own **Kobalt 24V 4.0 Ah batteries + charger**, Option B saves ~$68 on Phase 1 bench testing—just add a 24 V braking resistor or TVS clamp and keep dynamic landing velocities modest so the pack's internal BMS never disconnects mid-stride.

---

## 7. Verified Backup Sourcing & Shop Consumables

### Drop-In Alternative Parts
- **5008 335KV Motor (Direct Non-Marketplace Stock):** [RobotDigg 5008 KV335 ($29.00 ea)](https://www.robotdigg.com/product/1083/5008-KV335-or-5010-KV340-brushless-motor) — adds `$96.00` Full / `$24.00` Phase 1 if you prefer direct industrial sourcing over AliExpress.
- **9-DOF IMU ($5.45 Savings):** [Adafruit BNO085 STEMMA QT #4754 ($29.50)](https://www.adafruit.com/product/4754) — identical CEVA SH-2 I2C protocol and `0x4A/0x4B` address as SparkFun BNO086.
- **USB-C PD Smart Charger:** [SkyRC B6 Neo 200W DC / 80W USB-C PD (~$39)](https://www.getfpv.com/skyrc-b6-neo-200w-dc-usb-pd-dual-input-smart-charger.html) — charges from any 65–100 W laptop USB-C PD brick if you don't own a 12–24 V bench PSU.
- **Non-Printed Feet Alternative:** 4× Dunlop Pro Double-Yellow-Dot squash balls (~$15–$18) can replace the 1 kg TPU 95A spool if you prefer off-the-shelf rubber hemispheres.
- **PLA+ Budget Filament / PA6-CF Upgrade:** [Elegoo Rapid PLA+ ($15.99/kg)](https://us.elegoo.com/collections/buy-more-save-more-for-materials) saves `$9` for non-thermal brackets; upgrading sun/planet gears to PA6-CF increases gear tooth wear life.
- **688-2RS Branded Bearing Backup:** [FastEddy 688-2RS 10-Pack ($10.99)](https://www.fasteddybearings.com/8x16x5-rubber-sealed-bearing-688-2rs-10-units/).

### Assumed Shop Tools & Bench Consumables (Not Charged to Robot BOM)
- Soldering iron (≥ 60 W + brass heat-set tip), 60/40 rosin-core solder, flux, wire strippers, hex drivers (2.0/2.5 mm), digital multimeter.
- Hardened steel 0.4 mm nozzle (mandatory for printing PETG-CF).
- Blue **Loctite 243** (metal-to-metal screws), **Loctite 648** (sun gear retention), **Super Lube 21030** PTFE synthetic grease (light coat on planetary teeth), thin CA glue (sealing wet-cut CF tube ends), Kapton tape & high-temp varnish/epoxy (for motor rewind end-turns), Velcro battery straps, and zip ties.
