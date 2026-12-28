"""Parametric CadQuery generators for Chassis, Electronics Tray & Phase 1 Test Bench (3 parts).

Parts generated:
1. chassis_tube_clamp       - Split clamp for Ø16 mm CF tube -> Ab/Ad QDD actuator flange
2. electronics_battery_tray - Central deck bridging twin CF tubes (130 mm c-to-c) for
                              24V battery + Raspberry Pi 5 + Teensy 4.1 + PDB
3. phase1_test_bench_stand  - Desk-clampable single-leg Phase 1 test stand (fits desks <= 45 mm)
"""

from __future__ import annotations
import math
import cadquery as cq

from params import (
    CF_TUBE_OD,
    CF_TUBE_SPACING_Y,
    CF_TUBE_Z_OFFSET,
    HIP_SPACING_Y,
    BATTERY_BAY_L,
    BATTERY_BAY_W,
    BATTERY_BAY_H,
    PI5_HOLE_X,
    PI5_HOLE_Y,
    TEENSY41_L,
    TEENSY41_W,
    PDB_HOLE_SPACING,
    XDRIVE_HOLE_X,
    XDRIVE_HOLE_Y,
    ACTUATOR_OD,
    ACTUATOR_MOUNT_PCD,
    ACTUATOR_MOUNT_COUNT,
    M3_CLEARANCE_D,
    M3_HEAD_D,
    M3_HEAD_H,
    M3_INSERT_D,
    M3_INSERT_DEPTH,
    M25_INSERT_D,
    M25_INSERT_DEPTH,
    M8_CLEARANCE_D,
    M8_NUT_AF,
    bolt_circle_points,
)


