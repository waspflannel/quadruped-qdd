"""Shared engineering parameters for Jaden's Lean DIY QDD 12-DOF Quadruped Robot.

All dimensions are in millimeters (mm) and angles in degrees unless noted.
Single source of truth imported by every parametric CAD generator script and
by verify_meshes.py for dimensional/mass sanity checks.
"""

from __future__ import annotations
import math

# =============================================================================
# 1. GLOBAL ROBOT ENVELOPE & KINEMATICS
# =============================================================================
ROBOT_STANDING_LENGTH = 580.0   # mm (nominal standing footprint L)
ROBOT_STANDING_WIDTH = 300.0    # mm (nominal standing footprint W)
ROBOT_STANDING_HEIGHT = 380.0   # mm (nominal standing footprint H)

HIP_SPACING_X = 400.0           # mm longitudinal hip-to-hip (X = +/- 200)
HIP_SPACING_Y = 180.0           # mm lateral ab/ad-to-ab/ad (Y = +/- 90)

THIGH_LENGTH = 210.0            # mm joint-to-joint (hip pitch -> knee pitch)
SHIN_LENGTH = 210.0             # mm joint-to-joint (knee pitch -> foot sphere center)
FOOT_RADIUS = 18.0              # mm TPU spherical foot pad radius (OD 36 mm)

# =============================================================================
# 2. CHASSIS CARBON-FIBER TUBES & ELECTRONICS BAY
# =============================================================================
CF_TUBE_OD = 16.0               # mm outer diameter of longitudinal CF tubes
CF_TUBE_LENGTH = 460.0          # mm length of each CF tube
CF_TUBE_SPACING_Y = 130.0       # mm center-to-center spacing (Y = +/- 65)
CF_TUBE_Z_OFFSET = 52.0         # mm Z height of CF tube center above Ab/Ad axis
# Distance check: sqrt((90-65)^2 + 52^2) = 57.70 mm > 42.0 + 8.0 = 50.0 mm (7.7 mm wall)

# Electronics & 24V Battery dimensions
BATTERY_BAY_L = 158.0           # mm (fits 6S 3000-5200 mAh LiPo)
BATTERY_BAY_W = 58.0            # mm internal width
BATTERY_BAY_H = 48.0            # mm cradle depth

PI5_HOLE_X = 58.0               # mm Raspberry Pi 5 mounting pattern X
PI5_HOLE_Y = 49.0               # mm Raspberry Pi 5 mounting pattern Y
TEENSY41_L = 62.0               # mm Teensy 4.1 PCB cradle length
TEENSY41_W = 19.0               # mm Teensy 4.1 PCB cradle width
PDB_HOLE_SPACING = 45.0         # mm standard 45x45 mm (also inner 30.5x30.5 mm)

# =============================================================================
# 3. 3D PRINTING TOLERANCES, FASTENERS & HEAT-SET INSERTS
# =============================================================================
PRINT_CLEARANCE_SLIDE = 0.25    # mm radial clearance for sliding/slip fits
PRINT_CLEARANCE_PRESS = 0.15    # mm diametral press-fit compensation for bearings
PRINT_BACKLASH = 0.18           # mm circumferential gear tooth print backlash

# M3 hardware (primary fastener across the robot)
M3_CLEARANCE_D = 3.35           # mm clearance hole for M3 socket head cap screw
M3_HEAD_D = 6.0                 # mm counterbore for M3 SHCS head
M3_HEAD_H = 3.2                 # mm counterbore depth for M3 SHCS head
M3_INSERT_D = 4.2               # mm hole diameter for M3x5.7 heat-set brass insert
M3_INSERT_DEPTH = 6.2           # mm hole depth for M3 heat-set insert
M3_INSERT_BOSS_OD = 8.4         # mm minimum outer boss diameter around M3 insert

# M2.5 hardware (Raspberry Pi 5 standoffs)
M25_INSERT_D = 3.6              # mm hole for M2.5 heat-set insert
M25_INSERT_DEPTH = 5.0          # mm depth

# M8 clamp hardware (Phase 1 test bench desk clamp)
M8_CLEARANCE_D = 8.4            # mm clearance for M8 clamping bolt
M8_NUT_AF = 13.2                # mm across-flats hex pocket for M8 nut

# =============================================================================
# 4. 9:1 PLANETARY QDD ACTUATOR PARAMETERS
# =============================================================================
# Exact 9:1 planetary math: R = 1 + Z_ring / Z_sun = 1 + 96 / 12 = 9.0
# 3-planet symmetry: (Z_sun + Z_ring) / 3 = 108 / 3 = 36 (exact integer)
GEAR_MODULE = 0.7               # mm
GEAR_PRESSURE_ANGLE = 20.0      # degrees
Z_SUN = 12
Z_PLANET = 42
Z_RING = 96
N_PLANETS = 3

