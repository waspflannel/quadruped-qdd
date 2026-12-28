"""Parametric CadQuery generators for the 9:1 Planetary QDD Actuator (5 parts).

Parts generated:
1. qdd_sun_gear         - 12T involute sun gear with 5008 BLDC rotor flange
2. qdd_planet_gear      - 42T involute planet gear with dual 688-2RS bearing bore
3. qdd_ring_housing     - 96T internal ring gear housing (OD 84 x 42 mm) + 6808-2RS seat
4. qdd_planet_carrier   - 3-planet carrier with 6808-2RS journal & 6x M3 output hub
5. qdd_motor_backplate  - 5008 BLDC rear plate + MKS XDrive Mini mounting bosses
"""

from __future__ import annotations
import math
import cadquery as cq

from params import (
    GEAR_MODULE,
    GEAR_PRESSURE_ANGLE,
    Z_SUN,
    Z_PLANET,
    Z_RING,
    N_PLANETS,
    X_SUN,
    X_PLANET,
    X_RING,
    PRINT_BACKLASH,
    PLANET_ORBIT_R,
    GEAR_FACE_WIDTH,
    RING_GEAR_WIDTH,
    BEARING_MAIN_SEAT_OD,
    BEARING_MAIN_SHAFT_D,
    BEARING_MAIN_W,
    BEARING_PLANET_SEAT_OD,
    BEARING_PLANET_PIN_D,
    MOTOR_CAVITY_D,
    MOTOR_MOUNT_PCD_INNER,
    MOTOR_MOUNT_PCD_OUTER,
    MOTOR_ROTOR_PCD,
    MOTOR_ROTOR_PCD_ALT,
    XDRIVE_HOLE_X,
    XDRIVE_HOLE_Y,
    ACTUATOR_OD,
    ACTUATOR_HOUSING_H,
    ACTUATOR_BACKPLATE_H,
    ACTUATOR_MOUNT_PCD,
    ACTUATOR_MOUNT_COUNT,
    CARRIER_WEB_T,
    CARRIER_WEB_OD,
    CARRIER_HUB_PROTRUSION,
    CARRIER_OUTPUT_PCD,
    CARRIER_OUTPUT_COUNT,
    CARRIER_CENTER_BORE,
    M3_CLEARANCE_D,
    M3_HEAD_D,
    M3_HEAD_H,
    M3_INSERT_D,
    M3_INSERT_DEPTH,
    bolt_circle_points,
)
from gears import make_external_gear_solid, make_internal_gear_cutout_solid


def build_qdd_sun_gear() -> cq.Workplane:
    """Build 12T sun gear with integral 5008 BLDC rotor bell mounting flange.

    Prints flat on flange bottom (Z=0) with zero supports.
    Flange: Z = 0 .. 2.5 mm (OD 28 mm, 4x M3 mounting holes on 19 mm & 16 mm PCD)
    Gear teeth: Z = 2.5 .. 12.5 mm (10.0 mm face width, Z=12, m=0.7, x=+0.15)
    """
    flange_h = 2.5
    flange_od = 28.0
    pilot_bore = 5.2  # Clears 5008 rotor center shaft / alignment boss

    # Base mounting flange
    flange = cq.Workplane("XY").circle(flange_od / 2.0).extrude(flange_h)

    # Small strengthening shoulder under gear root
    shoulder = (
        cq.Workplane("XY")
        .workplane(offset=flange_h)
        .circle(6.2)
        .extrude(0.6)
    )

    # 12T involute gear body
    gear = (
        make_external_gear_solid(
            z=Z_SUN,
            module=GEAR_MODULE,
            thickness=GEAR_FACE_WIDTH + 0.5,
            pressure_angle_deg=GEAR_PRESSURE_ANGLE,
            profile_shift=X_SUN,
            backlash_tooth=PRINT_BACKLASH / 2.0,
            addendum_coeff=0.88,
            flank_steps=8,
        )
        .translate((0, 0, flange_h - 0.5))
    )

    part = flange.union(shoulder).union(gear)

    # Central alignment bore through entire sun gear
    part = part.faces("<Z").workplane().hole(pilot_bore)

    # 4x M3 rotor bell mounting holes on primary 19 mm PCD (at 0, 90, 180, 270 deg)
    pts_19 = bolt_circle_points(MOTOR_ROTOR_PCD, 4, start_angle_deg=0.0)
    part = (
        part.faces("<Z")
        .workplane()
        .pushPoints(pts_19)
        .hole(M3_CLEARANCE_D, flange_h + 1.0)
    )

    # 4x alternate M3 holes on 16 mm PCD rotated 45 deg for 5008 rotor variants
    pts_16 = bolt_circle_points(MOTOR_ROTOR_PCD_ALT, 4, start_angle_deg=45.0)
    part = (
        part.faces("<Z")
        .workplane()
        .pushPoints(pts_16)
        .hole(M3_CLEARANCE_D, flange_h + 1.0)
    )

    # Slight top chamfer on gear OD for easy planet engagement (built via frustum cut)
    tip_r = GEAR_MODULE * Z_SUN / 2.0 + GEAR_MODULE * (0.88 + X_SUN)
    part = (
        part.faces(">Z")
        .workplane()
        .circle(pilot_bore / 2.0 + 0.6)
        .cutBlind(-0.6)
    )
    # Outer edge chamfer on flange bottom
    part = part.edges("<Z").chamfer(0.4)
    return part