def build_chassis_tube_clamp() -> cq.Workplane:
    """Build corner clamp mounting a Ø16 mm CF chassis tube to an Ab/Ad QDD actuator.

    Exact shared geometry:
      Ab/Ad actuator axis : (X=0, Y=0) in print XY plane (robot YZ plane)
      CF tube centerline  : (X = -25.0 mm, Y = +52.0 mm)
        (Since tube is at robot Y=65 mm, Z=52 mm and Ab/Ad is at robot Y=90 mm, Z=0 mm!)
        Center distance = sqrt(25^2 + 52^2) = 57.70 mm.

    Print orientation: Flat on Ab/Ad actuator mounting face (Z=0) with ZERO supports!
      - Z = 0 .. 10.0 mm : Ø86 mm Ab/Ad mounting flange + connecting structural web
      - Z = 0 .. 38.0 mm : Ø28 mm split clamp sleeve for Ø16 mm CF tube + twin M3 pinch ears
      - Mirror in slicer for opposite robot side (2x normal + 2x mirrored = 4 corners).
    """
    flange_t = 10.0
    clamp_h = 38.0
    act_r = ACTUATOR_OD / 2.0 + 1.5  # 43.5 mm (OD 87 mm)

    # Relative offset from Ab/Ad axis to CF tube axis
    tx = -(HIP_SPACING_Y - CF_TUBE_SPACING_Y) / 2.0  # -25.0 mm
    ty = CF_TUBE_Z_OFFSET                            # +52.0 mm
    tube_boss_r = 14.0  # OD 28 mm around 16 mm tube (6 mm radial wall)

    # 1. Ab/Ad actuator mounting flange (Z = 0 .. 10 mm)
    act_flange = cq.Workplane("XY").circle(act_r).extrude(flange_t)

    # 2. CF tube clamp sleeve (Z = 0 .. 38 mm)
    tube_boss = (
        cq.Workplane("XY")
        .center(tx, ty)
        .circle(tube_boss_r)
        .extrude(clamp_h)
    )

    # 3. Structural connecting arm in XY plane (Z = 0 .. 10 mm) tangent-like bridge between flange & boss
    arm_pts = [
        (tx - 13.5, ty),
        (-act_r * 0.96, 10.0),
        (16.0, act_r * 0.92),
        (tx + 13.5, ty),
    ]
    arm_web = cq.Workplane("XY").polyline(arm_pts).close().extrude(flange_t)

    # 4. Full-height structural gusset spine connecting tube boss down to flange edge (clears bolt heads!)
    # Runs along the line from (tx, ty) toward (0, 0), stopping at R = 42.5 mm from (0,0)
    dist = math.hypot(tx, ty)  # 57.70 mm
    ux, uy = -tx / dist, -ty / dist  # unit vector from tube toward actuator center
    # Rib center starts at tube center (tx, ty) and runs 19 mm toward actuator (reaching R = 38.7 -> stop at 15 mm -> R = 42.7!)
    rib_ang_deg = math.degrees(math.atan2(uy, ux))
    rib = (
        cq.Workplane("XY")
        .workplane(offset=flange_t)
        .rect(16.0, 12.0)
        .extrude(clamp_h - flange_t)
        .translate((7.0, 0, 0))
        .rotate((0, 0, 0), (0, 0, 1), rib_ang_deg)
        .translate((tx, ty, 0))
    )

    # 5. Split-clamp pinch ears extending upward (+Y) from tube boss at (tx, ty + 15 mm)
    pinch_ears = (
        cq.Workplane("XY")
        .center(tx, ty + tube_boss_r + 4.5)
        .rect(18.0, 14.0)
        .extrude(clamp_h)
    )

    part = act_flange.union(tube_boss).union(arm_web).union(rib).union(pinch_ears)

    # 6. CF tube bore (Ø16.15 mm through Z=0..38 mm)
    tube_bore = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(tx, ty)
        .circle((CF_TUBE_OD + 0.15) / 2.0)
        .extrude(clamp_h + 2.0)
    )
    # Split pinch slot (2.2 mm wide along X=tx from Y=ty to Y=ty+30)
    pinch_slot = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(tx, ty + 14.0)
        .rect(2.2, 28.0)
        .extrude(clamp_h + 2.0)
    )
    part = part.cut(tube_bore).cut(pinch_slot)

    # 7. 2x M3 pinch clamp bolts across the pinch ears (along X axis at Y = ty + 19.5 mm, Z = 10 & 28 mm)
    pinch_y = ty + tube_boss_r + 6.0
    pinch_pts = [(pinch_y, 10.0), (pinch_y, 28.0)]
    # -X ear: M3 clearance + counterbore; +X ear: M3 heat-set insert
    p_clear = (
        cq.Workplane("YZ")
        .workplane(offset=tx - 11.0)
        .pushPoints(pinch_pts)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(11.0)
    )
    p_cbore = (
        cq.Workplane("YZ")
        .workplane(offset=tx - 10.0)
        .pushPoints(pinch_pts)
        .circle(M3_HEAD_D / 2.0)
        .extrude(M3_HEAD_H + 1.0)
    )
    p_insert = (
        cq.Workplane("YZ")
        .workplane(offset=tx + 0.5)
        .pushPoints(pinch_pts)
        .circle(M3_INSERT_D / 2.0)
        .extrude(10.0)
    )
    part = part.cut(p_clear).cut(p_cbore).cut(p_insert)

    # 8. Ab/Ad actuator mounting interface centered at (0, 0):
    # Central Ø58.0 mm bore (clears bearing + carrier hub / backplate)
    act_bore = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .circle(29.0)
        .extrude(flange_t + 2.0)
    )
    # 6x M3 counterbored bolt holes on Ø76.5 mm PCD
    act_pts = bolt_circle_points(ACTUATOR_MOUNT_PCD, ACTUATOR_MOUNT_COUNT, start_angle_deg=0.0)
    act_bolts = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .pushPoints(act_pts)
        .circle(M3_CLEARANCE_D / 2.0)
        .extrude(flange_t + 2.0)
    )
    act_cbore = (
        cq.Workplane("XY")
        .workplane(offset=flange_t - M3_HEAD_H)
        .pushPoints(act_pts)
        .circle(M3_HEAD_D / 2.0)
        .extrude(M3_HEAD_H + 2.0)
    )
    part = part.cut(act_bore).cut(act_bolts).cut(act_cbore)

    return part


