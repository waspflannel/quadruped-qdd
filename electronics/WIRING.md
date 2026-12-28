# Electronics & Wiring Specification

Complete electrical architecture, 24V power distribution, dual 1 Mbps CAN bus topology, pinout tables, wire gauges, and pre-power smoke-test checklist for the **Lean DIY QDD 12-DOF Quadruped Robot**.

---

## 1. 24V Power Distribution Architecture

The robot runs off a **6S LiPo battery (22.2 V nominal, 25.2 V fully charged, 19.5 V cutoff, 4000–5200 mAh, ≥35C)**. All 12 MKS XDrive Mini FOC drivers share a star-wired 24V Power Distribution Board (PDB) protected by a 60 A main fuse and a physical E-Stop kill path. Compute electronics (Raspberry Pi 5 + Teensy 4.1) are isolated onto a dedicated **5V / 5A switching UBEC** so motor regenerative braking spikes cannot brown out or damage logic rails.

```mermaid
flowchart LR
    BAT["6S LiPo Battery\n22.2V nom / 25.2V max\nXT90-S Anti-Spark"] -->|10 AWG| FUSE["Main Fuse\n60A MIDI / ANL"]
    FUSE -->|10 AWG| ESTOP["Main Power E-Stop\n100A Contactor / Relay\n+ NC Mushroom Switch"]
    ESTOP -->|10 AWG| PDB["24V Power Distribution Board\n+ 2x 1000uF 35V Low-ESR Bulk Caps\n+ 30V TVS Diode"]

    PDB -->|16 AWG + XT30 x3| FL["FL Leg FOCs\nNodes 0, 1, 2"]
    PDB -->|16 AWG + XT30 x3| FR["FR Leg FOCs\nNodes 3, 4, 5"]
    PDB -->|16 AWG + XT30 x3| RL["RL Leg FOCs\nNodes 6, 7, 8"]
    PDB -->|16 AWG + XT30 x3| RR["RR Leg FOCs\nNodes 9, 10, 11"]

    PDB -->|20 AWG| UBEC["5V / 5A Switching UBEC\n(6-36V Input)"]
    UBEC -->|18 AWG USB-C / 5V| PI5["Raspberry Pi 5\n(5V @ up to 5A)"]
    PI5 -->|USB-A to Micro-USB\nData + 5V| TEENSY["Teensy 4.1\n(Powered via USB from Pi 5)"]
    PI5 -->|I2C1 3.3V| IMU["BNO086 9-DOF IMU"]
    ESTOP -.->|"Aux NC Logic Contact\n(Pin 2 <-> GND)"| TEENSY
```

### Key Power Design Notes
- **Anti-spark connector (`XT90-S`)**: Required on the battery lead because the 12 FOC drivers + 2× 1000 µF PDB capacitors draw a large inrush current when plugged in.
- **Regenerative braking safety**: When landing from a trot stride or sudden crouch, QDD actuators push current back onto the 24V rail. Always run on a **6S LiPo battery** during dynamic walking (never an unbuffered bench PSU without a brake resistor or TVS clamp, or Vbus will spike > 27.5 V and trip over-voltage faults).
- **Bulk capacitance**: Solder **2× 1000 µF / 35V low-ESR electrolytic capacitors** and one **SMBJ28A (28V standoff) unidirectional TVS diode** directly across the PDB `24V` and `GND` bus bars.
- **Teensy 4.1 power isolation**: Power the Teensy 4.1 over its USB cable directly from the Raspberry Pi 5 (simplest, no back-feeding). If you instead feed 5V from the UBEC into Teensy `VIN`, you **MUST cut the VUSB–VIN trace** on the bottom of the Teensy 4.1 board first to avoid fighting the Pi 5 USB 5V rail.
- **Dual-channel E-Stop**: Use a 2-pole Normally-Closed (NC) latching mushroom E-stop switch on the top deck:
  - **Pole 1 (High-current coil)**: Cuts coil power to a 24V 100A automotive/EV contactor (or heavy-duty 100A DC breaker) feeding the 24V PDB motor rails (note: tap the 5V UBEC *upstream* of the motor contactor if you want Pi 5 + Teensy telemetry to stay alive during an E-stop!).
  - **Pole 2 (Logic sense)**: Wired between **Teensy Pin 2** and **GND** (`INPUT_PULLUP`, `ESTOP_NC_LOGIC = true`). Opening the switch pulls Pin 2 HIGH, immediately broadcasting CAN `ESTOP (0x002)` to all 12 drives and latching `SafetyState::ESTOP`.

---

