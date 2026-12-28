"""Crisp IKEA-style vector SVG icons and technical diagrams for the Quadruped QDD Manual."""

from __future__ import annotations
import math

# Palette (IKEA Manual Style: crisp black ink, subtle slate fills, clean accent blue/red/orange)
INK = "#14181F"
SLATE = "#4A5568"
LIGHT = "#EDF1F5"
MID = "#CBD5E1"
WHITE = "#FFFFFF"
BLUE = "#0058A3"      # IKEA signature technical blue (assembly arrows, dimensions, CAN)
BLUE_BG = "#EBF4FC"
RED = "#D92B2B"       # +24V / E-stop / danger
RED_BG = "#FDECEC"
ORANGE = "#E66A15"    # Safety badges / warnings / +5V
ORANGE_BG = "#FFF4EB"
GREEN = "#1A7F4B"     # PASS / PCB / CANL
GREEN_BG = "#EAF7F0"
GOLD = "#C88A1E"      # Brass / Copper / CANH


def _wrap(w: int, h: int, body: str, cls: str = "") -> str:
    c = f' class="{cls}"' if cls else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="100%" height="100%"{c} style="display:block;">{body}</svg>'
    )


# =============================================================================
# 1. TOOLS & CONSUMABLES ICONS (Page 2 — 90x70 viewBox)
# =============================================================================
def tool_icon(key: str) -> str:
    icons = {
        "printer": f"""
            <rect x="14" y="10" width="62" height="50" rx="3" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <line x1="14" y1="24" x2="76" y2="24" stroke="{INK}" stroke-width="2"/>
            <rect x="37" y="18" width="16" height="14" rx="2" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
            <polygon points="42,32 48,32 45,38" fill="{ORANGE}" stroke="{INK}" stroke-width="1.3"/>
            <rect x="24" y="50" width="42" height="5" fill="{MID}" stroke="{INK}" stroke-width="1.5"/>
            <circle cx="45" cy="45" r="5" fill="{BLUE_BG}" stroke="{BLUE}" stroke-width="1.6" stroke-dasharray="2 1.5"/>
            <text x="45" y="18" text-anchor="middle" font-size="6.5" font-weight="700" fill="{INK}">0.4mm HS</text>
        """,
        "soldering": f"""
            <line x1="14" y1="54" x2="34" y2="38" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>
            <line x1="34" y1="38" x2="54" y2="22" stroke="{MID}" stroke-width="3.2"/>
            <polygon points="54,22 65,13 60,24" fill="{GOLD}" stroke="{INK}" stroke-width="1.4"/>
            <rect x="64" y="25" width="10" height="12" rx="1.5" fill="{GOLD}" stroke="{INK}" stroke-width="1.5"/>
            <line x1="66" y1="28" x2="72" y2="28" stroke="{INK}" stroke-width="1"/>
            <line x1="66" y1="31" x2="72" y2="31" stroke="{INK}" stroke-width="1"/>
            <line x1="66" y1="34" x2="72" y2="34" stroke="{INK}" stroke-width="1"/>
            <path d="M58,8 Q61,12 58,15 M64,6 Q67,10 64,13" fill="none" stroke="{ORANGE}" stroke-width="1.5" stroke-linecap="round"/>
            <text x="45" y="64" text-anchor="middle" font-size="7" font-weight="700" fill="{SLATE}">≥60W • 235°C</text>
        """,
        "hex": f"""
            <g transform="translate(0,2)">
              <rect x="14" y="14" width="22" height="10" rx="3" fill="{BLUE}" stroke="{INK}" stroke-width="1.6"/>
              <line x1="36" y1="19" x2="74" y2="19" stroke="{INK}" stroke-width="2.6"/>
              <polygon points="74,17 78,19 74,21" fill="{INK}"/>
              <rect x="14" y="34" width="24" height="12" rx="3" fill="{SLATE}" stroke="{INK}" stroke-width="1.6"/>
              <line x1="38" y1="40" x2="76" y2="40" stroke="{INK}" stroke-width="3.2"/>
              <polygon points="76,38 80,40 76,42" fill="{INK}"/>
              <text x="46" y="59" text-anchor="middle" font-size="7" font-weight="700" fill="{INK}">2.0 / 2.5 mm HEX</text>
            </g>
        """,
        "multimeter": f"""
            <rect x="24" y="6" width="42" height="58" rx="4" fill="{ORANGE_BG}" stroke="{INK}" stroke-width="2"/>
            <rect x="29" y="11" width="32" height="15" rx="2" fill="{WHITE}" stroke="{INK}" stroke-width="1.4"/>
            <text x="45" y="22" text-anchor="middle" font-size="10" font-weight="800" font-family="monospace" fill="{GREEN}">OL Ω</text>
            <circle cx="45" cy="40" r="9" fill="{WHITE}" stroke="{INK}" stroke-width="1.6"/>
            <line x1="45" y1="40" x2="51" y2="35" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>
            <circle cx="34" cy="56" r="3" fill="{RED}" stroke="{INK}" stroke-width="1.2"/>
            <circle cx="56" cy="56" r="3" fill="{INK}"/>
        """,
        "loctite": f"""
            <rect x="16" y="24" width="24" height="36" rx="3" fill="{BLUE}" stroke="{INK}" stroke-width="1.8"/>
            <polygon points="24,24 32,24 29,12 27,12" fill="{WHITE}" stroke="{INK}" stroke-width="1.5"/>
            <text x="28" y="45" text-anchor="middle" font-size="8" font-weight="800" fill="{WHITE}">243</text>
            <rect x="50" y="24" width="24" height="36" rx="3" fill="{GREEN}" stroke="{INK}" stroke-width="1.8"/>
            <polygon points="58,24 66,24 63,12 61,12" fill="{WHITE}" stroke="{INK}" stroke-width="1.5"/>
            <text x="62" y="45" text-anchor="middle" font-size="8" font-weight="800" fill="{WHITE}">648</text>
        """,
        "grease": f"""
            <polygon points="16,44 62,22 68,34 22,56" fill="{LIGHT}" stroke="{INK}" stroke-width="1.8"/>
            <polygon points="62,22 72,18 74,23 68,34" fill="{BLUE}" stroke="{INK}" stroke-width="1.5"/>
            <line x1="14" y1="46" x2="22" y2="58" stroke="{INK}" stroke-width="3"/>
            <text x="44" y="42" text-anchor="middle" font-size="7" font-weight="800" fill="{BLUE}" transform="rotate(-26 44 42)">PTFE 21030</text>
        """,
        "ca_glue": f"""
            <rect x="30" y="24" width="30" height="36" rx="4" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
            <rect x="30" y="34" width="30" height="14" fill="{ORANGE_BG}" stroke="{INK}" stroke-width="1.2"/>
            <polygon points="40,24 50,24 46,10 44,10" fill="{INK}"/>
            <path d="M58,14 Q62,20 58,23 Q54,20 58,14 Z" fill="{BLUE}" stroke="{INK}" stroke-width="1"/>
            <text x="45" y="44" text-anchor="middle" font-size="8.5" font-weight="800" fill="{INK}">CA</text>
        """,
        "kapton": f"""
            <circle cx="38" cy="36" r="22" fill="{GOLD}" fill-opacity="0.35" stroke="{INK}" stroke-width="2"/>
            <circle cx="38" cy="36" r="10" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
            <path d="M56,22 L76,22 L74,34 L59,34" fill="{GOLD}" fill-opacity="0.55" stroke="{INK}" stroke-width="1.6"/>
            <text x="45" y="66" text-anchor="middle" font-size="6.8" font-weight="700" fill="{SLATE}">KAPTON + VARNISH</text>
        """,
        "strippers": f"""
            <path d="M20,56 Q34,40 45,32 L68,14" fill="none" stroke="{RED}" stroke-width="4.5" stroke-linecap="round"/>
            <path d="M20,16 Q34,32 45,32 L68,50" fill="none" stroke="{RED}" stroke-width="4.5" stroke-linecap="round"/>
            <path d="M45,32 L72,18 L66,28 Z" fill="{MID}" stroke="{INK}" stroke-width="1.5"/>
            <path d="M45,32 L72,46 L66,36 Z" fill="{MID}" stroke="{INK}" stroke-width="1.5"/>
            <circle cx="45" cy="32" r="3.5" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
        """,
    }
    return _wrap(90, 70, icons[key])