# Profile shift to eliminate undercut on 12T sun while preserving exact center distance
# x_sun + x_planet = 0  => sun-planet center distance unchanged
# x_ring - x_planet = 0 => ring-planet center distance unchanged
X_SUN = 0.15
X_PLANET = -0.15
X_RING = -0.15

# Derived gear pitch diameters & center distance
D_PITCH_SUN = GEAR_MODULE * Z_SUN         # 8.40 mm
D_PITCH_PLANET = GEAR_MODULE * Z_PLANET   # 29.40 mm
D_PITCH_RING = GEAR_MODULE * Z_RING       # 67.20 mm
PLANET_ORBIT_R = GEAR_MODULE * (Z_SUN + Z_PLANET) / 2.0  # 18.90 mm

# Verify exact planetary math at import time
assert (Z_RING - Z_PLANET) == (Z_SUN + Z_PLANET), "Planetary center distance mismatch!"
assert (Z_SUN + Z_RING) % N_PLANETS == 0, "Invalid planet symmetry!"
assert abs(1.0 + Z_RING / Z_SUN - 9.0) < 1e-9, "Gear ratio must be exact 9:1!"
assert abs(D_PITCH_RING - 67.2) < 1e-9, "Ring pitch diameter must be 67.2 mm!"

# Gear face widths
GEAR_FACE_WIDTH = 10.0          # mm (exact fit for dual 688-2RS 5 mm bearings)
RING_GEAR_WIDTH = 11.0          # mm (0.5 mm axial margin each side)

# Bearings
BEARING_MAIN_ID = 40.0          # 6808-2RS inner diameter
BEARING_MAIN_OD = 52.0          # 6808-2RS outer diameter
BEARING_MAIN_W = 7.0            # 6808-2RS width
BEARING_MAIN_SEAT_OD = BEARING_MAIN_OD + PRINT_CLEARANCE_PRESS   # 52.15 mm
BEARING_MAIN_SHAFT_D = BEARING_MAIN_ID - PRINT_CLEARANCE_PRESS   # 39.85 mm

BEARING_PLANET_ID = 8.0         # 688-2RS inner diameter
BEARING_PLANET_OD = 16.0        # 688-2RS outer diameter
BEARING_PLANET_W = 5.0          # 688-2RS width (2 stacked = 10.0 mm)
BEARING_PLANET_SEAT_OD = BEARING_PLANET_OD + PRINT_CLEARANCE_PRESS  # 16.15 mm
BEARING_PLANET_PIN_D = BEARING_PLANET_ID - 0.12                     # 7.88 mm

# 5008 BLDC motor & MKS XDrive Mini dimensions
MOTOR_OD = 58.0                 # mm 5008 BLDC rotor OD
MOTOR_CAVITY_D = 61.6           # mm housing bore for 5008 (1.8 mm radial air gap)
MOTOR_CAVITY_H = 21.0           # mm axial cavity for 5008 stator/bell
MOTOR_MOUNT_PCD_INNER = 25.0    # mm 4x M3 rear stator bolt pattern (standard 5008)
MOTOR_MOUNT_PCD_OUTER = 30.0    # mm 4x M3 alternate stator bolt pattern
MOTOR_ROTOR_PCD = 19.0          # mm 4x M3 rotor bell front bolt pattern (also 16 mm slots)
MOTOR_ROTOR_PCD_ALT = 16.0      # mm alternate 5008 rotor bell PCD

XDRIVE_L = 63.0                 # mm MKS XDrive Mini PCB length
XDRIVE_W = 58.0                 # mm MKS XDrive Mini PCB width
XDRIVE_HOLE_X = 55.0            # mm MKS XDrive Mini mount hole spacing X
XDRIVE_HOLE_Y = 50.0            # mm MKS XDrive Mini mount hole spacing Y

# QDD Actuator Housing & Output Interface
ACTUATOR_OD = 84.0              # mm outer diameter
ACTUATOR_HOUSING_H = 42.0       # mm ring housing axial height
ACTUATOR_BACKPLATE_H = 4.5      # mm motor backplate flange thickness
ACTUATOR_MOUNT_PCD = 76.5       # mm 6x M3 perimeter bolt circle (housing & backplate)
ACTUATOR_MOUNT_COUNT = 6