## 2. Dual 1 Mbps CAN Bus Topology

Splitting the 12 actuators across **two independent 1 Mbps CAN buses** (6 actuators per bus) cuts bus load in half and keeps 500 Hz full-duplex torque + encoder telemetry below ~45% bus utilization with zero dropped frames.

```mermaid
flowchart LR
    subgraph Teensy["Teensy 4.1"]
        CAN1_PINS["CAN1: TX=Pin 22, RX=Pin 23"]
        CAN2_PINS["CAN2: TX=Pin 1,  RX=Pin 0"]
    end

    CAN1_PINS --> XCVR1["SN65HVD230 #1\n(120Ω Term ON)"]
    XCVR1 -->|"CAN1 Twisted Pair\n(Front Bus, 1 Mbps)"| N0["Node 0\nFL_ABD"]
    N0 --> N1["Node 1\nFL_HIP"]
    N1 --> N2["Node 2\nFL_KNEE"]
    N2 --> N3["Node 3\nFR_ABD"]
    N3 --> N4["Node 4\nFR_HIP"]
    N4 --> N5["Node 5\nFR_KNEE\n(120Ω Term ON)"]

    CAN2_PINS --> XCVR2["SN65HVD230 #2\n(120Ω Term ON)"]
    XCVR2 -->|"CAN2 Twisted Pair\n(Rear Bus, 1 Mbps)"| N6["Node 6\nRL_ABD"]
    N6 --> N7["Node 7\nRL_HIP"]
    N7 --> N8["Node 8\nRL_KNEE"]
    N8 --> N9["Node 9\nRR_ABD"]
    N9 --> N10["Node 10\nRR_HIP"]
    N10 --> N11["Node 11\nRR_KNEE\n(120Ω Term ON)"]
```

### CAN Bus Wiring Rules
1. **Strict daisy-chain topology**: Keep stub drops to each MKS XDrive Mini `< 50 mm`. Do not star-wire CANH/CANL at 1 Mbps.
2. **120 Ω end termination ONLY**: Each bus must have **exactly two 120 Ω resistors** — one at the Teensy's SN65HVD230 transceiver (most breakout boards include an onboard 120 Ω resistor; verify with a multimeter!) and one at the physically farthest node (`Node 5` on CAN1, `Node 11` on CAN2). Disable/unsolder termination resistors on all intermediate nodes (`0..4` and `6..10`).
3. **Common ground reference**: Run a 3rd wire (`CAN_GND`) alongside the twisted `CANH`/`CANL` pair so transceivers share a clean ground reference even under high motor phase currents.
4. **Node ID assignment (global 0..11)**:

| Joint Index | Name | Bus | CAN Node ID | Leg / Role |
| :---: | :--- | :---: | :---: | :--- |
| 0 | `FL_ABD` | CAN1 | `0` | Front-Left Abduction |
| 1 | `FL_HIP` | CAN1 | `1` | Front-Left Hip Pitch |
| 2 | `FL_KNEE` | CAN1 | `2` | Front-Left Knee Pitch |
| 3 | `FR_ABD` | CAN1 | `3` | Front-Right Abduction |
| 4 | `FR_HIP` | CAN1 | `4` | Front-Right Hip Pitch |
| 5 | `FR_KNEE` | CAN1 | `5` | Front-Right Knee Pitch (CAN1 Term) |
| 6 | `RL_ABD` | CAN2 | `6` | Rear-Left Abduction |
| 7 | `RL_HIP` | CAN2 | `7` | Rear-Left Hip Pitch |
| 8 | `RL_KNEE` | CAN2 | `8` | Rear-Left Knee Pitch |
| 9 | `RR_ABD` | CAN2 | `9` | Rear-Right Abduction |
| 10 | `RR_HIP` | CAN2 | `10` | Rear-Right Hip Pitch |
| 11 | `RR_KNEE` | CAN2 | `11` | Rear-Right Knee Pitch (CAN2 Term) |

---

## 3. Exact Hardware Pinouts

### 3.1 Teensy 4.1 Pinout (`firmware/include/config.h`)

> **WARNING**: Teensy 4.1 GPIO pins are **strictly 3.3V** (NOT 5V tolerant). Always power the SN65HVD230 transceivers from Teensy's `3.3V` pin.

