"""Parametric CadQuery generators for the 3-DOF Quadruped Leg & Foot (5 parts).

Parts generated:
1. hip_abad_bracket  - 90-deg gusseted bracket: Ab/Ad output -> Hip Pitch actuator housing
2. hip_pitch_yoke    - Dual-ear clevis yoke: Hip Pitch output -> Thigh link clevis
3. thigh_link_210mm  - 210 mm joint-to-joint truss thigh with integrated Knee QDD mount
4. shin_link_210mm   - 210 mm joint-to-joint tapered shin with Knee output neck & ankle tenon
5. foot_pad_tpu      - Compliant spherical TPU 95A foot pad (R=18 mm) with keyed socket
"""

from __future__ import annotations
import math
import cadquery as cq

from params import (
    THIGH_LENGTH,
    SHIN_LENGTH,
    FOOT_RADIUS,
    ACTUATOR_OD,
    ACTUATOR_MOUNT_PCD,
    ACTUATOR_MOUNT_COUNT,
    CARRIER_OUTPUT_PCD,
    CARRIER_OUTPUT_COUNT,
    CARRIER_CENTER_BORE,
    BEARING_MAIN_SHAFT_D,
    ABAD_TO_HIP_PITCH_X,
    ABAD_TO_HIP_PITCH_Y,
    THIGH_CLEVIS_W,
    THIGH_CLEVIS_BOLT_SPACING,
    M3_CLEARANCE_D,
    M3_HEAD_D,
    M3_HEAD_H,
    M3_INSERT_D,
    M3_INSERT_DEPTH,
    bolt_circle_points,
)