# =============================================================================
# 2. ELECTRONICS, COMPUTE & SENSORS ICONS (E01 - E12 — 140x86 viewBox)
# =============================================================================
def elec_icon(code: str) -> str:
    d = {
        "E01": f"""
            <rect x="22" y="14" width="96" height="58" rx="4" fill="{GREEN_BG}" stroke="{INK}" stroke-width="2"/>
            <rect x="28" y="18" width="66" height="8" rx="1" fill="{INK}"/>
            <rect x="54" y="32" width="22" height="22" rx="2" fill="{MID}" stroke="{INK}" stroke-width="1.5"/>
            <text x="65" y="46" text-anchor="middle" font-size="6.8" font-weight="800" fill="{INK}">BCM</text>
            <rect x="108" y="20" width="14" height="14" fill="{LIGHT}" stroke="{INK}" stroke-width="1.4"/>
            <rect x="108" y="38" width="14" height="12" fill="{LIGHT}" stroke="{INK}" stroke-width="1.4"/>
            <rect x="108" y="53" width="14" height="12" fill="{LIGHT}" stroke="{INK}" stroke-width="1.4"/>
            <rect x="30" y="66" width="14" height="8" fill="{MID}" stroke="{INK}" stroke-width="1.3"/>
            <circle cx="27" cy="20" r="2.2" fill="{WHITE}" stroke="{INK}" stroke-width="1.2"/>
            <circle cx="95" cy="20" r="2.2" fill="{WHITE}" stroke="{INK}" stroke-width="1.2"/>
            <circle cx="27" cy="66" r="2.2" fill="{WHITE}" stroke="{INK}" stroke-width="1.2"/>
            <circle cx="95" cy="66" r="2.2" fill="{WHITE}" stroke="{INK}" stroke-width="1.2"/>
            <text x="38" y="56" text-anchor="middle" font-size="7.5" font-weight="900" fill="{GREEN}">Pi 5</text>
        """,
        "E02": f"""
            <rect x="24" y="18" width="92" height="50" rx="4" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            {"".join(f'<line x1="28" y1="{24+i*6}" x2="70" y2="{24+i*6}" stroke="{SLATE}" stroke-width="1.8"/>' for i in range(7))}
            <circle cx="92" cy="43" r="19" fill="{WHITE}" stroke="{INK}" stroke-width="2"/>
            <circle cx="92" cy="43" r="6" fill="{MID}" stroke="{INK}" stroke-width="1.5"/>
            {"".join(f'<line x1="92" y1="43" x2="{92+15*math.cos(a):.1f}" y2="{43+15*math.sin(a):.1f}" stroke="{INK}" stroke-width="1.6"/>' for a in [0,1,2,3,4,5])}
            <text x="48" y="79" text-anchor="middle" font-size="6.5" font-weight="700" fill="{SLATE}">PWM BLOWER + HEATSINK</text>
        """,
        "E03": f"""
            <path d="M46,12 L94,12 L94,74 L46,74 L46,42 L40,36 L40,26 L46,22 Z" fill="{INK}" stroke="{INK}" stroke-width="2"/>
            <rect x="52" y="20" width="36" height="22" rx="2" fill="{WHITE}"/>
            <text x="70" y="33" text-anchor="middle" font-size="9" font-weight="800" fill="{INK}">64GB</text>
            <text x="70" y="40" text-anchor="middle" font-size="5.5" font-weight="700" fill="{RED}">U3 • V30 • A2</text>
            <text x="70" y="62" text-anchor="middle" font-size="6.5" font-weight="700" fill="{WHITE}">microSDXC</text>
        """,
        "E04": f"""
            <rect x="18" y="24" width="104" height="38" rx="3" fill="{BLUE_BG}" stroke="{INK}" stroke-width="2"/>
            <rect x="12" y="36" width="10" height="14" rx="1" fill="{MID}" stroke="{INK}" stroke-width="1.5"/>
            <rect x="56" y="34" width="18" height="18" fill="{INK}" rx="1"/>
            <rect x="94" y="31" width="22" height="24" fill="{LIGHT}" stroke="{INK}" stroke-width="1.4"/>
            {"".join(f'<circle cx="{26+i*6.5:.1f}" cy="28" r="1.4" fill="{GOLD}"/>' for i in range(14))}
            {"".join(f'<circle cx="{26+i*6.5:.1f}" cy="58" r="1.4" fill="{GOLD}"/>' for i in range(14))}
            <text x="70" y="16" text-anchor="middle" font-size="7" font-weight="800" fill="{BLUE}">CAN1 (22/23) • CAN2 (0/1) • 600MHz</text>
        """,
        "E05": f"""
            <rect x="30" y="18" width="80" height="44" rx="3" fill="{BLUE_BG}" stroke="{INK}" stroke-width="2"/>
            <rect x="56" y="28" width="22" height="22" rx="1" fill="{INK}"/>
            <text x="67" y="42" text-anchor="middle" font-size="6" font-weight="700" fill="{WHITE}">230</text>
            <rect x="96" y="26" width="14" height="28" fill="{WHITE}" stroke="{INK}" stroke-width="1.5"/>
            <text x="103" y="37" text-anchor="middle" font-size="5.5" font-weight="800" fill="{GOLD}">H</text>
            <text x="103" y="49" text-anchor="middle" font-size="5.5" font-weight="800" fill="{GREEN}">L</text>
            <rect x="34" y="66" width="72" height="14" rx="3" fill="{RED_BG}" stroke="{RED}" stroke-width="1.4"/>
            <text x="70" y="76" text-anchor="middle" font-size="7.5" font-weight="800" fill="{RED}">3.3V ONLY • 120Ω</text>
        """,
        "E06": f"""
            <rect x="38" y="14" width="64" height="58" rx="4" fill="{RED_BG}" stroke="{INK}" stroke-width="2"/>
            <rect x="61" y="34" width="18" height="18" fill="{INK}" rx="1"/>
            <rect x="36" y="34" width="10" height="16" fill="{WHITE}" stroke="{INK}" stroke-width="1.4"/>
            <rect x="94" y="34" width="10" height="16" fill="{WHITE}" stroke="{INK}" stroke-width="1.4"/>
            <line x1="70" y1="43" x2="88" y2="43" stroke="{RED}" stroke-width="1.8"/>
            <line x1="70" y1="43" x2="70" y2="22" stroke="{GREEN}" stroke-width="1.8"/>
            <text x="90" y="45" font-size="6.5" font-weight="800" fill="{RED}">+X</text>
            <text x="73" y="23" font-size="6.5" font-weight="800" fill="{GREEN}">+Y</text>
            <text x="70" y="67" text-anchor="middle" font-size="6.5" font-weight="800" fill="{INK}">BNO086 I2C 0x4A</text>
        """,
        "E07": f"""
            <ellipse cx="70" cy="40" rx="38" ry="26" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <ellipse cx="70" cy="36" rx="38" ry="22" fill="{WHITE}" stroke="{INK}" stroke-width="2"/>
            <ellipse cx="70" cy="36" rx="22" ry="13" fill="{GOLD}" fill-opacity="0.35" stroke="{INK}" stroke-width="1.5"/>
            <circle cx="70" cy="36" r="5" fill="{MID}" stroke="{INK}" stroke-width="1.6"/>
            <path d="M104,48 L126,56 M102,53 L124,63 M98,58 L120,70" stroke="{INK}" stroke-width="2.2" stroke-linecap="round"/>
            <text x="70" y="79" text-anchor="middle" font-size="7" font-weight="800" fill="{INK}">5008 • 12N14P • Ø58mm</text>
        """,
        "E08": f"""
            <rect x="34" y="10" width="72" height="62" rx="4" fill="{GREEN_BG}" stroke="{INK}" stroke-width="2"/>
            <rect x="61" y="32" width="18" height="18" fill="{INK}" rx="1"/>
            <circle cx="70" cy="41" r="5" fill="none" stroke="{ORANGE}" stroke-width="1.6"/>
            <rect x="38" y="16" width="10" height="48" fill="{MID}" stroke="{INK}" stroke-width="1.3"/>
            <rect x="94" y="28" width="14" height="12" fill="{LIGHT}" stroke="{INK}" stroke-width="1.3"/>
            <rect x="52" y="64" width="36" height="8" fill="{WHITE}" stroke="{INK}" stroke-width="1.3"/>
            <text x="74" y="23" text-anchor="middle" font-size="5.6" font-weight="800" fill="{GREEN}">AS5047P + FOC</text>
            <text x="70" y="82" text-anchor="middle" font-size="6.5" font-weight="700" fill="{SLATE}">63×58mm • 8–56V</text>
        """,
        "E09": f"""
            <circle cx="54" cy="42" r="22" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <path d="M54,20 A22,22 0 0,1 54,64 Z" fill="{RED_BG}" stroke="{INK}" stroke-width="1.6"/>
            <path d="M54,20 A22,22 0 0,0 54,64 Z" fill="{BLUE_BG}" stroke="{INK}" stroke-width="1.6"/>
            <line x1="54" y1="20" x2="54" y2="64" stroke="{INK}" stroke-width="2"/>
            <text x="42" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="{BLUE}">S</text>
            <text x="66" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="{RED}">N</text>
            <text x="106" y="34" text-anchor="middle" font-size="7.5" font-weight="800" fill="{INK}">Ø6×2.5</text>
            <text x="106" y="46" text-anchor="middle" font-size="6.5" font-weight="700" fill="{BLUE}">DIAMETRIC</text>
            <text x="106" y="57" text-anchor="middle" font-size="6" fill="{SLATE}">(Split side-by-side)</text>
        """,
        "E10": f"""
            <ellipse cx="70" cy="18" rx="30" ry="8" fill="{LIGHT}" stroke="{INK}" stroke-width="1.8"/>
            <rect x="44" y="18" width="52" height="44" fill="{GOLD}" fill-opacity="0.7" stroke="{INK}" stroke-width="1.8"/>
            {"".join(f'<line x1="44" y1="{24+i*5}" x2="96" y2="{24+i*5}" stroke="{INK}" stroke-width="0.9" stroke-opacity="0.5"/>' for i in range(7))}
            <ellipse cx="70" cy="62" rx="30" ry="8" fill="{LIGHT}" stroke="{INK}" stroke-width="1.8"/>
            <text x="70" y="81" text-anchor="middle" font-size="7" font-weight="800" fill="{INK}">24 AWG • 200°C • 395 ft</text>
        """,
        "E11": f"""
            <path d="M36,24 Q70,18 104,24 Q118,28 118,52 Q116,68 104,68 Q94,68 88,54 L52,54 Q46,68 36,68 Q24,68 22,52 Q22,28 36,24 Z" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <circle cx="44" cy="38" r="7" fill="{WHITE}" stroke="{INK}" stroke-width="1.6"/>
            <circle cx="84" cy="46" r="6" fill="{WHITE}" stroke="{INK}" stroke-width="1.6"/>
            <circle cx="98" cy="34" r="2.6" fill="{BLUE}"/><circle cx="104" cy="39" r="2.6" fill="{RED}"/>
            <circle cx="92" cy="39" r="2.6" fill="{GREEN}"/><circle cx="98" cy="44" r="2.6" fill="{ORANGE}"/>
            <rect x="58" y="34" width="24" height="6" rx="2" fill="{MID}" stroke="{INK}" stroke-width="1.2"/>
        """,
        "E12": f"""
            <rect x="16" y="32" width="26" height="18" rx="2" fill="{LIGHT}" stroke="{INK}" stroke-width="1.8"/>
            <text x="29" y="44" text-anchor="middle" font-size="6.5" font-weight="800" fill="{INK}">USB-A</text>
            <path d="M42,41 C56,41 56,22 70,22 C84,22 84,41 98,41" fill="none" stroke="{INK}" stroke-width="3.2"/>
            <rect x="98" y="34" width="24" height="14" rx="2" fill="{BLUE_BG}" stroke="{INK}" stroke-width="1.8"/>
            <text x="110" y="43.5" text-anchor="middle" font-size="6" font-weight="800" fill="{BLUE}">µUSB</text>
            <text x="70" y="68" text-anchor="middle" font-size="7" font-weight="700" fill="{SLATE}">500 Hz COBS DATA + 5V</text>
        """,
    }
    return _wrap(140, 86, d[code])


