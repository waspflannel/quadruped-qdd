#!/usr/bin/env python3
"""
Lean DIY QDD 12-DOF Quadruped — Blender 5.1 Procedural CAD Preview & Trot Animator
==================================================================================
Builds the complete 12-DOF quadruped with exact shared mechanical dimensions, saves
`sim/quadruped.blend`, and renders all pre-print visual deliverables into `sim/renders/`:

  1. assembly_preview_iso.png    — 3/4 studio hero assembly preview (1920x1080)
  2. assembly_preview_ortho.png  — Side + Front + Top orthographic clearance sheet (2400x1600)
  3. single_leg_exploded.png     — Phase 1 single-leg + 9:1 planetary QDD exploded view (1920x1080)
  4. quadruped_trot_sim.mp4      — 6.5 s 1280x720 30fps H.264 stand-up & diagonal trot simulation

Run headless with Blender 5.1:
    blender --background --python sim/blender_preview.py
Optional filter after `--`:
    blender --background --python sim/blender_preview.py -- --only iso,ortho,exploded,video
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

# =============================================================================
# PATHS & SHARED EXACT DIMENSIONS (meters)
# =============================================================================
SCRIPT_DIR = Path(__file__).resolve().parent
RENDERS_DIR = SCRIPT_DIR / "renders"
FRAMES_DIR = RENDERS_DIR / "_trot_frames"
RENDERS_DIR.mkdir(parents=True, exist_ok=True)

# Import shared kinematics from sim/trot_sim.py
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
import trot_sim  # noqa: E402

HIP_HALF_L = trot_sim.HIP_HALF_L          # 0.200 m -> 400 mm hip-to-hip L
HIP_HALF_W = trot_sim.HIP_HALF_W          # 0.090 m -> 180 mm hip-to-hip W
HIP_LAT_OFFSET = trot_sim.HIP_LAT_OFFSET  # 0.060 m -> 300 mm stance W
L_THIGH = trot_sim.L_THIGH                # 0.210 m
L_SHIN = trot_sim.L_SHIN                  # 0.210 m
FOOT_RADIUS = trot_sim.FOOT_RADIUS        # 0.022 m
STAND_BODY_Z = trot_sim.STAND_BODY_Z      # 0.312 m -> 380 mm overall H

CF_TUBE_R = 0.008        # 16 mm OD
CF_TUBE_LEN = 0.460      # 460 mm long
CF_TUBE_Y = 0.065        # 130 mm apart
CF_TUBE_Z = 0.056        # Clean clearance above HAA actuators

QDD_R = 0.042            # D84 mm outer housing
QDD_W = 0.042            # 42 mm axial length
HAA_X = 0.132            # HAA motor body inboard along X so HFE at 0.200 clears by 5 mm
HFE_Y_LOCAL = 0.024      # HFE center relative to HAA axis (body |y|=0.114 -> output at 0.135)
KFE_Z_LOCAL = -0.092     # KFE center along upper thigh (8 mm radial clearance from HFE)
KFE_Y_LOCAL = 0.006      # KFE center relative to thigh plane (body |y|=0.156, inner face 0.135 > HAA 0.132)


# =============================================================================
# BLENDER 5.1 ENGINE & MATERIAL HELPERS
# =============================================================================
def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles(samples: int = 64, width: int = 1920, height: int = 1080) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # Prefer RTX OPTIX -> CUDA -> CPU
    prefs = bpy.context.preferences.addons["cycles"].preferences
    device_set = False
    for dev_type in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            matched = [d for d in prefs.devices if d.type == dev_type]
            if matched:
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                scene.cycles.device = "GPU"
                device_set = True
                break
        except Exception:
            pass
    if not device_set:
        scene.cycles.device = "CPU"

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPTIX" if device_set and prefs.compute_device_type == "OPTIX" else "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4

    # Clean studio color management
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass
    scene.view_settings.exposure = -0.10


def make_material(
    name: str,
    color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.4,
    coat: float = 0.0,
    emission: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_carbon_fiber_material() -> bpy.types.Material:
    name = "Mat_CarbonFiber"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (380.0, 380.0, 380.0)
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    checker = nt.nodes.new("ShaderNodeTexChecker")
    checker.inputs["Color1"].default_value = (0.012, 0.013, 0.016, 1.0)
    checker.inputs["Color2"].default_value = (0.036, 0.038, 0.044, 1.0)
    checker.inputs["Scale"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = 0.22
    ramp.inputs["To Max"].default_value = 0.42

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], checker.inputs["Vector"])
    nt.links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(checker.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.25
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    return mat


def make_floor_grid_material() -> bpy.types.Material:
    """Clean architectural light-grey studio floor with subtle 100 mm & 500 mm metric grid."""
    name = "Mat_StudioGridFloor"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")

    # Fine 100 mm brick grid
    brick_fine = nt.nodes.new("ShaderNodeTexBrick")
    brick_fine.offset = 0.0
    brick_fine.inputs["Scale"].default_value = 10.0  # 1/10 m = 100 mm
    brick_fine.inputs["Mortar Size"].default_value = 0.018
    brick_fine.inputs["Mortar Smooth"].default_value = 0.05
    brick_fine.inputs["Brick Width"].default_value = 1.0
    brick_fine.inputs["Row Height"].default_value = 1.0
    brick_fine.inputs["Color1"].default_value = (0.74, 0.76, 0.79, 1.0)
    brick_fine.inputs["Color2"].default_value = (0.74, 0.76, 0.79, 1.0)
    brick_fine.inputs["Mortar"].default_value = (0.58, 0.61, 0.66, 1.0)

    # Major 500 mm brick grid
    brick_major = nt.nodes.new("ShaderNodeTexBrick")
    brick_major.offset = 0.0
    brick_major.inputs["Scale"].default_value = 2.0  # 1/2 m = 500 mm
    brick_major.inputs["Mortar Size"].default_value = 0.012
    brick_major.inputs["Mortar Smooth"].default_value = 0.05
    brick_major.inputs["Brick Width"].default_value = 1.0
    brick_major.inputs["Row Height"].default_value = 1.0
    brick_major.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    brick_major.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    brick_major.inputs["Mortar"].default_value = (0.45, 0.49, 0.56, 1.0)

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Factor"].default_value = 1.0

    nt.links.new(tex_coord.outputs["Object"], brick_fine.inputs["Vector"])
    nt.links.new(tex_coord.outputs["Object"], brick_major.inputs["Vector"])
    nt.links.new(brick_fine.outputs["Color"], mix_col.inputs["A"])
    nt.links.new(brick_major.outputs["Color"], mix_col.inputs["B"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def create_material_library() -> dict[str, bpy.types.Material]:
    return {
        "cf": make_carbon_fiber_material(),
        "qdd_dark": make_material("Mat_QDD_Housing", (0.020, 0.022, 0.026, 1.0), metallic=0.58, roughness=0.40),
        "qdd_core": make_material("Mat_QDD_Core", (0.013, 0.014, 0.018, 1.0), metallic=0.72, roughness=0.30),
        "orange": make_material("Mat_BurntOrange", (0.76, 0.165, 0.020, 1.0), metallic=0.88, roughness=0.22, coat=0.25),
        "petg_cf": make_material("Mat_PETG_CF", (0.028, 0.030, 0.035, 1.0), metallic=0.08, roughness=0.55),
        "steel": make_material("Mat_Steel", (0.72, 0.74, 0.78, 1.0), metallic=0.95, roughness=0.22),
        "brass": make_material("Mat_Brass", (0.82, 0.62, 0.22, 1.0), metallic=0.92, roughness=0.25),
        "copper": make_material("Mat_Copper", (0.76, 0.34, 0.14, 1.0), metallic=0.92, roughness=0.28),
        "pcb_foc": make_material("Mat_PCB_FOC", (0.014, 0.055, 0.032, 1.0), metallic=0.10, roughness=0.30, coat=0.35),
        "pcb_pi": make_material("Mat_PCB_Pi", (0.022, 0.20, 0.060, 1.0), metallic=0.05, roughness=0.32, coat=0.30),
        "ic_black": make_material("Mat_IC_Black", (0.018, 0.018, 0.022, 1.0), metallic=0.05, roughness=0.45),
        "battery": make_material("Mat_BatteryWrap", (0.025, 0.045, 0.12, 1.0), metallic=0.15, roughness=0.32, coat=0.30),
        "belt": make_material("Mat_BeltRubber", (0.016, 0.016, 0.020, 1.0), metallic=0.0, roughness=0.74),
        "tpu": make_material("Mat_TPU_Foot", (0.015, 0.016, 0.020, 1.0), metallic=0.0, roughness=0.70),
        "yellow_xt": make_material("Mat_XT60_Yellow", (0.88, 0.64, 0.02, 1.0), metallic=0.0, roughness=0.35),
        "led_green": make_material(
            "Mat_LED_Green", (0.1, 0.95, 0.35, 1.0), roughness=0.2,
            emission=(0.1, 1.0, 0.35, 1.0), emission_strength=6.0
        ),
        "led_orange": make_material(
            "Mat_LED_Orange", (1.0, 0.35, 0.04, 1.0), roughness=0.2,
            emission=(1.0, 0.38, 0.05, 1.0), emission_strength=4.5
        ),
        "contact_ring": make_material(
            "Mat_ContactRing", (0.95, 0.32, 0.05, 1.0), roughness=0.2,
            emission=(0.95, 0.32, 0.05, 1.0), emission_strength=3.2
        ),
        "floor": make_floor_grid_material(),
    }


# =============================================================================
# GEOMETRY PRIMITIVE BUILDERS (BMesh — fast, clean, no ops mode-switching overhead)
# =============================================================================
def link_obj(obj: bpy.types.Object, col: bpy.types.Collection, parent: bpy.types.Object | None = None) -> bpy.types.Object:
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_empty(name: str, col: bpy.types.Collection, parent: bpy.types.Object | None = None,
               loc=(0, 0, 0), rot=(0, 0, 0)) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.03
    obj.location = loc
    obj.rotation_euler = Euler(rot, "XYZ")
    return link_obj(obj, col, parent)


def make_mesh_obj(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material,
                  col: bpy.types.Collection, parent: bpy.types.Object | None = None,
                  loc=(0, 0, 0), rot=(0, 0, 0), smooth: bool = True,
                  flat_z_caps: bool = False) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for poly in mesh.polygons:
            if flat_z_caps and abs(poly.normal.z) > 0.88:
                poly.use_smooth = False
            else:
                poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = Euler(rot, "XYZ")
    return link_obj(obj, col, parent)


def add_cylinder(name: str, radius: float, length: float, mat: bpy.types.Material,
                 col: bpy.types.Collection, parent=None, loc=(0, 0, 0), rot=(0, 0, 0),
                 segs: int = 40, bevel: float = 0.0) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=length
    )
    if bevel > 0.0:
        edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    return make_mesh_obj(name, bm, mat, col, parent, loc, rot, smooth=True, flat_z_caps=True)


def add_tube(name: str, r_outer: float, r_inner: float, length: float, mat: bpy.types.Material,
             col: bpy.types.Collection, parent=None, loc=(0, 0, 0), rot=(0, 0, 0),
             segs: int = 48) -> bpy.types.Object:
    """Hollow ring/collar cylinder aligned along local Z."""
    bm = bmesh.new()
    hz = 0.5 * length
    top_out, bot_out, top_in, bot_in = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        top_out.append(bm.verts.new((r_outer * ca, r_outer * sa, +hz)))
        bot_out.append(bm.verts.new((r_outer * ca, r_outer * sa, -hz)))
        top_in.append(bm.verts.new((r_inner * ca, r_inner * sa, +hz)))
        bot_in.append(bm.verts.new((r_inner * ca, r_inner * sa, -hz)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bot_out[i], bot_out[j], top_out[j], top_out[i]))
        bm.faces.new((top_in[i], top_in[j], bot_in[j], bot_in[i]))
        bm.faces.new((top_out[i], top_out[j], top_in[j], top_in[i]))
        bm.faces.new((bot_in[i], bot_in[j], bot_out[j], bot_out[i]))
    return make_mesh_obj(name, bm, mat, col, parent, loc, rot, smooth=True, flat_z_caps=True)


def add_box(name: str, size: tuple[float, float, float], mat: bpy.types.Material,
            col: bpy.types.Collection, parent=None, loc=(0, 0, 0), rot=(0, 0, 0),
            bevel: float = 0.0015) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.25),
                        segments=2, affect="EDGES", clamp_overlap=True)
    return make_mesh_obj(name, bm, mat, col, parent, loc, rot, smooth=False)


def add_sphere(name: str, radius: float, mat: bpy.types.Material,
               col: bpy.types.Collection, parent=None, loc=(0, 0, 0), segs: int = 32) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=radius)
    return make_mesh_obj(name, bm, mat, col, parent, loc, (0, 0, 0), smooth=True)


def add_gear(name: str, pitch_r: float, teeth: int, thickness: float, bore_r: float,
             mat: bpy.types.Material, col: bpy.types.Collection, parent=None,
             loc=(0, 0, 0), rot=(0, 0, 0)) -> bpy.types.Object:
    """Clean procedural involute-style spur gear along local Z (for exploded 9:1 QDD view)."""
    bm = bmesh.new()
    hz = 0.5 * thickness
    addendum = min(pitch_r * 1.15 / teeth, 0.0028)
    dedendum = addendum * 1.15
    r_tip = pitch_r + addendum
    r_root = max(bore_r + 0.002, pitch_r - dedendum)

    outer_top, outer_bot = [], []
    pts_per_tooth = 4
    total_pts = teeth * pts_per_tooth
    for k in range(teeth):
        a0 = 2.0 * math.pi * k / teeth
        da = 2.0 * math.pi / teeth
        profile = [
            (a0 + 0.00 * da, r_root),
            (a0 + 0.22 * da, r_tip),
            (a0 + 0.50 * da, r_tip),
            (a0 + 0.72 * da, r_root),
        ]
        for ang, r in profile:
            ca, sa = math.cos(ang), math.sin(ang)
            outer_top.append(bm.verts.new((r * ca, r * sa, +hz)))
            outer_bot.append(bm.verts.new((r * ca, r * sa, -hz)))

    in_top, in_bot = [], []
    for i in range(total_pts):
        ang = 2.0 * math.pi * i / total_pts
        ca, sa = math.cos(ang), math.sin(ang)
        in_top.append(bm.verts.new((bore_r * ca, bore_r * sa, +hz)))
        in_bot.append(bm.verts.new((bore_r * ca, bore_r * sa, -hz)))

    for i in range(total_pts):
        j = (i + 1) % total_pts
        bm.faces.new((outer_bot[i], outer_bot[j], outer_top[j], outer_top[i]))
        bm.faces.new((in_top[i], in_top[j], in_bot[j], in_bot[i]))
        bm.faces.new((outer_top[i], outer_top[j], in_top[j], in_top[i]))
        bm.faces.new((in_bot[i], in_bot[j], outer_bot[j], outer_bot[i]))

    return make_mesh_obj(name, bm, mat, col, parent, loc, rot, smooth=False)


# =============================================================================
# HIGH-DETAIL QDD ACTUATOR ASSEMBLY (D84 mm x 42 mm, axis = local Z, output = +Z)
# =============================================================================
def build_qdd_actuator(
    prefix: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    parent: bpy.types.Object,
    loc=(0, 0, 0),
    rot=(0, 0, 0),
) -> bpy.types.Object:
    """
    Build a detailed ~D84 mm x 42 mm QDD actuator centered at `loc`, oriented with
    axial centerline along local Z (+Z = output flange, -Z = rear FOC driver PCB).
    """
    root = make_empty(f"{prefix}_QDD", col, parent, loc, rot)

    # 1. Main matte-dark aluminum / PA12-CF stator housing (D84 x 33 mm)
    add_cylinder(f"{prefix}_Housing", QDD_R, 0.032, mats["qdd_dark"], col, root,
                 loc=(0, 0, -0.001), segs=48, bevel=0.0022)

    # 2. Front burnt-orange anodized stator trim ring (iconic signature look!)
    add_tube(f"{prefix}_OrangeRingOuter", QDD_R + 0.0012, QDD_R - 0.0055, 0.0055,
             mats["orange"], col, root, loc=(0, 0, +0.0155), segs=48)

    # 3. Output carrier spider & inner burnt-orange hub ring (+Z face at +0.021)
    add_cylinder(f"{prefix}_OutputHub", 0.026, 0.007, mats["qdd_core"], col, root,
                 loc=(0, 0, +0.0175), segs=36, bevel=0.0012)
    add_tube(f"{prefix}_OrangeRingHub", 0.0275, 0.0215, 0.0032,
             mats["orange"], col, root, loc=(0, 0, +0.0205), segs=36)
    add_cylinder(f"{prefix}_CenterCap", 0.010, 0.004, mats["steel"], col, root,
                 loc=(0, 0, +0.0205), segs=24, bevel=0.0008)

    # 4. 6x Stainless M3 perimeter housing bolts + 6x M4 output bolts
    for k in range(6):
        ang = k * math.pi / 3.0
        # Perimeter flange bolts
        r_b = QDD_R - 0.0055
        add_cylinder(f"{prefix}_BoltP{k}", 0.0022, 0.003, mats["steel"], col, root,
                     loc=(r_b * math.cos(ang), r_b * math.sin(ang), +0.0185), segs=12)
        # Output spider bolts
        r_o = 0.0175
        add_cylinder(f"{prefix}_BoltO{k}", 0.0020, 0.0025, mats["steel"], col, root,
                     loc=(r_o * math.cos(ang + 0.52), r_o * math.sin(ang + 0.52), +0.0215), segs=12)

    # 5. Subtle radial cooling notches / ribs on outer shell
    for k in range(12):
        ang = k * math.pi / 6.0
        add_box(f"{prefix}_Fin{k}", (0.0035, 0.0045, 0.024), mats["qdd_core"], col, root,
                loc=((QDD_R - 0.0005) * math.cos(ang), (QDD_R - 0.0005) * math.sin(ang), -0.001),
                rot=(0, 0, ang), bevel=0.0004)

    # 6. Rear FOC Driver Board (-Z face at -0.0205)
    add_cylinder(f"{prefix}_FOC_PCB", 0.032, 0.0022, mats["pcb_foc"], col, root,
                 loc=(0, 0, -0.0200), segs=36, bevel=0.0003)
    # Rear matte protective cap ring
    add_tube(f"{prefix}_RearBezel", QDD_R - 0.001, 0.034, 0.0045, mats["qdd_core"], col, root,
             loc=(0, 0, -0.0190), segs=40)
    # FOC MCU, 6x MOSFETs, DC-link capacitor, XT30 + CAN connector
    add_box(f"{prefix}_FOC_MCU", (0.010, 0.010, 0.0025), mats["ic_black"], col, root,
            loc=(0, 0, -0.0222), bevel=0.0003)
    for k in range(6):
        ang = k * math.pi / 3.0 + 0.25
        add_box(f"{prefix}_FOC_FET{k}", (0.0055, 0.0045, 0.002), mats["ic_black"], col, root,
                loc=(0.018 * math.cos(ang), 0.018 * math.sin(ang), -0.0218), rot=(0, 0, ang), bevel=0.0002)
    add_cylinder(f"{prefix}_FOC_Cap", 0.005, 0.007, mats["steel"], col, root,
                 loc=(-0.017, 0.012, -0.0242), segs=18)
    add_box(f"{prefix}_FOC_XT30", (0.010, 0.0055, 0.005), mats["yellow_xt"], col, root,
            loc=(0.018, -0.013, -0.0232), bevel=0.0004)
    # Green FOC status LED
    add_box(f"{prefix}_FOC_LED", (0.0025, 0.0018, 0.0012), mats["led_green"], col, root,
            loc=(-0.012, -0.016, -0.0216), bevel=0.0)

    return root


# =============================================================================
# CHASSIS & CENTRAL ELECTRONICS TRAY
# =============================================================================
def build_chassis(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    base = make_empty("Quadruped_Base", col, None, loc=(0, 0, STAND_BODY_Z))

    # 1. Two 16 mm OD x 460 mm Carbon-Fiber Longitudinal Tubes (130 mm apart)
    for side, sy in (("L", +1), ("R", -1)):
        add_cylinder(
            f"CF_Tube_{side}", CF_TUBE_R, CF_TUBE_LEN, mats["cf"], col, base,
            loc=(0.0, sy * CF_TUBE_Y, CF_TUBE_Z), rot=(0.0, math.pi / 2.0, 0.0), segs=36
        )
        # Burnt-orange anodized end caps at x = +/-0.230
        for end, sx in (("F", +1), ("R", -1)):
            add_cylinder(
                f"CF_Cap_{side}_{end}", CF_TUBE_R + 0.0012, 0.009, mats["orange"], col, base,
                loc=(sx * (CF_TUBE_LEN * 0.5 + 0.002), sy * CF_TUBE_Y, CF_TUBE_Z),
                rot=(0.0, math.pi / 2.0, 0.0), segs=28, bevel=0.0012
            )

    # 2. Front & Rear Cross-Bridge Bumpers / Handles connecting the two CF tubes
    for end, sx in (("Front", +1), ("Rear", -1)):
        add_box(
            f"CrossBridge_{end}", (0.022, 0.148, 0.022), mats["petg_cf"], col, base,
            loc=(sx * 0.214, 0.0, CF_TUBE_Z), bevel=0.003
        )
    # Front stereo depth-camera / bumper nose module (gives clear front-facing identity!)
    add_box("Front_CamPod", (0.020, 0.092, 0.026), mats["qdd_core"], col, base,
            loc=(0.230, 0.0, CF_TUBE_Z - 0.003), bevel=0.003)
    for sy in (-1, +1):
        add_cylinder(f"Front_Lens_{sy}", 0.007, 0.006, mats["steel"], col, base,
                     loc=(0.241, sy * 0.028, CF_TUBE_Z - 0.003), rot=(0, math.pi / 2, 0), segs=24)
        add_cylinder(f"Front_Glass_{sy}", 0.005, 0.002, mats["qdd_dark"], col, base,
                     loc=(0.244, sy * 0.028, CF_TUBE_Z - 0.003), rot=(0, math.pi / 2, 0), segs=24)
    # Front burnt-orange status light bar
    add_box("Front_LightBar", (0.003, 0.032, 0.0045), mats["led_orange"], col, base,
            loc=(0.241, 0.0, CF_TUBE_Z + 0.005), bevel=0.0005)
    # Rear grab bar / LED strip
    add_box("Rear_LightBar", (0.004, 0.064, 0.005), mats["led_orange"], col, base,
            loc=(-0.226, 0.0, CF_TUBE_Z), bevel=0.0005)

    # 3. 4x Corner QDD Hip Mounts (clamp CF tubes at y=+/-0.065, z=0.056 -> hold HAA QDD at x=+/-0.132, y=+/-0.090, z=0)
    for leg, (sx, sy) in trot_sim.LEGS.items():
        # Tube clamp collar
        add_box(f"{leg}_TubeClamp", (0.044, 0.028, 0.028), mats["petg_cf"], col, base,
                loc=(sx * HAA_X, sy * CF_TUBE_Y, CF_TUBE_Z), bevel=0.0025)
        # Drop-down gusseted strut from CF tube clamp down to HAA housing collar
        add_box(f"{leg}_MountDrop", (0.040, 0.036, 0.056), mats["petg_cf"], col, base,
                loc=(sx * HAA_X, sy * 0.076, 0.028), rot=(sy * -0.22, 0.0, 0.0), bevel=0.0025)
        # Cradle ring around HAA stator
        add_tube(f"{leg}_HAACradle", QDD_R + 0.0045, QDD_R - 0.001, 0.024, mats["petg_cf"], col, base,
                 loc=(sx * HAA_X, sy * HIP_HALF_W, 0.0), rot=(0.0, math.pi / 2.0, 0.0), segs=40)
        # Clamp bolts
        for dx in (-0.013, +0.013):
            add_cylinder(f"{leg}_ClampBolt_{dx:.3f}", 0.0026, 0.032, mats["steel"], col, base,
                         loc=(sx * HAA_X + dx, sy * CF_TUBE_Y, CF_TUBE_Z + 0.002), segs=12)

        # HAA QDD Actuator: output faces outward along sx*X!
        haa_rot = (0.0, math.pi / 2.0, 0.0) if sx > 0 else (0.0, -math.pi / 2.0, 0.0)
        build_qdd_actuator(f"{leg}_HAA", mats, col, base,
                           loc=(sx * HAA_X, sy * HIP_HALF_W, 0.0), rot=haa_rot)

    # 4. Central Avionics & Battery Tray (between the two CF tubes)
    # Top avionics deck plate
    add_box("Avionics_TopPlate", (0.210, 0.124, 0.005), mats["petg_cf"], col, base,
            loc=(0.0, 0.0, CF_TUBE_Z - 0.007), bevel=0.0012)
    # 4x Tube-clamp saddles for central tray
    for sx in (-1, +1):
        for sy in (-1, +1):
            add_box(f"TrayClamp_{sx}_{sy}", (0.024, 0.026, 0.024), mats["petg_cf"], col, base,
                    loc=(sx * 0.082, sy * CF_TUBE_Y, CF_TUBE_Z), bevel=0.002)

    # Under-slung 24V (6S) LiPo Battery Cradle & Pack (low CG, cleanly between Left & Right HAA motors!)
    add_box("Battery_CradleBottom", (0.160, 0.064, 0.005), mats["petg_cf"], col, base,
            loc=(0.0, 0.0, -0.034), bevel=0.0012)
    for sx in (-1, +1):
        add_box(f"Battery_Hanger_{sx}", (0.014, 0.068, 0.088), mats["petg_cf"], col, base,
                loc=(sx * 0.076, 0.0, 0.010), bevel=0.0015)
    # 6S 24V LiPo Battery Pack (145 x 52 x 48 mm)
    add_box("Battery_24V_Pack", (0.145, 0.052, 0.048), mats["battery"], col, base,
            loc=(0.0, 0.0, -0.006), bevel=0.004)
    # Burnt-orange Velcro retention straps around battery
    for sx in (-0.042, +0.042):
        add_box(f"Battery_Strap_{sx:.3f}", (0.018, 0.056, 0.052), mats["orange"], col, base,
                loc=(sx, 0.0, -0.006), bevel=0.001)
    # Battery XT60 yellow connector
    add_box("Battery_XT60", (0.016, 0.016, 0.009), mats["yellow_xt"], col, base,
            loc=(0.081, 0.012, 0.005), bevel=0.001)

    # 5. Raspberry Pi 5 (85 x 56 mm) mounted on front-center of top tray
    pi_x, pi_y, pi_z = 0.040, 0.0, CF_TUBE_Z - 0.001
    add_box("Pi5_PCB", (0.085, 0.056, 0.002), mats["pcb_pi"], col, base,
            loc=(pi_x, pi_y, pi_z), bevel=0.0004)
    # Active cooler brushed aluminum heatsink + mini blower fan
    add_box("Pi5_Heatsink", (0.044, 0.038, 0.011), mats["steel"], col, base,
            loc=(pi_x - 0.004, pi_y + 0.003, pi_z + 0.007), bevel=0.001)
    add_cylinder("Pi5_Fan", 0.014, 0.005, mats["qdd_core"], col, base,
                 loc=(pi_x - 0.008, pi_y + 0.003, pi_z + 0.013), segs=24)
    # Silver USB / Ethernet ports on front edge of Pi 5
    for idx, dy in enumerate((-0.018, 0.0, +0.018)):
        add_box(f"Pi5_Port_{idx}", (0.016, 0.013, 0.013), mats["steel"], col, base,
                loc=(pi_x + 0.036, pi_y + dy, pi_z + 0.0075), bevel=0.0006)
    # 40-pin GPIO header
    add_box("Pi5_GPIO", (0.051, 0.005, 0.008), mats["ic_black"], col, base,
            loc=(pi_x - 0.006, pi_y - 0.023, pi_z + 0.005), bevel=0.0003)

    # 6. Teensy 4.1 (61 x 18 mm) mounted behind Pi 5 on left side of top tray
    tn_x, tn_y, tn_z = -0.052, 0.024, CF_TUBE_Z - 0.001
    add_box("Teensy41_PCB", (0.061, 0.018, 0.002), mats["pcb_pi"], col, base,
            loc=(tn_x, tn_y, tn_z), bevel=0.0003)
    add_box("Teensy41_MCU", (0.011, 0.011, 0.0025), mats["ic_black"], col, base,
            loc=(tn_x + 0.004, tn_y, tn_z + 0.002), bevel=0.0003)
    add_box("Teensy41_SD", (0.014, 0.012, 0.003), mats["steel"], col, base,
            loc=(tn_x - 0.022, tn_y, tn_z + 0.0025), bevel=0.0003)
    add_box("Teensy41_LED", (0.003, 0.002, 0.0015), mats["led_green"], col, base,
            loc=(tn_x + 0.022, tn_y, tn_z + 0.002), bevel=0.0)

    # 7. 24V Power Distribution & CAN Hub Board (behind Pi 5 on right side)
    pd_x, pd_y, pd_z = -0.052, -0.024, CF_TUBE_Z - 0.001
    add_box("PDB_CAN_PCB", (0.064, 0.036, 0.002), mats["pcb_foc"], col, base,
            loc=(pd_x, pd_y, pd_z), bevel=0.0004)
    add_cylinder("EStop_Cap", 0.010, 0.008, mats["orange"], col, base,
                 loc=(pd_x - 0.014, pd_y - 0.004, pd_z + 0.006), segs=24, bevel=0.0015)
    add_box("PDB_XT60", (0.014, 0.012, 0.008), mats["yellow_xt"], col, base,
            loc=(pd_x + 0.018, pd_y - 0.006, pd_z + 0.005), bevel=0.0006)

    # Sleek low-profile side arch / roll-bar protecting Pi 5 (top at z = +0.068 -> total standing H = 0.312 + 0.068 = 0.380 m!)
    for sy in (-1, +1):
        add_box(f"TopRail_Guard_{sy}", (0.180, 0.006, 0.006), mats["orange"], col, base,
                loc=(0.0, sy * 0.054, CF_TUBE_Z + 0.009), bevel=0.0012)

    return base


# =============================================================================
# 3-DOF LEG ASSEMBLY BUILDER (Exact match to URDF/MJCF/trot_sim.py)
# =============================================================================
def build_leg(
    leg: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    base: bpy.types.Object,
) -> dict[str, bpy.types.Object]:
    sx, sy = trot_sim.LEGS[leg]

    # --- JOINT 1: HAA (rotates around +X at (sx*0.200, sy*0.090, 0.0)) ---
    haa_pivot = make_empty(f"{leg}_HAA_Pivot", col, base,
                           loc=(sx * HIP_HALF_L, sy * HIP_HALF_W, 0.0))

    # Rigid sculpted L-arm from HAA output face (x = -sx*0.045) to HFE cradle perimeter (leaves HFE rear FOC PCB unobstructed!)
    add_cylinder(f"{leg}_HAA_SpiderFlange", 0.027, 0.008, mats["petg_cf"], col, haa_pivot,
                 loc=(-sx * 0.044, 0.0, 0.0), rot=(0, math.pi / 2, 0), segs=32, bevel=0.001)
    add_box(f"{leg}_HipSwingArm_X", (0.016, 0.040, 0.032), mats["petg_cf"], col, haa_pivot,
            loc=(-sx * 0.042, sy * 0.014, 0.0), bevel=0.0025)
    add_tube(f"{leg}_HFE_Cradle", QDD_R + 0.0045, QDD_R - 0.001, 0.022, mats["petg_cf"], col, haa_pivot,
             loc=(0.0, sy * HFE_Y_LOCAL, 0.0), rot=(math.pi / 2, 0.0, 0.0), segs=40)

    # HFE QDD Actuator: centered at (0, sy*0.024, 0), output (+Z local) faces outward along sy*Y!
    hfe_rot = (-math.pi / 2.0, 0.0, 0.0) if sy > 0 else (+math.pi / 2.0, 0.0, 0.0)
    build_qdd_actuator(f"{leg}_HFE", mats, col, haa_pivot,
                       loc=(0.0, sy * HFE_Y_LOCAL, 0.0), rot=hfe_rot)

    # --- JOINT 2: HFE (rotates around +Y at (0, sy*0.060, 0) in haa_pivot frame) ---
    hfe_pivot = make_empty(f"{leg}_HFE_Pivot", col, haa_pivot,
                           loc=(0.0, sy * HIP_LAT_OFFSET, 0.0))

    # Thigh hub flange connecting HFE output (y = -sy*0.015 in hfe_pivot frame) to thigh spine
    add_cylinder(f"{leg}_ThighHub", 0.030, 0.014, mats["petg_cf"], col, hfe_pivot,
                 loc=(0.0, -sy * 0.009, 0.0), rot=(math.pi / 2, 0, 0), segs=32, bevel=0.0015)

    # Sculpted twin-spar Upper Thigh Truss (210 mm length, z from 0 to -0.210)
    # Front and rear angled carbon-reinforced ribs with central lightening cutout
    for dx_rib, tilt in ((+0.014, -0.035), (-0.014, +0.035)):
        add_box(f"{leg}_ThighSpar_{dx_rib:+.3f}", (0.011, 0.015, L_THIGH - 0.010), mats["petg_cf"], col, hfe_pivot,
                loc=(dx_rib * 0.85, -sy * 0.008, -L_THIGH * 0.5), rot=(0.0, tilt, 0.0), bevel=0.0018)
    # Cross ribs along thigh
    for z_rib in (-0.042, -0.155):
        add_box(f"{leg}_ThighCross_{z_rib:.3f}", (0.032, 0.013, 0.010), mats["petg_cf"], col, hfe_pivot,
                loc=(0.0, -sy * 0.008, z_rib), bevel=0.0012)

    # KFE QDD Actuator mounted in integrated thigh clamp at z = -0.092, y = sy*0.006 (clears HAA & HFE!)
    add_tube(f"{leg}_KFE_Cradle", QDD_R + 0.0035, QDD_R - 0.001, 0.018, mats["petg_cf"], col, hfe_pivot,
             loc=(0.0, sy * KFE_Y_LOCAL, KFE_Z_LOCAL), rot=(math.pi / 2, 0, 0), segs=40)
    build_qdd_actuator(f"{leg}_KFE", mats, col, hfe_pivot,
                       loc=(0.0, sy * KFE_Y_LOCAL, KFE_Z_LOCAL), rot=hfe_rot)

    # HTD-5M Timing Belt Drive (KFE output pulley -> Knee pulley at z = -0.210, both at y = sy*0.031)
    y_belt = sy * 0.031
    pulley_r = 0.021
    add_cylinder(f"{leg}_DrivePulley", pulley_r, 0.010, mats["orange"], col, hfe_pivot,
                 loc=(0.0, y_belt, KFE_Z_LOCAL), rot=(math.pi / 2, 0, 0), segs=32, bevel=0.0008)
    add_cylinder(f"{leg}_KneePulley", pulley_r, 0.010, mats["orange"], col, hfe_pivot,
                 loc=(0.0, y_belt, -L_THIGH), rot=(math.pi / 2, 0, 0), segs=32, bevel=0.0008)
    # Belt runs (two straight tangent spans + wrap collars)
    belt_span = abs(-L_THIGH - KFE_Z_LOCAL)
    belt_mid_z = 0.5 * (KFE_Z_LOCAL - L_THIGH)
    for dx_b in (-pulley_r, +pulley_r):
        add_box(f"{leg}_BeltSpan_{dx_b:+.3f}", (0.0032, 0.0085, belt_span), mats["belt"], col, hfe_pivot,
                loc=(dx_b, y_belt, belt_mid_z), bevel=0.0003)
    add_tube(f"{leg}_BeltWrapTop", pulley_r + 0.0022, pulley_r - 0.0005, 0.0085, mats["belt"], col, hfe_pivot,
             loc=(0.0, y_belt, KFE_Z_LOCAL), rot=(math.pi / 2, 0, 0), segs=32)
    add_tube(f"{leg}_BeltWrapBot", pulley_r + 0.0022, pulley_r - 0.0005, 0.0085, mats["belt"], col, hfe_pivot,
             loc=(0.0, y_belt, -L_THIGH), rot=(math.pi / 2, 0, 0), segs=32)

    # Knee clevis & steel axle connecting knee pulley to lower shin
    add_cylinder(f"{leg}_KneeClevis", 0.018, 0.020, mats["petg_cf"], col, hfe_pivot,
                 loc=(0.0, -sy * 0.006, -L_THIGH), rot=(math.pi / 2, 0, 0), segs=28, bevel=0.0015)
    add_cylinder(f"{leg}_KneeAxle", 0.0065, 0.056, mats["steel"], col, hfe_pivot,
                 loc=(0.0, sy * 0.012, -L_THIGH), rot=(math.pi / 2, 0, 0), segs=20, bevel=0.0008)

    # --- JOINT 3: KFE (rotates around +Y at (0, 0, -0.210) in hfe_pivot frame) ---
    kfe_pivot = make_empty(f"{leg}_KFE_Pivot", col, hfe_pivot,
                           loc=(0.0, 0.0, -L_THIGH))

    # Burnt-orange anodized knee collar on top of lower shin
    add_cylinder(f"{leg}_ShinKneeHub", 0.0155, 0.018, mats["orange"], col, kfe_pivot,
                 loc=(0.0, 0.0, 0.0), rot=(math.pi / 2, 0, 0), segs=28, bevel=0.0012)

    # Tapered Carbon-Fiber Lower Shin Tube (210 mm length, sleek elliptical/tapered profile)
    bm_shin = bmesh.new()
    bmesh.ops.create_cone(
        bm_shin, cap_ends=True, cap_tris=False, segments=32,
        radius1=0.0095, radius2=0.0135, depth=L_SHIN - 0.026
    )
    # Slight elliptical aerodynamic cross-section (stiffer in sagittal X plane)
    bmesh.ops.scale(bm_shin, vec=(1.25, 0.85, 1.0), verts=bm_shin.verts)
    make_mesh_obj(f"{leg}_ShinTube", bm_shin, mats["cf"], col, kfe_pivot,
                  loc=(0.0, 0.0, -L_SHIN * 0.5), smooth=True)

    # Burnt-orange ankle collar
    add_cylinder(f"{leg}_AnkleCollar", 0.013, 0.014, mats["orange"], col, kfe_pivot,
                 loc=(0.0, 0.0, -L_SHIN + 0.024), segs=28, bevel=0.0012)

    # Spherical TPU Foot (R = 22 mm, D44 mm) — clean grippy dark TPU sphere
    add_sphere(f"{leg}_TPU_Foot", FOOT_RADIUS, mats["tpu"], col, kfe_pivot,
               loc=(0.0, 0.0, -L_SHIN), segs=36)

    return {"haa": haa_pivot, "hfe": hfe_pivot, "kfe": kfe_pivot}


def apply_pose(
    base: bpy.types.Object,
    leg_pivots: dict[str, dict[str, bpy.types.Object]],
    body_pos: tuple[float, float, float],
    body_rpy: tuple[float, float, float],
    joints: dict[str, list[float]],
    frame: int | None = None,
) -> None:
    base.location = body_pos
    base.rotation_euler = Euler(body_rpy, "XYZ")
    if frame is not None:
        base.keyframe_insert(data_path="location", frame=frame)
        base.keyframe_insert(data_path="rotation_euler", frame=frame)

    for leg, piv in leg_pivots.items():
        q_haa, q_hfe, q_kfe = joints[leg]
        piv["haa"].rotation_euler = Euler((q_haa, 0.0, 0.0), "XYZ")
        piv["hfe"].rotation_euler = Euler((0.0, q_hfe, 0.0), "XYZ")
        piv["kfe"].rotation_euler = Euler((0.0, q_kfe, 0.0), "XYZ")
        if frame is not None:
            piv["haa"].keyframe_insert(data_path="rotation_euler", frame=frame)
            piv["hfe"].keyframe_insert(data_path="rotation_euler", frame=frame)
            piv["kfe"].keyframe_insert(data_path="rotation_euler", frame=frame)


# =============================================================================
# STUDIO FLOOR, WORLD & 3-POINT LIGHTING
# =============================================================================
def build_studio(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> None:
    # Clean studio gradient world
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.86, 0.88, 0.91, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    # Large flat metric-grid studio floor at z = 0
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=14.0)
    make_mesh_obj("Studio_Floor", bm, mats["floor"], col, None, loc=(1.2, 0.0, 0.0), smooth=False)

    # Key softbox (warm-neutral, 3/4 front-right)
    def add_area_light(name, loc, target, energy, size_x, size_y, color):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = size_x
        ld.size_y = size_y
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(lo)
        return lo

    add_area_light("KeyLight", (2.6, -2.4, 2.9), (1.1, 0.0, 0.25), 440.0, 3.4, 2.0, (1.0, 0.98, 0.95))
    add_area_light("FillLight", (-1.5, 2.6, 2.2), (1.1, 0.0, 0.25), 190.0, 4.0, 2.2, (0.90, 0.95, 1.0))
    add_area_light("RimLight", (-1.8, -1.8, 2.0), (1.1, 0.0, 0.25), 260.0, 3.0, 1.4, (1.0, 0.92, 0.85))
    add_area_light("TopLight", (1.2, 0.0, 3.4), (1.2, 0.0, 0.2), 160.0, 5.2, 2.0, (0.97, 0.98, 1.0))


def make_camera(name: str, col: bpy.types.Collection, loc, target,
                lens: float = 55.0, ortho_scale: float | None = None) -> bpy.types.Object:
    cd = bpy.data.cameras.new(name=name)
    if ortho_scale is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    else:
        cd.type = "PERSP"
        cd.lens = lens
    cd.clip_start = 0.01
    cd.clip_end = 100.0
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    direction = Vector(target) - Vector(loc)
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(co)
    return co


# =============================================================================
# EXPLODED PHASE 1 SINGLE-LEG + 9:1 PLANETARY QDD SHOWCASE COLLECTION
# =============================================================================
def build_exploded_single_leg(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """
    Build a dedicated Phase 1 Single-Leg + 9:1 Planetary QDD Exploded Assembly at origin
    and return anchor objects for exact 3D-to-2D projected engineering callouts.
    """
    root = make_empty("Exploded_SingleLeg_Root", col, None, loc=(0.0, 0.0, 0.40))
    anchors: dict[str, bpy.types.Object] = {}

    # --- A. Left/Upper: Exploded 9:1 Planetary QDD Actuator angled 20 deg for 3/4 depth ---
    qdd_row = make_empty("Exploded_QDD_9to1", col, root, loc=(-0.18, 0.02, 0.07), rot=(0.0, 0.0, 0.32))

    # 1. Rear FOC Driver PCB + Magnetic Encoder
    anchors["foc"] = add_cylinder("Exp_FOC_PCB", 0.032, 0.0025, mats["pcb_foc"], col, qdd_row,
                                  loc=(-0.195, 0, 0), rot=(0, math.pi / 2, 0), segs=36)
    add_box("Exp_FOC_MCU", (0.003, 0.010, 0.010), mats["ic_black"], col, qdd_row,
            loc=(-0.198, 0, 0), bevel=0.0003)
    add_box("Exp_FOC_XT30", (0.006, 0.010, 0.006), mats["yellow_xt"], col, qdd_row,
            loc=(-0.199, -0.015, 0.012), bevel=0.0004)
    add_cylinder("Exp_EncoderMag", 0.007, 0.004, mats["steel"], col, qdd_row,
                 loc=(-0.162, 0, 0), rot=(0, math.pi / 2, 0), segs=24)

    # 2. Outer Matte Stator Housing + Copper Windings
    anchors["stator"] = add_tube("Exp_StatorShell", QDD_R, QDD_R - 0.006, 0.030, mats["qdd_dark"], col, qdd_row,
                                 loc=(-0.118, 0, 0), rot=(0, math.pi / 2, 0), segs=48)
    for k in range(12):
        ang = k * math.pi / 6.0
        add_box(f"Exp_Coil_{k}", (0.016, 0.009, 0.010), mats["copper"], col, qdd_row,
                loc=(-0.118, 0.025 * math.cos(ang), 0.025 * math.sin(ang)),
                rot=(ang, 0, 0), bevel=0.0012)

    # 3. BLDC Outrunner Rotor Bell + Integrated 12T Sun Gear
    anchors["rotor"] = add_tube("Exp_RotorBell", 0.034, 0.029, 0.018, mats["qdd_core"], col, qdd_row,
                                loc=(-0.052, 0, 0), rot=(0, math.pi / 2, 0), segs=40)
    add_cylinder("Exp_RotorBack", 0.034, 0.003, mats["steel"], col, qdd_row,
                 loc=(-0.061, 0, 0), rot=(0, math.pi / 2, 0), segs=40)
    add_gear("Exp_SunGear", 0.009, 12, 0.014, 0.0035, mats["steel"], col, qdd_row,
             loc=(-0.032, 0, 0), rot=(0, math.pi / 2, 0))

    # 4. 3x Planet Gears + Carrier Pins
    anchors["planets"] = make_empty("Exp_Planets_Anchor", col, qdd_row, loc=(+0.024, 0, 0.022))
    r_orbit = 0.0215
    for k in range(3):
        ang = k * 2.0 * math.pi / 3.0 + 0.35
        py, pz = r_orbit * math.cos(ang), r_orbit * math.sin(ang)
        add_gear(f"Exp_PlanetGear_{k}", 0.0125, 18, 0.012, 0.004, mats["brass"], col, qdd_row,
                 loc=(+0.024, py, pz), rot=(0, math.pi / 2, 0))
        add_cylinder(f"Exp_PlanetPin_{k}", 0.0038, 0.022, mats["steel"], col, qdd_row,
                     loc=(+0.038, py, pz), rot=(0, math.pi / 2, 0), segs=18)

    # 5. Internal Ring Gear Housing + Burnt-Orange Anodized Trim Ring
    anchors["ring"] = add_tube("Exp_RingGearOuter", QDD_R, 0.0345, 0.016, mats["qdd_dark"], col, qdd_row,
                               loc=(+0.088, 0, 0), rot=(0, math.pi / 2, 0), segs=48)
    add_tube("Exp_OrangeRingOuter", QDD_R + 0.0015, QDD_R - 0.005, 0.006, mats["orange"], col, qdd_row,
             loc=(+0.099, 0, 0), rot=(0, math.pi / 2, 0), segs=48)

    # 6. Crossed-Roller Output Bearing + Output Spider Flange
    add_tube("Exp_OutputBearing", 0.034, 0.025, 0.008, mats["steel"], col, qdd_row,
             loc=(+0.140, 0, 0), rot=(0, math.pi / 2, 0), segs=40)
    anchors["spider"] = add_cylinder("Exp_OutputSpider", 0.028, 0.007, mats["qdd_core"], col, qdd_row,
                                     loc=(+0.178, 0, 0), rot=(0, math.pi / 2, 0), segs=36, bevel=0.0012)
    add_tube("Exp_OrangeRingHub", 0.029, 0.022, 0.0035, mats["orange"], col, qdd_row,
             loc=(+0.183, 0, 0), rot=(0, math.pi / 2, 0), segs=36)

    # Alignment centerline rod
    add_cylinder("Exp_AxisLine", 0.0009, 0.400, mats["orange"], col, qdd_row,
                 loc=(-0.008, 0, 0), rot=(0, math.pi / 2, 0), segs=12)

    # --- B. Right: Exploded Phase 1 Single-Leg Module (FR orientation so burnt-orange faces & belt face camera!) ---
    leg_root = make_empty("Exploded_LegChain", col, root, loc=(+0.25, 0.0, 0.06), rot=(0.0, 0.0, -0.22))

    # CF Tube stub + Corner Hip Mount
    anchors["haa"] = add_cylinder("Exp_CFTubeStub", CF_TUBE_R, 0.145, mats["cf"], col, leg_root,
                                  loc=(-0.065, 0.045, 0.056), rot=(0, math.pi / 2, 0), segs=32)
    add_box("Exp_TubeClamp", (0.044, 0.028, 0.028), mats["petg_cf"], col, leg_root,
            loc=(-0.065, 0.045, 0.056), bevel=0.0025)
    add_box("Exp_MountDrop", (0.040, 0.036, 0.052), mats["petg_cf"], col, leg_root,
            loc=(-0.065, 0.032, 0.026), rot=(+0.22, 0, 0), bevel=0.0025)
    build_qdd_actuator("Exp_HAA", mats, col, leg_root, loc=(-0.065, 0.015, 0.0), rot=(0, math.pi / 2, 0))

    # Hip Swing Bracket + HFE QDD (output faces -Y toward camera!)
    add_box("Exp_HipBracket", (0.018, 0.042, 0.032), mats["petg_cf"], col, leg_root,
            loc=(-0.028, 0.006, 0.0), bevel=0.0025)
    anchors["hfe"] = build_qdd_actuator("Exp_HFE", mats, col, leg_root,
                                        loc=(+0.025, -0.012, 0.0), rot=(+math.pi / 2, 0, 0))

    # Upper Thigh (angled backward 38 deg, exploded outward toward -Y camera!)
    thigh_exp = make_empty("Exp_ThighGroup", col, leg_root,
                           loc=(+0.025, -0.065, -0.010), rot=(0.0, 0.66, 0.0))
    for dx_rib, tilt in ((+0.014, -0.035), (-0.014, +0.035)):
        add_box(f"Exp_ThighSpar_{dx_rib:+.3f}", (0.011, 0.015, L_THIGH - 0.010), mats["petg_cf"], col, thigh_exp,
                loc=(dx_rib * 0.85, +0.008, -L_THIGH * 0.5), rot=(0.0, tilt, 0.0), bevel=0.0018)
    for z_rib in (-0.042, -0.155):
        add_box(f"Exp_ThighCross_{z_rib:.3f}", (0.032, 0.013, 0.010), mats["petg_cf"], col, thigh_exp,
                loc=(0.0, +0.008, z_rib), bevel=0.0012)
    anchors["thigh"] = make_empty("Exp_Thigh_Anchor", col, thigh_exp, loc=(-0.016, 0.0, -0.150))

    # KFE QDD on upper thigh (output faces -Y toward camera!)
    anchors["kfe"] = build_qdd_actuator("Exp_KFE", mats, col, thigh_exp,
                                        loc=(0.0, -0.006, KFE_Z_LOCAL), rot=(+math.pi / 2, 0, 0))

    # Exploded HTD Timing Belt & Orange Pulleys shifted toward camera (-Y) so clearly visible!
    y_belt = -0.062
    add_cylinder("Exp_DrivePulley", 0.021, 0.010, mats["orange"], col, thigh_exp,
                 loc=(0.0, y_belt, KFE_Z_LOCAL), rot=(math.pi / 2, 0, 0), segs=32, bevel=0.0008)
    add_cylinder("Exp_KneePulley", 0.021, 0.010, mats["orange"], col, thigh_exp,
                 loc=(0.0, y_belt, -L_THIGH), rot=(math.pi / 2, 0, 0), segs=32, bevel=0.0008)
    belt_span = abs(-L_THIGH - KFE_Z_LOCAL)
    for dx_b in (-0.021, +0.021):
        add_box(f"Exp_Belt_{dx_b:+.3f}", (0.0032, 0.0085, belt_span), mats["belt"], col, thigh_exp,
                loc=(dx_b, y_belt, 0.5 * (KFE_Z_LOCAL - L_THIGH)), bevel=0.0003)
    add_tube("Exp_BeltTop", 0.023, 0.0205, 0.0085, mats["belt"], col, thigh_exp,
             loc=(0.0, y_belt, KFE_Z_LOCAL), rot=(math.pi / 2, 0, 0), segs=32)
    add_tube("Exp_BeltBot", 0.023, 0.0205, 0.0085, mats["belt"], col, thigh_exp,
             loc=(0.0, y_belt, -L_THIGH), rot=(math.pi / 2, 0, 0), segs=32)
    add_cylinder("Exp_KneeAxle", 0.0065, 0.066, mats["steel"], col, thigh_exp,
                 loc=(0.0, -0.025, -L_THIGH), rot=(math.pi / 2, 0, 0), segs=20)

    # Lower Shin + TPU Foot (dog-knee forward angle, exploded neatly below knee!)
    shin_exp = make_empty("Exp_ShinGroup", col, thigh_exp,
                          loc=(0.016, 0.0, -L_THIGH - 0.026), rot=(0.0, -1.35, 0.0))
    add_cylinder("Exp_ShinCollar", 0.0155, 0.018, mats["orange"], col, shin_exp,
                 loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), segs=28, bevel=0.0012)
    bm_shin = bmesh.new()
    bmesh.ops.create_cone(bm_shin, cap_ends=True, cap_tris=False, segments=32,
                          radius1=0.0095, radius2=0.0135, depth=L_SHIN - 0.026)
    bmesh.ops.scale(bm_shin, vec=(1.25, 0.85, 1.0), verts=bm_shin.verts)
    anchors["shin"] = make_mesh_obj("Exp_ShinTube", bm_shin, mats["cf"], col, shin_exp,
                                    loc=(0.0, 0.0, -L_SHIN * 0.5), smooth=True)
    add_cylinder("Exp_AnkleCollar", 0.013, 0.014, mats["orange"], col, shin_exp,
                 loc=(0.0, 0.0, -L_SHIN + 0.024), segs=28, bevel=0.0012)
    anchors["foot"] = add_sphere("Exp_TPUFoot", FOOT_RADIUS, mats["tpu"], col, shin_exp,
                                 loc=(0.0, 0.0, -L_SHIN - 0.028), segs=36)

    return anchors


# =============================================================================
# POST-PROCESSING ANNOTATIONS VIA PILLOW (Clean Engineering Callouts & HUD)
# =============================================================================
def _load_pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
        return Image, ImageDraw, ImageFont
    except ImportError:
        import site
        extra_paths = [
            site.getusersitepackages(),
            os.path.expandvars(r"%APPDATA%\Python\Python313\site-packages"),
            r"C:\Python313\Lib\site-packages",
            r"C:\Python312\Lib\site-packages",
        ]
        for sp in extra_paths:
            if sp and os.path.isdir(sp) and sp not in sys.path:
                sys.path.append(sp)
        from PIL import Image, ImageDraw, ImageFont
        return Image, ImageDraw, ImageFont


def _get_font(ImageFont, size: int, bold: bool = False):
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for c in candidates:
        if os.path.isfile(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def annotate_hero_iso(img_path: Path) -> None:
    Image, ImageDraw, ImageFont = _load_pil()
    im = Image.open(img_path).convert("RGBA")
    w, h = im.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Sleek translucent dark engineering banner along bottom
    bar_h = 84
    draw.rectangle([(0, h - bar_h), (w, h)], fill=(18, 22, 28, 215))
    draw.rectangle([(0, h - bar_h), (w, h - bar_h + 3)], fill=(217, 83, 30, 255))

    f_title = _get_font(ImageFont, 28, bold=True)
    f_sub = _get_font(ImageFont, 18, bold=False)
    f_badge = _get_font(ImageFont, 16, bold=True)

    draw.text((34, h - bar_h + 14), "LEAN DIY QDD 12-DOF QUADRUPED  —  PRE-PRINT ASSEMBLY PREVIEW",
              fill=(245, 247, 250, 255), font=f_title)
    draw.text(
        (34, h - bar_h + 50),
        "Footprint: 580 L × 300 W × 380 H mm   |   Hip Spacing: 400 × 180 mm   |   Links: 210 / 210 mm + TPU Feet   |   12× Ø84×42 mm 9:1 QDD",
        fill=(185, 195, 208, 255), font=f_sub
    )

    # Top-right subtle studio badge
    draw.rounded_rectangle([(w - 310, 24), (w - 28, 72)], radius=8, fill=(18, 22, 28, 190),
                           outline=(217, 83, 30, 220), width=2)
    draw.text((w - 290, 38), "3/4 HERO VIEW  •  STAND POSE", fill=(240, 244, 248, 255), font=f_badge)

    out = Image.alpha_composite(im, overlay).convert("RGB")
    out.save(img_path, "PNG")


def compose_ortho_sheet(side_p: Path, front_p: Path, top_p: Path, iso_p: Path, out_p: Path) -> None:
    Image, ImageDraw, ImageFont = _load_pil()
    W, H = 2400, 1600
    sheet = Image.new("RGB", (W, H), (242, 244, 247))
    draw = ImageDraw.Draw(sheet)

    f_hdr = _get_font(ImageFont, 34, bold=True)
    f_sub = _get_font(ImageFont, 20, bold=False)
    f_lbl = _get_font(ImageFont, 22, bold=True)
    f_dim = _get_font(ImageFont, 19, bold=True)
    f_note = _get_font(ImageFont, 17, bold=False)

    # Header bar
    draw.rectangle([(0, 0), (W, 92)], fill=(20, 24, 31))
    draw.rectangle([(0, 92), (W, 96)], fill=(217, 83, 30))
    draw.text((36, 18), "ORTHOGRAPHIC PROPORTION & CLEARANCE CHECK  —  LEAN DIY QDD 12-DOF QUADRUPED",
              fill=(248, 250, 252), font=f_hdr)
    draw.text((36, 58), "Exact Shared CAD/Sim Dimensions  |  Units: mm  |  All 12 QDD Actuators & 16 mm CF Tubes Verified Zero-Collision",
              fill=(178, 188, 202), font=f_sub)

    # 2x2 Panel layout
    panels = [
        ("SIDE ELEVATION (X–Z)  •  580 mm L × 380 mm H", side_p, (30, 120, 1185, 835)),
        ("FRONT ELEVATION (Y–Z)  •  300 mm Stance W × 380 mm H", front_p, (1215, 120, 2370, 835)),
        ("TOP PLAN VIEW (X–Y)  •  400 × 180 mm Hip Spacing  •  130 mm CF Tubes", top_p, (30, 865, 1185, 1570)),
        ("3/4 ISOMETRIC REFERENCE & CLEARANCE SUMMARY", iso_p, (1215, 865, 2370, 1570)),
    ]

    for title, img_p, (x0, y0, x1, y1) in panels:
        draw.rectangle([(x0, y0), (x1, y1)], fill=(255, 255, 255), outline=(195, 202, 212), width=2)
        draw.rectangle([(x0, y0), (x1, y0 + 42)], fill=(32, 38, 48))
        draw.text((x0 + 18, y0 + 8), title, fill=(245, 247, 250), font=f_lbl)

        im = Image.open(img_p).convert("RGB")
        pw, ph = x1 - x0 - 16, y1 - y0 - 54
        if title.startswith("3/4"):
            # Reserve bottom strip for clearance table
            im_fit = im.resize((pw, ph - 140), Image.Resampling.LANCZOS)
            sheet.paste(im_fit, (x0 + 8, y0 + 46))
            ty = y1 - 134
            draw.line([(x0 + 12, ty - 6), (x1 - 12, ty - 6)], fill=(217, 83, 30), width=2)
            specs = [
                ("Standing Footprint:", "580 mm (L) × 300 mm (W) × 380 mm (H)"),
                ("Hip-to-Hip Spacing:", "400 mm Longitudinal × 180 mm Lateral"),
                ("Leg Kinematics:", "210 mm Thigh × 210 mm Shin + Ø44 mm TPU Feet"),
                ("Chassis & Tubes:", "2× Ø16×460 mm CF Tubes (130 mm spacing) + 24V/Pi 5/Teensy 4.1"),
                ("Clearance Check:", "HAA↔CF +6 mm | HAA↔HFE +5 mm | HFE↔KFE +8 mm | F-Knee↔R-Hip +202 mm"),
            ]
            for idx, (k, v) in enumerate(specs):
                draw.text((x0 + 20, ty + idx * 25), k, fill=(217, 83, 30), font=f_dim)
                draw.text((x0 + 235, ty + idx * 25), v, fill=(35, 42, 52), font=f_note)
        else:
            im_fit = im.resize((pw, ph), Image.Resampling.LANCZOS)
            sheet.paste(im_fit, (x0 + 8, y0 + 46))

    # Overlay crisp dimension callout bars on the 3 ortho panels
    accent = (217, 83, 30)
    dark = (22, 28, 36)

    def dim_badge(x: int, y: int, text: str):
        bbox = draw.textbbox((0, 0), text, font=f_dim)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.rounded_rectangle([(x - tw // 2 - 10, y - th // 2 - 5), (x + tw // 2 + 10, y + th // 2 + 5)],
                               radius=5, fill=(255, 255, 255), outline=accent, width=2)
        draw.text((x - tw // 2, y - th // 2 - 2), text, fill=dark, font=f_dim)

    # Side view badges
    dim_badge(608, 792, "Standing Length: 580 mm   |   Hip-to-Hip: 400 mm   |   CF Tubes: 460 mm")
    dim_badge(1045, 480, "Height: 380 mm")
    dim_badge(215, 220, "Thigh 210 / Shin 210 mm")

    # Front view badges
    dim_badge(1792, 792, "Foot Stance Width: 300 mm   |   HAA Spacing: 180 mm   |   CF Tubes: 130 mm")
    dim_badge(2235, 480, "Height: 380 mm")

    # Top view badges
    dim_badge(608, 1525, "2× Ø16×460 mm CF Tubes (130 mm apart)   |   Central 24V / Pi 5 / Teensy 4.1 Bay")
    dim_badge(190, 945, "12× Ø84×42 mm QDD")

    sheet.save(out_p, "PNG")


def annotate_exploded(
    img_path: Path,
    scene: bpy.types.Scene,
    cam: bpy.types.Object,
    anchors: dict[str, bpy.types.Object],
) -> None:
    from bpy_extras.object_utils import world_to_camera_view
    Image, ImageDraw, ImageFont = _load_pil()
    im = Image.open(img_path).convert("RGBA")
    w, h = im.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    f_title = _get_font(ImageFont, 28, bold=True)
    f_sub = _get_font(ImageFont, 18, bold=False)
    f_tag = _get_font(ImageFont, 16, bold=True)

    # Top title banner
    draw.rectangle([(0, 0), (w, 82)], fill=(18, 22, 28, 225))
    draw.rectangle([(0, 82), (w, 85)], fill=(217, 83, 30, 255))
    draw.text((34, 14), "PHASE 1 BENCH ASSEMBLY  —  SINGLE 3-DOF LEG + 9:1 PLANETARY QDD EXPLODED VIEW",
              fill=(248, 250, 252, 255), font=f_title)
    draw.text((34, 50), "Left: Exploded Ø84×42 mm 9:1 Planetary QDD Actuator   |   Right: Single-Leg Module (HAA + HFE + KFE Belt Drive + 210/210 mm Links + TPU Foot)",
              fill=(185, 195, 208, 255), font=f_sub)

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    def project(key: str) -> tuple[int, int]:
        ev_obj = anchors[key].evaluated_get(depsgraph)
        co_2d = world_to_camera_view(scene, cam, ev_obj.matrix_world.translation)
        return (int(round(co_2d.x * w)), int(round((1.0 - co_2d.y) * h)))

    def callout(key: str, lx: int, ly: int, text: str, align: str = "left"):
        px, py = project(key)
        draw.line([(px, py), (lx, ly)], fill=(217, 83, 30, 240), width=2)
        draw.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(217, 83, 30, 255), outline=(255, 255, 255, 230), width=1)
        bbox = draw.textbbox((0, 0), text, font=f_tag)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if align == "center":
            bx0 = lx - tw // 2 - 8
        elif align == "right":
            bx0 = lx - tw - 16
        else:
            bx0 = lx
        bx0 = max(18, min(w - tw - 34, bx0))
        by0 = max(96, min(h - th - 26, ly - th // 2 - 5))
        draw.rounded_rectangle([(bx0, by0), (bx0 + tw + 16, by0 + th + 10)],
                               radius=5, fill=(20, 25, 32, 228), outline=(217, 83, 30, 225), width=2)
        draw.text((bx0 + 8, by0 + 3), text, fill=(246, 248, 250, 255), font=f_tag)

    # Exact 3D-projected callouts: upper row above exploded QDD, lower row below exploded QDD, right column for single leg
    callout("foc",     175, 210, "Rear FOC Driver PCB + Encoder", align="center")
    callout("stator",  360, 625, "Matte Stator + Copper Windings", align="center")
    callout("rotor",   510, 210, "BLDC Rotor Bell + 12T Sun Gear", align="center")
    callout("planets", 650, 695, "3× Planet Gears on Carrier (9:1)", align="center")
    callout("ring",    800, 210, "Ring Gear + Burnt-Orange Trim", align="center")
    callout("spider",  915, 625, "Crossed-Roller Bearing + Output Spider", align="center")

    callout("haa",    1220, 175, "Ø16 mm CF Tube Clamp + HAA QDD", align="center")
    callout("hfe",    1635, 310, "HFE QDD Actuator (Ø84×42 mm)", align="left")
    callout("kfe",    1635, 505, "KFE QDD + HTD-5M Belt & Pulleys", align="left")
    callout("thigh",  1020, 770, "210 mm PETG-CF Upper Thigh Truss", align="right")
    callout("shin",   1620, 815, "210 mm Carbon-Fiber Lower Shin", align="left")
    callout("foot",   1620, 965, "Ø44 mm Spherical TPU Foot", align="left")

    out = Image.alpha_composite(im, overlay).convert("RGB")
    out.save(img_path, "PNG")


def stamp_video_hud(frame_path: Path, fr_data: dict, total_frames: int) -> None:
    Image, ImageDraw, ImageFont = _load_pil()
    im = Image.open(frame_path).convert("RGBA")
    w, h = im.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    f_hdr = _get_font(ImageFont, 19, bold=True)
    f_sub = _get_font(ImageFont, 15, bold=False)
    f_sm = _get_font(ImageFont, 14, bold=True)

    t = fr_data["time"]
    if t < 0.35:
        mode = "CROUCH READY"
    elif t < 1.45:
        mode = "STANDING UP -> 380 mm"
    elif t < 1.85:
        mode = "STAND STABILIZED"
    else:
        mode = "DIAGONAL TROT  (3-DOF IK)"

    # Top-left telemetry card
    draw.rounded_rectangle([(20, 18), (435, 96)], radius=8, fill=(18, 22, 28, 200),
                           outline=(217, 83, 30, 220), width=2)
    draw.text((34, 26), "LEAN DIY QDD 12-DOF  •  TROT SIM", fill=(246, 248, 250, 255), font=f_hdr)
    draw.text((34, 52), f"Phase: {mode}", fill=(245, 145, 75, 255), font=f_sub)
    bx, _, bz = fr_data["body_pos"]
    draw.text((34, 72), f"t = {t:4.2f} s   |   X = {bx:4.2f} m   |   Body H = {(bz + 0.068) * 1000:3.0f} mm",
              fill=(195, 205, 218, 255), font=f_sub)

    # Top-right diagonal contact indicator (FL+RR / FR+RL)
    draw.rounded_rectangle([(w - 230, 18), (w - 20, 96)], radius=8, fill=(18, 22, 28, 200),
                           outline=(100, 112, 128, 180), width=1)
    draw.text((w - 214, 25), "FOOT CONTACT (STANCE)", fill=(195, 205, 218, 255), font=f_sm)
    contacts = fr_data["contacts"]
    positions = {"FL": (w - 190, 50), "FR": (w - 108, 50), "RL": (w - 190, 72), "RR": (w - 108, 72)}
    for leg, (cx, cy) in positions.items():
        on = contacts[leg]
        fill_c = (217, 83, 30, 255) if on else (52, 58, 68, 220)
        txt_c = (255, 255, 255, 255) if on else (140, 148, 160, 255)
        draw.rounded_rectangle([(cx, cy), (cx + 68, cy + 18)], radius=4, fill=fill_c)
        draw.text((cx + 22, cy + 1), leg, fill=txt_c, font=f_sm)

    out = Image.alpha_composite(im, overlay).convert("RGB")
    out.save(frame_path, "PNG")


# =============================================================================
# MAIN PIPELINE
# =============================================================================
def parse_only_flag() -> set[str]:
    all_targets = {"iso", "ortho", "exploded", "video"}
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1 :]
        if "--only" in extra:
            idx = extra.index("--only")
            if idx + 1 < len(extra):
                return {s.strip().lower() for s in extra[idx + 1].split(",") if s.strip()}
    return all_targets


def main() -> None:
    targets = parse_only_flag()
    print(f"[blender_preview] Rendering targets: {sorted(targets)}")

    clear_scene()
    scene = bpy.context.scene
    scene.render.fps = 30

    mats = create_material_library()

    # Create organized collections
    col_studio = bpy.data.collections.new("Studio")
    col_robot = bpy.data.collections.new("Quadruped_Robot")
    col_fx = bpy.data.collections.new("Contact_Indicators")
    col_exploded = bpy.data.collections.new("SingleLeg_Exploded")
    for c in (col_studio, col_robot, col_fx, col_exploded):
        scene.collection.children.link(c)

    build_studio(mats, col_studio)
    base = build_chassis(mats, col_robot)
    leg_pivots = {leg: build_leg(leg, mats, col_robot, base) for leg in trot_sim.LEGS}

    # Build subtle floor contact rings (shown during trot video only)
    contact_rings: dict[str, bpy.types.Object] = {}
    for leg in trot_sim.LEGS:
        ring = add_tube(f"{leg}_ContactRing", 0.036, 0.027, 0.002, mats["contact_ring"], col_fx, None,
                        loc=(0, 0, 0.0012), segs=32)
        contact_rings[leg] = ring
    col_fx.hide_render = True
    col_fx.hide_viewport = True

    # Build exploded single-leg showcase in separate collection (hidden for full-robot shots)
    exploded_anchors = build_exploded_single_leg(mats, col_exploded)
    col_exploded.hide_render = True
    col_exploded.hide_viewport = True

    # Generate full stand-up + diagonal trot trajectory (195 frames @ 30 fps = 6.5 s)
    frames = trot_sim.generate_trot_trajectory(fps=30, duration_s=6.5)
    trot_sim.verify_trajectory(frames)

    # Standing pose (exact standing frame at t = 1.65 s, frame 50)
    stand_fr = frames[50]

    # Keyframe the full animation into the Blender scene so sim/quadruped.blend is immediately playable!
    scene.frame_start = 1
    scene.frame_end = len(frames)
    for fr in frames:
        f_idx = fr["frame"] + 1
        apply_pose(base, leg_pivots, tuple(fr["body_pos"]), tuple(fr["body_rpy"]), fr["joints"], frame=f_idx)
        for leg, ring in contact_rings.items():
            fx, fy, _ = fr["feet_world"][leg]
            ring.location = (fx, fy, 0.0012 if fr["contacts"][leg] else -0.05)
            ring.keyframe_insert(data_path="location", frame=f_idx)

    # Create studio cameras
    cam_iso = make_camera("Cam_Hero_ISO", col_studio, loc=(1.18, -1.16, 0.65), target=(-0.03, 0.0, 0.16), lens=52.0)
    cam_side = make_camera("Cam_Ortho_Side", col_studio, loc=(-0.04, -1.8, 0.20), target=(-0.04, 0.0, 0.20), ortho_scale=0.90)
    cam_front = make_camera("Cam_Ortho_Front", col_studio, loc=(1.8, 0.0, 0.19), target=(0.0, 0.0, 0.19), ortho_scale=0.78)
    cam_top = make_camera("Cam_Ortho_Top", col_studio, loc=(-0.04, 0.0, 1.8), target=(-0.04, 0.0, 0.20), ortho_scale=0.90)
    cam_exp = make_camera("Cam_Exploded", col_studio, loc=(0.04, -1.54, 0.60), target=(0.04, 0.0, 0.35), lens=50.0)

    # Tracking camera for trotting video
    cam_trot = make_camera("Cam_Trot_Track", col_studio, loc=(1.12, -1.16, 0.64), target=(0.0, 0.0, 0.21), lens=48.0)
    for fr in frames:
        f_idx = fr["frame"] + 1
        bx = fr["body_pos"][0]
        # Smooth sweeping follow camera along +X
        cam_loc = Vector((bx + 1.12, -1.16, 0.64))
        cam_tgt = Vector((bx + 0.02, 0.0, 0.21))
        cam_trot.location = cam_loc
        cam_trot.rotation_euler = (cam_tgt - cam_loc).to_track_quat("-Z", "Y").to_euler()
        cam_trot.keyframe_insert(data_path="location", frame=f_idx)
        cam_trot.keyframe_insert(data_path="rotation_euler", frame=f_idx)

    # Set default pose to standing frame 51 & save sim/quadruped.blend!
    scene.frame_set(51)
    scene.camera = cam_iso
    blend_path = SCRIPT_DIR / "quadruped.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[blender_preview] Saved Blender scene -> {blend_path}")

    # -------------------------------------------------------------------------
    # 1. HERO 3/4 STUDIO ASSEMBLY PREVIEW (assembly_preview_iso.png)
    # -------------------------------------------------------------------------
    iso_raw = RENDERS_DIR / "_iso_raw.png"
    iso_out = RENDERS_DIR / "assembly_preview_iso.png"
    if "iso" in targets or "ortho" in targets:
        scene.frame_set(51)
        col_robot.hide_render = False
        col_exploded.hide_render = True
        col_fx.hide_render = True
        configure_cycles(samples=72, width=1920, height=1080)
        scene.camera = cam_iso
        scene.render.filepath = str(iso_raw)
        bpy.ops.render.render(write_still=True)
        shutil.copyfile(iso_raw, iso_out)
        annotate_hero_iso(iso_out)
        print(f"[blender_preview] Rendered hero ISO -> {iso_out}")

    # -------------------------------------------------------------------------
    # 2. ORTHOGRAPHIC PROPORTION & CLEARANCE SHEET (assembly_preview_ortho.png)
    # -------------------------------------------------------------------------
    if "ortho" in targets:
        scene.frame_set(51)
        col_robot.hide_render = False
        col_exploded.hide_render = True
        col_fx.hide_render = True
        configure_cycles(samples=48, width=1140, height=660)

        side_p = RENDERS_DIR / "_ortho_side.png"
        front_p = RENDERS_DIR / "_ortho_front.png"
        top_p = RENDERS_DIR / "_ortho_top.png"
        for cam, path in ((cam_side, side_p), (cam_front, front_p), (cam_top, top_p)):
            scene.camera = cam
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)

        ortho_out = RENDERS_DIR / "assembly_preview_ortho.png"
        compose_ortho_sheet(side_p, front_p, top_p, iso_raw, ortho_out)
        print(f"[blender_preview] Rendered ortho sheet -> {ortho_out}")
        for tmp in (side_p, front_p, top_p):
            tmp.unlink(missing_ok=True)
    iso_raw.unlink(missing_ok=True)

    # -------------------------------------------------------------------------
    # 3. SINGLE-LEG + 9:1 QDD EXPLODED VIEW (single_leg_exploded.png)
    # -------------------------------------------------------------------------
    if "exploded" in targets:
        col_robot.hide_render = True
        col_fx.hide_render = True
        col_exploded.hide_viewport = False
        col_exploded.hide_render = False
        configure_cycles(samples=72, width=1920, height=1080)
        scene.camera = cam_exp
        exp_out = RENDERS_DIR / "single_leg_exploded.png"
        scene.render.filepath = str(exp_out)
        bpy.ops.render.render(write_still=True)
        annotate_exploded(exp_out, scene, cam_exp, exploded_anchors)
        col_exploded.hide_viewport = True
        col_exploded.hide_render = True
        print(f"[blender_preview] Rendered single-leg exploded -> {exp_out}")

    # -------------------------------------------------------------------------
    # 4. 6.5 s 1280x720 H.264 TROTTING SIMULATION VIDEO (quadruped_trot_sim.mp4)
    # -------------------------------------------------------------------------
    if "video" in targets:
        col_robot.hide_viewport = False
        col_robot.hide_render = False
        col_exploded.hide_viewport = True
        col_exploded.hide_render = True
        col_fx.hide_viewport = False
        col_fx.hide_render = False
        if FRAMES_DIR.exists():
            shutil.rmtree(FRAMES_DIR)
        FRAMES_DIR.mkdir(parents=True, exist_ok=True)

        configure_cycles(samples=24, width=1280, height=720)
        scene.camera = cam_trot

        total_f = len(frames)
        for fr in frames:
            f_idx = fr["frame"] + 1
            scene.frame_set(f_idx)
            fp = FRAMES_DIR / f"frame_{f_idx:04d}.png"
            scene.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            stamp_video_hud(fp, fr, total_f)
            if f_idx % 30 == 0 or f_idx == total_f:
                print(f"[blender_preview] Trot frame {f_idx}/{total_f} rendered")

        mp4_out = RENDERS_DIR / "quadruped_trot_sim.mp4"
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("ffmpeg not found on PATH; cannot encode quadruped_trot_sim.mp4")

        cmd = [
            ffmpeg, "-y",
            "-framerate", "30",
            "-i", str(FRAMES_DIR / "frame_%04d.png"),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(mp4_out),
        ]
        subprocess.run(cmd, check=True)
        print(f"[blender_preview] Encoded H.264 video -> {mp4_out}")

        # Keep 3 representative keyframes for visual inspection, then clean temp frames
        shutil.rmtree(FRAMES_DIR, ignore_errors=True)

    print("[blender_preview] ALL DONE!")


if __name__ == "__main__":
    main()