def build_hip_abad_bracket() -> cq.Workplane:
    """Build 90-deg gusseted bracket connecting Ab/Ad carrier to Hip Pitch housing.

    Print orientation: Hip Pitch mounting plate flat on Z=0 (support-free).
      - Hip Pitch axis along Z at (X=0, Y=0); QDD housing bolts to Z=0 face (motor in Z<0).
      - Ab/Ad output axis along X at (Y=0, Z=48.0 mm); Ab/Ad carrier bolts to X=-54.0 mm face.
      - Two full-height gussets brace the 90-deg transition outside the Ø58 mm central bore.
    """
    flange_t = 8.0
    hip_r = ACTUATOR_OD / 2.0 + 1.5  # 43.5 mm (OD 87 mm)
    x_abad = -ABAD_TO_HIP_PITCH_X    # -54.0 mm
    z_abad = ABAD_TO_HIP_PITCH_Y     # 48.0 mm
    abad_flange_r = 27.0             # Ø54 mm outer boss for Ab/Ad output

    # 1. Base Hip Pitch mounting plate (flat on Z=0..8.0 mm)
    hip_disk = cq.Workplane("XY").circle(hip_r).extrude(flange_t)
    # Rectangular bridge extending to X = x_abad
    bridge = (
        cq.Workplane("XY")
        .center(x_abad / 2.0, 0)
        .rect(abs(x_abad), 54.0)
        .extrude(flange_t)
    )
    base = hip_disk.union(bridge)

    # 2. Vertical Ab/Ad mounting plate at X = x_abad .. x_abad + flange_t
    # Rectangular lower web from Z=0 to Z=z_abad, plus circular top boss at Z=z_abad
    vert_rect = (
        cq.Workplane("YZ")
        .workplane(offset=x_abad)
        .center(0, z_abad / 2.0)
        .rect(abad_flange_r * 2.0, z_abad)
        .extrude(flange_t)
    )
    vert_boss = (
        cq.Workplane("YZ")
        .workplane(offset=x_abad)
        .center(0, z_abad)
        .circle(abad_flange_r)
        .extrude(flange_t)
    )
    vert = vert_rect.union(vert_boss)

    # 3. Twin triangular stiffening gussets at Y = +/- 23.0 mm (thickness 7.0 mm)
    # Run from X = x_abad + flange_t (-46 mm) to X = -12 mm along base, clearing Ø58 mm bore (R=29 mm)
    # Check at Y = +/- 23 mm: circle R=31 mm reaches X = -sqrt(31^2 - 23^2) = -20.8 mm
    # Keep gusset front tip at X = -25.0 mm (well clear of Ø58 mm bore & bolt heads on Ø76.5 mm PCD!)
    gusset_pts = [
        (x_abad + flange_t - 0.5, flange_t - 0.5),
        (-24.0, flange_t - 0.5),
        (x_abad + flange_t - 0.5, z_abad + 10.0),
    ]
    gusset_pos = (
        cq.Workplane("XZ")
        .workplane(offset=-27.0)  # XZ normal is -Y -> offset -27 puts plane at Y=+27, extrude +7 -> Y=20..27
        .polyline(gusset_pts)
        .close()
        .extrude(7.0)
    )
    gusset_neg = (
        cq.Workplane("XZ")
        .workplane(offset=20.0)   # Y=-20..-27
        .polyline(gusset_pts)
        .close()
        .extrude(7.0)
    )

    part = base.union(vert).union(gusset_pos).union(gusset_neg)

    # 4. Hip Pitch central clearance bore (Ø58.0 mm through baseplate)
    part = part.faces("<Z").workplane().hole(58.0)

    # 5. Hip Pitch 6x M3 counterbored bolt holes on Ø76.5 mm PCD (bolted from +Z into QDD housing at Z=0)
    hip_pts = bolt_circle_points(ACTUATOR_MOUNT_PCD, ACTUATOR_MOUNT_COUNT, start_angle_deg=0.0)
    hip_hole_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .pushPoints(hip_pts)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(flange_t + 2.0)
    )
    hip_cbore_cut = (
        cq.Workplane("XY")
        .workplane(offset=flange_t - M3_HEAD_H)
        .pushPoints(hip_pts)
        .circle(M3_HEAD_D / 2.0)
        .extrude(M3_HEAD_H + 2.0)
    )
    part = part.cut(hip_hole_cut).cut(hip_cbore_cut)

    # 6. Ab/Ad output interface on X = x_abad face, centered at (Y=0, Z=z_abad):
    # Pilot recess Ø40.25 mm x 2.5 mm deep for Ab/Ad planet carrier hub
    abad_pilot = (
        cq.Workplane("YZ")
        .workplane(offset=x_abad - 0.5)
        .center(0, z_abad)
        .circle((BEARING_MAIN_SHAFT_D + 0.4) / 2.0)
        .extrude(3.0)
    )
    # Central wire/alignment pass-through Ø12.5 mm
    abad_center = (
        cq.Workplane("YZ")
        .workplane(offset=x_abad - 1.0)
        .center(0, z_abad)
        .circle((CARRIER_CENTER_BORE + 0.5) / 2.0)
        .extrude(flange_t + 2.0)
    )
    # 6x M3 clearance holes on Ø30.0 mm PCD (bolted from +X side into Ab/Ad carrier M3 inserts)
    abad_pts = bolt_circle_points(CARRIER_OUTPUT_PCD, CARRIER_OUTPUT_COUNT, start_angle_deg=30.0)
    abad_pts_shifted = [(y, z + z_abad) for (y, z) in abad_pts]
    abad_bolts = (
        cq.Workplane("YZ")
        .workplane(offset=x_abad - 1.0)
        .pushPoints(abad_pts_shifted)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(flange_t + 2.0)
    )
    abad_cbore = (
        cq.Workplane("YZ")
        .workplane(offset=x_abad + flange_t - M3_HEAD_H)
        .pushPoints(abad_pts_shifted)
        .circle(M3_HEAD_D / 2.0)
        .extrude(M3_HEAD_H + 2.0)
    )

    part = part.cut(abad_pilot).cut(abad_center).cut(abad_bolts).cut(abad_cbore)
    return part