# =============================================================================
# 3. POWER, SAFETY & WIRING ICONS (W01 - W14 — 140x86 viewBox)
# =============================================================================
def power_icon(code: str) -> str:
    d = {
        "W01": f"""
            <rect x="18" y="20" width="84" height="46" rx="4" fill="{BLUE_BG}" stroke="{INK}" stroke-width="2"/>
            <text x="60" y="40" text-anchor="middle" font-size="11" font-weight="800" fill="{INK}">6S 5000mAh</text>
            <text x="60" y="54" text-anchor="middle" font-size="7.5" font-weight="700" fill="{BLUE}">22.2V • 65C LiPo</text>
            <path d="M102,34 L116,34" stroke="{RED}" stroke-width="3.2"/><path d="M102,42 L116,42" stroke="{INK}" stroke-width="3.2"/>
            <rect x="115" y="30" width="12" height="16" rx="2" fill="{GOLD}" stroke="{INK}" stroke-width="1.5"/>
            <text x="121" y="57" text-anchor="middle" font-size="6" font-weight="800" fill="{INK}">XT90</text>
        """,
        "W02": f"""
            <rect x="26" y="14" width="88" height="58" rx="6" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <rect x="34" y="22" width="52" height="32" rx="2" fill="{INK}"/>
            <text x="60" y="36" text-anchor="middle" font-size="8" font-weight="800" fill="#4ADE80">22.8V 6S</text>
            <text x="60" y="48" text-anchor="middle" font-size="6.5" fill="{WHITE}">200W • 8A BAL</text>
            <circle cx="100" cy="38" r="8" fill="{WHITE}" stroke="{INK}" stroke-width="1.6"/>
            <text x="70" y="81" text-anchor="middle" font-size="6.5" font-weight="700" fill="{SLATE}">iSDT Q6 NANO (1–6S)</text>
        """,
        "W03": f"""
            <rect x="36" y="20" width="68" height="44" rx="4" fill="{ORANGE_BG}" stroke="{INK}" stroke-width="2"/>
            <line x1="12" y1="34" x2="36" y2="34" stroke="{RED}" stroke-width="2.5"/>
            <line x1="12" y1="48" x2="36" y2="48" stroke="{INK}" stroke-width="2.5"/>
            <line x1="104" y1="34" x2="128" y2="34" stroke="{ORANGE}" stroke-width="2.5"/>
            <line x1="104" y1="48" x2="128" y2="48" stroke="{INK}" stroke-width="2.5"/>
            <text x="70" y="38" text-anchor="middle" font-size="9" font-weight="800" fill="{INK}">5V / 5A</text>
            <text x="70" y="52" text-anchor="middle" font-size="6.8" font-weight="700" fill="{ORANGE}">UBEC 6–36V IN</text>
        """,
        "W04": f"""
            <rect x="28" y="28" width="38" height="28" rx="4" fill="{MID}" stroke="{INK}" stroke-width="2"/>
            <rect x="66" y="22" width="46" height="40" rx="3" fill="{BLUE_BG}" stroke="{INK}" stroke-width="2"/>
            <circle cx="96" cy="34" r="3.5" fill="{RED}" stroke="{INK}" stroke-width="1.2"/>
            <circle cx="96" cy="50" r="3.5" fill="{INK}"/>
            <text x="80" y="37" text-anchor="middle" font-size="6.5" font-weight="800" fill="{RED}">+5V</text>
            <text x="80" y="53" text-anchor="middle" font-size="6.5" font-weight="800" fill="{INK}">GND</text>
            <text x="47" y="45" text-anchor="middle" font-size="7" font-weight="800" fill="{INK}">USB-C</text>
        """,
        "W05": f"""
            <rect x="28" y="14" width="84" height="58" rx="4" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <rect x="36" y="20" width="68" height="11" rx="1.5" fill="{RED_BG}" stroke="{RED}" stroke-width="1.4"/>
            <rect x="36" y="35" width="68" height="11" rx="1.5" fill="{MID}" stroke="{INK}" stroke-width="1.4"/>
            <text x="70" y="28" text-anchor="middle" font-size="6.5" font-weight="800" fill="{RED}">+24V BUS BAR</text>
            <text x="70" y="43" text-anchor="middle" font-size="6.5" font-weight="800" fill="{INK}">GND BUS BAR</text>
            <rect x="38" y="52" width="18" height="12" fill="{WHITE}" stroke="{BLUE}" stroke-width="1.4"/>
            <rect x="61" y="52" width="18" height="12" fill="{WHITE}" stroke="{BLUE}" stroke-width="1.4"/>
            <rect x="84" y="52" width="18" height="12" fill="{WHITE}" stroke="{BLUE}" stroke-width="1.4"/>
            <text x="70" y="82" text-anchor="middle" font-size="6.5" font-weight="700" fill="{BLUE}">PDB + JST-GH CAN HUB</text>
        """,
        "W06": f"""
            <rect x="42" y="14" width="42" height="48" rx="5" fill="{INK}"/>
            <rect x="72" y="14" width="10" height="48" fill="{MID}"/>
            <text x="77" y="42" text-anchor="middle" font-size="11" font-weight="900" fill="{INK}">−</text>
            <text x="57" y="36" text-anchor="middle" font-size="6.4" font-weight="800" fill="{WHITE}">1000µF</text>
            <text x="57" y="48" text-anchor="middle" font-size="6.8" font-weight="700" fill="{GOLD}">35V</text>
            <line x1="56" y1="62" x2="56" y2="78" stroke="{RED}" stroke-width="2.4"/>
            <line x1="74" y1="62" x2="74" y2="74" stroke="{INK}" stroke-width="2.4"/>
            <text x="106" y="42" text-anchor="middle" font-size="7" font-weight="800" fill="{INK}">LOW-ESR</text>
            <text x="106" y="53" text-anchor="middle" font-size="6.5" fill="{SLATE}">Stripe = GND</text>
        """,
        "W07": f"""
            <line x1="16" y1="42" x2="42" y2="42" stroke="{INK}" stroke-width="3"/>
            <line x1="98" y1="42" x2="124" y2="42" stroke="{RED}" stroke-width="3"/>
            <rect x="42" y="24" width="56" height="36" rx="3" fill="{INK}"/>
            <rect x="82" y="24" width="10" height="36" fill="{MID}"/>
            <text x="62" y="45" text-anchor="middle" font-size="8" font-weight="800" fill="{WHITE}">SMBJ28A</text>
            <text x="90" y="17" text-anchor="middle" font-size="6.5" font-weight="800" fill="{RED}">Band → +24V</text>
            <text x="70" y="75" text-anchor="middle" font-size="6.8" font-weight="700" fill="{SLATE}">28V / 600W TVS CLAMP</text>
        """,
        "W08": f"""
            <line x1="10" y1="44" x2="36" y2="44" stroke="{RED}" stroke-width="5"/>
            <line x1="104" y1="44" x2="130" y2="44" stroke="{RED}" stroke-width="5"/>
            <rect x="36" y="20" width="68" height="44" rx="6" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <rect x="46" y="28" width="48" height="28" rx="3" fill="{WHITE}" stroke="{INK}" stroke-width="1.5"/>
            <text x="70" y="44.5" text-anchor="middle" font-size="6.6" font-weight="800" fill="{INK}">MAXI 8 AWG</text>
        """,
        "W09": f"""
            <rect x="20" y="16" width="42" height="34" rx="4" fill="{GREEN_BG}" stroke="{GREEN}" stroke-width="2"/>
            <rect x="28" y="50" width="8" height="18" fill="{MID}" stroke="{INK}" stroke-width="1.4"/>
            <rect x="46" y="50" width="8" height="18" fill="{MID}" stroke="{INK}" stroke-width="1.4"/>
            <text x="41" y="37" text-anchor="middle" font-size="10" font-weight="900" fill="{GREEN}">30A</text>
            <text x="41" y="78" text-anchor="middle" font-size="6.5" font-weight="700" fill="{GREEN}">Phase 1</text>
            <rect x="78" y="16" width="42" height="34" rx="4" fill="{BLUE_BG}" stroke="{BLUE}" stroke-width="2"/>
            <rect x="86" y="50" width="8" height="18" fill="{MID}" stroke="{INK}" stroke-width="1.4"/>
            <rect x="104" y="50" width="8" height="18" fill="{MID}" stroke="{INK}" stroke-width="1.4"/>
            <text x="99" y="37" text-anchor="middle" font-size="10" font-weight="900" fill="{BLUE}">60A</text>
            <text x="99" y="78" text-anchor="middle" font-size="6.5" font-weight="700" fill="{BLUE}">Full 12-DOF</text>
        """,
        "W10": f"""
            <ellipse cx="70" cy="24" rx="28" ry="12" fill="{RED}" stroke="{INK}" stroke-width="2"/>
            <rect x="58" y="34" width="24" height="14" fill="{GOLD}" stroke="{INK}" stroke-width="1.8"/>
            <rect x="44" y="48" width="52" height="24" rx="2" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <text x="70" y="27" text-anchor="middle" font-size="7.5" font-weight="900" fill="{WHITE}">E-STOP</text>
            <text x="70" y="63" text-anchor="middle" font-size="5.8" font-weight="800" fill="{INK}">1NO+1NC • Ø22</text>
        """,
        "W11": f"""
            <rect x="38" y="12" width="64" height="46" rx="4" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <text x="70" y="32" text-anchor="middle" font-size="9.5" font-weight="900" fill="{INK}">24V 70A</text>
            <text x="70" y="46" text-anchor="middle" font-size="6.8" font-weight="700" fill="{SLATE}">SPST-NO RELAY</text>
            <rect x="46" y="58" width="8" height="16" fill="{GOLD}" stroke="{INK}" stroke-width="1.3"/>
            <rect x="60" y="58" width="6" height="14" fill="{MID}" stroke="{INK}" stroke-width="1.3"/>
            <rect x="74" y="58" width="6" height="14" fill="{MID}" stroke="{INK}" stroke-width="1.3"/>
            <rect x="86" y="58" width="8" height="16" fill="{GOLD}" stroke="{INK}" stroke-width="1.3"/>
            <text x="70" y="83" text-anchor="middle" font-size="6" font-weight="700" fill="{SLATE}">30 / 87 LOAD • 85 / 86 COIL</text>
        """,
        "W12": f"""
            <rect x="14" y="18" width="38" height="32" rx="4" fill="{GOLD}" stroke="{INK}" stroke-width="1.8"/>
            <text x="33" y="37" text-anchor="middle" font-size="7.5" font-weight="900" fill="{INK}">XT90-S</text>
            <rect x="58" y="24" width="32" height="26" rx="3" fill="{GOLD}" fill-opacity="0.7" stroke="{INK}" stroke-width="1.8"/>
            <text x="74" y="40" text-anchor="middle" font-size="7.5" font-weight="800" fill="{INK}">XT60H</text>
            <rect x="96" y="30" width="28" height="20" rx="3" fill="{GOLD}" fill-opacity="0.5" stroke="{INK}" stroke-width="1.8"/>
            <text x="110" y="43" text-anchor="middle" font-size="7" font-weight="800" fill="{INK}">XT30</text>
            <text x="70" y="70" text-anchor="middle" font-size="6.8" font-weight="700" fill="{SLATE}">Anti-Spark Main + Per-FOC</text>
        """,
        "W13": f"""
            <circle cx="48" cy="40" r="22" fill="none" stroke="{RED}" stroke-width="5"/>
            <circle cx="48" cy="40" r="14" fill="none" stroke="{RED}" stroke-width="3.5"/>
            <circle cx="92" cy="40" r="22" fill="none" stroke="{INK}" stroke-width="5"/>
            <circle cx="92" cy="40" r="14" fill="none" stroke="{INK}" stroke-width="3.5"/>
            <text x="70" y="76" text-anchor="middle" font-size="7.5" font-weight="800" fill="{INK}">12 / 16 / 22 AWG SILICONE</text>
        """,
        "W14": f"""
            <rect x="18" y="20" width="22" height="28" rx="2" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
            <line x1="40" y1="26" x2="96" y2="26" stroke="{GOLD}" stroke-width="2.2"/>
            <line x1="40" y1="34" x2="96" y2="34" stroke="{GREEN}" stroke-width="2.2"/>
            <line x1="40" y1="42" x2="96" y2="42" stroke="{INK}" stroke-width="2.2"/>
            <rect x="96" y="20" width="22" height="28" rx="2" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
            <rect x="24" y="58" width="24" height="10" rx="2" fill="{RED}" stroke="{INK}" stroke-width="1.2"/>
            <rect x="54" y="58" width="24" height="10" rx="2" fill="{INK}"/>
            <rect x="84" y="58" width="24" height="10" rx="2" fill="{BLUE}" stroke="{INK}" stroke-width="1.2"/>
            <text x="70" y="81" text-anchor="middle" font-size="6.5" font-weight="700" fill="{SLATE}">JST-GH/SH + HEAT SHRINK</text>
        """,
    }
    return _wrap(140, 86, d[code])


