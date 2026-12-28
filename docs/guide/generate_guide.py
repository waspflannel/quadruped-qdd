#!/usr/bin/env python3
"""
IKEA-Style Illustrated PDF Assembly Manual Generator
====================================================
Generates `docs/guide/assembly_guide.html` (with embedded STL line-art renders and
crisp vector SVG diagrams) and compiles `docs/ASSEMBLY_GUIDE_IKEA.pdf` using
headless Chrome / Edge.

Usage:
    python docs/guide/generate_guide.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

GUIDE_DIR = Path(__file__).resolve().parent
REPO_ROOT = GUIDE_DIR.parents[1]
HTML_OUT = GUIDE_DIR / "assembly_guide.html"
PDF_OUT = REPO_ROOT / "docs" / "ASSEMBLY_GUIDE_IKEA.pdf"

sys.path.insert(0, str(GUIDE_DIR))
from svg_icons import (  # noqa: E402
    tool_icon,
    elec_icon,
    power_icon,
    mech_icon,
    svg_fastener_scale_1to1,
    svg_step1_inserts,
    svg_step2_rewind,
    svg_step3_short_test,
    svg_step4_magnet_gap,
    svg_step8_can_bus,
    svg_step15_full_wiring,
)

TOTAL_PAGES = 18


# =============================================================================
# VERIFIED DATA TABLES (1:1 MATCH TO bom/BOM.md, cad/PRINT_SETTINGS.md, params.py)
# =============================================================================
PRINTED_PARTS = [
    # (id, stl_file, name, p1, full, material, settings, mass_g)
    ("P01", "qdd_sun_gear.stl", "QDD 12T Sun Gear", "×3", "×12", "PETG-CF / PA6-CF", "0.12mm • 5w • 100%", "2.0 g"),
    ("P02", "qdd_planet_gear.stl", "QDD 42T Planet Gear", "×9", "×36", "PETG-CF / PA6-CF", "0.12mm • 5w • 100%", "5.0 g"),
    ("P03", "qdd_ring_housing.stl", "QDD 96T Ring Housing", "×3", "×12", "PETG-CF / PA6-CF", "0.16mm • 5w • 40% Gyr", "112.3 g"),
    ("P04", "qdd_planet_carrier.stl", "QDD Planet Carrier", "×3", "×12", "PETG-CF / PA6-CF", "0.16mm • 6w • 100%", "19.7 g"),
    ("P05", "qdd_motor_backplate.stl", "Motor & XDrive Backplate", "×3", "×12", "PETG-CF", "0.20mm • 4w • 35% Gyr", "22.7 g"),
    ("P06", "hip_abad_bracket.stl", "Hip Ab/Ad to Pitch Bracket", "×1", "×4", "PETG-CF", "0.20mm • 5w • 40% Gyr", "58.8 g"),
    ("P07", "hip_pitch_yoke.stl", "Hip Pitch Output Yoke", "×1", "×4", "PETG-CF", "0.20mm • 5w • 45% Gyr*", "44.3 g"),
    ("P08", "thigh_link_210mm.stl", "Thigh Link (210 mm)", "×1", "×4", "PETG-CF", "0.20mm • 5w • 35% Gyr", "118.1 g"),
    ("P09", "shin_link_210mm.stl", "Shin Link (210 mm)", "×1", "×4", "PETG-CF", "0.20mm • 5w • 35% Gyr", "72.6 g"),
    ("P10", "foot_pad_tpu.stl", "Compliant TPU Foot Pad", "×1", "×4", "TPU 95A", "0.20mm • 4w • 25% Gyr", "15.8 g"),
    ("P11", "chassis_tube_clamp.stl", "16 mm CF Tube Clamp", "×0", "×4†", "PETG-CF", "0.20mm • 5w • 40% Gyr", "56.1 g"),
    ("P12", "electronics_battery_tray.stl", "Battery & Electronics Tray", "×0", "×1", "PETG / PETG-CF", "0.24mm • 4w • 25% Gyr", "281.8 g"),
    ("P13", "phase1_test_bench_stand.stl", "Phase 1 Desk Test Stand", "×1", "×0", "PETG / PLA+", "0.24mm • 5w • 35% Gyr", "414.3 g"),
]

ELECTRONICS_PARTS = [
    ("E01", "Raspberry Pi 5 (4GB)", "BCM2712, Wi-Fi, USB-A, I2C1 • Gait & IK", "×0", "×1"),
    ("E02", "Official Pi 5 Active Cooler", "SC1148 heatsink + PWM temperature blower", "×0", "×1"),
    ("E03", "64GB microSDXC (U3/A2)", "Kingston Canvas Go! Plus • 64-bit RPi OS Lite", "×0", "×1"),
    ("E04", "Teensy 4.1 (DEV-16771)", "600 MHz M7, Dual CAN (FlexCAN_T4), 3.3V", "×1", "×1"),
    ("E05", "SN65HVD230 CAN Transceiver", "Waveshare 3.3V ONLY + onboard 120 Ω term", "×1", "×2"),
    ("E06", "SparkFun BNO086 9-DOF IMU", "SEN-22857 hardware-fused • Qwiic I2C 0x4A", "×0", "×1"),
    ("E07", "5008 335KV BLDC Motor", "12N14P, 4 mm shaft, 25/30 mm M3 • Rewind", "×3", "×12"),
    ("E08", "MKS XDrive Mini FOC", "ODrive v3.6, 8–56V, 1 Mbps CAN, AS5047P", "×3", "×12"),
    ("E09", "6×2.5 mm Diametric Magnet", "Incl. w/ XDrive Mini • Split N|S across Ø", "×3", "×12"),
    ("E10", "24 AWG Magnet Wire (8 oz)", "Remington 24H200P.5 Class-H 200°C (~395 ft)", "×1", "×2"),
    ("E11", "8BitDo Ultimate 2C Gamepad", "2.4 GHz USB dongle, Hall sticks • teleop.py", "×0", "×1"),
    ("E12", "USB-A to Micro-USB Cable", "Short data bridge Pi 5 → Teensy 4.1 (500 Hz)", "×1", "×1"),
]

POWER_PARTS = [
    ("W01", "CNHL 6S 5000mAh 65C LiPo", "22.2V nom / 25.2V max, XT90 • Absorbs regen", "×1", "×1"),
    ("W02", "iSDT Q6 Nano 200W Charger", "1–6S 8A balance charger, XT60 DC input", "×1", "×1"),
    ("W03", "Hobbywing UBEC 5A Air", "6–36V in → isolated 5.0V / 5A cont for Pi 5", "×0", "×1"),
    ("W04", "Adafruit USB-C Breakout", "#5978 male USB-C plug for 18 AWG UBEC lead", "×0", "×1"),
    ("W05", "MATEKSYS CANPDB (2S–12S)", "High-current 24V PDB + JST-GH CAN hub", "×0", "×1"),
    ("W06", "1000 µF 35V Low-ESR Cap", "Panasonic FC-Series • 2× across PDB 24V/GND", "×0", "×2"),
    ("W07", "SMBJ28A 28V TVS Diode", "Littelfuse 600W clamp (1 on PDB + 1 spare)", "×0", "×2"),
    ("W08", "MAXI Inline Fuse Holder", "Del City 8 AWG weather-resistant (20–60A)", "×1", "×1"),
    ("W09", "30A & 60A MAXI Fuses", "Littelfuse 32V: 30A (P1) / 60A (Full robot)", "1×30A", "1×60A+30A"),
    ("W10", "22 mm Mushroom E-Stop", "DFRobot latching twist-release 1NO+1NC 10A", "×1", "×1"),
    ("W11", "TE 24V 70A SPST-NO Relay", "Maxi ISO contactor (1-1393304-1) for 24V bus", "×0", "×1"),
    ("W12", "XT90-S, XT60H & XT30 Kit", "Anti-spark main + charger + 12× FOC drops", "1/2/5pr", "1/2/15pr"),
    ("W13", "Silicone Wire (12/16/22G)", "1 ft Red + 1 ft Black tinned copper sets", "3 sets", "12 sets"),
    ("W14", "JST-GH/SH + Heat Shrink", "Pre-crimped CAN/Qwiic leads + polyolefin", "1+1 pk", "2+1 pk"),
]

MECH_PARTS = [
    ("M01", "6808-2RS Main Bearings", "40×52×7 mm thin-section (4-pk; 1/actuator)", "4 (3 u)", "12 pcs"),
    ("M02", "688-2RS Planet Bearings", "8×16×5 mm dual-stacked (20-pk; 6/actuator)", "20 (18u)", "80 (72u)"),
    ("M03", "3K Carbon Fiber Tubes", "16 OD × 14 ID × 500 mm (wet-cut to 460 mm)", "×0", "×2"),
    ("M04", "HTD 3M Timing Belts", "480-3M-09 closed loop • 160T, 9 mm wide", "×1", "×4"),
    ("M05", "HTD 3M 20T Pulleys", "Aluminum, 10 mm width (drive + driven/leg)", "×2", "×8"),
    ("M06", "M3 SHCS Assortment Kit", "Grade 12.9 M3×6–30 mm + nuts/washers (~400)", "×1 kit", "×1 kit"),
    ("M07", "M3×5.7 Brass Inserts", "Knurled for Ø4.2 mm pockets (100-packs)", "1 pk*", "3–4 pk*"),
    ("M08", "M2.5 Nylon Standoff Kit", "Adafruit #3299 (380-pc) Pi 5 / Teensy / IMU", "×0", "×1 kit"),
]


# =============================================================================
# HTML COMPONENT HELPERS
# =============================================================================
def page_header(section_badge: str, title: str, page_num: int, badge_color: str = "blue") -> str:
    return f"""
    <div class="page-header">
      <div class="ph-left">
        <span class="phase-pill pill-{badge_color}">{section_badge}</span>
        <span class="ph-title">{title}</span>
      </div>
      <div class="ph-num">{page_num:02d}</div>
    </div>
    """


def page_footer(left_note: str, page_num: int) -> str:
    return f"""
    <div class="page-footer">
      <span>QUADRUPED QDD — 12-DOF LEAN DIY ASSEMBLY MANUAL</span>
      <span>{left_note}</span>
      <span>Page {page_num} of {TOTAL_PAGES}</span>
    </div>
    """


def bubbles(items: list[tuple[str, str]]) -> str:
    """Render IKEA part callout bubbles like [P03 ×1] [M01 ×1]."""
    out = []
    for code, qty in items:
        cls = "b-part"
        if code.startswith("E"):
            cls = "b-elec"
        elif code.startswith("W"):
            cls = "b-pwr"
        elif code.startswith("M"):
            cls = "b-mech"
        elif code.startswith("T"):
            cls = "b-tool"
        out.append(f'<span class="part-bubble {cls}"><b>{code}</b> {qty}</span>')
    return '<div class="bubble-row">' + "".join(out) + "</div>"


def step_block(
    step_num: int,
    title: str,
    part_list: list[tuple[str, str]],
    visual_html: str,
    bullets: list[str],
    note_html: str = "",
    compact: bool = False,
) -> str:
    cls = "step-card compact" if compact else "step-card"
    ul_items = "".join(f"<li>{b}</li>" for b in bullets)
    return f"""
    <div class="{cls}">
      <div class="step-head">
        <div class="step-badge">STEP {step_num}</div>
        <div class="step-title-wrap">
          <div class="step-title">{title}</div>
          {bubbles(part_list)}
        </div>
      </div>
      <div class="step-body">
        <div class="step-visual">{visual_html}</div>
        <div class="step-instructions">
          <ul class="step-bullets">{ul_items}</ul>
          {note_html}
        </div>
      </div>
    </div>
    """


def printed_part_card(p: tuple) -> str:
    pid, stl, name, p1, full, mat, settings, mass = p
    stem = stl.replace(".stl", "")
    mat_cls = "tag-tpu" if "TPU" in mat else "tag-petg"
    return f"""
    <div class="inv-card printed-card">
      <div class="inv-top">
        <span class="id-badge id-p">{pid}</span>
        <span class="qty-pills"><span class="q-p1">P1 {p1}</span><span class="q-full">Full {full}</span></span>
      </div>
      <div class="inv-img-wrap">
        <img src="renders/parts/{stem}.png" alt="{stl}"/>
      </div>
      <div class="inv-name">{name}</div>
      <div class="inv-file">{stl}</div>
      <div class="inv-meta">
        <span class="mat-tag {mat_cls}">{mat}</span>
        <span class="mass-tag">{mass}</span>
      </div>
      <div class="inv-sub">{settings}</div>
    </div>
    """


def vector_inv_card(code: str, name: str, spec: str, p1: str, full: str, svg_str: str, badge_cls: str) -> str:
    return f"""
    <div class="inv-card vec-card">
      <div class="inv-top">
        <span class="id-badge {badge_cls}">{code}</span>
        <span class="qty-pills"><span class="q-p1">P1 {p1}</span><span class="q-full">Full {full}</span></span>
      </div>
      <div class="inv-svg-wrap">{svg_str}</div>
      <div class="inv-name">{name}</div>
      <div class="inv-sub">{spec}</div>
    </div>
    """


# =============================================================================
# PAGE BUILDERS (18 CRISP A4 PAGES)
# =============================================================================
def build_html() -> str:
    pages: list[str] = []

    # -------------------------------------------------------------------------
    # PAGE 1 — COVER PAGE
    # -------------------------------------------------------------------------
    pages.append(f"""
    <section class="page cover-page">
      <div class="cover-topbar">
        <div class="cover-brand">
          <div class="ikea-box">QDD-12</div>
          <div class="cover-series">LEAN DIY ROBOTICS • OPEN HARDWARE MANUAL</div>
        </div>
        <div class="cover-rev">REV 1.0 • 12-DOF</div>
      </div>

      <div class="cover-hero-title">
        <h1>QUADRUPED QDD</h1>
        <div class="cover-subtitle">12-DOF Lean DIY Assembly Manual</div>
      </div>

      <div class="cover-art-box">
        <img src="renders/assemblies/hero_robot.png" alt="Assembled 12-DOF Quadruped QDD Robot"/>
        <div class="cover-dim-pill dim-l">580 mm L</div>
        <div class="cover-dim-pill dim-w">300 mm W</div>
        <div class="cover-dim-pill dim-h">380 mm H</div>
      </div>

      <div class="cover-phases">
        <div class="phase-summary-card p1-card">
          <div class="ps-head">
            <span class="phase-pill pill-green">PHASE 1 — SINGLE-LEG BENCH</span>
            <span class="ps-price">$446.70</span>
          </div>
          <p>Build &amp; validate <b>1 complete Front-Left (FL) 3-DOF leg</b> (Nodes 0, 1, 2) on the printed desk-clamp test stand before committing to the full robot. <b>100% of Phase 1 hardware transfers directly into Phase 2</b> — zero throwaway parts.</p>
          <div class="ps-tags"><span>3× 9:1 QDD</span><span>Teensy 4.1 + CAN1</span><span>6S LiPo + 30A Fuse</span><span>~1.24 kg Filament</span></div>
        </div>
        <div class="phase-summary-card full-card">
          <div class="ps-head">
            <span class="phase-pill pill-blue">FULL 12-DOF QUADRUPED</span>
            <span class="ps-price">$1,515.93</span>
          </div>
          <p>Scale ×4 onto twin <b>16 mm 3K carbon-fiber rails</b> with Raspberry Pi 5, BNO086 9-DOF IMU, dual 1 Mbps CAN buses (500 Hz), MATEKSYS CANPDB, and 70 A hardware E-stop contactor. Target weight ~4.8–5.5 kg, 11.5 Nm joint torque.</p>
          <div class="ps-tags"><span>12× 9:1 QDD</span><span>Pi 5 + BNO086</span><span>Dual 1 Mbps CAN</span><span>~3.80 kg Filament</span></div>
        </div>
      </div>

      <div class="cover-specs-bar">
        <div class="spec-cell"><div class="spec-k">FOOTPRINT (L×W×H)</div><div class="spec-v">580 × 300 × 380 mm</div></div>
        <div class="spec-cell"><div class="spec-k">ACTUATORS</div><div class="spec-v">12× 9:1 Planetary QDD</div></div>
        <div class="spec-cell"><div class="spec-k">POWER BUS</div><div class="spec-v">24 V (6S 5000mAh LiPo)</div></div>
        <div class="spec-cell"><div class="spec-k">CONTROL LOOP</div><div class="spec-v">500 Hz Dual-CAN FOC</div></div>
      </div>

      <div class="cover-footer">
        <span>Synced 1:1 with <code>bom/BOM.md</code> • <code>cad/stl/*.stl</code> • <code>cad/PRINT_SETTINGS.md</code> • <code>electronics/WIRING.md</code> • <code>firmware/include/config.h</code></span>
        <span>01 / {TOTAL_PAGES:02d}</span>
      </div>
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 2 — TOOLS, CONSUMABLES & SAFETY
    # -------------------------------------------------------------------------
    tools_data = [
        ("printer", "3D Printer + 0.4 mm Hardened Nozzle", "Hardened steel nozzle mandatory for PETG-CF / PA6-CF; 235×235+ mm bed (45° diagonal for thigh)."),
        ("soldering", "≥60 W Soldering Iron + Insert Tip", "Brass heat-set tip for M3×5.7 & M2.5×4 inserts (235°C PETG-CF, 275°C PA6-CF) + 60/40 solder."),
        ("hex", "Precision Hex Drivers (2.0 / 2.5 mm)", "2.5 mm for M3 SHCS fasteners, 2.0 mm for 20T pulley grub screws & M2.5 nylon standoffs."),
        ("multimeter", "Digital Multimeter (Ω & DC V)", "Mandatory for OL (>10 MΩ) stator short check, 60 Ω CAN bus check, and 5.0–5.15 V UBEC check."),
        ("loctite", "Loctite 243 (Blue) & 648 (Green)", "243 on metal-to-metal screws (never bare plastic!); 648 retaining compound on 12T sun gear hub."),
        ("grease", "Super Lube 21030 PTFE Grease", "Light coat on 9:1 planetary teeth only (never petroleum lithium grease on PETG/Nylon gears!)."),
        ("ca_glue", "Thin CA Glue", "Seals wet-cut 16 mm carbon-fiber tube ends against delamination and conductive dust shedding."),
        ("kapton", "Kapton Tape + High-Temp Varnish", "Insulates rewound 5008 star neutral points; epoxy/varnish locks end-turns against vibration."),
        ("strippers", "Wire Strippers, Cutters & Zip Ties", "Strips 12/16/22 AWG silicone wire; Velcro cinch straps secure 6S LiPo cleanly inside battery bay."),
    ]
    tool_cards_html = "".join(
        f"""
        <div class="tool-card">
          <div class="tool-svg">{tool_icon(k)}</div>
          <div class="tool-name">{nm}</div>
          <div class="tool-desc">{desc}</div>
        </div>
        """
        for k, nm, desc in tools_data
    )

    pages.append(f"""
    <section class="page">
      {page_header("BEFORE YOU START", "Required Tools, Consumables & Critical Safety", 2, "dark")}
      <div class="section-intro">Gather all bench tools and shop consumables below before starting Phase 0. Every safety warning at the bottom prevents permanent hardware damage or personal injury.</div>
      <div class="tools-grid">{tool_cards_html}</div>

      <div class="safety-header">CRITICAL SAFETY &amp; HARDWARE PROTECTION WARNINGS</div>
      <div class="safety-grid">
        <div class="safety-box sb-orange">
          <div class="sb-icon">!</div>
          <div>
            <div class="sb-title">1. WET-CUT CARBON FIBER ONLY — WEAR RESPIRATOR</div>
            <div class="sb-text">Carbon-fiber dust is both a lung hazard and electrically conductive (can short electronics). Cut the 16 mm CF tubes <b>submerged in water</b> or sprayed continuously while wearing an <b>N95/P100 respirator + safety glasses</b>, then seal cut ends with thin CA glue.</div>
          </div>
        </div>
        <div class="safety-box sb-red">
          <div class="sb-icon">Ω</div>
          <div>
            <div class="sb-title">2. MANDATORY MULTIMETER "OL" STATOR SHORT CHECK</div>
            <div class="sb-text">After rewinding each 5008 BLDC, measure resistance from all 3 phase leads to the bare aluminum stator core. It <b>MUST read OL (&gt;10 MΩ)</b>. A single nicked enamel short instantly destroys an MKS XDrive Mini MOSFET half-bridge on power-up.</div>
          </div>
        </div>
        <div class="safety-box sb-red">
          <div class="sb-icon">3V3</div>
          <div>
            <div class="sb-title">3. STRICTLY 3.3 V CAN TRANSCEIVERS &amp; TEENSY GPIO</div>
            <div class="sb-text">Teensy 4.1 pins are <b>NOT 5 V tolerant</b>. Power both Waveshare SN65HVD230 CAN modules strictly from Teensy's <b>3.3 V</b> pin — NEVER 5 V. Also verify UBEC output reads <b>5.00–5.15 V</b> before ever plugging into Raspberry Pi 5.</div>
          </div>
        </div>
        <div class="safety-box sb-orange">
          <div class="sb-icon">60A</div>
          <div>
            <div class="sb-title">4. 6S LIPO, 60 A FUSE &amp; USB GROUND-LOOP SAFETY</div>
            <div class="sb-text">Always install the <b>30 A (P1) / 60 A (Full) MAXI fuse</b> directly after the anti-spark <b>XT90-S</b>. Use a real 6S LiPo for dynamic tests (absorbs regen spikes). <b>NEVER</b> plug a mains-grounded laptop into XDrive USB-C while powered from a grounded bench PSU — unplug laptop charger or use a USB isolator.</div>
          </div>
        </div>
      </div>
      {page_footer("Tools & Safety Reference", 2)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 3 — PARTS INVENTORY: 3D-PRINTED PARTS (P01 - P08)
    # -------------------------------------------------------------------------
    p1_8_html = "".join(printed_part_card(p) for p in PRINTED_PARTS[:8])
    pages.append(f"""
    <section class="page">
      {page_header("PARTS INVENTORY 1/6", "3D-Printed Parts — QDD Gearbox & Upper Leg (P01–P08)", 3, "blue")}
      <div class="section-intro">Rendered directly from <code>cad/stl/*.stl</code> (all 13 meshes verified watertight via <code>cad/verify_meshes.py</code>). Use a <b>0.4 mm hardened steel nozzle</b>, <b>Arachne</b> perimeter generator, <b>Outer/Inner</b> wall order, and <b>0.15–0.20 mm Elephant Foot Compensation</b> on gears.</div>
      <div class="inv-grid-4x2">{p1_8_html}</div>
      <div class="footnote-bar">* <code>hip_pitch_yoke.stl</code> (P07) is the ONLY part requiring supports: enable <b>Tree Supports (buildplate only)</b> under the upper clevis ear. All other 12 parts print 100% support-free.</div>
      {page_footer("3D-Printed Inventory (P01–P08) • cad/PRINT_SETTINGS.md", 3)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 4 — PARTS INVENTORY: 3D-PRINTED PARTS (P09 - P13) + PRINT SUMMARY
    # -------------------------------------------------------------------------
    p9_13_html = "".join(printed_part_card(p) for p in PRINTED_PARTS[8:])
    pages.append(f"""
    <section class="page">
      {page_header("PARTS INVENTORY 2/6", "3D-Printed Parts — Lower Leg, Chassis & Bench (P09–P13)", 4, "blue")}
      <div class="section-intro">Remaining 5 printed STL components plus complete Phase 1 vs. Full 12-DOF filament budget. †Print <code>chassis_tube_clamp.stl</code> (P11) as <b>2 normal + 2 X-mirrored</b> in your slicer for Left/Right symmetry.</div>
      <div class="inv-grid-3x2">
        {p9_13_html}
        <div class="inv-card summary-card">
          <div class="sum-title">FILAMENT BUDGET SUMMARY</div>
          <div class="sum-block">
            <div class="sum-h">Phase 1 (1 Leg + Stand): <b>1.24 kg</b></div>
            <div class="sum-line">• Gears &amp; Carriers (PA6/PETG-CF): <b>110 g</b></div>
            <div class="sum-line">• 3× Ring Housings (PETG-CF): <b>337 g</b></div>
            <div class="sum-line">• Backplates &amp; Leg Links (PETG-CF): <b>362 g</b></div>
            <div class="sum-line">• 1× TPU 95A Foot Pad: <b>16 g</b></div>
            <div class="sum-line">• 1× Desk Test Stand (PETG/PLA+): <b>414 g</b></div>
          </div>
          <div class="sum-block">
            <div class="sum-h">Full 12-DOF (4 Legs + Chassis): <b>3.80 kg</b></div>
            <div class="sum-line">• Gears &amp; Carriers (12× sets): <b>439 g</b></div>
            <div class="sum-line">• 12× Ring Housings: <b>1,348 g</b></div>
            <div class="sum-line">• Links, Clamps &amp; Backplates: <b>1,672 g</b></div>
            <div class="sum-line">• Electronics Tray (PETG) + 4× Feet (TPU): <b>345 g</b></div>
          </div>
          <div class="sum-tip"><b>Bed Fit Tip:</b> Place <code>thigh_link_210mm</code> (268.5 mm) at 45° diagonal on 235–256 mm beds.</div>
        </div>
      </div>
      <div class="slicer-strip">
        <div><b>Nozzle:</b> 0.4 mm Hardened Steel</div>
        <div><b>Wall Generator:</b> Arachne (m=0.7 teeth)</div>
        <div><b>Wall Order:</b> Outer / Inner (bearings)</div>
        <div><b>Z-Seam:</b> Aligned / Scarf (not Random)</div>
      </div>
      {page_footer("3D-Printed Inventory (P09–P13) • cad/PRINT_SETTINGS.md", 4)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 5 — PARTS INVENTORY: ELECTRONICS, COMPUTE & SENSORS (E01 - E12)
    # -------------------------------------------------------------------------
    elec_cards = "".join(
        vector_inv_card(c, nm, sp, p1, fl, elec_icon(c), "id-e")
        for c, nm, sp, p1, fl in ELECTRONICS_PARTS
    )
    pages.append(f"""
    <section class="page">
      {page_header("PARTS INVENTORY 3/6", "Electronics, Compute & Sensors (E01–E12)", 5, "green")}
      <div class="section-intro">Exact compute, sensing, motor, and FOC controller inventory matching <code>bom/BOM.md</code>. Phase 1 requires only Teensy 4.1, 1× SN65HVD230, 3× motors, 3× XDrive Minis, and 1 spool of 24 AWG magnet wire (100% reused in Full 12-DOF).</div>
      <div class="inv-grid-3x4">{elec_cards}</div>
      <div class="footnote-bar"><b>Drop-In Alternatives:</b> Adafruit BNO085 (#4754, $29.50) is 100% I2C compatible with SparkFun BNO086 (E06); RobotDigg 5008 335KV ($29) is direct stock backup for E07.</div>
      {page_footer("Electronics & Compute Inventory (E01–E12) • bom/BOM.md", 5)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 6 — PARTS INVENTORY: POWER, SAFETY & WIRING (W01 - W09)
    # -------------------------------------------------------------------------
    pwr_1_9 = "".join(
        vector_inv_card(c, nm, sp, p1, fl, power_icon(c), "id-w")
        for c, nm, sp, p1, fl in POWER_PARTS[:9]
    )
    pages.append(f"""
    <section class="page">
      {page_header("PARTS INVENTORY 4/6", "Power, Safety & Protection (W01–W09)", 6, "orange")}
      <div class="section-intro">24 V LiPo power source, isolated 5 V Pi 5 regulator, star-wired CANPDB, regenerative-braking bulk caps &amp; TVS clamp, and MAXI inline fuse protection matching <code>bom/BOM.md</code> and <code>electronics/WIRING.md</code>.</div>
      <div class="inv-grid-3x3">{pwr_1_9}</div>
      <div class="footnote-bar"><b>Why 6S LiPo over Power-Tool Packs?</b> Raw 6S LiPo cells natively absorb regenerative braking spikes during trot landings without tripping an internal BMS over-voltage disconnect.</div>
      {page_footer("Power & Safety Inventory (W01–W09) • bom/BOM.md", 6)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 7 — PARTS INVENTORY: POWER, SAFETY & WIRING (W10 - W14) + WIRE TABLE
    # -------------------------------------------------------------------------
    pwr_10_14 = "".join(
        vector_inv_card(c, nm, sp, p1, fl, power_icon(c), "id-w")
        for c, nm, sp, p1, fl in POWER_PARTS[9:]
    )
    pages.append(f"""
    <section class="page">
      {page_header("PARTS INVENTORY 5/6", "E-Stop, Connectors, Wire & Harnesses (W10–W14)", 7, "orange")}
      <div class="section-intro">Hardware emergency-stop kill path, anti-spark battery disconnect, per-actuator XT30 smoke-test drops, silicone power wire, and pre-crimped JST-GH/SH signal cables.</div>
      <div class="inv-grid-3x2">
        {pwr_10_14}
        <div class="inv-card summary-card">
          <div class="sum-title">SILICONE WIRE ORDER GUIDE</div>
          <div class="sum-block">
            <div class="sum-h">Phase 1 (3 sets = 3 ft R + 3 ft B):</div>
            <div class="sum-line">• 1× <b>12 AWG</b> (Battery → Fuse → FOCs)</div>
            <div class="sum-line">• 1× <b>16 AWG</b> (3× XT30 motor power)</div>
            <div class="sum-line">• 1× <b>22 AWG</b> (CAN1 + E-Stop logic)</div>
          </div>
          <div class="sum-block">
            <div class="sum-h">Full 12-DOF (12 sets total):</div>
            <div class="sum-line">• 2× <b>12 AWG</b> (Main 24V bus / relay)</div>
            <div class="sum-line">• 7× <b>16 AWG</b> (12× XT30 FOC drops)</div>
            <div class="sum-line">• 3× <b>22 AWG</b> (Twisted CAN1 &amp; CAN2)</div>
          </div>
        </div>
      </div>

      <table class="ikea-table" style="margin-top:4mm;">
        <thead>
          <tr><th>Circuit</th><th>Wire Gauge</th><th>Connector</th><th>Peak Current</th><th>Color Code</th></tr>
        </thead>
        <tbody>
          <tr><td><b>Battery → Fuse → 70A Relay → PDB</b></td><td><code>10–12 AWG</code></td><td>XT90-S, M5 lugs</td><td>60 A cont / 120 A pk</td><td>Red (+24V), Black (GND)</td></tr>
          <tr><td><b>PDB → Each MKS XDrive Mini (×12)</b></td><td><code>16 AWG</code></td><td>XT30 (per-FOC)</td><td>10 A cont / 25 A pk</td><td>Red (+24V), Black (GND)</td></tr>
          <tr><td><b>5008 BLDC Motor Phases (×36)</b></td><td><code>16–18 AWG</code></td><td>Direct solder / 3.5 mm</td><td>25 A peak phase</td><td>Black / Sleeve U, V, W</td></tr>
          <tr><td><b>PDB → 5V/5A UBEC → Pi 5</b></td><td><code>20G in / 18G out</code></td><td>USB-C plug (#5978)</td><td>1.5 A @24V / 5 A @5V</td><td>Red/Orange (+5V), Black</td></tr>
          <tr><td><b>Dual 1 Mbps CAN1 &amp; CAN2</b></td><td><code>22–24 AWG twisted</code></td><td>JST-GH 4-pin</td><td>&lt; 50 mA</td><td>Yel (CANH), Grn (CANL), Blk</td></tr>
          <tr><td><b>BNO086 I2C &amp; E-Stop Logic</b></td><td><code>24–26 AWG</code></td><td>JST-SH (Qwiic) / NC</td><td>&lt; 20 mA</td><td>Qwiic std / Red-Blk NC</td></tr>
        </tbody>
      </table>
      {page_footer("Power & Wiring Inventory (W10–W14) • electronics/WIRING.md", 7)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 8 — PARTS INVENTORY: MECHANICAL HARDWARE (M01 - M08) + 1:1 SCALE GUIDE
    # -------------------------------------------------------------------------
    mech_cards = "".join(
        vector_inv_card(c, nm, sp, p1, fl, mech_icon(c), "id-m")
        for c, nm, sp, p1, fl in MECH_PARTS
    )
    pages.append(f"""
    <section class="page">
      {page_header("PARTS INVENTORY 6/6", "Mechanical Hardware, Bearings, Belts & Fasteners (M01–M08)", 8, "dark")}
      <div class="section-intro">Precision bearings, 3K carbon-fiber frame tubes, HTD 3M timing drive, and M3/M2.5 fasteners matching <code>bom/BOM.md</code> and <code>cad/src/params.py</code>. *Order 3× 100-packs M3×5.7 mm inserts (BOM baseline); add 1× pack if populating all optional tray &amp; M3×4 backplate bosses (340 full schedule).</div>
      <div class="inv-grid-4x2">{mech_cards}</div>
      <div class="scale-guide-wrap">
        {svg_fastener_scale_1to1()}
      </div>
      {page_footer("Mechanical Hardware & 1:1 Screw Scale • bom/BOM.md", 8)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 9 — PHASE 0: PREP (STEP 1 & STEP 2)
    # -------------------------------------------------------------------------
    step1_note = """
      <div class="mini-table-wrap">
        <table class="mini-table">
          <tr><th>Part</th><th>Insert</th><th>Qty/Pt</th><th>P1</th><th>Full</th></tr>
          <tr><td><b>P03</b> Ring Housing</td><td>M3×5.7</td><td>15</td><td>45</td><td>180</td></tr>
          <tr><td><b>P04</b> Planet Carrier</td><td>M3×5.7</td><td>6</td><td>18</td><td>72</td></tr>
          <tr><td><b>P05</b> Motor Backplate</td><td>M3×4/5</td><td>4</td><td>12</td><td>48</td></tr>
          <tr><td><b>P07</b> Hip Pitch Yoke</td><td>M3×5.7</td><td>4</td><td>4</td><td>16</td></tr>
          <tr><td><b>P11/P12/P13</b> Frame/Stand</td><td>M3 / M2.5</td><td>2/16+4/10</td><td>10</td><td>24+4</td></tr>
        </table>
      </div>
    """
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 0 — PREP", "Heat-Set Brass Inserts & 5008 BLDC Motor Rewinding", 9, "blue")}
      {step_block(
          1,
          "Press M3 & M2.5 Brass Heat-Set Inserts",
          [("M07", "×89 P1 / ×340 Full"), ("M08", "×4 M2.5 (Pi 5)"), ("T2", "Iron 235°C")],
          svg_step1_inserts(),
          [
              "Set soldering iron with brass heat-set tip to <b>235 °C (PETG-CF)</b> or <b>275–285 °C (PA6-CF)</b>.",
              "Let iron weight sink each insert 90% straight down into Ø4.2 mm pilot holes, then press hot part flat on a cold steel/aluminum plate for <b>3 seconds</b> so mating faces stay dead flush.",
              "Chase blind holes with a spare M3×10 bolt to clear any tiny melted plastic curl.",
          ],
          note_html=step1_note,
          compact=True,
      )}
      {step_block(
          2,
          "Rewind 5008 BLDC Stators (335 KV → ~90 KV Wye)",
          [("E07", "×3 P1 / ×12 Full"), ("E10", "24 AWG 200°C"), ("T8", "Kapton + Varnish")],
          svg_step2_rewind(),
          [
              "Pull rotor bell straight off (strong N52 magnets!) and unwind stock 335 KV copper while keeping green slot liners intact.",
              "Wind single-strand <b>24 AWG Class-H wire</b> in <code>12N14P</code> pattern <b>AabBCcAabBCc</b> (UPPER = CW, lower = CCW looking inward): <b>~32–36 turns/tooth</b> for ~90 KV lean spec (~48 ft/motor; or 20–24 turns for ~150 KV).",
              "Terminate in <b>Star (Wye / Y)</b>: solder A+B+C finish leads together, insulate neutral with Kapton + heat shrink, and bring A/B/C start leads to 16–18 AWG silicone phase wires.",
          ],
          note_html='<div class="tip-strip"><b>Firmware Sync:</b> For ~90 KV rewind set <code>MOTOR_KT_NM_PER_A = 0.092f</code> in <code>firmware/include/config.h</code> (default <code>0.055f</code> matches ~150 KV).</div>',
          compact=True,
      )}
      {page_footer("Phase 0 — Mechanical & Motor Prep", 9)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 10 — PHASE 0: PREP CONT. (STEP 3 & STEP 4)
    # -------------------------------------------------------------------------
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 0 — PREP", "Mandatory Stator Short Test & Diametric Encoder Magnet", 10, "blue")}
      {step_block(
          3,
          "Mandatory Multimeter 'OL' Stator Short Check & Varnish",
          [("E07", "Rewound 5008"), ("T4", "Multimeter Ω"), ("T8", "High-Temp Varnish")],
          svg_step3_short_test(),
          [
              "Probe resistance from each phase lead (<b>A, B, C</b>) to the bare aluminum stator core: multimeter <b>MUST read OL (&gt;10 MΩ)</b> on every single motor.",
              "Verify phase-to-phase resistances (<b>R_AB, R_BC, R_CA</b>) match within <b>±3%</b> (confirms equal turn counts across all 3 phases).",
              "Brush high-temp thin epoxy or motor varnish onto end-turns and cure completely so vibration never chafes enamel insulation.",
          ],
          note_html='<div class="warn-strip"><b>STOP IF NOT OL:</b> Even a 1 kΩ stator leak will instantly blow an MKS XDrive Mini MOSFET half-bridge! Strip and rewind any failing stator.</div>',
          compact=True,
      )}
      {step_block(
          4,
          "Glue 6×2.5 mm Diametric Encoder Magnet on Rotor Shaft",
          [("E07", "5008 Rotor"), ("E09", "×1 Diametric Magnet"), ("T7", "CA / Epoxy")],
          svg_step4_magnet_gap(),
          [
              "Confirm you are using the supplied <b>6×2.5 mm diametrically magnetized</b> magnet (poles split side-by-side — test by rolling near another magnet; axial magnets will NOT work!).",
              "Clean rear rotor shaft recess with IPA and bond the magnet dead concentric (<b>≤ 0.2 mm radial runout</b>) using thin epoxy or gel CA.",
              "Verify <b>1.0–1.5 mm axial air gap</b> between the magnet face and the onboard <b>AS5047P</b> IC when MKS XDrive Mini is mounted on backplate standoffs.",
          ],
          note_html='<div class="tip-strip"><b>Runout Tip:</b> Spin the rotor slowly by hand while checking magnet wobble through the Ø16 mm window in <code>qdd_motor_backplate</code> (P05) before adhesive cures.</div>',
          compact=True,
      )}
      {page_footer("Phase 0 — Electrical Verification & Encoder Magnet", 10)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 11 — PHASE 1A: 9:1 PLANETARY QDD ACTUATOR (STEP 5 & STEP 6)
    # -------------------------------------------------------------------------
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 1A • 9:1 QDD", "Bearing Press-Fits, Sun Gear & Planetary Build (×3 P1 / ×12 Full)", 11, "blue")}
      {step_block(
          5,
          "Press 6808-2RS Main & Dual-Stacked 688-2RS Planet Bearings",
          [("P02", "×3"), ("P03", "×1"), ("P04", "×1"), ("M01", "×1 (6808)"), ("M02", "×6 (688)"), ("M06", "3× M3×16 + 3× M3×6")],
          '<img class="asm-img" src="renders/assemblies/step_qdd_bearings.png" alt="Bearing press-fit exploded view"/>',
          [
              "Drive <b>3× M3×16 steel screws</b> coaxially into the Ø2.9 mm cores of <code>qdd_planet_carrier</code> (P04) posts to reinforce shear strength against trot impact loads.",
              "Press <b>2× stacked 688-2RS bearings</b> (2 × 5 mm = 10 mm flush) squarely into each of the 3× <code>qdd_planet_gear</code> (P02) bores (6 bearings/actuator).",
              "Insert carrier (P04) into <code>qdd_ring_housing</code> (P03) from the <b>rear</b>; press <b>6808-2RS</b> (M01) from the front onto both seats and lock outer race with <b>3× M3×6 screws + M3 fender washers</b>.",
          ],
          note_html='<div class="tip-strip"><b>Press-Fit Rule:</b> Press squarely with flat vise jaws—never push through the inner race to seat an outer race!</div>',
          compact=True,
      )}
      {step_block(
          6,
          "Mount 12T Sun Gear & Mesh 3× Planet Gears + PTFE Lube",
          [("P01", "×1"), ("P02", "×3 w/ 688"), ("P03", "×1"), ("P04", "×1"), ("E07", "×1"), ("T5", "Loctite 648/243"), ("T6", "Super Lube")],
          '<img class="asm-img" src="renders/assemblies/step_qdd_geartrain.png" alt="9:1 planetary geartrain exploded view"/>',
          [
              "Bolt <code>qdd_sun_gear</code> (P01) to the 5008 rotor bell front (4× M3×6 on Ø19/16 mm PCD w/ blue <b>Loctite 243</b>) plus a drop of green <b>Loctite 648</b> on the central alignment pilot.",
              "Flip housing rear-up and drop all 3× bearing-equipped <code>qdd_planet_gear</code>s (P02) onto carrier posts, meshing cleanly into the 96T ring teeth (exact integer symmetry: <code>(12+96)/3 = 36</code>).",
              "Apply a <b>light coat</b> of <b>Super Lube 21030</b> PTFE grease on gear teeth — never overpack (excess grease ruins QDD backdrivability).",
          ],
          compact=True,
      )}
      {page_footer("Phase 1A — 9:1 Planetary QDD Mechanical Build (Steps 5–6)", 11)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 12 — PHASE 1A: 9:1 QDD CLOSING & CALIBRATION (STEP 7 & STEP 8)
    # -------------------------------------------------------------------------
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 1A • 9:1 QDD", "Motor Backplate, XDrive Mini FOC & CANSimple Calibration", 12, "blue")}
      {step_block(
          7,
          "Bolt 5008 Motor, Backplate & MKS XDrive Mini FOC",
          [("P05", "×1"), ("E07", "×1"), ("E08", "×1"), ("M06", "4×M3×8 + 6×M3×12"), ("M08", "4× M3×6 Standoffs")],
          '<img class="asm-img" src="renders/assemblies/step_qdd_closing.png" alt="QDD rear motor backplate and XDrive Mini exploded view"/>',
          [
              "Bolt 5008 stator rear to <code>qdd_motor_backplate</code> (P05) with <b>4× M3×8 SHCS</b> (Ø25 or Ø30 mm PCD) + Loctite 243; route the 3 phase leads through the bottom wire slot.",
              "Slide motor + sun gear into housing rear (gently twist rotor to mesh 12T sun into the 3 planets) and torque <b>6× M3×12 SHCS</b> in a star pattern (~0.8 Nm).",
              "Mount <b>MKS XDrive Mini</b> (E08) on 4× standoffs over the Ø16 mm window (1.0–1.5 mm gap to magnet). Hand-spin output hub (wires unplugged): must spin 360° smoothly (~0.15–0.30 Nm backdrive).",
          ],
          compact=True,
      )}
      {step_block(
          8,
          "USB-C FOC Calibration, Node IDs (0–11) & 120 Ω Bus Rule",
          [("E08", "MKS XDrive Mini"), ("E05", "SN65HVD230"), ("T4", "Multimeter 60 Ω")],
          svg_step8_can_bus(),
          [
              "Power <b>one</b> actuator on battery (or unplugged laptop + 24 V / 5 A PSU). In <code>odrivetool==0.5.1.post0</code> set <code>pole_pairs=7</code>, <code>current_lim=25</code>, <code>torque_constant=0.092</code> (~90KV) or <code>0.055</code> (~150KV), <code>can.baud_rate=1000000</code>, <code>heartbeat=10ms</code>, <code>encoder=2ms</code>, <code>iq=10ms</code>.",
              "Set unique <code>node_id</code> (<b>CAN1:</b> FL 0–2, FR 3–5; <b>CAN2:</b> RL 6–8, RR 9–11), run <code>requested_state=3</code> (full calibration), confirm zero errors, set <code>pre_calibrated=True</code> (motor &amp; encoder), and run <code>save_configuration()</code>.",
              "<b>120 Ω Rule:</b> Remove/disable 120 Ω termination on intermediate nodes (<b>0–4</b> &amp; <b>6–10</b>). Keep 120 Ω ONLY at bus ends (SN65HVD230 + Node 5 / Node 11, or Node 2 in Phase 1). Verify <b>60 Ω ± 3 Ω</b> power-off!",
          ],
          note_html='<div class="warn-strip"><b>USB Ground-Loop Warning:</b> Never connect a mains-grounded laptop charger to XDrive USB-C while powered by a grounded bench PSU!</div>',
          compact=True,
      )}
      {page_footer("Phase 1A — QDD Final Assembly & FOC Calibration (Steps 7–8)", 12)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 13 — PHASE 1B: 3-DOF LEG ASSEMBLY (STEP 9 & STEP 10)
    # -------------------------------------------------------------------------
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 1B • 3-DOF LEG", "Hip Module, Thigh, Knee Belt Transmission, Shin & TPU Foot", 13, "blue")}
      {step_block(
          9,
          "Assemble Hip Ab/Ad Bracket & Hip Pitch Output Yoke",
          [("P06", "×1"), ("P07", "×1"), ("QDD", "×2 (Ab/Ad + Hip)"), ("M06", "18× M3×12 SHCS"), ("T5", "Loctite 243")],
          '<img class="asm-img" src="renders/assemblies/step_leg_hip.png" alt="Hip module exploded view"/>',
          [
              "Bolt <code>hip_abad_bracket</code> (P06) vertical pilot recess onto the <b>Ab/Ad QDD</b> (Node 0) output carrier hub using <b>6× M3×12 SHCS</b> on Ø30 mm PCD.",
              "Bolt the <b>Hip Pitch QDD</b> (Node 1) housing onto P06's Ø87 mm circular flange using <b>6× M3×12 SHCS</b> on Ø76.5 mm PCD (body facing inboard, output facing outboard).",
              "Insert <code>hip_pitch_yoke</code> (P07) stepped neck through the Ø58 mm bore onto the Hip Pitch carrier hub; drive <b>6× M3×12 SHCS</b> straight through the Ø38 mm hex-driver access window in the upper clevis ear.",
          ],
          compact=True,
      )}
      {step_block(
          10,
          "Mount Thigh, Knee QDD, 20T Pulleys + 480-3M-09 Belt, Shin & Foot",
          [("P08", "×1"), ("P09", "×1"), ("P10", "×1"), ("QDD", "×1 Knee"), ("M04", "×1 Belt"), ("M05", "×2 20T"), ("M06", "4×M3×30 + 1×M3×22")],
          '<img class="asm-img" src="renders/assemblies/step_leg_lower.png" alt="Lower leg exploded view with belt and TPU foot"/>',
          [
              "Slide <code>thigh_link_210mm</code> (P08) upper tongue into P07's 22.3 mm clevis slot and lock with <b>4× M3×30 SHCS</b> into P07's lower-ear brass inserts.",
              "Bolt <b>Knee QDD</b> (Node 2) onto thigh flange (6× M3×12) and install the 1:1 <b>20T drive &amp; driven pulleys</b> (M05, lock grub screws w/ Loctite 243) + <b>480-3M-09 belt</b> (M04, tension for <b>1.5–2.0 mm</b> mid-span deflection @ 10 N). Attach <code>shin_link_210mm</code> (P09) with 6× M3×12.",
              "Press <code>foot_pad_tpu</code> (P10) fully onto shin's 14×14 mm ankle tenon (exact <code>L_SHIN = 210 mm</code> to sphere center) and lock with <b>1× M3×22 cross-bolt + locknut</b>.",
          ],
          compact=True,
      )}
      {page_footer("Phase 1B — 3-DOF Leg Mechanical Assembly (Steps 9–10)", 13)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 14 — PHASE 1B: DESK TEST BENCH VERIFICATION (STEP 11)
    # -------------------------------------------------------------------------
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 1B • BENCH GATE", "Desk Test Bench Stand & Single-Leg Bring-Up Before Phase 2", 14, "green")}
      <div class="step-card full-step">
        <div class="step-head">
          <div class="step-badge">STEP 11</div>
          <div class="step-title-wrap">
            <div class="step-title">Clamp FL Leg on Phase 1 Test Bench &amp; Pass Go/No-Go Gate</div>
            {bubbles([("P13", "×1 Stand"), ("E04", "Teensy 4.1"), ("E05", "×1 CAN1"), ("W01", "6S LiPo"), ("W09", "30A Fuse"), ("W10", "E-Stop NC")])}
          </div>
        </div>
        <div class="hero-step-img">
          <img src="renders/assemblies/step_phase1_bench.png" alt="Phase 1 desk-clamp test stand with complete 3-DOF FL leg"/>
        </div>
        <div class="two-col-instr">
          <div>
            <div class="col-h">BENCH RIG SETUP &amp; FIRMWARE TESTS</div>
            <ul class="step-bullets">
              <li>Slide <code>phase1_test_bench_stand</code> (P13) onto a sturdy workbench edge (10–45 mm thick). Drop 2× M8 hex nuts into the lower jaw pockets and tighten <b>2× M8×60 bolts</b> (use scrap wood/TPU pad) until rock-solid.</li>
              <li>Bolt the FL <b>Ab/Ad QDD (Node 0)</b> directly to P13's cantilevered front flange (6× M3×12 on Ø76.5 PCD) so the entire 3-DOF leg hangs free with ≥450 mm clearance below the hip.</li>
              <li>Wire Teensy 4.1 (<code>Pin 22/23</code>) → <b>SN65HVD230 #1 (3.3V!)</b> → daisy-chain <b>Nodes 0 → 1 → 2 (120 Ω ON at Node 2)</b>; confirm <b>60 Ω</b> power-off. Wire E-Stop NC to Teensy <code>Pin 2 ↔ GND</code>.</li>
              <li>Flash <code>pio run -e single_actuator_test -t upload</code> (test compliance &amp; E-stop), then <code>pio run -e phase1_single_leg -t upload</code>: hold calibration pose (<code>abd=0, hip=+0.70, knee=-1.40 rad</code>), press <code>z</code> to zero, verify joint signs, press <code>e</code> for 0.4 Hz squat soak!</li>
            </ul>
          </div>
          <div class="gate-box">
            <div class="gate-title">PHASE 1 GO / NO-GO GATE (MUST PASS BEFORE PHASE 2!)</div>
            <div class="chk-row"><span class="chk-sq"></span><span>All 3 FL nodes report <code>active=0x007</code>, zero CAN drops &amp; zero ODrive faults over a 5-min run.</span></div>
            <div class="chk-row"><span class="chk-sq"></span><span>Knee <code>480-3M-09</code> belt shows zero tooth skip under a <b>25 N</b> upward foot push.</span></div>
            <div class="chk-row"><span class="chk-sq"></span><span>Smooth squat tracking with <b>&lt; 3 mm</b> foot-tip backlash and silky backdrivability.</span></div>
            <div class="chk-row"><span class="chk-sq"></span><span>5-min thermal soak (15–20 N foot load): motor <b>&lt; 60 °C</b>, XDrive <b>&lt; 65 °C</b>, housing <b>&lt; 45 °C</b>.</span></div>
            <div class="chk-row"><span class="chk-sq"></span><span>Hardware E-Stop drops leg to limp mode in <b>&lt; 10 ms</b> (Teensy LED rapid strobe).</span></div>
            <div class="gate-foot">Passed all 5 checks? Proceed to order Phase 2 ($1,069.23 delta) and build Steps 12–15!</div>
          </div>
        </div>
      </div>
      {page_footer("Phase 1B — Desk Test Bench Verification (Step 11) • docs/PHASE1_SINGLE_LEG.md", 14)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 15 — PHASE 2A: CARBON-FIBER CHASSIS & 4-LEG INTEGRATION (STEPS 12–13)
    # -------------------------------------------------------------------------
    node_overlay_html = """
    <div class="overlay-wrap">
      <img class="asm-img" src="renders/assemblies/step_chassis_4legs.png" alt="4-leg quadruped integration with Node ID map"/>
      <div class="map-tag mt-fl"><b>FL (CAN1)</b><br/>0: ABD • 1: HIP • 2: KNEE</div>
      <div class="map-tag mt-fr"><b>FR (CAN1) ★</b><br/>3: ABD • 4: HIP • 5: KNEE (120Ω)</div>
      <div class="map-tag mt-rl"><b>RL (CAN2)</b><br/>6: ABD • 7: HIP • 8: KNEE</div>
      <div class="map-tag mt-rr"><b>RR (CAN2) ★</b><br/>9: ABD • 10: HIP • 11: KNEE (120Ω)</div>
    </div>
    """
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 2A • CHASSIS & LEGS", "Carbon-Fiber Rail Frame & Symmetric 4-Leg Mounting", 15, "blue")}
      {step_block(
          12,
          "Wet-Cut 460 mm CF Tubes, Slide Clamps & Central Tray",
          [("M03", "×2 CF Tubes"), ("P11", "×4 (2 Norm + 2 Mirr)"), ("P12", "×1 Tray"), ("M06", "8× M3×20 Pinch"), ("T7", "Thin CA Glue")],
          '<img class="asm-img" src="renders/assemblies/step_chassis_frame.png" alt="Exploded CF tubes, 4 tube clamps, and central electronics tray"/>',
          [
              "<b>WET-CUT ONLY</b> (wear N95/P100 + goggles): trim both 16×14×500 mm 3K CF tubes (M03) to exact <b>460.0 mm</b> and seal all 4 cut ends with thin CA glue.",
              "Slide <b>2× normal + 2× X-mirrored</b> <code>chassis_tube_clamp</code>s (P11) onto the twin tubes (130 mm center-to-center) flanking <code>electronics_battery_tray</code> (P12).",
              "Square the frame before tightening pinch bolts (~1.0 Nm, never crush CF!): verify longitudinal hip pitch spacing = <b>400.0 mm ± 0.5 mm</b> and matching diagonals within <b>≤ 1.0 mm</b>.",
          ],
          compact=True,
      )}
      {step_block(
          13,
          "Bolt FL / FR / RL / RR Legs & Audit Dual-CAN Node Map",
          [("Legs", "2× Left + 2× Right"), ("M06", "24× M3×12 SHCS"), ("T5", "Loctite 243")],
          node_overlay_html,
          [
              "<b>Mirror Check:</b> Assemble 2 Left legs (<b>FL, RL</b>) and 2 Right legs (<b>FR, RR</b>) so all four knees point <b>backward</b> in the mammal/dog standing posture (<code>q1 &gt; 0, q2 &lt; 0</code>).",
              "Bolt all 4 Ab/Ad QDD housings into their corner tube clamps (6× M3×12 each) matching the exact Node ID map above (<b>CAN1:</b> 0–5, 120 Ω on Node 5; <b>CAN2:</b> 6–11, 120 Ω on Node 11).",
              "Route each leg's 3× XT30 power leads + CAN daisy-chain with generous service loops across the abduction hinge; sweep <code>±0.65 rad</code> by hand to confirm zero wire pinching.",
          ],
          compact=True,
      )}
      {page_footer("Phase 2A — Carbon-Fiber Chassis & 4-Leg Integration (Steps 12–13) • docs/ASSEMBLY.md", 15)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 16 — PHASE 2B: ELECTRONICS BAY POPULATION (STEP 14)
    # -------------------------------------------------------------------------
    elec_bay_overlay = """
    <div class="overlay-wrap bay-wrap">
      <img class="asm-img" src="renders/assemblies/step_electronics_bay.png" alt="Populated central electronics and battery tray"/>
      <div class="bay-tag bt-pi"><b>E01 + E02</b> Pi 5 + Cooler<br/><span>M2.5 Nylon Standoffs</span></div>
      <div class="bay-tag bt-estop"><b>W10</b> 22mm E-Stop<br/><span>Top Rear Deck</span></div>
      <div class="bay-tag bt-imu"><b>E06</b> BNO086 IMU<br/><span>Center • +X Fwd +Y Left</span></div>
      <div class="bay-tag bt-pdb"><b>W05 + W06 + W07</b><br/><span>CANPDB + 2×1000µF + TVS</span></div>
      <div class="bay-tag bt-teensy"><b>E04 + 2× E05</b><br/><span>Teensy 4.1 + 3.3V CAN1/2</span></div>
      <div class="bay-tag bt-lipo"><b>W01</b> 6S 5000mAh LiPo<br/><span>Lower Bay + Velcro Straps</span></div>
    </div>
    """
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 2B • ELECTRONICS BAY", "Populate Central Battery Cradle & Upper Compute Deck", 16, "orange")}
      <div class="step-card full-step">
        <div class="step-head">
          <div class="step-badge">STEP 14</div>
          <div class="step-title-wrap">
            <div class="step-title">Mount Compute, IMU, PDB, Bulk Caps, TVS, Relay, E-Stop &amp; 6S LiPo</div>
            {bubbles([("P12", "Tray"), ("E01–E06", "Compute+IMU"), ("W01", "6S LiPo"), ("W03–W11", "Power+Safety"), ("M08", "M2.5 Nylon")])}
          </div>
        </div>
        <div class="hero-step-img">{elec_bay_overlay}</div>
        <div class="two-col-instr">
          <div>
            <div class="col-h">LOWER BAY &amp; HIGH-CURRENT STACK</div>
            <ul class="step-bullets">
              <li><b>6S LiPo (W01):</b> Slide into P12's lower cradle (158×58×48 mm) over a non-slip silicone pad and cinch tightly with 2–3 wide Velcro straps through the floor/deck slots so CG sits at <code>(x=0, y=0)</code>.</li>
              <li><b>CANPDB Prep (W05):</b> Before bolting down (45×45 mm M3 standoffs), solder <b>2× 1000 µF 35V low-ESR caps (W06)</b> (<code>−</code> stripe to GND!) and <b>1× SMBJ28A TVS diode (W07)</b> (<b>cathode band to +24V!</b>) directly across PDB <code>24V / GND</code> pads.</li>
              <li><b>Fuse, Relay &amp; E-Stop (W08–W11):</b> Install <b>XT90-S → 60 A MAXI Fuse → 70 A Relay (pins 30/87) → PDB</b> in 10–12 AWG. Mount the <b>22 mm Mushroom E-Stop</b> prominently on the top rear deck.</li>
            </ul>
          </div>
          <div>
            <div class="col-h">UPPER COMPUTE, IMU &amp; ISOLATED 5 V RAIL</div>
            <ul class="step-bullets">
              <li><b>5V/5A UBEC (W03 + W04):</b> Tap UBEC input <b>upstream of the 70 A motor relay</b> so Pi 5 &amp; Teensy telemetry stay alive when E-stop is slapped! Solder 18 AWG output to USB-C breakout (#5978).</li>
              <li><b>Pi 5 + Cooler (E01–E03):</b> Attach Official Active Cooler, insert flashed 64 GB microSDXC, and bolt onto P12's 58×49 mm bosses with <b>M2.5 nylon standoffs (M08)</b> for electrical isolation.</li>
              <li><b>Teensy 4.1 + Dual CAN (E04, 2× E05):</b> Snap Teensy into the 62×19 mm rails; link to Pi 5 with short USB-A→µUSB (E12). Keep 22 AWG twisted CAN leads away from 12/16 AWG motor cables.</li>
              <li><b>BNO086 IMU (E06):</b> Mount rigidly at chassis center aligned strictly to body frame (<b>+X forward, +Y left, +Z up</b>), away from PDB power traces.</li>
            </ul>
          </div>
        </div>
      </div>
      {page_footer("Phase 2B — Electronics Bay Integration (Step 14) • docs/ASSEMBLY.md", 16)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 17 — PHASE 2B: FULL COLOR-CODED WIRING SCHEMATIC (STEP 15)
    # -------------------------------------------------------------------------
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 2B • FULL WIRING", "24V Power, E-Stop Contactor, 5V UBEC, IMU & Dual 1 Mbps CAN", 17, "orange")}
      <div class="step-head" style="margin-bottom:2.5mm;">
        <div class="step-badge">STEP 15</div>
        <div class="step-title-wrap">
          <div class="step-title">Wire Complete Power Distribution, Safety Loop &amp; Dual-CAN Buses</div>
          {bubbles([("W01–W14", "Full Harness"), ("E01/E04/E05/E06", "Logic & Buses"), ("E08", "12× FOC Drivers")])}
        </div>
      </div>

      <div class="wiring-svg-box">
        {svg_step15_full_wiring()}
      </div>

      <div class="pinout-duo">
        <div>
          <div class="col-h">TEENSY 4.1 EXACT PINOUT (<code>firmware/include/config.h</code>)</div>
          <table class="mini-table">
            <tr><th>Teensy Pin</th><th>Signal</th><th>Connects To</th></tr>
            <tr><td><code>Pin 22 / 23</code></td><td>CAN1 TX / RX</td><td>SN65HVD230 #1 CTX / CRX (Front 0–5)</td></tr>
            <tr><td><code>Pin 1 / 0</code></td><td>CAN2 TX / RX</td><td>SN65HVD230 #2 CTX / CRX (Rear 6–11)</td></tr>
            <tr><td><code>Pin 2</code></td><td>ESTOP_IN</td><td>E-Stop Aux NC Contact ↔ GND (Pullup)</td></tr>
            <tr><td><code>3.3V / GND</code></td><td>Logic Power</td><td>SN65HVD230 #1 &amp; #2 VCC (<b>NEVER 5V!</b>)</td></tr>
            <tr><td><code>Pin 4 / 13</code></td><td>Buzzer / LED</td><td>Optional 3.3V Piezo / SafetyState LED</td></tr>
            <tr><td><code>Micro-USB</code></td><td>COBS Bridge</td><td>Pi 5 USB-A (Data + 5V; cut VUSB if VIN)</td></tr>
          </table>
        </div>
        <div>
          <div class="col-h">BNO086 IMU → RASPBERRY PI 5 (I2C1 @ 400 kHz)</div>
          <table class="mini-table">
            <tr><th>BNO086</th><th>Pi 5 Header</th><th>Function / Notes</th></tr>
            <tr><td><code>VIN / 3V3</code></td><td>Pin 1 (3.3V)</td><td>Logic &amp; sensor power (Qwiic Red)</td></tr>
            <tr><td><code>GND</code></td><td>Pin 6 (GND)</td><td>Ground reference (Qwiic Black)</td></tr>
            <tr><td><code>SDA</code></td><td>Pin 3 (GPIO 2)</td><td>I2C1_SDA (Qwiic Blue) • Addr <code>0x4A</code></td></tr>
            <tr><td><code>SCL</code></td><td>Pin 5 (GPIO 3)</td><td>I2C1_SCL (Qwiic Yellow) • PS0/PS1=LOW</td></tr>
          </table>
          <div class="warn-strip" style="margin-top:2.2mm;"><b>Double-Check Polarity:</b> Reverse DC+/DC− on an XT30 instantly destroys an MKS XDrive Mini! Verify every connector with a multimeter before plugging in.</div>
        </div>
      </div>
      {page_footer("Phase 2B — Full Wiring & Pinout Specification (Step 15) • electronics/WIRING.md", 17)}
    </section>
    """)

    # -------------------------------------------------------------------------
    # PAGE 18 — PHASE 2C: PRINTABLE PRE-POWER SAFETY & FIRST STAND-UP CHECKLIST
    # -------------------------------------------------------------------------
    pages.append(f"""
    <section class="page">
      {page_header("PHASE 2C — COMMISSIONING CHECKLIST", "Pre-Power Safety Audit, Bring-Up & First Stand-Up", 18, "green")}
      <div class="section-intro">Print and check off <b>every single box in strict order</b> before ever connecting the 6S LiPo battery or arming the robot on the floor! Place the robot on a padded stand with all 4 legs hanging free for Stages 1–6.</div>

      <div class="checklist-grid">
        <div class="chk-section">
          <div class="chk-sec-head sh-red">1. POWER-OFF CONTINUITY &amp; POLARITY AUDIT (BATTERY DISCONNECTED)</div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Visual Polarity Audit:</b> Verify every XT90-S, XT30, PDB pad, 1000 µF cap (<code>−</code> stripe → GND), SMBJ28A TVS (cathode band → <code>+24V</code>), and UBEC in/out polarity.</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Main 24V Bus Short Check:</b> Probe across PDB <code>24V+</code> and <code>GND</code> in Ω mode — capacitance charges upward to <b>&gt; 10 kΩ</b>. <b>STOP</b> if &lt; 100 Ω!</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Logic Rail Short Check:</b> Probe UBEC <code>5V ↔ GND</code> (Pi 5 unplugged) → <b>&gt; 1 kΩ</b>. Probe Teensy <code>3.3V ↔ GND</code> → <b>&gt; 500 Ω</b>.</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Dual-CAN Termination Check (Power OFF):</b> Measure <code>CAN1_H ↔ CAN1_L</code> = <b>60 Ω ± 3 Ω</b> AND <code>CAN2_H ↔ CAN2_L</code> = <b>60 Ω ± 3 Ω</b>.</div></div>
        </div>

        <div class="chk-section">
          <div class="chk-sec-head sh-orange">2. ISOLATED 5 V UBEC, LOGIC &amp; E-STOP TEST (MOTOR XT30s UNPLUGGED)</div>
          <div class="chk-item"><span class="chk-box"></span><div><b>UBEC Voltage Verification (Pi 5 UNPLUGGED!):</b> Feed 24.0 V / 0.5 A current-limited bench PSU → confirm USB-C breakout reads exactly <b>5.00 V – 5.15 V</b> with correct polarity before plugging Pi 5.</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Pi 5, Teensy &amp; IMU Check:</b> Boot Pi 5 + Teensy 4.1 (<code>pio run -e full_12dof_bridge -t upload</code>). Confirm Teensy LED blinks slowly (<code>DISARMED</code>) and <code>sudo i2cdetect -y 1</code> detects BNO086 at <b>0x4a</b>.</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Hardware E-Stop Cut Test:</b> Slap the red 22 mm mushroom switch → confirm 70 A relay clicks open immediately AND Teensy LED switches to rapid strobe (<code>ESTOP</code>). Twist to release.</div></div>
        </div>

        <div class="chk-section">
          <div class="chk-sec-head sh-blue">3. ONE-BY-ONE XT30 SMOKE TEST &amp; 12-DOF ZERO CALIBRATION</div>
          <div class="chk-item"><span class="chk-box"></span><div><b>One-by-One FOC Bring-Up (24.0 V, 2.0 A PSU Limit):</b> Plug in <b>one</b> MKS XDrive Mini XT30 at a time (~40–60 mA idle each; ~0.6 A total for 12). Verify telemetry reports <code>active_mask == 0x0FFF</code> and <code>fault_mask == 0x0000</code>.</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Joint Sign Audit (Motors DISARMED):</b> Move all 12 joints by hand: Abduction leftward = <code>+q0</code>, Thigh backward = <code>+q1</code>, Knee tucking = <code>−q2</code>. Fix any inverted sign in <code>JOINT_CFG[i].dir</code>.</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Crouched Home Zeroing &amp; IMU Level:</b> Seat robot flat in crouched home pose (<code>[0, +0.70, -1.40]</code>), record/save <code>zero_turns</code>, confirm all 4 legs match within ±0.02 rad, and run <code>imu.tare_level()</code>.</div></div>
        </div>

        <div class="chk-section">
          <div class="chk-sec-head sh-green">4. 6S LIPO HANDOVER, FIRST CROUCH &amp; PROGRESSIVE STAND-UP</div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Battery Handover:</b> Disconnect bench PSU, confirm E-stop is <b>PRESSED</b>, plug in balanced 6S LiPo via <b>XT90-S</b> (3.85–4.20 V/cell), twist E-stop to release, and verify <code>bus_voltage = 22.0–25.2 V</code>.</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>Air Test on Stand (Half Gains):</b> Run <code>python -m quadruped.teleop --port /dev/ttyACM0 --no-imu</code>. Test <code>1</code> (Sit) → <code>e</code> (Arm) → <code>2</code> (Stand) → <code>3</code> (Trot diagonal pairs FL+RR / FR+RL).</div></div>
          <div class="chk-item"><span class="chk-box"></span><div><b>First Ground Stand (High-Traction Mat + Loose Overhead Tether):</b> Nominal gains (<code>KP=32/35/35, KD=1.1/1.2/1.2</code>). Start in <code>SIT</code>, press <code>e</code> → <code>2</code> (Stand, ~4–8 A draw, 0.30 m height). Enable IMU leveling (<code>i</code>) before in-place trot!</div></div>
        </div>
      </div>

      <div class="signoff-bar">
        <span><b>BUILDER SIGN-OFF:</b> _______________________</span>
        <span><b>DATE:</b> ____ / ____ / ______</span>
        <span><b>FIRST STAND V_BUS:</b> ______ V</span>
      </div>
      {page_footer("Phase 2C — Pre-Power & Commissioning Sign-Off", 18)}
    </section>
    """)

    css = """
    @page {
      size: A4 portrait;
      margin: 0;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 210mm;
      background: #ffffff;
      color: #14181F;
      font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    code {
      font-family: "Consolas", "Courier New", monospace;
      font-size: 0.92em;
      background: #EDF1F5;
      padding: 0.3mm 1.1mm;
      border-radius: 1mm;
      color: #0F172A;
    }

    /* EXACT A4 PAGE FRAME */
    .page {
      width: 210mm;
      height: 297mm;
      padding: 11mm 12mm 12mm 12mm;
      background: #ffffff;
      position: relative;
      page-break-after: always;
      break-after: page;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }
    .page:last-child { page-break-after: auto; break-after: auto; }

    /* HEADER & FOOTER */
    .page-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 2px solid #14181F;
      padding-bottom: 2.2mm;
      margin-bottom: 3.2mm;
      flex-shrink: 0;
    }
    .ph-left { display: flex; align-items: center; gap: 2.8mm; }
    .ph-title { font-size: 11.8pt; font-weight: 800; letter-spacing: -0.01em; color: #14181F; white-space: nowrap; }
    .ph-num { font-size: 17pt; font-weight: 900; color: #14181F; line-height: 1; white-space: nowrap; }
    .phase-pill {
      display: inline-block;
      padding: 1mm 2.4mm;
      border-radius: 1.2mm;
      font-size: 7.1pt;
      font-weight: 900;
      letter-spacing: 0.04em;
      color: #ffffff;
      text-transform: uppercase;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .pill-blue { background: #0058A3; }
    .pill-green { background: #1A7F4B; }
    .pill-orange { background: #E66A15; }
    .pill-dark { background: #14181F; }

    .page-footer {
      position: absolute;
      left: 12mm; right: 12mm; bottom: 5.5mm;
      border-top: 1px solid #CBD5E1;
      padding-top: 1.5mm;
      display: flex;
      justify-content: space-between;
      font-size: 6.8pt;
      color: #64748B;
      font-weight: 600;
      white-space: nowrap;
    }

    .section-intro {
      font-size: 8.3pt;
      line-height: 1.38;
      color: #334155;
      margin-bottom: 3.5mm;
      flex-shrink: 0;
    }

    /* ================= COVER PAGE ================= */
    .cover-page { padding: 13mm 14mm 12mm 14mm; justify-content: space-between; }
    .cover-topbar {
      display: flex; justify-content: space-between; align-items: center;
      border-bottom: 3px solid #14181F; padding-bottom: 3mm;
    }
    .cover-brand { display: flex; align-items: center; gap: 3.5mm; }
    .ikea-box {
      background: #0058A3; color: #FFDA1A; font-weight: 900; font-size: 13pt;
      padding: 1.6mm 3.6mm; border-radius: 1.5mm; letter-spacing: 0.05em;
    }
    .cover-series { font-size: 8.5pt; font-weight: 800; letter-spacing: 0.08em; color: #334155; }
    .cover-rev { font-size: 8.5pt; font-weight: 800; color: #14181F; border: 1.5px solid #14181F; padding: 1mm 2.5mm; border-radius: 1mm; }

    .cover-hero-title { margin-top: 4mm; text-align: left; }
    .cover-hero-title h1 { font-size: 34pt; font-weight: 900; letter-spacing: -0.02em; line-height: 1.02; color: #14181F; }
    .cover-subtitle { font-size: 14.5pt; font-weight: 700; color: #0058A3; margin-top: 1.2mm; }

    .cover-art-box {
      position: relative;
      height: 122mm;
      border: 1.5px solid #CBD5E1;
      border-radius: 3mm;
      background: #FFFFFF;
      display: flex; align-items: center; justify-content: center;
      margin: 4mm 0;
      overflow: hidden;
    }
    .cover-art-box img { max-width: 96%; max-height: 95%; object-fit: contain; }
    .cover-dim-pill {
      position: absolute;
      background: #FFFFFF; border: 1.5px solid #0058A3; color: #0058A3;
      font-size: 8pt; font-weight: 900; padding: 0.8mm 2.2mm; border-radius: 1.2mm;
    }
    .dim-l { bottom: 3.5mm; left: 5mm; }
    .dim-w { bottom: 3.5mm; right: 5mm; }
    .dim-h { top: 4mm; right: 5mm; }

    .cover-phases { display: grid; grid-template-columns: 1fr 1fr; gap: 4mm; margin-bottom: 3.5mm; }
    .phase-summary-card {
      border: 1.6px solid #14181F; border-radius: 2.5mm; padding: 3.5mm 4mm; background: #F8FAFC;
    }
    .p1-card { border-top: 4px solid #1A7F4B; }
    .full-card { border-top: 4px solid #0058A3; }
    .ps-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 2mm; }
    .ps-price { font-size: 13pt; font-weight: 900; color: #14181F; }
    .phase-summary-card p { font-size: 7.9pt; line-height: 1.4; color: #1E293B; margin-bottom: 2.5mm; }
    .ps-tags { display: flex; flex-wrap: wrap; gap: 1.5mm; }
    .ps-tags span {
      font-size: 6.7pt; font-weight: 800; background: #FFFFFF; border: 1px solid #CBD5E1;
      padding: 0.6mm 1.8mm; border-radius: 1mm; color: #334155;
    }

    .cover-specs-bar {
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 2.5mm;
      background: #14181F; color: #FFFFFF; border-radius: 2mm; padding: 3mm 3.5mm;
    }
    .spec-cell { border-right: 1px solid #334155; padding-right: 2mm; }
    .spec-cell:last-child { border-right: none; }
    .spec-k { font-size: 6.2pt; font-weight: 700; color: #94A3B8; letter-spacing: 0.05em; }
    .spec-v { font-size: 9pt; font-weight: 900; color: #FFFFFF; margin-top: 0.5mm; }

    .cover-footer {
      display: flex; justify-content: space-between; font-size: 6.8pt; color: #64748B;
      border-top: 1px solid #CBD5E1; padding-top: 2mm; margin-top: 2mm;
    }

    /* ================= PAGE 2: TOOLS & SAFETY ================= */
    .tools-grid {
      display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; margin-bottom: 4.5mm;
    }
    .tool-card {
      border: 1.4px solid #CBD5E1; border-radius: 2mm; padding: 2.5mm 3mm; background: #FFFFFF;
      display: flex; flex-direction: column; align-items: center; text-align: center;
    }
    .tool-svg { width: 26mm; height: 20mm; margin-bottom: 1.2mm; }
    .tool-name { font-size: 8.2pt; font-weight: 800; color: #14181F; margin-bottom: 0.8mm; }
    .tool-desc { font-size: 7pt; line-height: 1.32; color: #475569; }

    .safety-header {
      background: #14181F; color: #FFFFFF; font-size: 8.5pt; font-weight: 900;
      letter-spacing: 0.05em; padding: 1.6mm 3.5mm; border-radius: 1.5mm; margin-bottom: 2.8mm;
    }
    .safety-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 3mm; }
    .safety-box {
      display: flex; gap: 2.8mm; padding: 2.8mm 3.2mm; border-radius: 2mm; border: 1.8px solid;
      align-items: flex-start;
    }
    .sb-orange { background: #FFF4EB; border-color: #E66A15; }
    .sb-red { background: #FDECEC; border-color: #D92B2B; }
    .sb-icon {
      flex-shrink: 0; width: 8.5mm; height: 8.5mm; border-radius: 50%;
      display: flex; align-items: center; justify-content: center;
      font-weight: 900; font-size: 8.5pt; color: #FFFFFF;
    }
    .sb-orange .sb-icon { background: #E66A15; }
    .sb-red .sb-icon { background: #D92B2B; }
    .sb-title { font-size: 7.7pt; font-weight: 900; color: #14181F; margin-bottom: 0.8mm; }
    .sb-text { font-size: 7.1pt; line-height: 1.35; color: #1E293B; }

    /* ================= PARTS INVENTORY GRIDS ================= */
    .inv-grid-4x2 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 2.8mm; }
    .inv-grid-3x2 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3.2mm; }
    .inv-grid-3x3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3.2mm; }
    .inv-grid-3x4 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2.8mm; }

    .inv-card {
      border: 1.4px solid #CBD5E1; border-radius: 2mm; padding: 2.2mm 2.5mm;
      background: #FFFFFF; display: flex; flex-direction: column;
    }
    .printed-card { min-height: 92mm; justify-content: space-between; }
    .inv-grid-3x2 .printed-card { min-height: 78mm; }
    .inv-grid-3x3 .vec-card { min-height: 67mm; }
    .inv-grid-3x4 .vec-card { min-height: 52.5mm; }
    .inv-grid-4x2 .vec-card { min-height: 50mm; }

    .inv-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.2mm; }
    .id-badge {
      font-size: 8pt; font-weight: 900; padding: 0.5mm 2mm; border-radius: 1mm; color: #FFFFFF;
    }
    .id-p { background: #14181F; }
    .id-e { background: #1A7F4B; }
    .id-w { background: #E66A15; }
    .id-m { background: #0058A3; }

    .qty-pills { display: flex; gap: 1mm; font-size: 6.4pt; font-weight: 800; }
    .q-p1 { background: #EAF7F0; color: #1A7F4B; border: 1px solid #86EFAC; padding: 0.4mm 1.3mm; border-radius: 0.9mm; }
    .q-full { background: #EBF4FC; color: #0058A3; border: 1px solid #93C5FD; padding: 0.4mm 1.3mm; border-radius: 0.9mm; }

    .inv-img-wrap {
      height: 52mm; display: flex; align-items: center; justify-content: center; margin: 1mm 0 1.5mm 0;
    }
    .inv-grid-3x2 .inv-img-wrap { height: 42mm; }
    .inv-img-wrap img { max-width: 100%; max-height: 100%; object-fit: contain; }

    .inv-svg-wrap { height: 24mm; display: flex; align-items: center; justify-content: center; margin: 0.5mm 0 1mm 0; }
    .inv-grid-3x3 .inv-svg-wrap { height: 34mm; }
    .inv-grid-3x2 .inv-svg-wrap { height: 30mm; }
    .inv-grid-4x2 .inv-svg-wrap { height: 23mm; }

    .inv-name { font-size: 8pt; font-weight: 800; color: #14181F; line-height: 1.2; }
    .inv-file { font-family: "Consolas", monospace; font-size: 6.3pt; color: #0058A3; margin-top: 0.5mm; word-break: break-all; }
    .inv-meta { display: flex; justify-content: space-between; align-items: center; margin-top: 1.2mm; }
    .mat-tag { font-size: 6.2pt; font-weight: 800; padding: 0.4mm 1.4mm; border-radius: 0.8mm; }
    .tag-petg { background: #EDF1F5; color: #1E293B; }
    .tag-tpu { background: #FFF4EB; color: #C2410C; border: 1px solid #FDBA74; }
    .mass-tag { font-size: 7pt; font-weight: 800; color: #14181F; }
    .inv-sub { font-size: 6.7pt; color: #475569; line-height: 1.28; margin-top: 0.8mm; }

    .summary-card { background: #F8FAFC; border-color: #14181F; justify-content: space-between; }
    .sum-title { font-size: 8.4pt; font-weight: 900; color: #0058A3; border-bottom: 1.5px solid #0058A3; padding-bottom: 1mm; margin-bottom: 1.5mm; }
    .sum-block { margin-bottom: 1.8mm; }
    .sum-h { font-size: 7.4pt; font-weight: 800; color: #14181F; margin-bottom: 0.5mm; }
    .sum-line { font-size: 6.9pt; color: #334155; line-height: 1.32; }
    .sum-tip { font-size: 6.8pt; background: #EBF4FC; color: #0058A3; padding: 1.4mm 2mm; border-radius: 1.2mm; }

    .slicer-strip {
      margin-top: 4mm; display: grid; grid-template-columns: repeat(4, 1fr); gap: 2mm;
      background: #14181F; color: #FFFFFF; padding: 2.2mm 3mm; border-radius: 1.5mm; font-size: 7.3pt;
    }
    .footnote-bar {
      margin-top: auto; margin-bottom: 5mm;
      background: #F8FAFC; border-left: 3px solid #0058A3; padding: 1.8mm 3mm;
      font-size: 7.4pt; color: #334155; line-height: 1.35;
    }

    .scale-guide-wrap { margin-top: 4.5mm; display: flex; justify-content: center; }

    /* TABLES */
    .ikea-table { width: 100%; border-collapse: collapse; font-size: 7.4pt; }
    .ikea-table th {
      background: #14181F; color: #FFFFFF; text-align: left; padding: 1.6mm 2.2mm; font-weight: 800;
    }
    .ikea-table td { border-bottom: 1px solid #CBD5E1; padding: 1.5mm 2.2mm; color: #1E293B; }
    .ikea-table tr:nth-child(even) td { background: #F8FAFC; }

    .mini-table { width: 100%; border-collapse: collapse; font-size: 6.8pt; margin-top: 1.5mm; }
    .mini-table th { background: #EDF1F5; color: #14181F; text-align: left; padding: 1mm 1.6mm; border-bottom: 1.2px solid #94A3B8; }
    .mini-table td { padding: 0.9mm 1.6mm; border-bottom: 1px solid #E2E8F0; color: #1E293B; }

    /* ================= STEP-BY-STEP CARDS ================= */
    .step-card {
      border: 1.6px solid #14181F; border-radius: 2.5mm; padding: 3.2mm 3.6mm;
      margin-bottom: 3.8mm; background: #FFFFFF;
    }
    .step-card.compact {
      padding: 3.2mm 3.6mm; margin-bottom: 4.5mm;
      flex: 1; display: flex; flex-direction: column; justify-content: space-between;
    }
    .step-card.compact:last-of-type { margin-bottom: 7mm; }
    .step-card.full-step { flex: 1; margin-bottom: 6mm; display: flex; flex-direction: column; justify-content: space-between; }

    .step-head { display: flex; align-items: flex-start; gap: 3mm; margin-bottom: 2.4mm; }
    .step-badge {
      background: #14181F; color: #FFFFFF; font-size: 11pt; font-weight: 900;
      padding: 1.4mm 3.2mm; border-radius: 1.5mm; white-space: nowrap; flex-shrink: 0;
    }
    .step-title-wrap { flex: 1; }
    .step-title { font-size: 11pt; font-weight: 800; color: #14181F; line-height: 1.15; margin-bottom: 1.2mm; }

    .bubble-row { display: flex; flex-wrap: wrap; gap: 1.4mm; }
    .part-bubble {
      font-size: 7pt; font-weight: 700; padding: 0.5mm 2mm; border-radius: 10mm; border: 1.3px solid;
      background: #FFFFFF;
    }
    .b-part { border-color: #14181F; color: #14181F; background: #F8FAFC; }
    .b-elec { border-color: #1A7F4B; color: #1A7F4B; background: #EAF7F0; }
    .b-pwr { border-color: #E66A15; color: #C2410C; background: #FFF4EB; }
    .b-mech { border-color: #0058A3; color: #0058A3; background: #EBF4FC; }
    .b-tool { border-color: #64748B; color: #334155; background: #F1F5F9; }

    .step-body { display: grid; grid-template-columns: 1.25fr 1fr; gap: 3.8mm; align-items: center; flex: 1; }
    .step-visual {
      border: 1px solid #E2E8F0; border-radius: 2mm; padding: 1.8mm; background: #FFFFFF;
      display: flex; align-items: center; justify-content: center; min-height: 60mm;
    }
    .step-card.compact .step-visual { height: 84mm; }
    .asm-img { max-width: 100%; max-height: 100%; object-fit: contain; display: block; }

    .step-instructions { display: flex; flex-direction: column; justify-content: center; }
    .step-bullets { padding-left: 4.2mm; font-size: 7.8pt; line-height: 1.42; color: #1E293B; }
    .step-bullets li { margin-bottom: 1.8mm; }
    .step-bullets li:last-child { margin-bottom: 0; }

    .tip-strip {
      margin-top: 2mm; background: #EBF4FC; border-left: 3px solid #0058A3;
      padding: 1.4mm 2.2mm; font-size: 7.2pt; color: #0F172A; line-height: 1.32;
    }
    .warn-strip {
      margin-top: 2mm; background: #FDECEC; border-left: 3px solid #D92B2B;
      padding: 1.4mm 2.2mm; font-size: 7.2pt; color: #7F1D1D; line-height: 1.32;
    }

    /* FULL-PAGE STEP LAYOUTS (Pages 14 & 16) */
    .hero-step-img {
      height: 112mm; border: 1px solid #E2E8F0; border-radius: 2mm;
      display: flex; align-items: center; justify-content: center;
      margin-bottom: 3.5mm; background: #FFFFFF; padding: 2mm;
    }
    .hero-step-img img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .two-col-instr { display: grid; grid-template-columns: 1.05fr 1fr; gap: 4mm; align-items: start; }
    .col-h {
      font-size: 8.2pt; font-weight: 900; color: #0058A3; letter-spacing: 0.03em;
      border-bottom: 1.5px solid #0058A3; padding-bottom: 0.8mm; margin-bottom: 2mm;
    }

    /* GO / NO-GO GATE BOX */
    .gate-box {
      border: 2px solid #1A7F4B; border-radius: 2mm; padding: 2.8mm 3.2mm; background: #F4FBF7;
    }
    .gate-title { font-size: 8pt; font-weight: 900; color: #1A7F4B; margin-bottom: 2mm; }
    .chk-row { display: flex; gap: 2mm; align-items: flex-start; font-size: 7.4pt; line-height: 1.35; margin-bottom: 1.6mm; }
    .chk-sq { width: 3.5mm; height: 3.5mm; border: 1.4px solid #1A7F4B; border-radius: 0.6mm; flex-shrink: 0; margin-top: 0.4mm; background: #FFFFFF; }
    .gate-foot { margin-top: 2mm; font-size: 7.2pt; font-weight: 800; color: #14532D; background: #DCFCE7; padding: 1.2mm 2mm; border-radius: 1mm; }

    /* OVERLAY CALLOUT TAGS ON 3D RENDERS */
    .overlay-wrap { position: relative; width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }
    .map-tag {
      position: absolute; background: rgba(255,255,255,0.95); border: 1.4px solid #0058A3;
      border-radius: 1.4mm; padding: 0.9mm 1.8mm; font-size: 6.3pt; line-height: 1.22; color: #14181F;
    }
    .mt-fl { top: 2mm; left: 2mm; }
    .mt-fr { bottom: 2mm; left: 2mm; border-color: #1A7F4B; }
    .mt-rl { top: 2mm; right: 2mm; }
    .mt-rr { bottom: 2mm; right: 2mm; border-color: #1A7F4B; }

    .bay-tag {
      position: absolute; background: rgba(255,255,255,0.96); border: 1.4px solid #14181F;
      border-radius: 1.4mm; padding: 1mm 2.2mm; font-size: 7.2pt; line-height: 1.25; color: #14181F;
    }
    .bay-tag span { font-size: 6.4pt; color: #475569; font-weight: 600; }
    .bt-pi { top: 3mm; right: 30mm; border-color: #1A7F4B; }
    .bt-estop { top: 3mm; right: 2mm; border-color: #D92B2B; }
    .bt-imu { top: 22mm; left: 3mm; border-color: #E66A15; }
    .bt-pdb { bottom: 24mm; right: 3mm; border-color: #0058A3; }
    .bt-teensy { top: 3mm; left: 3mm; border-color: #0058A3; }
    .bt-lipo { bottom: 3mm; left: 3mm; border-color: #0058A3; }

    /* PAGE 17 WIRING */
    .wiring-svg-box { height: 158mm; margin-bottom: 3.5mm; display: flex; align-items: center; justify-content: center; }
    .pinout-duo { display: grid; grid-template-columns: 1.15fr 1fr; gap: 4mm; }

    /* PAGE 18 CHECKLIST */
    .checklist-grid { display: flex; flex-direction: column; gap: 3.2mm; flex: 1; }
    .chk-section { border: 1.5px solid #CBD5E1; border-radius: 2mm; overflow: hidden; }
    .chk-sec-head {
      padding: 1.6mm 3mm; font-size: 8.2pt; font-weight: 900; color: #FFFFFF; letter-spacing: 0.03em;
    }
    .sh-red { background: #D92B2B; }
    .sh-orange { background: #E66A15; }
    .sh-blue { background: #0058A3; }
    .sh-green { background: #1A7F4B; }

    .chk-item {
      display: flex; gap: 2.8mm; align-items: flex-start; padding: 2mm 3mm;
      border-bottom: 1px solid #E2E8F0; font-size: 7.8pt; line-height: 1.38; color: #1E293B;
    }
    .chk-item:last-child { border-bottom: none; }
    .chk-box {
      width: 4.5mm; height: 4.5mm; border: 1.8px solid #14181F; border-radius: 0.8mm;
      flex-shrink: 0; margin-top: 0.3mm; background: #FFFFFF;
    }

    .signoff-bar {
      margin-top: 3mm; margin-bottom: 5.5mm;
      display: flex; justify-content: space-between; align-items: center;
      border: 1.6px solid #14181F; border-radius: 1.8mm; padding: 2.5mm 4mm;
      background: #F8FAFC; font-size: 8.2pt;
    }
    """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>Quadruped QDD — 12-DOF Lean DIY Assembly Manual</title>
  <style>{css}</style>
</head>
<body>
{"".join(pages)}
</body>
</html>
"""


def find_browser() -> Path:
    candidates = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ]
    for c in candidates:
        if c.exists():
            return c
    for name in ("chrome", "google-chrome", "chromium", "msedge"):
        found = shutil.which(name)
        if found:
            return Path(found)
    raise FileNotFoundError("Could not find Chrome or Edge for headless PDF generation.")


def main() -> int:
    html = build_html()
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"Wrote HTML source: {HTML_OUT} ({len(html):,} chars)")

    browser = find_browser()
    PDF_OUT.parent.mkdir(parents=True, exist_ok=True)
    file_url = HTML_OUT.as_uri()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--allow-file-access-from-files",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={PDF_OUT}",
        file_url,
    ]
    print(f"Rendering PDF via {browser.name} ...")
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not PDF_OUT.exists():
        print("STDERR:", res.stderr, file=sys.stderr)
        raise RuntimeError(f"PDF export failed (code {res.returncode})")

    size_mb = PDF_OUT.stat().st_size / (1024 * 1024)
    print(f"SUCCESS: {PDF_OUT} ({size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