def build_qdd_planet_gear() -> cq.Workplane:
    """Build 42T involute planet gear with dual 688-2RS (8x16x5 mm) bearing seat.

    Face width = 10.0 mm (fits two stacked 688-2RS bearings = 10.0 mm).
    Prints flat on Z=0 with zero supports.
    """
    gear = make_external_gear_solid(
        z=Z_PLANET,
        module=GEAR_MODULE,
        thickness=GEAR_FACE_WIDTH,
        pressure_angle_deg=GEAR_PRESSURE_ANGLE,
        profile_shift=X_PLANET,
        backlash_tooth=PRINT_BACKLASH / 2.0,
        addendum_coeff=0.90,
        flank_steps=7,
    )

    # Dual 688-2RS bearing press-fit bore (OD 16.0 -> 16.15 mm)
    part = gear.faces(">Z").workplane().hole(BEARING_PLANET_SEAT_OD)

    # 6x weight-reduction / grease-relief holes on Ø22 mm PCD
    relief_pts = bolt_circle_points(22.0, 6, start_angle_deg=0.0)
    part = (
        part.faces(">Z")
        .workplane()
        .pushPoints(relief_pts)
        .hole(3.0)
    )

    # Chamfer inner bearing bore edges for smooth 688-2RS press-in
    lead_cut_top = (
        cq.Workplane("XY")
        .workplane(offset=GEAR_FACE_WIDTH)
        .circle(BEARING_PLANET_SEAT_OD / 2.0 + 0.45)
        .workplane(offset=-0.45)
        .circle(BEARING_PLANET_SEAT_OD / 2.0)
        .loft()
    )
    lead_cut_bot = (
        cq.Workplane("XY")
        .circle(BEARING_PLANET_SEAT_OD / 2.0 + 0.45)
        .workplane(offset=0.45)
        .circle(BEARING_PLANET_SEAT_OD / 2.0)
        .loft()
    )
    part = part.cut(lead_cut_top).cut(lead_cut_bot)
    return part