# =============================================================================
# 4. MECHANICAL HARDWARE ICONS (M01 - M08 — 140x86 viewBox)
# =============================================================================
def mech_icon(code: str) -> str:
    d = {
        "M01": f"""
            <circle cx="52" cy="43" r="30" fill="{MID}" stroke="{INK}" stroke-width="2"/>
            <circle cx="52" cy="43" r="24" fill="{SLATE}" stroke="{INK}" stroke-width="1.5"/>
            <circle cx="52" cy="43" r="19" fill="{LIGHT}" stroke="{INK}" stroke-width="1.5"/>
            <circle cx="52" cy="43" r="15" fill="{WHITE}" stroke="{INK}" stroke-width="2"/>
            <text x="108" y="34" text-anchor="middle" font-size="8" font-weight="800" fill="{INK}">6808-2RS</text>
            <text x="108" y="47" text-anchor="middle" font-size="7" font-weight="700" fill="{BLUE}">40×52×7</text>
            <text x="108" y="58" text-anchor="middle" font-size="6.5" fill="{SLATE}">mm (1/QDD)</text>
        """,
        "M02": f"""
            <circle cx="44" cy="43" r="21" fill="{MID}" stroke="{INK}" stroke-width="2"/>
            <circle cx="44" cy="43" r="15" fill="{SLATE}" stroke="{INK}" stroke-width="1.4"/>
            <circle cx="44" cy="43" r="8" fill="{WHITE}" stroke="{INK}" stroke-width="2"/>
            <rect x="78" y="25" width="12" height="36" rx="1" fill="{MID}" stroke="{INK}" stroke-width="1.8"/>
            <rect x="91" y="25" width="12" height="36" rx="1" fill="{LIGHT}" stroke="{INK}" stroke-width="1.8"/>
            <text x="91" y="18" text-anchor="middle" font-size="7" font-weight="800" fill="{BLUE}">2× STACKED</text>
            <text x="91" y="75" text-anchor="middle" font-size="6.8" font-weight="700" fill="{INK}">8×16×5 (10mm)</text>
        """,
        "M03": f"""
            <rect x="16" y="30" width="102" height="22" fill="{SLATE}" stroke="{INK}" stroke-width="2"/>
            {"".join(f'<line x1="{22+i*12}" y1="30" x2="{34+i*12}" y2="52" stroke="{INK}" stroke-width="1.1" stroke-opacity="0.45"/>' for i in range(8))}
            <ellipse cx="118" cy="41" rx="5" ry="11" fill="{LIGHT}" stroke="{INK}" stroke-width="1.8"/>
            <ellipse cx="118" cy="41" rx="3" ry="8" fill="{WHITE}" stroke="{INK}" stroke-width="1.2"/>
            <line x1="16" y1="64" x2="118" y2="64" stroke="{BLUE}" stroke-width="1.5"/>
            <text x="68" y="77" text-anchor="middle" font-size="7.5" font-weight="800" fill="{BLUE}">Ø16×14 → CUT 460 mm</text>
        """,
        "M04": f"""
            <rect x="18" y="22" width="104" height="36" rx="18" fill="none" stroke="{INK}" stroke-width="6.5"/>
            <rect x="18" y="22" width="104" height="36" rx="18" fill="none" stroke="{MID}" stroke-width="1.5" stroke-dasharray="3 3"/>
            <text x="70" y="43" text-anchor="middle" font-size="8.5" font-weight="800" fill="{INK}">480-3M-09</text>
            <text x="70" y="74" text-anchor="middle" font-size="7" font-weight="700" fill="{SLATE}">160T • 9 mm WIDE • HTD 3M</text>
        """,
        "M05": f"""
            <circle cx="52" cy="42" r="24" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
            <circle cx="52" cy="42" r="19" fill="{MID}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="4 2.5"/>
            <circle cx="52" cy="42" r="7" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
            <text x="106" y="34" text-anchor="middle" font-size="8.5" font-weight="800" fill="{INK}">20T HTD3M</text>
            <text x="106" y="47" text-anchor="middle" font-size="7" font-weight="700" fill="{BLUE}">ALUMINUM</text>
            <text x="106" y="59" text-anchor="middle" font-size="6.5" fill="{SLATE}">2 / LEG (1:1)</text>
        """,
        "M06": f"""
            <rect x="20" y="20" width="12" height="16" rx="1.5" fill="{SLATE}" stroke="{INK}" stroke-width="1.8"/>
            <rect x="32" y="24" width="44" height="8" fill="{MID}" stroke="{INK}" stroke-width="1.6"/>
            {"".join(f'<line x1="{38+i*4}" y1="24" x2="{36+i*4}" y2="32" stroke="{INK}" stroke-width="1"/>' for i in range(9))}
            <polygon points="94,20 104,20 109,28 104,36 94,36 89,28" fill="{LIGHT}" stroke="{INK}" stroke-width="1.6"/>
            <circle cx="99" cy="28" r="3.5" fill="{WHITE}" stroke="{INK}" stroke-width="1.4"/>
            <circle cx="99" cy="54" r="9" fill="{LIGHT}" stroke="{INK}" stroke-width="1.6"/>
            <circle cx="99" cy="54" r="4" fill="{WHITE}" stroke="{INK}" stroke-width="1.4"/>
            <text x="48" y="58" text-anchor="middle" font-size="7.5" font-weight="800" fill="{INK}">M3×6–30 SHCS</text>
            <text x="48" y="69" text-anchor="middle" font-size="6.5" fill="{SLATE}">Grade 12.9 + Nuts/Washers</text>
        """,
        "M07": f"""
            <rect x="32" y="22" width="38" height="36" rx="2" fill="{GOLD}" fill-opacity="0.75" stroke="{INK}" stroke-width="2"/>
            {"".join(f'<line x1="{36+i*6}" y1="22" x2="{42+i*6}" y2="58" stroke="{INK}" stroke-width="1"/>' for i in range(5))}
            {"".join(f'<line x1="{42+i*6}" y1="22" x2="{36+i*6}" y2="58" stroke="{INK}" stroke-width="1"/>' for i in range(5))}
            <rect x="44" y="31" width="14" height="18" fill="{WHITE}" stroke="{INK}" stroke-width="1.3"/>
            <text x="104" y="34" text-anchor="middle" font-size="8" font-weight="800" fill="{INK}">M3×5.7 mm</text>
            <text x="104" y="47" text-anchor="middle" font-size="7" font-weight="700" fill="{GOLD}">KNURLED BRASS</text>
            <text x="104" y="59" text-anchor="middle" font-size="6.5" fill="{SLATE}">Ø4.2mm Pocket</text>
        """,
        "M08": f"""
            <rect x="24" y="24" width="16" height="34" rx="1" fill="{INK}"/>
            <rect x="29" y="14" width="6" height="10" fill="{SLATE}" stroke="{INK}" stroke-width="1.2"/>
            <rect x="52" y="30" width="16" height="28" rx="1" fill="{INK}"/>
            <rect x="57" y="20" width="6" height="10" fill="{SLATE}" stroke="{INK}" stroke-width="1.2"/>
            <text x="104" y="34" text-anchor="middle" font-size="8" font-weight="800" fill="{INK}">M2.5 NYLON</text>
            <text x="104" y="47" text-anchor="middle" font-size="7" font-weight="700" fill="{BLUE}">ISOLATED</text>
            <text x="104" y="59" text-anchor="middle" font-size="6.5" fill="{SLATE}">Pi 5 / Teensy / IMU</text>
        """,
    }
    return _wrap(140, 86, d[code])