def build_hip_pitch_yoke() -> cq.Workplane:
    """Build coaxial dual-ear clevis yoke coupling Hip Pitch QDD carrier to Thigh Link.

    Kinematics:
      - Hip Pitch rotation axis = Z axis at (X=0, Y=0).
      - Z =  0.0 ..  6.5 mm : Ø46.0 mm stepped neck (reaches through hip_abad_bracket Ø58 mm bore)
      - Z =  6.5 .. 13.0 mm : Lower clevis ear (6.5 mm thick, carries 6x M3 carrier bolts + 4x M3 inserts)
      - Z = 13.0 .. 35.3 mm : 22.3 mm clevis slot accepting thigh_link_210mm (centered on Hip axis!)
      - Z = 35.3 .. 41.8 mm : Upper clevis ear (6.5 mm thick, Ø38 mm hex-driver access window at X=0,
                              4x M3 counterbored cross-bolts at X=24 & 40 mm, Y=+/-10 mm).
    """
    neck_h = 6.5
    neck_od = 46.0
    ear_t = 6.5
    clevis_gap = THIGH_CLEVIS_W + 0.3   # 22.3 mm
    z_low_top = neck_h + ear_t         # 13.0 mm
    z_high_bot = z_low_top + clevis_gap  # 35.3 mm
    z_high_top = z_high_bot + ear_t    # 41.8 mm
    ear_w_y = 38.0
    ear_x_end = 48.0

    # 1. Stepped cylindrical neck reaching into hip_abad_bracket Ø58 mm bore (Z=0..6.5 mm)
    neck = cq.Workplane("XY").circle(neck_od / 2.0).extrude(neck_h).edges("<Z").chamfer(0.6)

    # 2. Lower clevis ear (Z = 6.5 .. 13.0 mm): circular hub at (0,0) + rectangular arm to X=+48 mm
    low_hub = cq.Workplane("XY").workplane(offset=neck_h).circle(24.0).extrude(ear_t)
    low_arm = (
        cq.Workplane("XY")
        .workplane(offset=neck_h)
        .center(ear_x_end / 2.0, 0)
        .rect(ear_x_end, ear_w_y)
        .extrude(ear_t)
    )
    low_ear = low_hub.union(low_arm)

    # 3. Rear spine connecting lower ear to upper ear at X = -24 .. -14 mm (clears thigh nose at X=-12!)
    # Wait: thigh nose around (0,0) has R = 15 mm -> reaches X = -15 mm!
    # So put rear clevis spine at X = -25 .. -16.5 mm (8.5 mm thick, 1.5 mm clearance to thigh nose!)
    spine = (
        cq.Workplane("XY")
        .workplane(offset=neck_h)
        .center(-20.75, 0)
        .rect(8.5, ear_w_y)
        .extrude(z_high_top - neck_h)
    )

    # 4. Upper clevis ear (Z = 35.3 .. 41.8 mm): circular hub + rectangular arm to X=+48 mm
    high_hub = cq.Workplane("XY").workplane(offset=z_high_bot).circle(24.0).extrude(ear_t)
    high_arm = (
        cq.Workplane("XY")
        .workplane(offset=z_high_bot)
        .center(ear_x_end / 2.0, 0)
        .rect(ear_x_end, ear_w_y)
        .extrude(ear_t)
    )
    high_ear = high_hub.union(high_arm)

    part = neck.union(low_ear).union(spine).union(high_ear)

    # 5. Pilot recess on Z=0 for Hip Pitch planet carrier hub (Ø40.25 mm x 2.5 mm)
    pilot_cut = cq.Workplane("XY").circle((BEARING_MAIN_SHAFT_D + 0.4) / 2.0).extrude(2.5)
    # Central bore Ø12.5 mm through neck + lower ear
    center_cut = cq.Workplane("XY").circle((CARRIER_CENTER_BORE + 0.5) / 2.0).extrude(z_low_top + 1.0)
    # Hex-driver assembly access window (Ø38.0 mm) through UPPER ear so 6x M3 carrier bolts drop straight in!
    access_cut = (
        cq.Workplane("XY")
        .workplane(offset=z_high_bot - 1.0)
        .circle(19.0)
        .extrude(ear_t + 2.0)
    )

    # 6. 6x M3 counterbored bolt holes on Ø30.0 mm PCD through neck + lower ear
    out_pts = bolt_circle_points(CARRIER_OUTPUT_PCD, CARRIER_OUTPUT_COUNT, start_angle_deg=30.0)
    bolt_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .pushPoints(out_pts)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(z_low_top + 2.0)
    )
    cbore_cut = (
        cq.Workplane("XY")
        .workplane(offset=z_low_top - M3_HEAD_H)
        .pushPoints(out_pts)
        .circle(M3_HEAD_D / 2.0)
        .extrude(M3_HEAD_H + 2.0)
    )
    part = part.cut(pilot_cut).cut(center_cut).cut(access_cut).cut(bolt_cut).cut(cbore_cut)

    # 7. 4x M3 thigh-clamping bolts at X = 24.0 & 40.0 mm, Y = +/- 10.0 mm (matches thigh_link_210mm!)
    # Upper ear: M3 clearance + counterbore; Lower ear: M3 heat-set insert bore!
    thigh_bolt_pts = [
        (24.0, -10.0),
        (24.0, 10.0),
        (40.0, -10.0),
        (40.0, 10.0),
    ]
    top_clear = (
        cq.Workplane("XY")
        .workplane(offset=z_high_bot - 1.0)
        .pushPoints(thigh_bolt_pts)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(ear_t + 2.0)
    )
    top_cbore = (
        cq.Workplane("XY")
        .workplane(offset=z_high_top - M3_HEAD_H)
        .pushPoints(thigh_bolt_pts)
        .circle(M3_HEAD_D / 2.0)
        .extrude(M3_HEAD_H + 2.0)
    )
    bot_insert = (
        cq.Workplane("XY")
        .workplane(offset=neck_h - 0.5)
        .pushPoints(thigh_bolt_pts)
        .circle(M3_INSERT_D / 2.0)
        .extrude(ear_t + 1.5)
    )
    part = part.cut(top_clear).cut(top_cbore).cut(bot_insert)
    return part