| Teensy 4.1 Pin | Signal | Connects To | Notes |
| :---: | :--- | :--- | :--- |
| `Pin 22` (`CTX1`) | `CAN1_TX` | SN65HVD230 #1 `CTX` / `D` | Front legs CAN bus |
| `Pin 23` (`CRX1`) | `CAN1_RX` | SN65HVD230 #1 `CRX` / `R` | Front legs CAN bus |
| `Pin 1` (`CTX2`) | `CAN2_TX` | SN65HVD230 #2 `CTX` / `D` | Rear legs CAN bus |
| `Pin 0` (`CRX2`) | `CAN2_RX` | SN65HVD230 #2 `CRX` / `R` | Rear legs CAN bus |
| `Pin 2` | `ESTOP_IN` | E-Stop Aux NC contact | `INPUT_PULLUP`; other side of NC switch to `GND` |
| `Pin 4` | `BUZZER` | Active 3.3V piezo buzzer `+` (optional) | Other leg to `GND` |
| `Pin 13` | `STATUS_LED` | Built-in Teensy LED | Blink pattern shows `SafetyState` |
| `3.3V` | Logic power | SN65HVD230 #1 & #2 `VCC` | Max 250 mA budget (transceivers draw ~10 mA each) |
| `GND` | Ground | SN65HVD230 #1 & #2 `GND`, E-Stop `GND` | Common logic reference |
| `Micro-USB` | Serial Bridge | Raspberry Pi 5 USB-A port | High-Speed USB CDC (`/dev/ttyACM0`, 500 Hz COBS) |

### 3.2 SN65HVD230 CAN Transceiver Module (×2)

| Module Pin | Connection | Notes |
| :--- | :--- | :--- |
| `3V3` / `VCC` | Teensy 4.1 `3.3V` | **Never connect to 5V** |
| `GND` | Teensy 4.1 `GND` + `CAN_GND` wire | Shared reference |
| `CTX` / `D` | Teensy `Pin 22` (CAN1) / `Pin 1` (CAN2) | Transmit data |
| `CRX` / `R` | Teensy `Pin 23` (CAN1) / `Pin 0` (CAN2) | Receive data |
| `RS` (if broken out) | Tie to `GND` (0 Ω or ≤10 kΩ) | Forces High-Speed 1 Mbps mode |
| `CANH` | Bus `CANH` (Yellow/White) | 120 Ω across CANH–CANL at this end |
| `CANL` | Bus `CANL` (Green/Blue) | Twisted pair with CANH |

### 3.3 BNO086 9-DOF IMU → Raspberry Pi 5 (I2C1)

Mount the BNO086 breakout flat near the chassis geometric center on thin foam/silicone standoffs, oriented so the board's axes match the robot body frame (`+X` forward, `+Y` left, `+Z` up). Verify `PS0 = LOW` and `PS1 = LOW` jumpers on the breakout for I2C mode (default address `0x4A`, or `0x4B` if `DI/ADR` is pulled high).

| BNO086 Pin | Raspberry Pi 5 Header Pin | Pi GPIO / Function | Notes |
| :--- | :---: | :--- | :--- |
| `VIN` / `3V3` | `Pin 1` | `3.3V` | Logic & sensor power |
| `GND` | `Pin 6` | `GND` | Ground |
| `SDA` | `Pin 3` | `GPIO 2` (`I2C1_SDA`) | 400 kHz Fast-Mode I2C |
| `SCL` | `Pin 5` | `GPIO 3` (`I2C1_SCL`) | 400 kHz Fast-Mode I2C |
| `INT` (optional) | `Pin 11` | `GPIO 17` | Leave NC for polled mode |
| `RST` (optional) | `Pin 13` | `GPIO 27` | Leave NC or wire for SW reset |

Enable I2C on Raspberry Pi 5:
```bash
sudo raspi-config nonint do_i2c 0
sudo i2cdetect -y 1   # Should show 0x4a (or 0x4b)
```

### 3.4 MKS XDrive Mini FOC Driver (×12)

| Driver Port | Connection | Notes |
| :--- | :--- | :--- |
| `DC+ / DC-` | 16 AWG silicone wire to `XT30` male → PDB | Double-check polarity! Reverse polarity instantly destroys the MOSFET stage |
| `M0_A / M0_B / M0_C` | 5008 BLDC 3 phase wires (16–18 AWG) | Order does not matter; FOC calibration detects phase sequence |
| `CANH / CANL / GND` | GH1.25 / JST-GH 3-pin or 4-pin daisy-chain | Twist CANH + CANL tightly |
| `Onboard Magnetic Sensor` | Faces diametrically magnetized 6×2.5 mm magnet on motor shaft | 1.0–1.5 mm air gap, concentric within ≤0.2 mm |
| `USB-C` | Bench calibration only | **Disconnect USB** or use a USB isolator before applying 24V if laptop is earth-grounded! |

---