# =============================================================================
# 5. TRUE 1:1 MILLIMETER VISUAL FASTENER SCALE GUIDE (Page 8)
# =============================================================================
def svg_fastener_scale_1to1() -> str:
    """True 1:1 scale millimeter guide (1 SVG user unit = 1 mm!) for M3 screws & brass inserts."""
    # Width = 180 mm, Height = 58 mm -> rendered at exact width="180mm" height="58mm"!
    items = [
        ("M3×6", 6, "Sun gear, 6808 retainer"),
        ("M3×8", 8, "5008 motor stator"),
        ("M3×12", 12, "QDD housing & backplate"),
        ("M3×16", 16, "Planet post steel core"),
        ("M3×22", 22, "TPU foot ankle cross-bolt"),
        ("M3×30", 30, "Hip clevis & tube clamps"),
    ]
    parts = []
    # Top 0..60mm metric reference ruler
    parts.append(f'<rect x="0" y="0" width="180" height="58" rx="2.5" fill="#F8FAFC" stroke="{MID}" stroke-width="0.4"/>')
    parts.append(f'<text x="4" y="6.0" font-size="2.95" font-weight="800" fill="{INK}">1:1 TRUE-SCALE FASTENER &amp; INSERT CHECKER (PRINT AT 100% — HOLD SCREWS ON PAGE)</text>')

    # Draw 6 screws side by side across x = 14 .. 120 mm
    x_pos = 14.5
    for label, length_mm, note in items:
        # SHCS head = 3.0mm tall x 5.5mm wide; shaft = length_mm tall x 3.0mm wide
        y_head = 11.5
        parts.append(f'<rect x="{x_pos - 2.75:.2f}" y="{y_head:.2f}" width="5.5" height="3.0" rx="0.4" fill="{INK}"/>')
        parts.append(f'<rect x="{x_pos - 1.5:.2f}" y="{y_head + 3.0:.2f}" width="3.0" height="{length_mm:.2f}" fill="{SLATE}" stroke="{INK}" stroke-width="0.3"/>')
        # Thread lines every 1.2 mm
        n_th = int(length_mm / 1.4)
        for t in range(1, n_th):
            ty = y_head + 3.0 + t * 1.4
            parts.append(f'<line x1="{x_pos - 1.5:.2f}" y1="{ty:.2f}" x2="{x_pos + 1.5:.2f}" y2="{ty + 0.4:.2f}" stroke="{WHITE}" stroke-width="0.25"/>')
        # Dimension tick + label
        parts.append(f'<text x="{x_pos:.2f}" y="{y_head + 3.0 + length_mm + 3.8:.2f}" text-anchor="middle" font-size="2.9" font-weight="800" fill="{BLUE}">{label}</text>')
        parts.append(f'<text x="{x_pos:.2f}" y="{y_head + 3.0 + length_mm + 6.9:.2f}" text-anchor="middle" font-size="2.0" fill="{SLATE}">{note}</text>')
        x_pos += 20.5

    # Right panel: M3x5.7 & M2.5x4 Brass Inserts + 40mm 1:1 calibration bar
    ix = 148.0
    parts.append(f'<line x1="136" y1="10" x2="136" y2="54" stroke="{MID}" stroke-width="0.4" stroke-dasharray="1.5 1.5"/>')
    # M3x5.7 insert (exact 4.6mm OD x 5.7mm tall)
    parts.append(f'<rect x="{ix - 2.3:.2f}" y="14" width="4.6" height="5.7" rx="0.3" fill="{GOLD}" stroke="{INK}" stroke-width="0.35"/>')
    parts.append(f'<text x="{ix + 5:.2f}" y="16.5" font-size="2.8" font-weight="800" fill="{INK}">M3×5.7 mm</text>')
    parts.append(f'<text x="{ix + 5:.2f}" y="19.5" font-size="2.1" fill="{SLATE}">Ø4.2 mm hole</text>')

    # M2.5x4.0 insert (exact 3.8mm OD x 4.0mm tall)
    parts.append(f'<rect x="{ix - 1.9:.2f}" y="25" width="3.8" height="4.0" rx="0.3" fill="{GOLD}" stroke="{INK}" stroke-width="0.35"/>')
    parts.append(f'<text x="{ix + 5:.2f}" y="27.2" font-size="2.8" font-weight="800" fill="{INK}">M2.5×4.0 mm</text>')
    parts.append(f'<text x="{ix + 5:.2f}" y="30.0" font-size="2.1" fill="{SLATE}">Pi 5 standoffs</text>')

    # 35 mm 1:1 verification ruler
    rx0, ry0 = 140.0, 42.0
    parts.append(f'<line x1="{rx0}" y1="{ry0}" x2="{rx0 + 35}" y2="{ry0}" stroke="{INK}" stroke-width="0.4"/>')
    for mm in range(36):
        th = 3.2 if mm % 10 == 0 else (2.0 if mm % 5 == 0 else 1.2)
        parts.append(f'<line x1="{rx0 + mm}" y1="{ry0}" x2="{rx0 + mm}" y2="{ry0 - th}" stroke="{INK}" stroke-width="0.3"/>')
        if mm % 10 == 0:
            parts.append(f'<text x="{rx0 + mm}" y="{ry0 + 3.2}" text-anchor="middle" font-size="2.3" font-weight="700" fill="{INK}">{mm}</text>')
    parts.append(f'<text x="{rx0 + 17.5}" y="{ry0 + 7.5}" text-anchor="middle" font-size="2.2" font-weight="700" fill="{SLATE}">mm (verify 100% scale)</text>')

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 58" '
        'width="180mm" height="58mm" style="display:block; margin:0 auto;">'
        + "".join(parts)
        + "</svg>"
    )


# =============================================================================
# 6. STEP-SPECIFIC TECHNICAL VECTOR DIAGRAMS (Steps 1, 2, 3, 4, 8)
# =============================================================================
def svg_step1_inserts() -> str:
    body = f"""
        <rect x="4" y="4" width="512" height="212" rx="6" fill="{WHITE}" stroke="{MID}" stroke-width="1.2"/>
        <!-- Stage A: Press 90% with iron weight -->
        <text x="130" y="24" text-anchor="middle" font-size="11" font-weight="800" fill="{INK}">A. PRESS 90% STRAIGHT DOWN</text>
        <path d="M55,142 L105,142 L105,186 L155,186 L155,142 L205,142 L205,198 L55,198 Z" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
        <rect x="109" y="106" width="42" height="44" rx="2" fill="{GOLD}" fill-opacity="0.8" stroke="{INK}" stroke-width="2"/>
        <line x1="115" y1="112" x2="145" y2="144" stroke="{INK}" stroke-width="1"/><line x1="145" y1="112" x2="115" y2="144" stroke="{INK}" stroke-width="1"/>
        <!-- Iron tip -->
        <polygon points="118,52 142,52 137,104 123,104" fill="{ORANGE_BG}" stroke="{INK}" stroke-width="2"/>
        <rect x="115" y="34" width="30" height="18" rx="2" fill="{SLATE}" stroke="{INK}" stroke-width="1.8"/>
        <!-- Down arrow -->
        <line x1="176" y1="64" x2="176" y2="116" stroke="{BLUE}" stroke-width="3.2"/>
        <polygon points="168,112 184,112 176,126" fill="{BLUE}"/>
        <text x="192" y="88" font-size="9.5" font-weight="800" fill="{ORANGE}">235°C</text>
        <text x="192" y="100" font-size="8" font-weight="700" fill="{SLATE}">PETG-CF</text>
        <text x="192" y="114" font-size="9.5" font-weight="800" fill="{RED}">275°C</text>
        <text x="192" y="125" font-size="8" font-weight="700" fill="{SLATE}">PA6-CF</text>
        <text x="130" y="195" text-anchor="middle" font-size="7.5" font-weight="800" fill="{INK}">Pilot Hole: Ø4.2 × 6.2 mm</text>

        <!-- Divider arrow -->
        <line x1="252" y1="115" x2="278" y2="115" stroke="{BLUE}" stroke-width="3"/>
        <polygon points="274,108 288,115 274,122" fill="{BLUE}"/>

        <!-- Stage B: Cold plate flush seat -->
        <text x="392" y="24" text-anchor="middle" font-size="11" font-weight="800" fill="{INK}">B. FLUSH PRESS ON COLD PLATE (3s)</text>
        <path d="M312,142 L362,142 L362,186 L412,186 L412,142 L462,142 L462,198 L312,198 Z" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
        <rect x="366" y="142" width="42" height="40" rx="1.5" fill="{GOLD}" fill-opacity="0.85" stroke="{INK}" stroke-width="2"/>
        <!-- Cold steel ruler pressing flush -->
        <rect x="304" y="126" width="166" height="16" rx="2" fill="{MID}" stroke="{INK}" stroke-width="2"/>
        <text x="387" y="137.5" text-anchor="middle" font-size="8.5" font-weight="800" fill="{INK}">COLD ALUMINUM / STEEL PLATE</text>
        <line x1="387" y1="78" x2="387" y2="114" stroke="{BLUE}" stroke-width="3.2"/>
        <polygon points="379,110 395,110 387,124" fill="{BLUE}"/>
        <rect x="322" y="54" width="130" height="20" rx="4" fill="{GREEN_BG}" stroke="{GREEN}" stroke-width="1.4"/>
        <text x="387" y="67.5" text-anchor="middle" font-size="9" font-weight="800" fill="{GREEN}">✓ DEAD FLUSH (0.0 mm)</text>
    """
    return _wrap(520, 220, body)


def svg_step2_rewind() -> str:
    """12N14P stator winding diagram: AabBCcAabBCc + Star (Wye) termination."""
    cx, cy = 140, 118
    r_inner, r_outer = 32, 74
    pattern = [
        ("A", RED, True), ("a", RED, False),
        ("b", BLUE, False), ("B", BLUE, True),
        ("C", GREEN, True), ("c", GREEN, False),
        ("A", RED, True), ("a", RED, False),
        ("b", BLUE, False), ("B", BLUE, True),
        ("C", GREEN, True), ("c", GREEN, False),
    ]
    teeth_svg = [
        f'<circle cx="{cx}" cy="{cy}" r="{r_inner}" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>',
        f'<circle cx="{cx}" cy="{cy}" r="16" fill="{WHITE}" stroke="{INK}" stroke-width="1.6"/>',
        f'<text x="{cx}" y="{cy+2.5}" text-anchor="middle" font-size="6.8" font-weight="900" fill="{INK}">12N14P</text>',
    ]
    for i, (lbl, col, cw) in enumerate(pattern):
        ang = math.radians(-90 + i * 30)
        x1, y1 = cx + r_inner * math.cos(ang), cy + r_inner * math.sin(ang)
        x2, y2 = cx + r_outer * math.cos(ang), cy + r_outer * math.sin(ang)
        tx, ty = cx + (r_outer + 15) * math.cos(ang), cy + (r_outer + 15) * math.sin(ang)
        mx, my = cx + 53 * math.cos(ang), cy + 53 * math.sin(ang)
        teeth_svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{MID}" stroke-width="10" stroke-linecap="butt"/>')
        teeth_svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="6.5" stroke-dasharray="3 2"/>')
        teeth_svg.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="10.5" fill="{WHITE}" stroke="{col}" stroke-width="1.8"/>')
        teeth_svg.append(f'<text x="{tx:.1f}" y="{ty+3.5:.1f}" text-anchor="middle" font-size="10" font-weight="900" fill="{col}">{lbl}</text>')
        teeth_svg.append(f'<text x="{mx:.1f}" y="{my+2.5:.1f}" text-anchor="middle" font-size="6.5" font-weight="800" fill="{INK}">{i+1}</text>')

    # Right side: Star (Wye / Y) schematic & target table
    wye = f"""
        <rect x="275" y="14" width="232" height="114" rx="5" fill="#F8FAFC" stroke="{MID}" stroke-width="1.4"/>
        <text x="391" y="32" text-anchor="middle" font-size="10.5" font-weight="800" fill="{INK}">STAR (WYE / Y) TERMINATION</text>
        <!-- Wye center neutral -->
        <circle cx="385" cy="80" r="6" fill="{GOLD}" stroke="{INK}" stroke-width="1.8"/>
        <line x1="385" y1="74" x2="385" y2="45" stroke="{RED}" stroke-width="3"/>
        <line x1="380" y1="84" x2="338" y2="108" stroke="{BLUE}" stroke-width="3"/>
        <line x1="390" y1="84" x2="432" y2="108" stroke="{GREEN}" stroke-width="3"/>
        <text x="385" y="42" text-anchor="middle" font-size="9.5" font-weight="900" fill="{RED}">Phase A (Start)</text>
        <text x="322" y="114" text-anchor="middle" font-size="9.5" font-weight="900" fill="{BLUE}">Phase B</text>
        <text x="448" y="114" text-anchor="middle" font-size="9.5" font-weight="900" fill="{GREEN}">Phase C</text>
        <text x="448" y="75" text-anchor="middle" font-size="7.5" font-weight="800" fill="{GOLD}">Solder A+B+C</text>
        <text x="448" y="85" text-anchor="middle" font-size="7.5" font-weight="700" fill="{SLATE}">ends + Kapton</text>

        <!-- Formula box -->
        <rect x="262" y="138" width="248" height="80" rx="5" fill="{BLUE_BG}" stroke="{BLUE}" stroke-width="1.4"/>
        <text x="386" y="155" text-anchor="middle" font-size="9" font-weight="800" fill="{BLUE}">24 AWG CLASS-H (200°C) TARGETS</text>
        <text x="270" y="172" font-size="7.6" font-weight="800" fill="{INK}">• ~90 KV (Lean Spec): 32–36 turns/tooth (~48 ft/motor)</text>
        <text x="270" y="185" font-size="7.2" fill="{SLATE}">   Kt ≈ 0.092 Nm/A  |  14.9 Nm @ 20 A (clamped 11.5 Nm)</text>
        <text x="270" y="200" font-size="7.6" font-weight="800" fill="{INK}">• ~150 KV (Fast Trot): 20–24 turns/tooth (~32 ft/motor)</text>
        <text x="270" y="212" font-size="7.2" fill="{SLATE}">   Kt ≈ 0.055 Nm/A  |  Matches default config.h</text>
        <text x="140" y="228" text-anchor="middle" font-size="8.5" font-weight="800" fill="{SLATE}">UPPERCASE = CW  |  lowercase = CCW (looking inward)</text>
    """
    return _wrap(520, 236, f'<rect x="2" y="2" width="516" height="232" rx="6" fill="{WHITE}" stroke="{MID}" stroke-width="1.2"/>' + "".join(teeth_svg) + wye)