def build_electronics_battery_tray() -> cq.Workplane:
    """Build central chassis battery cradle + upper electronics deck bridging twin CF tubes.

    Mates to twin Ø16 mm CF longitudinal tubes at Y = +/- 65.0 mm (130.0 mm c-to-c).
    Fits:
      - Lower bay (Z=4..48 mm, between Y=-29..+29 mm): 6S 24V LiPo (158 x 58 x 44 mm) + Velcro slots
      - Upper deck (Z=52 mm, 200 x 154 mm):
          * Raspberry Pi 5 (58 x 49 mm M2.5 standoffs)
          * Teensy 4.1 (62 x 19 mm retention bay)
          * PDB (45 x 45 mm M3 standoffs)

    Print orientation: Upright on battery tray floor (Z=0), 45-deg structural wings -> ZERO supports!
    """
    tray_l = 200.0
    deck_w = CF_TUBE_SPACING_Y + CF_TUBE_OD + 10.0  # 130 + 16 + 10 = 156.0 mm
    tube_y = CF_TUBE_SPACING_Y / 2.0                # 65.0 mm

    bay_l = BATTERY_BAY_L  # 158.0 mm
    bay_w = BATTERY_BAY_W  # 58.0 mm
    wall_t = 3.5
    floor_t = 4.0
    deck_z = 50.0          # Top surface of upper deck (battery bay height = 46 mm clear)
    deck_t = 4.0

    # 1. Cross-section profile in YZ plane extruded along X = [-tray_l/2, +tray_l/2]
    # Wait: battery cradle spans X = [-83, +83] (166 mm), upper deck spans full 200 mm!
    # Build via clean 45-deg self-supporting cross-section:
    # Inner bottom at Y = +/- 29, Z = 0..4; Outer wall at Y = +/- 32.5 up to Z = 16;
    # 45-deg wing flare from (Y=32.5, Z=12) up to (Y=78.0, Z=50) -> slope dy/dz = 45.5/38 (actually ~50 deg?
    # Let's make flare start at Z = 4.5 mm: (32.5, 4.5) to (78.0, 50.0) -> dy = 45.5, dz = 45.5 -> EXACT 45.0 deg!)
    # Check Ab/Ad actuator clearance: Ab/Ad sits at X = +/- 145 mm (OUTSIDE the tray's X = +/- 100 mm!),
    # so the 45-deg wing inside X = [-100, +100] has ZERO interference with the front/rear Ab/Ad actuators!
    half_bay_in = bay_w / 2.0             # 29.0 mm
    half_bay_out = half_bay_in + wall_t   # 32.5 mm
    half_deck = deck_w / 2.0              # 78.0 mm

    profile_yz = [
        (-half_bay_out, 0.0),
        (half_bay_out, 0.0),
        (half_bay_out, floor_t),
        (half_deck, deck_z - deck_t),
        (half_deck, deck_z),
        (-half_deck, deck_z),
        (-half_deck, deck_z - deck_t),
        (-half_bay_out, floor_t),
    ]
    shell = (
        cq.Workplane("YZ")
        .workplane(offset=-tray_l / 2.0)
        .polyline(profile_yz)
        .close()
        .extrude(tray_l)
    )

    # Carve out the hollow interior of the 45-deg shell (battery bay + hollow wing void)
    # Leave 4.0 mm wall thickness along the 45-deg wings and 4.0 mm deck top!
    # Note: keep battery bay vertical inner walls at Y = +/- 29.0 mm (Z = 4.0 .. 46.0 mm)
    bay_cavity = (
        cq.Workplane("XY")
        .workplane(offset=floor_t)
        .rect(tray_l + 4.0, bay_w)
        .extrude(deck_z - deck_t - floor_t)
    )
    # Open triangular box-beam voids running full length along X (open at front & rear -> single watertight body!)
    tri_pos = [
        (half_bay_out + 2.0, floor_t + 6.0),
        (half_deck - 10.0, deck_z - deck_t - 4.0),
        (half_bay_out + 2.0, deck_z - deck_t - 4.0),
    ]
    tri_neg = [(-y, z) for (y, z) in tri_pos]
    void_pos = (
        cq.Workplane("YZ")
        .workplane(offset=-tray_l / 2.0 - 2.0)
        .polyline(tri_pos)
        .close()
        .extrude(tray_l + 4.0)
    )
    void_neg = (
        cq.Workplane("YZ")
        .workplane(offset=-tray_l / 2.0 - 2.0)
        .polyline(tri_neg)
        .close()
        .extrude(tray_l + 4.0)
    )
    part = shell.cut(bay_cavity).cut(void_pos).cut(void_neg)

    # 2. Twin CF tube semi-cylindrical clamping saddles along the top outer edges (Y = +/- 65.0 mm)
    # Tube centerline sits at Z = deck_z + CF_TUBE_OD/2 - 4.0 = 54.0 mm (4 mm nested into deck top!)
    # Wait: let's nest the CF tubes cleanly in saddle cradles on the TOP edge of the tray at Y = +/- 65 mm,
    # Z_tube = deck_z + 2.0 = 52.0 mm (so tube bottom is at Z=44, recessed 6 mm into thickened outer rail!)
    rail_pos = (
        cq.Workplane("XY")
        .workplane(offset=deck_z)
        .center(0, tube_y)
        .rect(tray_l, 26.0)
        .extrude(6.0)
    )
    rail_neg = (
        cq.Workplane("XY")
        .workplane(offset=deck_z)
        .center(0, -tube_y)
        .rect(tray_l, 26.0)
        .extrude(6.0)
    )
    part = part.union(rail_pos).union(rail_neg)

    # Cut Ø16.2 mm CF tube channels along X at (Y = +/- 65.0 mm, Z = deck_z + 4.0 mm)
    tube_z = deck_z + 4.0
    for ty in (tube_y, -tube_y):
        t_cut = (
            cq.Workplane("YZ")
            .workplane(offset=-tray_l / 2.0 - 2.0)
            .center(ty, tube_z)
            .circle((CF_TUBE_OD + 0.2) / 2.0)
            .extrude(tray_l + 4.0)
        )
        part = part.cut(t_cut)

    # Zip-tie / M3 strap-clamp holes flanking each CF tube at X = -80, 0, +80 mm
    tube_tie_pts = []
    for x_pos in (-80.0, 0.0, 80.0):
        for ty in (tube_y, -tube_y):
            tube_tie_pts.append((x_pos, ty - 10.5))
            tube_tie_pts.append((x_pos, ty + 10.5))
    part = (
        part.faces(">Z")
        .workplane()
        .pushPoints(tube_tie_pts)
        .hole(M3_INSERT_D, 8.0)
    )

    # 3. Upper Electronics Deck Mounts (at Z = deck_z = 50.0 mm, inside Y = -50 .. +50 mm):
    # (a) Raspberry Pi 5 standoffs (centered at X = -42 mm, Y = 0, exact 58 x 49 mm hole pattern)
    pi_cx, pi_cy = -42.0, 0.0
    pi_pts = [
        (pi_cx - PI5_HOLE_X / 2.0, pi_cy - PI5_HOLE_Y / 2.0),
        (pi_cx + PI5_HOLE_X / 2.0, pi_cy - PI5_HOLE_Y / 2.0),
        (pi_cx - PI5_HOLE_X / 2.0, pi_cy + PI5_HOLE_Y / 2.0),
        (pi_cx + PI5_HOLE_X / 2.0, pi_cy + PI5_HOLE_Y / 2.0),
    ]
    pi_bosses = (
        cq.Workplane("XY")
        .workplane(offset=deck_z)
        .pushPoints(pi_pts)
        .circle(4.0)
        .extrude(5.0)
    )
    part = part.union(pi_bosses)
    pi_holes = (
        cq.Workplane("XY")
        .workplane(offset=deck_z + 5.0 - M25_INSERT_DEPTH)
        .pushPoints(pi_pts)
        .circle(M25_INSERT_D / 2.0)
        .extrude(M25_INSERT_DEPTH + 1.0)
    )
    part = part.cut(pi_holes)

    # (b) PDB standoffs (centered at X = +48 mm, Y = +20 mm, 45 x 45 mm M3 pattern)
    pdb_cx, pdb_cy = 48.0, 20.0
    pdb_pts = [
        (pdb_cx - PDB_HOLE_SPACING / 2.0, pdb_cy - PDB_HOLE_SPACING / 2.0),
        (pdb_cx + PDB_HOLE_SPACING / 2.0, pdb_cy - PDB_HOLE_SPACING / 2.0),
        (pdb_cx - PDB_HOLE_SPACING / 2.0, pdb_cy + PDB_HOLE_SPACING / 2.0),
        (pdb_cx + PDB_HOLE_SPACING / 2.0, pdb_cy + PDB_HOLE_SPACING / 2.0),
    ]
    pdb_bosses = (
        cq.Workplane("XY")
        .workplane(offset=deck_z)
        .pushPoints(pdb_pts)
        .circle(4.4)
        .extrude(5.0)
    )
    part = part.union(pdb_bosses)
    pdb_holes = (
        cq.Workplane("XY")
        .workplane(offset=deck_z + 5.0 - M3_INSERT_DEPTH)
        .pushPoints(pdb_pts)
        .circle(M3_INSERT_D / 2.0)
        .extrude(M3_INSERT_DEPTH + 1.0)
    )
    part = part.cut(pdb_holes)

    # (c) Teensy 4.1 cradle rails (centered at X = +48 mm, Y = -26 mm, 62 x 19 mm bay)
    t_cx, t_cy = 48.0, -26.0
    teensy_rail_1 = (
        cq.Workplane("XY")
        .workplane(offset=deck_z)
        .center(t_cx, t_cy - TEENSY41_W / 2.0 - 1.5)
        .rect(TEENSY41_L + 4.0, 2.5)
        .extrude(4.5)
    )
    teensy_rail_2 = (
        cq.Workplane("XY")
        .workplane(offset=deck_z)
        .center(t_cx, t_cy + TEENSY41_W / 2.0 + 1.5)
        .rect(TEENSY41_L + 4.0, 2.5)
        .extrude(4.5)
    )
    part = part.union(teensy_rail_1).union(teensy_rail_2)

    # 4. Battery Velcro strap slots (3x pairs along X = -55, 0, +55 mm in battery bay floor + deck)
    for sx in (-55.0, 0.0, 55.0):
        # Floor cooling/strap slot
        fl_slot = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .center(sx, 0)
            .rect(22.0, 36.0)
            .extrude(floor_t + 2.0)
        )
        # Side strap pass-through slots in the upper deck flanking the battery bay
        for sy in (-32.0, 32.0):
            dk_slot = (
                cq.Workplane("XY")
                .workplane(offset=deck_z - deck_t - 2.0)
                .center(sx, sy)
                .rect(22.0, 5.0)
                .extrude(deck_t + 4.0)
            )
            part = part.cut(dk_slot)
        part = part.cut(fl_slot)

    # 5. Main 24V power cable pass-through slot from battery bay up to PDB (at X = +12 mm, Y = 0)
    pwr_slot = (
        cq.Workplane("XY")
        .workplane(offset=deck_z - deck_t - 2.0)
        .center(12.0, 0.0)
        .slot2D(26.0, 12.0, angle=90.0)
        .extrude(deck_t + 4.0)
    )
    part = part.cut(pwr_slot)

    # 6. Low battery end-retainer lips at X = +/- (tray_l/2 - 3) inside battery floor
    for ex in (-tray_l / 2.0 + 3.0, tray_l / 2.0 - 3.0):
        lip = (
            cq.Workplane("XY")
            .workplane(offset=floor_t)
            .center(ex, 0)
            .rect(5.0, bay_w - 4.0)
            .extrude(7.0)
        )
        part = part.union(lip)

    return part