def build_thigh_link_210mm() -> cq.Workplane:
    """Build 210.0 mm joint-to-joint upper thigh link with integrated Knee QDD mount.

    Exact center-to-center distance:
      Hip Pitch joint axis : (X = 0.0, Y = 0.0)
      Knee Pitch joint axis: (X = 210.0, Y = 0.0)

    Print orientation: 100% flat on Z=0 with zero supports!
      - Upper end (X=0): 22.0 mm thick clevis tongue mating into hip_pitch_yoke (4x M3 holes)
      - Mid spine (X=38..166): Tapered truss I-beam (22.0 -> 12.0 mm) with cable routing channel
      - Lower end (X=210.0): Integrated Ø86.0 mm Knee QDD mounting ring (10.0 mm thick,
        Ø58.0 mm bore, 6x M3 counterbored bolt holes on Ø76.5 mm PCD).
    """
    L = THIGH_LENGTH  # 210.0 mm
    hip_t = THIGH_CLEVIS_W  # 22.0 mm
    knee_t = 10.0
    knee_r = ACTUATOR_OD / 2.0 + 1.5  # 43.5 mm (OD 87 mm)

    # 1. Hip clevis tongue block (centered at X=0, Y=0, Z=0..22 mm)
    # Rounded end around X=0 (R=15 mm -> clears hip_pitch_yoke spine at X=-16.5) extending to X=48 mm
    hip_end = cq.Workplane("XY").circle(15.0).extrude(hip_t)
    hip_tang = (
        cq.Workplane("XY")
        .center(24.0, 0)
        .rect(48.0, 34.0)
        .extrude(hip_t)
    )
    hip_block = hip_end.union(hip_tang)

    # 2. Tapered main structural beam from X=42 to X=178 (flat bottom on Z=0)
    spine_t = 14.0
    beam_outline = [
        (40.0, -17.0),
        (178.0, -28.0),
        (178.0, 28.0),
        (40.0, 17.0),
    ]
    spine = cq.Workplane("XY").polyline(beam_outline).close().extrude(spine_t)

    # 3. Integrated Knee QDD mounting ring centered at (X = 210.0, Y = 0), Z = 0..10.0 mm
    knee_ring = (
        cq.Workplane("XY")
        .center(L, 0)
        .circle(knee_r)
        .extrude(knee_t)
    )
    # Reinforcing shoulder blending spine (14 mm) into knee ring (10 mm) at X=160..178
    knee_gusset = (
        cq.Workplane("XY")
        .center(172.0, 0)
        .rect(24.0, 52.0)
        .extrude(knee_t)
    )

    part = hip_block.union(spine).union(knee_ring).union(knee_gusset)

    # 4. Hip clevis bolt holes (4x M3 through Z=0..22 mm matching hip_pitch_yoke!)
    # Pattern: X = 24.0 & 40.0 mm (16 mm spacing along thigh), Y = +/- 10.0 mm (20 mm across)
    hip_bolt_pts = [
        (24.0, -10.0),
        (24.0, 10.0),
        (40.0, -10.0),
        (40.0, 10.0),
    ]
    hip_bolts = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .pushPoints(hip_bolt_pts)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(hip_t + 2.0)
    )
    # Central Ø8.0 mm reference/alignment bore right on the Hip Pitch axis (X=0, Y=0)
    hip_axis_hole = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .circle(4.1)
        .extrude(hip_t + 2.0)
    )
    part = part.cut(hip_bolts).cut(hip_axis_hole)

    # 5. Lightweight truss pockets through the spine (3x clean oblong windows leaving 7 mm rails)
    pockets = [
        # (x_center, length, width_y)
        (72.0, 26.0, 16.0),
        (110.0, 30.0, 20.0),
        (148.0, 26.0, 24.0),
    ]
    for xc, pl, pw in pockets:
        pocket_cut = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(xc, 0)
            .slot2D(pl, pw, angle=0.0)
            .extrude(spine_t + 2.0)
        )
        part = part.cut(pocket_cut)

    # 6. Recessed Knee QDD cable routing channel along the upper edge (Z = spine_t - 4.0 .. spine_t)
    wire_ch = (
        cq.Workplane("XY")
        .workplane(offset=spine_t - 3.5)
        .center(102.0, 13.0)
        .rect(128.0, 5.0)
        .extrude(5.0)
    )
    part = part.cut(wire_ch)

    # 7. Knee QDD mounting interface centered at (X = 210.0, Y = 0):
    # Central Ø58.0 mm bore (clears Knee QDD carrier & shin stepped mounting neck)
    knee_bore = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(L, 0)
        .circle(29.0)
        .extrude(knee_t + 6.0)
    )
    # 6x M3 counterbored bolt holes on Ø76.5 mm PCD (bolted from +Z into Knee QDD housing at Z=0)
    knee_pts = [
        (L + px, py)
        for (px, py) in bolt_circle_points(ACTUATOR_MOUNT_PCD, ACTUATOR_MOUNT_COUNT, start_angle_deg=0.0)
    ]
    knee_bolts = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .pushPoints(knee_pts)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(knee_t + 6.0)
    )
    knee_cbore = (
        cq.Workplane("XY")
        .workplane(offset=knee_t - M3_HEAD_H)
        .pushPoints(knee_pts)
        .circle(M3_HEAD_D / 2.0)
        .extrude(M3_HEAD_H + 6.0)
    )
    part = part.cut(knee_bore).cut(knee_bolts).cut(knee_cbore)
    return part