def svg_step3_short_test() -> str:
    body = f"""
        <rect x="2" y="2" width="516" height="216" rx="6" fill="{WHITE}" stroke="{MID}" stroke-width="1.2"/>
        <!-- Stator core -->
        <circle cx="96" cy="108" r="52" fill="{LIGHT}" stroke="{INK}" stroke-width="2.2"/>
        <circle cx="96" cy="108" r="24" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
        <text x="96" y="106" text-anchor="middle" font-size="8.5" font-weight="800" fill="{INK}">BARE</text>
        <text x="96" y="117" text-anchor="middle" font-size="8.5" font-weight="800" fill="{INK}">STATOR</text>
        <!-- 3 Phase leads -->
        <line x1="145" y1="88" x2="188" y2="66" stroke="{RED}" stroke-width="3.2"/>
        <line x1="148" y1="108" x2="188" y2="108" stroke="{BLUE}" stroke-width="3.2"/>
        <line x1="145" y1="128" x2="188" y2="150" stroke="{GREEN}" stroke-width="3.2"/>
        <text x="196" y="70" font-size="10" font-weight="900" fill="{RED}">A</text>
        <text x="196" y="112" font-size="10" font-weight="900" fill="{BLUE}">B</text>
        <text x="196" y="154" font-size="10" font-weight="900" fill="{GREEN}">C</text>

        <!-- Multimeter -->
        <rect x="242" y="24" width="110" height="168" rx="8" fill="{ORANGE_BG}" stroke="{INK}" stroke-width="2.2"/>
        <rect x="254" y="38" width="86" height="40" rx="3" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
        <text x="297" y="64" text-anchor="middle" font-size="22" font-weight="900" font-family="monospace" fill="{GREEN}">OL</text>
        <text x="297" y="74" text-anchor="middle" font-size="7.5" font-weight="700" fill="{SLATE}">&gt; 10 MΩ OPEN</text>
        <circle cx="297" cy="116" r="22" fill="{WHITE}" stroke="{INK}" stroke-width="2"/>
        <line x1="297" y1="116" x2="312" y2="104" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>
        <text x="319" y="100" font-size="9" font-weight="900" fill="{INK}">Ω</text>
        <circle cx="272" cy="166" r="7" fill="{RED}" stroke="{INK}" stroke-width="1.6"/>
        <circle cx="322" cy="166" r="7" fill="{INK}"/>
        <!-- Probe wires -->
        <path d="M272,166 C230,196 205,82 188,66" fill="none" stroke="{RED}" stroke-width="2.2" stroke-dasharray="5 3"/>
        <path d="M322,166 C270,210 130,206 96,160" fill="none" stroke="{INK}" stroke-width="2.2" stroke-dasharray="5 3"/>

        <!-- PASS / FAIL boxes -->
        <rect x="372" y="24" width="130" height="62" rx="5" fill="{GREEN_BG}" stroke="{GREEN}" stroke-width="1.8"/>
        <text x="437" y="44" text-anchor="middle" font-size="11" font-weight="900" fill="{GREEN}">✓ PASS: OL (&gt;10 MΩ)</text>
        <text x="437" y="60" text-anchor="middle" font-size="8.5" fill="{INK}">Test A, B, C to bare core</text>
        <text x="437" y="74" text-anchor="middle" font-size="8.5" font-weight="700" fill="{GREEN}">R_AB ≈ R_BC ≈ R_CA (±3%)</text>

        <rect x="372" y="100" width="130" height="92" rx="5" fill="{RED_BG}" stroke="{RED}" stroke-width="1.8"/>
        <text x="437" y="120" text-anchor="middle" font-size="11" font-weight="900" fill="{RED}">✕ FAIL: ANY OHMS</text>
        <text x="437" y="138" text-anchor="middle" font-size="8.5" font-weight="800" fill="{RED}">DO NOT POWER FOC!</text>
        <text x="437" y="154" text-anchor="middle" font-size="8" fill="{INK}">A single nicked enamel wire</text>
        <text x="437" y="166" text-anchor="middle" font-size="8" fill="{INK}">instantly destroys XDrive</text>
        <text x="437" y="178" text-anchor="middle" font-size="8" fill="{INK}">MOSFETs. Strip &amp; rewind!</text>
    """
    return _wrap(520, 220, body)


def svg_step4_magnet_gap() -> str:
    body = f"""
        <rect x="2" y="2" width="516" height="210" rx="6" fill="{WHITE}" stroke="{MID}" stroke-width="1.2"/>
        <!-- Cross-section cutaway -->
        <text x="175" y="22" text-anchor="middle" font-size="10.5" font-weight="800" fill="{INK}">AXIAL AIR GAP &amp; CONCENTRICITY CUTAWAY</text>
        <!-- Motor body -->
        <rect x="24" y="48" width="94" height="122" rx="4" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
        <text x="71" y="104" text-anchor="middle" font-size="9.5" font-weight="800" fill="{INK}">5008 BLDC</text>
        <text x="71" y="118" text-anchor="middle" font-size="8" fill="{SLATE}">Rear Shaft</text>
        <!-- Rotor shaft -->
        <rect x="118" y="92" width="34" height="34" fill="{MID}" stroke="{INK}" stroke-width="1.8"/>
        <!-- Backplate wall with 16mm window -->
        <rect x="132" y="38" width="18" height="44" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
        <rect x="132" y="136" width="18" height="44" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
        <text x="141" y="34" text-anchor="middle" font-size="7.5" font-weight="700" fill="{SLATE}">P05</text>

        <!-- Diametric Magnet 6x2.5mm -->
        <rect x="152" y="90" width="18" height="19" fill="{RED_BG}" stroke="{INK}" stroke-width="1.8"/>
        <rect x="152" y="109" width="18" height="19" fill="{BLUE_BG}" stroke="{INK}" stroke-width="1.8"/>
        <text x="161" y="103" text-anchor="middle" font-size="9" font-weight="900" fill="{RED}">N</text>
        <text x="161" y="122" text-anchor="middle" font-size="9" font-weight="900" fill="{BLUE}">S</text>

        <!-- Air gap callout -->
        <line x1="170" y1="68" x2="170" y2="90" stroke="{BLUE}" stroke-width="1.3" stroke-dasharray="2 2"/>
        <line x1="210" y1="68" x2="210" y2="90" stroke="{BLUE}" stroke-width="1.3" stroke-dasharray="2 2"/>
        <line x1="170" y1="74" x2="210" y2="74" stroke="{BLUE}" stroke-width="2.2"/>
        <text x="190" y="64" text-anchor="middle" font-size="9.5" font-weight="900" fill="{BLUE}">1.0–1.5 mm</text>

        <!-- AS5047P IC + XDrive PCB -->
        <rect x="210" y="94" width="14" height="30" fill="{INK}"/>
        <rect x="224" y="42" width="18" height="134" rx="2" fill="{GREEN_BG}" stroke="{INK}" stroke-width="2"/>
        <text x="233" y="112" text-anchor="middle" font-size="8" font-weight="800" fill="{GREEN}" transform="rotate(-90 233 112)">MKS XDRIVE MINI</text>
        <text x="208" y="140" text-anchor="end" font-size="8" font-weight="800" fill="{INK}">AS5047P</text>

        <!-- Center axis -->
        <line x1="16" y1="109" x2="255" y2="109" stroke="{RED}" stroke-width="1.1" stroke-dasharray="6 3"/>
        <text x="190" y="196" text-anchor="middle" font-size="8.5" font-weight="800" fill="{INK}">Concentric runout ≤ 0.2 mm</text>

        <!-- Right side: Diametric vs Axial check -->
        <rect x="294" y="24" width="208" height="78" rx="5" fill="{GREEN_BG}" stroke="{GREEN}" stroke-width="1.8"/>
        <circle cx="332" cy="63" r="22" fill="{WHITE}" stroke="{INK}" stroke-width="1.8"/>
        <path d="M332,41 A22,22 0 0,1 332,85 Z" fill="{RED_BG}" stroke="{INK}" stroke-width="1.5"/>
        <path d="M332,41 A22,22 0 0,0 332,85 Z" fill="{BLUE_BG}" stroke="{INK}" stroke-width="1.5"/>
        <text x="321" y="67" text-anchor="middle" font-size="10" font-weight="900" fill="{BLUE}">S</text>
        <text x="343" y="67" text-anchor="middle" font-size="10" font-weight="900" fill="{RED}">N</text>
        <text x="424" y="52" text-anchor="middle" font-size="10.5" font-weight="900" fill="{GREEN}">✓ DIAMETRIC (USE)</text>
        <text x="424" y="68" text-anchor="middle" font-size="8.5" fill="{INK}">Poles split side-by-side</text>
        <text x="424" y="81" text-anchor="middle" font-size="8" fill="{SLATE}">Included w/ XDrive Mini</text>

        <rect x="294" y="114" width="208" height="78" rx="5" fill="{RED_BG}" stroke="{RED}" stroke-width="1.8"/>
        <rect x="310" y="138" width="44" height="15" fill="{RED_BG}" stroke="{INK}" stroke-width="1.6"/>
        <rect x="310" y="153" width="44" height="15" fill="{BLUE_BG}" stroke="{INK}" stroke-width="1.6"/>
        <text x="332" y="149" text-anchor="middle" font-size="8.5" font-weight="900" fill="{RED}">N</text>
        <text x="332" y="164" text-anchor="middle" font-size="8.5" font-weight="900" fill="{BLUE}">S</text>
        <text x="424" y="142" text-anchor="middle" font-size="10.5" font-weight="900" fill="{RED}">✕ AXIAL (WRONG!)</text>
        <text x="424" y="158" text-anchor="middle" font-size="8.5" fill="{INK}">Poles on flat faces —</text>
        <text x="424" y="171" text-anchor="middle" font-size="8.5" fill="{INK}">AS5047P will NOT read!</text>
    """
    return _wrap(520, 214, body)