## 4. Wire Gauges & Connectors

| Circuit | Wire Gauge (Silicone) | Connector | Peak Current | Color Code |
| :--- | :---: | :--- | :---: | :--- |
| Battery → Fuse → E-Stop → PDB | `10 AWG` | `XT90-S` (battery), M5 ring lugs | 60 A cont / 120 A peak | Red (`+24V`), Black (`GND`) |
| PDB → Each MKS XDrive Mini (×12) | `16 AWG` | `XT30` | 10 A cont / 25 A peak | Red (`+24V`), Black (`GND`) |
| 5008 BLDC Motor Phases (×36) | `16–18 AWG` | Direct solder or 3.5 mm bullets | 25 A peak phase | Black / Sleeve labeled U,V,W |
| PDB → 5V/5A UBEC Input | `20 AWG` | JST-SYP / Solder to PDB | 1.5 A @ 24V | Red / Black |
| UBEC 5V Output → Raspberry Pi 5 | `18 AWG` | USB-C male pigtail (5.1V) | 5 A peak | Red (`+5V`), Black (`GND`) |
| CAN1 & CAN2 Bus (CANH / CANL / GND) | `22–24 AWG` twisted | JST-GH 3-pin / 4-pin | < 50 mA | Yellow (`CANH`), Green (`CANL`), Black (`GND`) |
| BNO086 I2C & E-Stop Logic | `24–26 AWG` | JST-SH (Qwiic) / Dupont latching | < 20 mA | Red/Blk/Blu/Yel (Qwiic std) |

---

## 5. Pre-Power Smoke-Test Checklist

Complete **every** step in order before ever connecting the 6S LiPo battery!

- [ ] **1. Visual polarity audit**: Inspect every `XT90`, `XT30`, PDB pad, electrolytic capacitor (`-` stripe to `GND`), TVS diode cathode band (to `+24V`), and UBEC input/output.
- [ ] **2. Short-circuit resistance check (power OFF)**:
  - Probe across PDB `24V+` and `GND` with a multimeter in resistance mode. Expect capacitance charging upward to `> 10 kΩ`. **STOP** if you read `< 100 Ω`.
  - Probe across UBEC `5V` output and `GND` (with Pi 5 unplugged). Expect `> 1 kΩ`.
  - Probe across Teensy `3.3V` and `GND`. Expect `> 500 Ω`.
- [ ] **3. CAN bus termination check (power OFF)**:
  - Measure resistance between `CAN1_H` and `CAN1_L`: must read **`60 Ω ± 3 Ω`** (two 120 Ω resistors in parallel).
    - Reads `~120 Ω` → missing one end terminator.
    - Reads `~40 Ω` or lower → an intermediate node still has its 120 Ω terminator enabled.
    - Reads `OL` / open → broken wire or missing both terminators.
  - Measure resistance between `CAN2_H` and `CAN2_L`: must also read **`60 Ω ± 3 Ω`**.
- [ ] **4. Isolated 5V UBEC verification (Pi 5 & Teensy UNPLUGGED)**:
  - Power the 24V input from a **current-limited bench PSU set to 24.0 V, 0.5 A limit** (or through an XT60 smoke-stopper).
  - Verify UBEC output reads **`5.00 V – 5.15 V`** with correct polarity before plugging in the Raspberry Pi 5.
- [ ] **5. Logic-only check (Motor XT30s UNPLUGGED)**:
  - Power Pi 5 and Teensy 4.1 via USB.
  - Confirm Teensy status LED blinks slowly (`DISARMED`, 0.5 Hz).
  - Press the physical E-stop mushroom switch → confirm Teensy status LED switches to rapid strobe (`ESTOP`). Twist to release.
  - Run `sudo i2cdetect -y 1` on Pi 5 → confirm BNO086 responds at `0x4a` (or `0x4b`).
- [ ] **6. One-by-one FOC driver bring-up (Bench PSU @ 24.0 V, 2.0 A limit)**:
  - Plug in **one** MKS XDrive Mini `XT30` at a time while watching bench PSU current (idle draw should be ~40–60 mA per board; ~0.5–0.7 A total for all 12 boards in IDLE).
  - Confirm heartbeat arrives on Teensy CAN1 (nodes 0–5) and CAN2 (nodes 6–11) with `active_mask == 0x0FFF` and `fault_mask == 0x0000`.
- [ ] **7. Final battery handover**:
  - Disconnect bench PSU, confirm E-stop is **PRESSED** (open), connect 6S LiPo via `XT90-S`, release E-stop, and verify `bus_voltage` telemetry reads `22.0–25.2 V`.