def build_qdd_ring_housing() -> cq.Workplane:
    """Build 96T internal ring gear housing (OD 84.0 x H 42.0 mm) with 6808-2RS seat.

    Axial stackup (Z=0 is rear motor-backplate mating face, Z=42.0 is front output face):
      Z =  0.0 ..  1.5 mm : Backplate alignment spigot recess (Ø64.0 mm)
      Z =  0.0 .. 21.0 mm : 5008 BLDC motor cavity (Ø61.6 mm bore) + bottom phase-wire slot
      Z = 21.0 .. 32.0 mm : Internal 96T involute ring gear (pitch Ø67.2 mm, 11.0 mm wide)
      Z = 32.0 .. 35.0 mm : Planet carrier web clearance chamber (Ø50.5 mm) + outer race shelf (Ø48.6 mm)
      Z = 35.0 .. 42.0 mm : 6808-2RS main output bearing press-fit seat (Ø52.15 mm x 7.0 mm)

    Fasteners:
      - 6x M3 heat-set insert bosses on Ø76.5 mm PCD on REAR face (backplate bolts)
      - 6x M3 heat-set insert bosses on Ø76.5 mm PCD on FRONT face (bracket/chassis bolts)
      - 3x M3 bearing-retainer screw bosses on Ø57.5 mm PCD on FRONT face (retain 6808 outer race)
    """
    H = ACTUATOR_HOUSING_H  # 42.0 mm
    R_out = ACTUATOR_OD / 2.0  # 42.0 mm

    # Main cylindrical outer body
    housing = cq.Workplane("XY").circle(R_out).extrude(H)

    # Slight ergonomic chamfer on front and rear outer edges
    housing = housing.edges("<Z or >Z").chamfer(1.0)

    # 1. Through-bore Ø48.6 mm (forms the inner retaining shelf for 6808-2RS outer race at Z=35.0)
    housing = housing.faces(">Z").workplane().hole(48.6)

    # 2. Motor cavity from rear face Z=0 to Z=21.0 mm (Ø61.6 mm)
    motor_cav = cq.Workplane("XY").circle(MOTOR_CAVITY_D / 2.0).extrude(21.0)
    # Tapered transition from Ø61.6 to Ø65.5 at Z=20.0..21.2 for overhang-free printing
    motor_trans = (
        cq.Workplane("XY")
        .workplane(offset=20.0)
        .circle(MOTOR_CAVITY_D / 2.0)
        .workplane(offset=1.2)
        .circle(32.5)
        .loft()
    )
    # Backplate centering spigot recess at Z=0..1.6 mm (Ø65.0 mm)
    spigot_rec = cq.Workplane("XY").circle(32.5).extrude(1.6)
    housing = housing.cut(motor_cav).cut(motor_trans).cut(spigot_rec)

    # 3. Internal 96T involute ring gear cavity from Z=21.0 to Z=32.0 mm (11.0 mm wide)
    ring_cut = make_internal_gear_cutout_solid(
        z=Z_RING,
        module=GEAR_MODULE,
        thickness=RING_GEAR_WIDTH,
        z_offset=21.0,
        pressure_angle_deg=GEAR_PRESSURE_ANGLE,
        profile_shift=X_RING,
        backlash_space=PRINT_BACKLASH / 2.0,
        addendum_coeff=0.90,
        flank_steps=5,
    )
    housing = housing.cut(ring_cut)

    # 4. Printable 45-deg roof taper above ring gear (Z=32.0 to Z=35.0 mm) stepping from Ø65.0 to Ø48.6
    # Wait: (65.0 - 48.6)/2 = 8.2 mm radial step over 3.0 mm -> let's start taper from Z=32.0 to Z=35.0
    # and keep Ø50.0 clearance right above planet tips (carrier web is Ø47.4 mm so Ø48.6 clears carrier!)
    carrier_chamfer = (
        cq.Workplane("XY")
        .workplane(offset=32.0)
        .circle(32.5)
        .workplane(offset=3.0)
        .circle(24.3)
        .loft()
    )
    housing = housing.cut(carrier_chamfer)

    # 5. Front 6808-2RS bearing press-fit seat from Z=35.0 to Z=42.0 mm (depth = 7.0 mm)
    bearing_seat = (
        cq.Workplane("XY")
        .workplane(offset=H - BEARING_MAIN_W)
        .circle(BEARING_MAIN_SEAT_OD / 2.0)
        .extrude(BEARING_MAIN_W + 0.5)
    )
    # Lead-in chamfer at front edge of bearing bore
    bearing_lead = (
        cq.Workplane("XY")
        .workplane(offset=H)
        .circle(BEARING_MAIN_SEAT_OD / 2.0 + 0.6)
        .workplane(offset=-0.6)
        .circle(BEARING_MAIN_SEAT_OD / 2.0)
        .loft()
    )
    housing = housing.cut(bearing_seat).cut(bearing_lead)

    # 6. Perimeter 6x M3 heat-set insert holes on Ø76.5 mm PCD (FRONT and REAR faces)
    mount_pts = bolt_circle_points(ACTUATOR_MOUNT_PCD, ACTUATOR_MOUNT_COUNT, start_angle_deg=0.0)
    # Front face M3 heat-set inserts (for bolting actuator to chassis/brackets)
    housing = (
        housing.faces(">Z")
        .workplane()
        .pushPoints(mount_pts)
        .hole(M3_INSERT_D, M3_INSERT_DEPTH + 1.0)
    )
    # Rear face M3 heat-set inserts (for bolting motor backplate)
    housing = (
        housing.faces("<Z")
        .workplane()
        .pushPoints(mount_pts)
        .hole(M3_INSERT_D, M3_INSERT_DEPTH + 1.0)
    )

    # 7. 3x M3 bearing-retention washer screws on Ø58.5 mm PCD on front face
    ret_pts = bolt_circle_points(58.5, 3, start_angle_deg=30.0)
    housing = (
        housing.faces(">Z")
        .workplane()
        .pushPoints(ret_pts)
        .hole(M3_INSERT_D, 6.0)
    )

    # 8. Motor phase-wire exit slot at bottom (-Y) near rear face (Z=0..8.5 mm, width 12 mm)
    wire_slot = (
        cq.Workplane("XY")
        .center(0, -R_out + 6.0)
        .rect(12.0, 20.0)
        .extrude(8.5)
    )
    housing = housing.cut(wire_slot)

    # 9. 4x radial cooling slots in motor zone (Z=6..15 mm) aligned away from bolt holes
    for ang_deg in (30.0, 150.0, 210.0, 330.0):
        slot = (
            cq.Workplane("XY")
            .workplane(offset=6.0)
            .rect(24.0, 7.0)
            .extrude(8.0)
            .translate((32.0, 0, 0))
            .rotate((0, 0, 0), (0, 0, 1), ang_deg)
        )
        housing = housing.cut(slot)

    return housing