def svg_step8_can_bus() -> str:
    """120-Ohm CAN bus termination rule + 60-Ohm multimeter verification."""
    body = f"""
        <rect x="2" y="2" width="516" height="168" rx="6" fill="{WHITE}" stroke="{MID}" stroke-width="1.2"/>
        <text x="260" y="20" text-anchor="middle" font-size="10.5" font-weight="900" fill="{INK}">DUAL 1 Mbps CAN DAISY-CHAIN &amp; 120 Ω TERMINATION RULE (STUBS &lt; 50 mm)</text>
        <!-- Twisted pair bus lines -->
        <line x1="68" y1="62" x2="462" y2="62" stroke="{GOLD}" stroke-width="2.8"/>
        <line x1="68" y1="74" x2="462" y2="74" stroke="{GREEN}" stroke-width="2.8"/>
        <text x="22" y="65" font-size="7.5" font-weight="800" fill="{GOLD}">CANH</text>
        <text x="22" y="77" font-size="7.5" font-weight="800" fill="{GREEN}">CANL</text>

        <!-- Left end: SN65HVD230 120 Ohm ON -->
        <rect x="46" y="42" width="76" height="50" rx="4" fill="{BLUE_BG}" stroke="{BLUE}" stroke-width="2"/>
        <text x="84" y="58" text-anchor="middle" font-size="8" font-weight="800" fill="{BLUE}">SN65HVD230</text>
        <rect x="56" y="64" width="56" height="18" rx="3" fill="{GREEN}" />
        <text x="84" y="76" text-anchor="middle" font-size="8" font-weight="900" fill="{WHITE}">120 Ω ON</text>

        <!-- Intermediate nodes (OFF) -->
        {"".join(
            f'<rect x="{144+i*50}" y="46" width="42" height="44" rx="3" fill="{LIGHT}" stroke="{INK}" stroke-width="1.5"/>'
            f'<text x="{165+i*50}" y="61" text-anchor="middle" font-size="8" font-weight="800" fill="{INK}">N{i}</text>'
            f'<text x="{165+i*50}" y="73" text-anchor="middle" font-size="6.5" font-weight="700" fill="{SLATE}">(N{i+6})</text>'
            f'<text x="{165+i*50}" y="84" text-anchor="middle" font-size="6.8" font-weight="800" fill="{RED}">TERM OFF</text>'
            for i in range(5)
        )}

        <!-- Far end node: Node 5 / Node 11 (or Node 2 in Phase 1) 120 Ohm ON -->
        <rect x="400" y="42" width="96" height="50" rx="4" fill="{BLUE_BG}" stroke="{BLUE}" stroke-width="2"/>
        <text x="448" y="57" text-anchor="middle" font-size="8" font-weight="800" fill="{INK}">Node 5 / Node 11</text>
        <rect x="414" y="64" width="68" height="18" rx="3" fill="{GREEN}"/>
        <text x="448" y="76" text-anchor="middle" font-size="8" font-weight="900" fill="{WHITE}">120 Ω ON</text>
        <text x="448" y="104" text-anchor="middle" font-size="7" font-weight="700" fill="{SLATE}">(Node 2 in Phase 1)</text>

        <!-- Power-off ohmmeter check bar -->
        <rect x="30" y="114" width="460" height="42" rx="5" fill="{GREEN_BG}" stroke="{GREEN}" stroke-width="1.6"/>
        <text x="260" y="131" text-anchor="middle" font-size="10.5" font-weight="900" fill="{GREEN}">POWER-OFF MULTIMETER CHECK ACROSS CANH ↔ CANL = 60 Ω ± 3 Ω</text>
        <text x="260" y="147" text-anchor="middle" font-size="8.2" fill="{INK}">Reads ~120 Ω → Missing 1 end terminator   |   Reads ≤ 40 Ω → Intermediate node still terminated   |   OL → Open wire</text>
    """
    return _wrap(520, 172, body)