CARRIER_WEB_T = 3.4             # mm carrier web thickness behind 6808-2RS
CARRIER_WEB_OD = 47.4           # mm clears 48.6 mm bearing retention lip
CARRIER_HUB_PROTRUSION = 2.5    # mm output face proud of housing front face
CARRIER_OUTPUT_PCD = 30.0       # mm 6x M3 output bolt circle on planet carrier
CARRIER_OUTPUT_COUNT = 6
CARRIER_CENTER_BORE = 12.0      # mm central wire/alignment pass-through

# =============================================================================
# 5. LEG LINKAGE SHARED INTERFACES
# =============================================================================
# Ab/Ad bracket offsets
ABAD_TO_HIP_PITCH_X = 54.0      # mm from Ab/Ad output face to Hip Pitch axis
ABAD_TO_HIP_PITCH_Y = 48.0      # mm lateral offset from Ab/Ad axis to Hip Pitch outer face

# Hip pitch yoke -> Thigh link clevis interface
THIGH_CLEVIS_W = 22.0           # mm width of thigh top tongue fitting inside yoke
THIGH_CLEVIS_BOLT_SPACING = 18.0  # mm bolt spacing in thigh clevis
THIGH_CLEVIS_OFFSET_Z = 24.0    # mm offset from Hip Pitch axis to first clevis bolt

# =============================================================================
# 6. FILAMENT MATERIAL DENSITIES & SLICING MASS ESTIMATES
# =============================================================================
# Effective density accounts for solid walls + partial gyroid infill
DENSITY_PETG_CF = 1.29e-3       # g / mm^3 (1.29 g/cm^3)
DENSITY_PA6_CF = 1.22e-3        # g / mm^3 (1.22 g/cm^3, nylon-CF for gears/carrier)
DENSITY_PETG = 1.27e-3          # g / mm^3
DENSITY_TPU95A = 1.21e-3        # g / mm^3

# Metadata table for verify_meshes.py & PRINT_SETTINGS.md
PARTS_MANIFEST = [
    # (filename_stem, display_name, material, density_g_mm3, effective_fill, qty_phase1, qty_full)
    ("qdd_sun_gear", "QDD 12T Sun Gear", "PA6-CF / PETG-CF", DENSITY_PA6_CF, 1.00, 3, 12),
    ("qdd_planet_gear", "QDD 42T Planet Gear", "PA6-CF / PETG-CF", DENSITY_PA6_CF, 1.00, 9, 36),
    ("qdd_ring_housing", "QDD 96T Ring Housing", "PETG-CF / PA6-CF", DENSITY_PETG_CF, 0.85, 3, 12),
    ("qdd_planet_carrier", "QDD Planet Carrier", "PA6-CF / PETG-CF", DENSITY_PA6_CF, 0.95, 3, 12),
    ("qdd_motor_backplate", "QDD Motor & XDrive Backplate", "PETG-CF", DENSITY_PETG_CF, 0.75, 3, 12),
    ("hip_abad_bracket", "Hip Ab/Ad to Pitch Bracket", "PETG-CF", DENSITY_PETG_CF, 0.75, 1, 4),
    ("hip_pitch_yoke", "Hip Pitch Output Yoke", "PETG-CF", DENSITY_PETG_CF, 0.80, 1, 4),
    ("thigh_link_210mm", "Thigh Link (210 mm)", "PETG-CF", DENSITY_PETG_CF, 0.70, 1, 4),
    ("shin_link_210mm", "Shin Link (210 mm)", "PETG-CF", DENSITY_PETG_CF, 0.70, 1, 4),
    ("foot_pad_tpu", "Compliant TPU Foot Pad", "TPU 95A", DENSITY_TPU95A, 0.55, 1, 4),
    ("chassis_tube_clamp", "Chassis 16 mm CF Tube Clamp", "PETG-CF", DENSITY_PETG_CF, 0.75, 0, 4),
    ("electronics_battery_tray", "Central Battery & Electronics Tray", "PETG", DENSITY_PETG, 0.55, 0, 1),
    ("phase1_test_bench_stand", "Phase 1 Desk-Clamp Test Stand", "PETG / PLA+", DENSITY_PETG, 0.60, 1, 0),
]


def bolt_circle_points(pcd: float, count: int, start_angle_deg: float = 0.0) -> list[tuple[float, float]]:
    """Return (x, y) coordinates for `count` equally spaced holes on a pitch circle."""
    r = pcd / 2.0
    pts = []
    for i in range(count):
        ang = math.radians(start_angle_deg + 360.0 * i / count)
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    return pts