def build_shin_link_210mm() -> cq.Workplane:
    """Build 210.0 mm joint-to-joint lower shin link with Knee QDD neck & TPU ankle tenon.

    Exact center-to-center distance:
      Knee Pitch joint axis : (X = 0.0, Y = 0.0)
      Foot sphere center    : (X = 210.0, Y = 0.0)

    Print orientation: Entire shin body flat on Z=0; stepped Knee mounting neck rises +Z (support-free!).
      - Z =  0.0 .. 14.0 mm : Shin boss + tapered truss beam + 14x14 mm ankle tenon
      - Z = 14.0 .. 22.5 mm : Ø46.0 mm stepped Knee QDD mounting neck (slips into thigh Ø58 mm bore)
    """
    L = SHIN_LENGTH  # 210.0 mm
    body_t = 14.0
    neck_h = 8.5     # Reaches through thigh's 10 mm knee ring to mate flush with carrier at +2.5 mm
    neck_od = 46.0

    # 1. Knee boss at X=0 (OD 48 mm, Z=0..14 mm)
    knee_boss = cq.Workplane("XY").circle(24.0).extrude(body_t)

    # 2. Tapered main shin strut from X=0 to X=188 mm (tapers from 34 mm down to 16 mm)
    strut_pts = [
        (0.0, -17.0),
        (188.0, -8.5),
        (188.0, 8.5),
        (0.0, 17.0),
    ]
    strut = cq.Workplane("XY").polyline(strut_pts).close().extrude(body_t)

    # 3. Stepped Knee QDD mounting neck on +Z (Z = 14.0 .. 22.5 mm, OD 46.0 mm)
    neck = (
        cq.Workplane("XY")
        .workplane(offset=body_t)
        .circle(neck_od / 2.0)
        .extrude(neck_h)
        .edges(">Z")
        .chamfer(0.6)
    )

    # 4. Ankle tenon (14 x 14 mm square cross-section from X=188 to X=210 mm, centered at Y=0, Z=0..14 mm)
    # Inserts 22 mm deep into foot_pad_tpu socket!
    tenon = (
        cq.Workplane("XY")
        .center(199.0, 0)
        .rect(22.0, 14.0)
        .extrude(body_t)
    )

    part = knee_boss.union(strut).union(neck).union(tenon)

    # 5. Knee QDD planet carrier interface on TOP of neck (Z = 22.5 mm):
    # Pilot recess Ø40.25 mm x 2.5 mm deep
    total_h = body_t + neck_h  # 22.5 mm
    pilot_cut = (
        cq.Workplane("XY")
        .workplane(offset=total_h - 2.5)
        .circle((BEARING_MAIN_SHAFT_D + 0.4) / 2.0)
        .extrude(3.0)
    )
    # Central bore Ø12.5 mm
    center_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .circle((CARRIER_CENTER_BORE + 0.5) / 2.0)
        .extrude(total_h + 2.0)
    )
    # 6x M3 counterbored bolt holes on Ø30.0 mm PCD (bolted from Z=0 into Knee QDD carrier inserts!)
    knee_pts = bolt_circle_points(CARRIER_OUTPUT_PCD, CARRIER_OUTPUT_COUNT, start_angle_deg=30.0)
    bolts_cut = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .pushPoints(knee_pts)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(total_h + 2.0)
    )
    cbore_cut = (
        cq.Workplane("XY")
        .workplane(offset=-0.5)
        .pushPoints(knee_pts)
        .circle(M3_HEAD_D / 2.0)
        .extrude(M3_HEAD_H + 0.5)
    )
    part = part.cut(pilot_cut).cut(center_cut).cut(bolts_cut).cut(cbore_cut)

    # 6. Lightweight truss windows along the shin strut (4x graduated oblong cutouts)
    shin_pockets = [
        (46.0, 24.0, 15.0),
        (82.0, 26.0, 12.0),
        (118.0, 24.0, 9.5),
        (152.0, 20.0, 7.0),
    ]
    for xc, pl, pw in shin_pockets:
        p_cut = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(xc, 0)
            .slot2D(pl, pw, angle=0.0)
            .extrude(body_t + 2.0)
        )
        part = part.cut(p_cut)

    # 7. Ankle M3 cross-bolt retaining hole at X = 198.0 mm (through Z=0..14 mm -> mates foot_pad_tpu)
    ankle_bolt = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(198.0, 0)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(body_t + 2.0)
    )
    part = part.cut(ankle_bolt)
    return part