def build_phase1_test_bench_stand() -> cq.Workplane:
    """Build desk-clampable single-leg Phase 1 test bench stand.

    Allows clamping ONE full 3-DOF QDD leg (Ab/Ad + Hip Pitch + Knee + Thigh + Shin + TPU Foot)
    to any workbench/desk up to 45 mm thick so the leg hangs freely over the desk edge!

    Print orientation: Flat on its side (Z = 0 .. 92.0 mm width along desk edge) -> 100% support-free
    with continuous layer lines along the cantilever bending plane!
      - X = -70 .. 0 mm   : Heavy C-clamp desk saddle (46 mm throat, 2x M8 clamp bolts + 2x M6 desk holes)
      - X = 0 .. +62 mm   : Cantilevered Ab/Ad actuator tower (axis at X=+62, Y=+102, Z=46 mm)
      - Front face (X=+62): Exact Ø86 mm QDD flange, Ø58 mm center bore, 6x M3 heat-set inserts on Ø76.5 PCD
      - Top bench deck    : 4x M3 insert holes (55 x 50 mm) for benchtop MKS XDrive Mini / Teensy + tie slots.
    """
    W = 92.0           # Width along desk edge (Z = 0 .. 92 mm)
    zc = W / 2.0       # Center Z = 46.0 mm
    jaw_t = 14.0       # Thick 14 mm C-clamp jaws
    throat_h = 46.0    # Fits desks up to 45 mm thick
    throat_d = 56.0    # 56 mm grip depth onto desk
    act_x = 62.0       # Actuator mounting face X (+62 mm past desk edge)
    act_y = 102.0      # Actuator center height Y (+102 mm above desk surface)
    flange_t = 12.0    # Thick 12 mm vertical QDD mounting plate
    act_r = ACTUATOR_OD / 2.0 + 2.0  # 44.0 mm (OD 88 mm)

    # 1. C-clamp main body + cantilevered horizontal arm in XY plane, extruded Z = 0 .. W
    c_profile = [
        (-throat_d - jaw_t, -throat_h - jaw_t),  # Bottom-rear (-70, -60)
        (-10.0, -throat_h - jaw_t),              # Bottom-front of lower jaw (-10, -60)
        (-10.0, -throat_h),                      # Inner top of lower jaw (-10, -46)
        (-throat_d, -throat_h),                  # Inner rear-bottom (-56, -46)
        (-throat_d, 0.0),                        # Inner rear-top (-56, 0)
        (0.0, 0.0),                              # Desk front corner (0, 0)
        (act_x, 0.0),                            # Cantilever underside to front face (62, 0)
        (act_x, jaw_t),                          # Front plate lower edge (62, 14)
        (-throat_d - jaw_t, jaw_t),              # Top-rear of desk deck (-70, 14)
    ]
    base_c = cq.Workplane("XY").polyline(c_profile).close().extrude(W)

    # 2. Vertical Ab/Ad actuator mounting tower at X = act_x - flange_t .. act_x (50 .. 62 mm)
    # Rectangular column from Y = 0 to Y = act_y + 10, blended with circular Ø88 mm boss centered at (Y=act_y, Z=zc)
    tower_rect = (
        cq.Workplane("YZ")
        .workplane(offset=act_x - flange_t)
        .center(act_y / 2.0, zc)
        .rect(act_y, W)
        .extrude(flange_t)
    )
    # Note: in CadQuery YZ workplane, local X = global Y, local Y = global Z!
    tower_disk = (
        cq.Workplane("YZ")
        .workplane(offset=act_x - flange_t)
        .center(act_y, zc)
        .circle(act_r)
        .extrude(flange_t)
    )

    # 3. Heavy twin side triangular gussets (11 mm thick at Z = 0..11 and Z = W-11..W)
    # Tie the top of the actuator tower straight back to the rear of the desk clamp!
    gusset_pts = [
        (-throat_d - jaw_t + 2.0, jaw_t - 0.5),
        (act_x - flange_t + 0.5, jaw_t - 0.5),
        (act_x - flange_t + 0.5, act_y + 20.0),
        (act_x - flange_t - 10.0, act_y + 20.0),
    ]
    gusset_bot = cq.Workplane("XY").polyline(gusset_pts).close().extrude(11.0)
    gusset_top = (
        cq.Workplane("XY")
        .workplane(offset=W - 11.0)
        .polyline(gusset_pts)
        .close()
        .extrude(11.0)
    )

    part = base_c.union(tower_rect).union(tower_disk).union(gusset_bot).union(gusset_top)

    # 4. Ab/Ad actuator mounting interface on front face (X = act_x, centered at Y=act_y, Z=zc):
    # Central Ø58.0 mm clear bore
    act_bore = (
        cq.Workplane("YZ")
        .workplane(offset=act_x - flange_t - 1.0)
        .center(act_y, zc)
        .circle(29.0)
        .extrude(flange_t + 2.0)
    )
    # 6x M3 heat-set insert holes on Ø76.5 mm PCD (drilled into front face X = act_x, depth 9 mm)
    act_pts = [
        (act_y + py, zc + pz)
        for (py, pz) in bolt_circle_points(ACTUATOR_MOUNT_PCD, ACTUATOR_MOUNT_COUNT, start_angle_deg=0.0)
    ]
    act_inserts = (
        cq.Workplane("YZ")
        .workplane(offset=act_x - M3_INSERT_DEPTH - 2.0)
        .pushPoints(act_pts)
        .circle(M3_INSERT_D / 2.0)
        .extrude(M3_INSERT_DEPTH + 3.0)
    )
    part = part.cut(act_bore).cut(act_inserts)

    # 5. Lower jaw: 2x M8 desk-clamping screw holes + hex nut pockets (at X = -32 mm, Z = 22 & 70 mm)
    # In XZ workplane: local X = global X, local Y = global Z, normal = -Y
    m8_pts = [(-32.0, 22.0), (-32.0, W - 22.0)]
    m8_holes = (
        cq.Workplane("XZ")
        .workplane(offset=throat_h - 1.0)  # global Y = -(throat_h - 1) = -45 mm, extrude +Y_local_normal (-Y global)
        .pushPoints(m8_pts)
        .circle(M8_CLEARANCE_D / 2.0)
        .extrude(jaw_t + 3.0)
    )
    # Recessed M8 hex nut pocket on top surface of lower jaw (Y = -46 .. -52 mm)
    # Hex circumradius = AF / sqrt(3)
    hex_d = M8_NUT_AF / math.cos(math.radians(30.0))
    m8_nuts = (
        cq.Workplane("XZ")
        .workplane(offset=throat_h - 0.5)
        .pushPoints(m8_pts)
        .polygon(6, hex_d)
        .extrude(6.5)
    )
    part = part.cut(m8_holes).cut(m8_nuts)

    # 6. Upper desk deck: 2x M6 permanent bench bolt-down holes (X = -32 mm, Z = 22 & 70 mm)
    m6_holes = (
        cq.Workplane("XZ")
        .workplane(offset=-jaw_t - 1.0)
        .pushPoints(m8_pts)
        .circle(6.4 / 2.0)
        .extrude(jaw_t + 2.0)
    )
    part = part.cut(m6_holes)

    # 7. Benchtop electronics mounting inserts on upper deck (X = -20..+35, Z = 21..71 mm)
    # 4x M3 heat-set insert holes matching MKS XDrive Mini (55 x 50 mm pattern!)
    xd_cx = 10.0
    xd_pts = [
        (xd_cx - XDRIVE_HOLE_X / 2.0, zc - XDRIVE_HOLE_Y / 2.0),
        (xd_cx + XDRIVE_HOLE_X / 2.0, zc - XDRIVE_HOLE_Y / 2.0),
        (xd_cx - XDRIVE_HOLE_X / 2.0, zc + XDRIVE_HOLE_Y / 2.0),
        (xd_cx + XDRIVE_HOLE_X / 2.0, zc + XDRIVE_HOLE_Y / 2.0),
    ]
    xd_inserts = (
        cq.Workplane("XZ")
        .workplane(offset=-jaw_t - 0.5)
        .pushPoints(xd_pts)
        .circle(M3_INSERT_D / 2.0)
        .extrude(M3_INSERT_DEPTH + 1.0)
    )
    part = part.cut(xd_inserts)

    # 8. Weight-reduction circular cutout in the side gussets (safe margin away from edges)
    # Centered at (X = 18, Y = 46 mm), Ø26 mm through both gussets
    gusset_light = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(22.0, 44.0)
        .circle(13.0)
        .extrude(W + 2.0)
    )
    part = part.cut(gusset_light)

    return part