def build_qdd_planet_carrier() -> cq.Workplane:
    """Build 3-planet carrier with 6808-2RS journal and 6x M3 output mounting hub.

    Prints flat on the output face (flipped so output face is at Z=0, posts point +Z)
    with ZERO supports!
    Geometry (in print orientation, output face at Z=0):
      Z =  0.0 ..  9.5 mm : Main output hub Ø39.85 mm (2.5 mm proud + 7.0 mm 6808-2RS journal)
      Z =  9.5 .. 12.9 mm : Carrier structural web Ø47.4 mm (seats against 6808-2RS inner race)
      Z = 12.9 .. 23.1 mm : 3x planet posts at R=18.90 mm (Ø7.88 mm for dual 688-2RS bearings)
                            Each post has a coaxial M3 through-hole for an M3x20 steel reinforcement bolt!
    """
    hub_h = CARRIER_HUB_PROTRUSION + BEARING_MAIN_W  # 2.5 + 7.0 = 9.5 mm
    web_z0 = hub_h
    web_z1 = web_z0 + CARRIER_WEB_T  # 12.9 mm
    post_h = GEAR_FACE_WIDTH + 0.2   # 10.2 mm (clears 10.0 mm dual 688-2RS stack)

    # 1. Main output hub / 6808-2RS inner race journal
    hub = cq.Workplane("XY").circle(BEARING_MAIN_SHAFT_D / 2.0).extrude(hub_h)

    # 2. Carrier structural web plate (seats cleanly against 6808-2RS inner race)
    web = (
        cq.Workplane("XY")
        .workplane(offset=web_z0)
        .circle(CARRIER_WEB_OD / 2.0)
        .extrude(CARRIER_WEB_T)
    )

    # 3. 3x planet bearing posts at exact orbit radius R = 18.90 mm (120 deg apart)
    planet_pts = bolt_circle_points(2.0 * PLANET_ORBIT_R, N_PLANETS, start_angle_deg=0.0)

    # Small thrust washer bosses (0.35 mm high, Ø9.0 mm) so planet inner races clear carrier web
    # Radius 4.5 mm -> 18.9 + 4.5 = 23.4 mm < 23.7 mm (avoids exact tangency with web OD)
    thrust_bosses = (
        cq.Workplane("XY")
        .workplane(offset=web_z1)
        .pushPoints(planet_pts)
        .circle(4.5)
        .extrude(0.35)
    )

    posts = (
        cq.Workplane("XY")
        .workplane(offset=web_z1)
        .pushPoints(planet_pts)
        .circle(BEARING_PLANET_PIN_D / 2.0)
        .extrude(post_h + 0.35)
    )

    part = hub.union(web).union(thrust_bosses).union(posts)

    # 4. Central pass-through bore (Ø12.0 mm)
    part = part.faces("<Z").workplane().hole(CARRIER_CENTER_BORE)

    # 5. 6x M3 heat-set insert holes on Ø30.0 mm PCD on output face (Z=0)
    # Offset by 30 deg from planet posts so inserts sit cleanly between post roots!
    out_pts = bolt_circle_points(CARRIER_OUTPUT_PCD, CARRIER_OUTPUT_COUNT, start_angle_deg=30.0)
    part = (
        part.faces("<Z")
        .workplane()
        .pushPoints(out_pts)
        .hole(M3_INSERT_D, M3_INSERT_DEPTH + 1.5)
    )

    # 6. Coaxial M3 steel bolt reinforcement holes through all 3 planet posts + rear M3 nut/head counterbore
    part = (
        part.faces(">Z")
        .workplane()
        .pushPoints(planet_pts)
        .hole(M3_CLEARANCE_D)
    )
    # Counterbore for M3 insert/bolt head on output face side under the posts
    # (note: posts are at R=18.9, outside hub R=19.9 -> still inside hub R=19.925,
    # wait: 18.9 + 1.675 = 20.575 > 19.925! So drill from >Z through web only, depth = post_h + CARRIER_WEB_T)
    # Let's rebuild cleanly: only drill planet post coaxial M3 heat-set insert hole from >Z down to Z = web_z0 + 0.5!
    part = hub.union(web).union(thrust_bosses).union(posts)
    part = part.faces("<Z").workplane().hole(CARRIER_CENTER_BORE)
    part = (
        part.faces("<Z")
        .workplane()
        .pushPoints(out_pts)
        .hole(M3_INSERT_D, M3_INSERT_DEPTH + 1.5)
    )
    # Coaxial M3 core screw hole (Ø2.9 mm self-tapping / M3x12 reinforcement pin) inside each planet post
    part = (
        part.faces(">Z")
        .workplane()
        .pushPoints(planet_pts)
        .hole(2.9, post_h + CARRIER_WEB_T - 0.5)
    )

    # Small lead-in chamfer on top of planet posts and bottom of output hub
    part = part.edges("<Z").chamfer(0.5)
    part = part.edges(">Z").chamfer(0.4)
    return part