def build_foot_pad_tpu() -> cq.Workplane:
    """Build compliant spherical TPU 95A foot pad (R = 18.0 mm, OD 36 mm).

    Print orientation: Flat ankle collar on Z=0, spherical contact dome pointing +Z (support-free!).
      - Z =  0.0 .. 22.0 mm : Reinforced cylindrical collar (OD 32 mm -> 36 mm flare)
      - Z = 22.0 .. 40.0 mm : Spherical contact dome (R = 18.0 mm centered at Z = 22.0 mm)
      - Internal square socket (14.4 x 14.4 mm, 22.5 mm deep) slips snugly onto shin_link_210mm tenon
      - Transverse M3 cross-bolt retaining hole at Z = 10.0 mm (matches shin X=198 -> 10 mm from collar)
      - Internal compliance cavity & radial tread grooves for shock absorption and floor grip.
    """
    R = FOOT_RADIUS  # 18.0 mm
    collar_h = 22.0  # Sphere center sits at Z = 22.0 mm -> matches shin end at X=210 mm!

    # 1. Single clean revolved outer profile (chamfered collar -> sloped flare -> R=18 mm dome)
    # Drawn in XZ plane (X = radius >= 0, Y_local = global Z) and revolved 360 deg around Z axis.
    # End arc at r=0.8 mm flat apex cap to avoid OCCT spherical pole tessellation singularity.
    apex_r = 0.8
    apex_z = collar_h + math.sqrt(R * R - apex_r * apex_r)
    profile = (
        cq.Workplane("XZ")
        .moveTo(0.0, 0.0)
        .lineTo(14.9, 0.0)
        .lineTo(15.5, 0.6)
        .lineTo(15.5, 14.0)
        .lineTo(R, collar_h)
        .threePointArc(
            (R * math.cos(math.radians(45.0)), collar_h + R * math.sin(math.radians(45.0))),
            (apex_r, apex_z),
        )
        .lineTo(0.0, apex_z)
        .close()
        .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    )
    part = profile

    # 2. Internal square socket for shin_link_210mm tenon (14.4 x 14.4 mm, depth 22.5 mm from Z=0)
    socket = (
        cq.Workplane("XY")
        .workplane(offset=-0.5)
        .rect(14.4, 14.4)
        .extrude(23.0)
    )
    part = part.cut(socket)

    # 3. Internal cushion/damping cavity inside dome (overlaps socket cleanly from Z=21.0 to Z=30.0)
    cushion = (
        cq.Workplane("XY")
        .workplane(offset=21.0)
        .circle(6.8)
        .extrude(9.0)
    )
    part = part.cut(cushion)

    # 4. Transverse M3 retaining bolt through-hole at Z = 10.0 mm (along Y axis)
    # Matches shin tenon: tenon runs X=188..210 (length 22 mm), bolt at X=198 (10 mm from X=188 shoulder!)
    cross_bolt = (
        cq.Workplane("XZ")
        .workplane(offset=-25.0)
        .center(0, 10.0)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(50.0)
    )
    part = part.cut(cross_bolt)

    # 5. Anti-slip traction flutes around lower dome (offset +30 deg from revolve seam!)
    for k in range(6):
        ang_rad = math.radians(k * 60.0 + 30.0)
        gx = (R + 0.6) * math.cos(ang_rad)
        gy = (R + 0.6) * math.sin(ang_rad)
        flute = (
            cq.Workplane("XY")
            .workplane(offset=collar_h - 1.0)
            .center(gx, gy)
            .circle(2.2)
            .extrude(13.0)
        )
        part = part.cut(flute)
    return part