# =============================================================================
# 7. FULL-PAGE COLOR-CODED WIRING SCHEMATIC (Page 17 — Step 15)
# =============================================================================
def svg_step15_full_wiring() -> str:
    """Complete crisp vector IKEA-style Power, Safety, Compute, IMU & Dual-CAN schematic."""
    # 760 x 560 viewBox
    body = f"""
        <rect x="2" y="2" width="756" height="556" rx="6" fill="{WHITE}" stroke="{INK}" stroke-width="1.6"/>

        <!-- SECTION A: 24V POWER & SAFETY PATH (TOP BAND) -->
        <rect x="14" y="12" width="732" height="190" rx="5" fill="#FFFDFB" stroke="{RED}" stroke-width="1.4" stroke-dasharray="5 3"/>
        <text x="26" y="31" font-size="10.5" font-weight="900" fill="{RED}">A. 24V HIGH-CURRENT POWER &amp; HARDWARE E-STOP PATH (10–12 AWG RED / BLACK)</text>

        <!-- Battery -->
        <rect x="26" y="48" width="114" height="70" rx="5" fill="{BLUE_BG}" stroke="{INK}" stroke-width="2"/>
        <text x="83" y="68" text-anchor="middle" font-size="10" font-weight="900" fill="{INK}">6S 5000mAh LiPo</text>
        <text x="83" y="83" text-anchor="middle" font-size="8.5" font-weight="700" fill="{BLUE}">22.2V nom / 25.2V</text>
        <text x="83" y="98" text-anchor="middle" font-size="8" font-weight="800" fill="{GOLD}">XT90-S Anti-Spark</text>
        <text x="83" y="110" text-anchor="middle" font-size="7.2" fill="{SLATE}">W01 + W12</text>

        <!-- Arrow -> Fuse -->
        <line x1="140" y1="74" x2="174" y2="74" stroke="{RED}" stroke-width="4"/>
        <line x1="140" y1="92" x2="174" y2="92" stroke="{INK}" stroke-width="4"/>
        <text x="157" y="66" text-anchor="middle" font-size="7.5" font-weight="800" fill="{RED}">10–12G</text>

        <!-- MAXI Fuse -->
        <rect x="174" y="50" width="96" height="64" rx="5" fill="{ORANGE_BG}" stroke="{ORANGE}" stroke-width="2"/>
        <text x="222" y="70" text-anchor="middle" font-size="9.5" font-weight="900" fill="{INK}">MAXI FUSE</text>
        <text x="222" y="84" text-anchor="middle" font-size="9" font-weight="800" fill="{BLUE}">60A Full</text>
        <text x="222" y="97" text-anchor="middle" font-size="8" font-weight="700" fill="{GREEN}">(30A Phase 1)</text>
        <text x="222" y="109" text-anchor="middle" font-size="7" fill="{SLATE}">W08 + W09</text>

        <!-- Arrow -> 70A Relay -->
        <line x1="270" y1="74" x2="314" y2="74" stroke="{RED}" stroke-width="4"/>
        <line x1="270" y1="92" x2="452" y2="92" stroke="{INK}" stroke-width="4"/>

        <!-- Upstream tap to 5V UBEC (stays alive on E-stop!) -->
        <circle cx="292" cy="74" r="4" fill="{RED}"/>
        <line x1="292" y1="74" x2="292" y2="146" stroke="{RED}" stroke-width="2.5"/>
        <circle cx="282" cy="92" r="4" fill="{INK}"/>
        <line x1="282" y1="92" x2="282" y2="162" stroke="{INK}" stroke-width="2.5"/>

        <!-- 70A Relay -->
        <rect x="314" y="44" width="106" height="68" rx="5" fill="{LIGHT}" stroke="{INK}" stroke-width="2"/>
        <text x="367" y="63" text-anchor="middle" font-size="9.5" font-weight="900" fill="{INK}">70A RELAY (W11)</text>
        <text x="367" y="77" text-anchor="middle" font-size="8" font-weight="700" fill="{RED}">30 → 87 (Load)</text>
        <text x="367" y="90" text-anchor="middle" font-size="8" font-weight="700" fill="{BLUE}">85/86 (24V Coil)</text>
        <text x="367" y="103" text-anchor="middle" font-size="7" fill="{SLATE}">Cut by E-Stop NC</text>

        <!-- Mushroom E-Stop connected to Relay coil & Teensy Pin 2 -->
        <rect x="314" y="132" width="114" height="64" rx="5" fill="{RED_BG}" stroke="{RED}" stroke-width="2"/>
        <text x="371" y="150" text-anchor="middle" font-size="9.5" font-weight="900" fill="{RED}">22mm E-STOP (W10)</text>
        <text x="371" y="164" text-anchor="middle" font-size="7.8" font-weight="700" fill="{INK}">Pole 1 NC → Relay Coil</text>
        <text x="371" y="177" text-anchor="middle" font-size="7.8" font-weight="700" fill="{BLUE}">Pole 2 NC → Teensy Pin 2</text>
        <text x="371" y="189" text-anchor="middle" font-size="7" fill="{SLATE}">(ESTOP_NC_LOGIC = true)</text>
        <line x1="367" y1="112" x2="367" y2="132" stroke="{RED}" stroke-width="2" stroke-dasharray="3 2"/>

        <!-- Arrow -> CANPDB -->
        <line x1="420" y1="74" x2="452" y2="74" stroke="{RED}" stroke-width="4"/>

        <!-- MATEKSYS CANPDB -->
        <rect x="452" y="42" width="154" height="90" rx="5" fill="{LIGHT}" stroke="{INK}" stroke-width="2.2"/>
        <text x="529" y="60" text-anchor="middle" font-size="10" font-weight="900" fill="{INK}">MATEKSYS CANPDB</text>
        <text x="529" y="75" text-anchor="middle" font-size="8" font-weight="800" fill="{RED}">+ 2× 1000µF 35V Caps (W06)</text>
        <text x="529" y="89" text-anchor="middle" font-size="8" font-weight="800" fill="{ORANGE}">+ SMBJ28A TVS (Band→+24V)</text>
        <text x="529" y="104" text-anchor="middle" font-size="7.8" font-weight="700" fill="{SLATE}">Star-Wired 24V Motor Bus</text>
        <text x="529" y="119" text-anchor="middle" font-size="7.5" font-weight="700" fill="{BLUE}">12× 16 AWG + XT30 Drops</text>

        <!-- 4 Leg Power Blocks -->
        {"".join(
            f'<line x1="606" y1="{56+i*36}" x2="634" y2="{56+i*36}" stroke="{RED}" stroke-width="2.4"/>'
            f'<line x1="606" y1="{64+i*36}" x2="634" y2="{64+i*36}" stroke="{INK}" stroke-width="2.4"/>'
            f'<rect x="634" y="{44+i*36}" width="102" height="28" rx="4" fill="{WHITE}" stroke="{INK}" stroke-width="1.6"/>'
            f'<text x="685" y="{56+i*36}" text-anchor="middle" font-size="8" font-weight="900" fill="{INK}">{lbl}</text>'
            f'<text x="685" y="{67+i*36}" text-anchor="middle" font-size="7" fill="{SLATE}">3× XT30 (16 AWG)</text>'
            for i, lbl in enumerate(["FL (Nodes 0–2)", "FR (Nodes 3–5)", "RL (Nodes 6–8)", "RR (Nodes 9–11)"])
        )}

        <!-- 5V UBEC (tapped upstream of relay!) -->
        <rect x="148" y="136" width="124" height="58" rx="5" fill="{ORANGE_BG}" stroke="{ORANGE}" stroke-width="2"/>
        <text x="210" y="154" text-anchor="middle" font-size="9.5" font-weight="900" fill="{INK}">5V/5A UBEC (W03)</text>
        <text x="210" y="168" text-anchor="middle" font-size="7.8" font-weight="700" fill="{ORANGE}">Tap UPSTREAM of Relay</text>
        <text x="210" y="181" text-anchor="middle" font-size="7.5" font-weight="700" fill="{SLATE}">18G → USB-C (5.00–5.15V)</text>
        <line x1="292" y1="146" x2="272" y2="146" stroke="{RED}" stroke-width="2.5"/>
        <line x1="282" y1="162" x2="272" y2="162" stroke="{INK}" stroke-width="2.5"/>

        <!-- SECTION B: COMPUTE, IMU & LOGIC (MIDDLE BAND) -->
        <rect x="14" y="226" width="732" height="144" rx="5" fill="#F8FBFF" stroke="{BLUE}" stroke-width="1.4" stroke-dasharray="5 3"/>
        <text x="26" y="242" font-size="10.2" font-weight="900" fill="{BLUE}">B. COMPUTE, 9-DOF IMU &amp; REAL-TIME BRIDGE (5V ISOLATED + STRICTLY 3.3V LOGIC!)</text>

        <!-- UBEC 5V line down to Pi 5 -->
        <line x1="210" y1="194" x2="210" y2="254" stroke="{ORANGE}" stroke-width="3.2"/>
        <rect x="216" y="206" width="84" height="14" rx="2" fill="{WHITE}"/>
        <text x="220" y="216" font-size="7.6" font-weight="900" fill="{ORANGE}">5.1V USB-C (W04)</text>

        <!-- Raspberry Pi 5 -->
        <rect x="136" y="254" width="150" height="96" rx="5" fill="{GREEN_BG}" stroke="{GREEN}" stroke-width="2"/>
        <text x="211" y="274" text-anchor="middle" font-size="10.2" font-weight="900" fill="{INK}">RASPBERRY PI 5 (E01)</text>
        <text x="211" y="289" text-anchor="middle" font-size="7.8" font-weight="700" fill="{GREEN}">+ Official Active Cooler (E02)</text>
        <text x="211" y="303" text-anchor="middle" font-size="7.6" fill="{INK}">• Gait, IK, IMU &amp; Teleop (500 Hz)</text>
        <text x="211" y="316" text-anchor="middle" font-size="7.6" fill="{INK}">• USB Dongle: 8BitDo 2C (E11)</text>
        <text x="211" y="330" text-anchor="middle" font-size="7.0" font-weight="700" fill="{BLUE}">• I2C1: Pin 1(3V3) 3(SDA) 5(SCL) 6(GND)</text>

        <!-- BNO086 IMU -->
        <rect x="24" y="264" width="88" height="76" rx="5" fill="{RED_BG}" stroke="{INK}" stroke-width="1.8"/>
        <text x="68" y="284" text-anchor="middle" font-size="9.5" font-weight="900" fill="{INK}">BNO086 IMU</text>
        <text x="68" y="298" text-anchor="middle" font-size="8" font-weight="700" fill="{RED}">I2C 0x4A (400k)</text>
        <text x="68" y="312" text-anchor="middle" font-size="7.5" fill="{INK}">+X Fwd, +Y Left</text>
        <text x="68" y="325" text-anchor="middle" font-size="7.5" fill="{SLATE}">+Z Up (Center)</text>
        <line x1="112" y1="302" x2="136" y2="302" stroke="{BLUE}" stroke-width="2.5"/>
        <text x="124" y="296" text-anchor="middle" font-size="7" font-weight="800" fill="{BLUE}">Qwiic</text>

        <!-- USB Bridge Pi 5 -> Teensy 4.1 -->
        <line x1="286" y1="302" x2="352" y2="302" stroke="{INK}" stroke-width="3.2"/>
        <text x="319" y="295" text-anchor="middle" font-size="7.2" font-weight="800" fill="{INK}">USB-A → µUSB</text>
        <text x="319" y="314" text-anchor="middle" font-size="6.7" font-weight="700" fill="{SLATE}">500 Hz COBS+5V</text>

        <!-- Teensy 4.1 -->
        <rect x="352" y="252" width="166" height="104" rx="5" fill="{BLUE_BG}" stroke="{BLUE}" stroke-width="2.2"/>
        <text x="435" y="271" text-anchor="middle" font-size="10.5" font-weight="900" fill="{INK}">TEENSY 4.1 (E04)</text>
        <text x="435" y="285" text-anchor="middle" font-size="8" font-weight="800" fill="{RED}">STRICTLY 3.3V GPIO (NO 5V!)</text>
        <text x="362" y="301" font-size="8" font-weight="800" fill="{BLUE}">CAN1: TX=Pin 22, RX=Pin 23</text>
        <text x="362" y="315" font-size="8" font-weight="800" fill="{BLUE}">CAN2: TX=Pin 1,  RX=Pin 0</text>
        <text x="362" y="329" font-size="8" font-weight="800" fill="{RED}">E-Stop: Pin 2 ↔ GND (NC)</text>
        <text x="362" y="343" font-size="8" font-weight="700" fill="{SLATE}">Buzzer: Pin 4 | LED: Pin 13</text>

        <!-- E-stop logic line from E-stop to Teensy Pin 2 -->
        <path d="M428,174 L446,174 L446,252" fill="none" stroke="{RED}" stroke-width="2" stroke-dasharray="4 2"/>
        <rect x="450" y="206" width="54" height="14" rx="2" fill="{WHITE}"/>
        <text x="454" y="216" font-size="7.4" font-weight="800" fill="{RED}">NC → Pin 2</text>

        <!-- Dual SN65HVD230 Transceivers -->
        <rect x="558" y="252" width="174" height="46" rx="4" fill="{WHITE}" stroke="{BLUE}" stroke-width="2"/>
        <text x="645" y="269" text-anchor="middle" font-size="9" font-weight="900" fill="{BLUE}">SN65HVD230 #1 (CAN1)</text>
        <text x="645" y="284" text-anchor="middle" font-size="7.8" font-weight="800" fill="{RED}">3.3V VCC ONLY • 120 Ω ON</text>
        <line x1="518" y1="275" x2="558" y2="275" stroke="{BLUE}" stroke-width="2.4"/>
        <text x="538" y="269" text-anchor="middle" font-size="7" font-weight="800" fill="{BLUE}">22/23</text>

        <rect x="558" y="310" width="174" height="46" rx="4" fill="{WHITE}" stroke="{BLUE}" stroke-width="2"/>
        <text x="645" y="327" text-anchor="middle" font-size="9" font-weight="900" fill="{BLUE}">SN65HVD230 #2 (CAN2)</text>
        <text x="645" y="342" text-anchor="middle" font-size="7.8" font-weight="800" fill="{RED}">3.3V VCC ONLY • 120 Ω ON</text>
        <line x1="518" y1="333" x2="558" y2="333" stroke="{BLUE}" stroke-width="2.4"/>
        <text x="538" y="327" text-anchor="middle" font-size="7" font-weight="800" fill="{BLUE}">0 / 1</text>

        <!-- SECTION C: DUAL 1 Mbps CAN DAISY-CHAINS (BOTTOM BAND) -->
        <rect x="14" y="382" width="732" height="162" rx="5" fill="#F9FAFB" stroke="{GREEN}" stroke-width="1.5"/>
        <text x="26" y="400" font-size="10.5" font-weight="900" fill="{GREEN}">C. DUAL 1 Mbps CANSimple DAISY-CHAINS (22 AWG TWISTED: YEL=CANH, GRN=CANL, BLK=GND • STUBS &lt; 50 mm)</text>

        <!-- CAN1 Row -->
        <text x="26" y="432" font-size="9.5" font-weight="900" fill="{BLUE}">CAN1 (FRONT)</text>
        <text x="26" y="445" font-size="7.5" font-weight="800" fill="{GREEN}">60 Ω Check</text>
        <line x1="108" y1="432" x2="720" y2="432" stroke="{GOLD}" stroke-width="2.6"/>
        <line x1="108" y1="440" x2="720" y2="440" stroke="{GREEN}" stroke-width="2.6"/>
        {"".join(
            f'<rect x="{122+i*100}" y="414" width="88" height="44" rx="4" fill="{BLUE_BG if i==5 else WHITE}" stroke="{BLUE if i==5 else INK}" stroke-width="{2.0 if i==5 else 1.5}"/>'
            f'<text x="{166+i*100}" y="430" text-anchor="middle" font-size="8.5" font-weight="900" fill="{INK}">Node {i}: {nm}</text>'
            f'<text x="{166+i*100}" y="444" text-anchor="middle" font-size="7.2" font-weight="800" fill="{GREEN if i==5 else SLATE}">{"120 Ω ON ✓" if i==5 else "120 Ω OFF"}</text>'
            for i, nm in enumerate(["FL_ABD", "FL_HIP", "FL_KNEE", "FR_ABD", "FR_HIP", "FR_KNEE"])
        )}

        <!-- CAN2 Row -->
        <text x="26" y="498" font-size="9.5" font-weight="900" fill="{BLUE}">CAN2 (REAR)</text>
        <text x="26" y="511" font-size="7.5" font-weight="800" fill="{GREEN}">60 Ω Check</text>
        <line x1="108" y1="498" x2="720" y2="498" stroke="{GOLD}" stroke-width="2.6"/>
        <line x1="108" y1="506" x2="720" y2="506" stroke="{GREEN}" stroke-width="2.6"/>
        {"".join(
            f'<rect x="{122+i*100}" y="480" width="88" height="44" rx="4" fill="{BLUE_BG if i==5 else WHITE}" stroke="{BLUE if i==5 else INK}" stroke-width="{2.0 if i==5 else 1.5}"/>'
            f'<text x="{166+i*100}" y="496" text-anchor="middle" font-size="8.5" font-weight="900" fill="{INK}">Node {i+6}: {nm}</text>'
            f'<text x="{166+i*100}" y="510" text-anchor="middle" font-size="7.2" font-weight="800" fill="{GREEN if i==5 else SLATE}">{"120 Ω ON ✓" if i==5 else "120 Ω OFF"}</text>'
            for i, nm in enumerate(["RL_ABD", "RL_HIP", "RL_KNEE", "RR_ABD", "RR_HIP", "RR_KNEE"])
        )}
    """
    return _wrap(760, 560, body)