def build_qdd_motor_backplate() -> cq.Workplane:
    """Build 5008 BLDC rear mounting plate + MKS XDrive Mini mounting bosses.

    Prints flat on rear face (Z=0) with zero supports!
    Z = 0.0 .. 4.5 mm : Main circular plate OD 84.0 mm (with 1.5 mm recessed motor pocket on front)
    Z = 4.5 .. 6.0 mm : Centering spigot ring (OD 64.6 mm, ID 60.0 mm) piloting into ring housing
    MKS XDrive Mini (63 x 58 mm, 55 x 50 mm hole pattern): 4x M3 heat-set inserts on rear face
    5008 BLDC stator mount: 4x M3 counterbored holes on Ø25 mm AND Ø30 mm PCD + Ø16 mm encoder window.
    """
    H = ACTUATOR_BACKPLATE_H  # 4.5 mm
    R_out = ACTUATOR_OD / 2.0  # 42.0 mm

    # Main plate
    plate = cq.Workplane("XY").circle(R_out).extrude(H)

    # Centering spigot ring piloting into rear of ring housing (Z = 4.5 .. 6.0 mm)
    spigot = (
        cq.Workplane("XY")
        .workplane(offset=H)
        .circle(32.25)
        .circle(29.5)
        .extrude(1.4)
    )

    # 4x MKS XDrive Mini rear standoff bosses (flush/slightly raised 1.5 mm on rear? Keep Z=0 flat for
    # support-free printing by placing M3 heat-set inserts flush on the Z=0 face and slightly thickened
    # boss pads on the inner face where motor clears!)
    xd_pts = [
        (XDRIVE_HOLE_X / 2.0, XDRIVE_HOLE_Y / 2.0),
        (-XDRIVE_HOLE_X / 2.0, XDRIVE_HOLE_Y / 2.0),
        (XDRIVE_HOLE_X / 2.0, -XDRIVE_HOLE_Y / 2.0),
        (-XDRIVE_HOLE_X / 2.0, -XDRIVE_HOLE_Y / 2.0),
    ]
    # Note: sqrt((55/2)^2 + (50/2)^2) = 37.17 mm -> safely outside motor OD/2 (29 mm) and inside OD/2 (42 mm)!
    # Add local boss thickening on +Z side (Z=4.5..6.5 mm) where it sits in the housing margin
    xd_bosses = (
        cq.Workplane("XY")
        .workplane(offset=H)
        .pushPoints(xd_pts)
        .circle(4.4)
        .extrude(1.5)
    )
    # Wait: check if xd_pts (R=37.17 mm) interferes with housing wall at R=32.5..42.0 mm!
    # YES! At R=37.17 mm, the ring housing face sits directly against Z=H (4.5 mm)!
    # So do NOT add bosses protruding into +Z at R=37.17 mm — instead make the plate 6.0 mm thick at those
    # locations OR use the full plate thickness 4.5 mm + short M3x4 heat-set inserts (or raised 2.0 mm bosses
    # on Z=0 rear face? Wait: if plate is 5.5 mm thick with a 2.0 mm recessed central motor pocket, then the
    # outer ring at R=37.17 mm is 5.5 mm thick — fits standard M3x4/5 mm heat-set inserts completely flush!).
    H_outer = 5.5
    plate = cq.Workplane("XY").circle(R_out).extrude(H_outer).edges("<Z").chamfer(0.8)
    spigot = (
        cq.Workplane("XY")
        .workplane(offset=H_outer)
        .circle(32.25)
        .circle(29.8)
        .extrude(1.4)
    )
    part = plate.union(spigot)

    # Recessed 5008 motor mounting floor (1.5 mm recess -> 4.0 mm solid floor under motor)
    motor_recess = (
        cq.Workplane("XY")
        .workplane(offset=H_outer - 1.5)
        .circle(29.8)
        .extrude(2.0)
    )
    part = part.cut(motor_recess)

    # Central Ø16.0 mm magnetic encoder / rotor shaft access window
    part = part.faces("<Z").workplane().hole(16.0)

    # 4x 5008 BLDC stator mounting holes on Ø25 mm PCD (at 45, 135, 225, 315 deg) with rear counterbore
    m25_pts = bolt_circle_points(MOTOR_MOUNT_PCD_INNER, 4, start_angle_deg=45.0)
    part = (
        part.faces("<Z")
        .workplane()
        .pushPoints(m25_pts)
        .cboreHole(M3_CLEARANCE_D, M3_HEAD_D, 2.2)
    )

    # 4x alternate 5008 stator holes on Ø30 mm PCD (at 0, 90, 180, 270 deg) with rear counterbore
    m30_pts = bolt_circle_points(MOTOR_MOUNT_PCD_OUTER, 4, start_angle_deg=0.0)
    part = (
        part.faces("<Z")
        .workplane()
        .pushPoints(m30_pts)
        .cboreHole(M3_CLEARANCE_D, M3_HEAD_D, 2.2)
    )

    # 6x perimeter M3 counterbored through-holes on Ø76.5 mm PCD (bolt into ring housing rear inserts)
    perim_pts = bolt_circle_points(ACTUATOR_MOUNT_PCD, ACTUATOR_MOUNT_COUNT, start_angle_deg=0.0)
    part = (
        part.faces("<Z")
        .workplane()
        .pushPoints(perim_pts)
        .cboreHole(M3_CLEARANCE_D, M3_HEAD_D, M3_HEAD_H)
    )

    # 4x MKS XDrive Mini M3 heat-set insert holes on 55 x 50 mm pattern (rear face Z=0, depth 5.0 mm)
    part = (
        part.faces("<Z")
        .workplane()
        .pushPoints(xd_pts)
        .hole(M3_INSERT_D, 5.0)
    )

    # 4x radial stator cooling vent slots on Ø44 mm PCD (between motor bolt holes and spigot)
    for ang_deg in (22.5, 112.5, 202.5, 292.5):
        vent = (
            cq.Workplane("XY")
            .workplane(offset=-1.0)
            .slot2D(12.0, 5.0, angle=ang_deg + 90.0)
            .extrude(H_outer + 3.0)
            .translate((22.0 * math.cos(math.radians(ang_deg)), 22.0 * math.sin(math.radians(ang_deg)), 0))
        )
        part = part.cut(vent)

    # Bottom phase-wire notch in spigot ring at -Y
    notch = (
        cq.Workplane("XY")
        .workplane(offset=H_outer - 1.5)
        .center(0, -31.0)
        .rect(12.0, 8.0)
        .extrude(4.0)
    )
    part = part.cut(notch)
    return part
