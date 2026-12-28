"""Exact analytic involute spur & internal ring gear solid builders for CadQuery.

Generates watertight B-Rep extrusions with exact module, pressure angle,
profile shift, and FDM print backlash clearance.
"""

from __future__ import annotations
import math
import cadquery as cq


def _inv(phi: float) -> float:
    return math.tan(phi) - phi


def external_gear_points(
    z: int,
    module: float,
    pressure_angle_deg: float = 20.0,
    profile_shift: float = 0.0,
    backlash_tooth: float = 0.09,
    addendum_coeff: float = 0.90,
    dedendum_coeff: float = 1.25,
    root_clearance_extra: float = 0.08,
    flank_steps: int = 7,
) -> list[tuple[float, float]]:
    """Return 2D closed polygon vertices (CCW) for an external involute spur gear."""
    alpha = math.radians(pressure_angle_deg)
    r_p = module * z / 2.0
    r_b = r_p * math.cos(alpha)
    r_a = r_p + module * (addendum_coeff + profile_shift)
    r_f = r_p - module * (dedendum_coeff - profile_shift) - root_clearance_extra

    # Pitch-circle tooth thickness reduced by backlash_tooth
    s_p = module * (math.pi / 2.0 + 2.0 * profile_shift * math.tan(alpha)) - backlash_tooth
    theta_half = s_p / (2.0 * r_p)
    theta_b = theta_half + _inv(alpha)

    # Check tip is non-degenerate
    phi_a = math.acos(min(1.0, r_b / r_a))
    tip_half_ang = theta_b - _inv(phi_a)
    if tip_half_ang <= 0.002:
        raise ValueError(
            f"Gear z={z}, x={profile_shift} has pointed/degenerate tip (half_ang={tip_half_ang:.4f})"
        )

    # Build one tooth centered on angle 0, from -pi/z to +pi/z
    pitch_step = 2.0 * math.pi / z
    r_start = max(r_b, r_f)

    # Right flank angles (positive side, r goes r_start -> r_a)
    right_flank: list[tuple[float, float]] = []
    if r_f < r_b - 1e-4:
        # Slight root fillet flare at r_f
        root_ang = min(theta_b + 0.015, pitch_step / 2.0 - 0.005)
        right_flank.append((r_f, root_ang))
    for i in range(flank_steps + 1):
        t = i / flank_steps
        r = r_start + (r_a - r_start) * t
        phi = math.acos(min(1.0, r_b / r))
        ang = theta_b - _inv(phi)
        right_flank.append((r, ang))

    # Assemble single tooth CCW: root-left -> left flank -> tip -> right flank -> root-right
    tooth_polar: list[tuple[float, float]] = []
    # Root midpoint on - side
    tooth_polar.append((r_f, -pitch_step / 2.0))
    # Left flank (ascending r -> angle becomes less negative, approaching 0)
    for r, ang in right_flank:
        tooth_polar.append((r, -ang))
    # Tip center point for clean arc
    tooth_polar.append((r_a, 0.0))
    # Right flank (descending r -> angle goes from tip_half_ang to theta_b)
    for r, ang in reversed(right_flank):
        tooth_polar.append((r, ang))

    pts: list[tuple[float, float]] = []
    for k in range(z):
        base_ang = k * pitch_step
        for r, local_ang in tooth_polar:
            a = base_ang + local_ang
            pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def internal_gear_cutout_points(
    z: int,
    module: float,
    pressure_angle_deg: float = 20.0,
    profile_shift: float = 0.0,
    backlash_space: float = 0.09,
    addendum_coeff: float = 0.90,
    dedendum_coeff: float = 1.25,
    root_clearance_extra: float = 0.08,
    flank_steps: int = 6,
) -> list[tuple[float, float]]:
    """Return 2D closed polygon vertices for the internal gear BORE cutout.

    Subtracting this extruded profile from a solid cylinder produces an internal
    ring gear with Z inward-pointing involute teeth.
    """
    alpha = math.radians(pressure_angle_deg)
    r_p = module * z / 2.0
    r_b = r_p * math.cos(alpha)
    # Inner tip radius of ring teeth (minimum bore radius)
    r_tip = r_p - module * (addendum_coeff - profile_shift)
    # Outer root radius of ring teeth (maximum cutout gullet radius)
    r_root = r_p + module * (dedendum_coeff + profile_shift) + root_clearance_extra

    if r_tip <= r_b:
        r_tip = r_b + 0.05

    # Space width at pitch circle widened by backlash_space
    w_space = module * (math.pi / 2.0 + 2.0 * profile_shift * math.tan(alpha)) + backlash_space
    theta_s = w_space / (2.0 * r_p)
    theta_b = theta_s + _inv(alpha)

    phi_root = math.acos(min(1.0, r_b / r_root))
    gullet_half_ang = theta_b - _inv(phi_root)
    if gullet_half_ang <= 0.001:
        raise ValueError(
            f"Internal ring z={z}, x={profile_shift} has degenerate gullet ({gullet_half_ang:.4f})"
        )

    pitch_step = 2.0 * math.pi / z
    # Right side of one space lobe (r goes r_tip -> r_root; angle decreases as r increases)
    right_flank: list[tuple[float, float]] = []
    for i in range(flank_steps + 1):
        t = i / flank_steps
        r = r_tip + (r_root - r_tip) * t
        phi = math.acos(min(1.0, r_b / r))
        ang = theta_b - _inv(phi)
        right_flank.append((r, ang))

    # One space lobe centered on angle 0
    lobe_polar: list[tuple[float, float]] = []
    lobe_polar.append((r_tip, -pitch_step / 2.0))
    for r, ang in right_flank:
        lobe_polar.append((r, -ang))
    lobe_polar.append((r_root, 0.0))
    for r, ang in reversed(right_flank):
        lobe_polar.append((r, ang))

    pts: list[tuple[float, float]] = []
    for k in range(z):
        base_ang = k * pitch_step
        for r, local_ang in lobe_polar:
            a = base_ang + local_ang
            pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def make_external_gear_solid(
    z: int,
    module: float,
    thickness: float,
    pressure_angle_deg: float = 20.0,
    profile_shift: float = 0.0,
    backlash_tooth: float = 0.09,
    addendum_coeff: float = 0.90,
    flank_steps: int = 7,
) -> cq.Workplane:
    """Create a CadQuery solid for an external involute spur gear along Z=[0, thickness]."""
    pts = external_gear_points(
        z=z,
        module=module,
        pressure_angle_deg=pressure_angle_deg,
        profile_shift=profile_shift,
        backlash_tooth=backlash_tooth,
        addendum_coeff=addendum_coeff,
        flank_steps=flank_steps,
    )
    return cq.Workplane("XY").polyline(pts).close().extrude(thickness)


def make_internal_gear_cutout_solid(
    z: int,
    module: float,
    thickness: float,
    z_offset: float = 0.0,
    pressure_angle_deg: float = 20.0,
    profile_shift: float = 0.0,
    backlash_space: float = 0.09,
    addendum_coeff: float = 0.90,
    flank_steps: int = 5,
) -> cq.Workplane:
    """Create a CadQuery cutout solid for subtracting an internal ring gear."""
    pts = internal_gear_cutout_points(
        z=z,
        module=module,
        pressure_angle_deg=pressure_angle_deg,
        profile_shift=profile_shift,
        backlash_space=backlash_space,
        addendum_coeff=addendum_coeff,
        flank_steps=flank_steps,
    )
    return (
        cq.Workplane("XY")
        .workplane(offset=z_offset)
        .polyline(pts)
        .close()
        .extrude(thickness)
    )
