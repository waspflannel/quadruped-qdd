#!/usr/bin/env python3
"""
Blender 5.1 Headless IKEA-Style Technical Line-Art Renderer
===========================================================
Renders all 13 printable STL meshes from `cad/stl/*.stl` plus 10 hero & step-by-step
sub-assembly illustrations directly from the real CAD meshes, with clean matte clay
shading + crisp Freestyle black technical ink outlines on pure white (#FFFFFF).

Usage:
    blender --background --python docs/guide/render_stls.py
    blender --background --python docs/guide/render_stls.py -- --only parts
    blender --background --python docs/guide/render_stls.py -- --only assemblies
    blender --background --python docs/guide/render_stls.py -- --only hero_robot,step_qdd_bearings
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
STL_DIR = REPO_ROOT / "cad" / "stl"
OUT_DIR = Path(__file__).resolve().parent / "renders"
PARTS_OUT = OUT_DIR / "parts"
ASM_OUT = OUT_DIR / "assemblies"

MM = 0.001  # STL coordinates are in mm -> convert to Blender meters


# =============================================================================
# BLENDER 5.1 SCENE & FREESTYLE TECHNICAL LINE-ART ENGINE
# =============================================================================
def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_ikea_renderer(width: int = 800, height: int = 640, samples: int = 24, line_px: float = 1.65) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True  # Composite onto pure #FFFFFF afterwards

    # Use RTX GPU if available, otherwise CPU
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
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPTIX" if device_set and prefs.compute_device_type == "OPTIX" else "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2

    # Standard color management keeps whites crisp & true (no AgX gray clipping)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    # Pure white ambient world lighting (soft technical studio feel)
    world = bpy.data.worlds.new("IKEA_White_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bg.inputs["Strength"].default_value = 0.66

    # Crisp Freestyle technical ink outlines
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = line_px

    vl = scene.view_layers[0]
    fs = vl.freestyle_settings
    fs.mode = "EDITOR"
    fs.crease_angle = math.radians(142.0)

    if len(fs.linesets) == 0:
        ls = fs.linesets.new("IKEA_Ink")
    else:
        ls = fs.linesets[0]
        ls.name = "IKEA_Ink"

    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_contour = True
    ls.select_external_contour = True
    ls.select_edge_mark = False
    ls.select_material_boundary = True
    ls.visibility = "VISIBLE"

    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("IKEA_Ink_Style")
    style = ls.linestyle
    style.color = (0.06, 0.07, 0.09)
    style.alpha = 1.0
    style.thickness = line_px
    style.caps = "ROUND"
    style.chaining = "PLAIN"
    style.use_same_object = False


def add_studio_lights() -> None:
    # Key light (top-front-left) for gentle IKEA technical shading
    key_data = bpy.data.lights.new("KeyLight", type="SUN")
    key_data.energy = 1.90
    key_data.angle = math.radians(20.0)
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.rotation_euler = Euler((math.radians(42), math.radians(18), math.radians(-35)), "XYZ")

    # Soft fill light from opposite side
    fill_data = bpy.data.lights.new("FillLight", type="SUN")
    fill_data.energy = 0.55
    fill_data.angle = math.radians(45.0)
    fill_obj = bpy.data.objects.new("FillLight", fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = Euler((math.radians(60), math.radians(-20), math.radians(135)), "XYZ")


# =============================================================================
# TECHNICAL CLAY MATERIALS (IKEA HIGH-CONTRAST B&W + SUBTLE TINTS)
# =============================================================================
def make_clay_mat(name: str, rgb: tuple[float, float, float], roughness: float = 0.72, metallic: float = 0.0) -> bpy.types.Material:
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def get_mats() -> dict[str, bpy.types.Material]:
    return {
        "printed": make_clay_mat("Mat_Printed", (0.89, 0.91, 0.94), roughness=0.74),
        "printed_alt": make_clay_mat("Mat_PrintedAlt", (0.81, 0.85, 0.90), roughness=0.72),
        "gear": make_clay_mat("Mat_Gear", (0.84, 0.88, 0.93), roughness=0.68),
        "tpu": make_clay_mat("Mat_TPU", (0.68, 0.71, 0.75), roughness=0.82),
        "bearing_steel": make_clay_mat("Mat_BearingSteel", (0.74, 0.78, 0.83), roughness=0.35, metallic=0.35),
        "bearing_seal": make_clay_mat("Mat_BearingSeal", (0.28, 0.31, 0.36), roughness=0.65),
        "motor_body": make_clay_mat("Mat_Motor", (0.42, 0.45, 0.50), roughness=0.45, metallic=0.25),
        "copper": make_clay_mat("Mat_Copper", (0.84, 0.52, 0.30), roughness=0.42, metallic=0.35),
        "pcb": make_clay_mat("Mat_PCB", (0.66, 0.82, 0.72), roughness=0.58),
        "pcb_blue": make_clay_mat("Mat_PCB_Blue", (0.62, 0.76, 0.90), roughness=0.55),
        "cf_tube": make_clay_mat("Mat_CFTube", (0.36, 0.39, 0.44), roughness=0.45),
        "belt": make_clay_mat("Mat_Belt", (0.25, 0.27, 0.31), roughness=0.75),
        "pulley": make_clay_mat("Mat_Pulley", (0.78, 0.81, 0.85), roughness=0.35, metallic=0.30),
        "lipo": make_clay_mat("Mat_LiPo", (0.58, 0.68, 0.82), roughness=0.55),
        "accent_blue": make_clay_mat("Mat_AccentBlue", (0.14, 0.45, 0.82), roughness=0.50),
        "accent_orange": make_clay_mat("Mat_AccentOrange", (0.90, 0.42, 0.12), roughness=0.50),
        "desk": make_clay_mat("Mat_Desk", (0.96, 0.95, 0.93), roughness=0.85),
    }


def assign_mat(obj: bpy.types.Object, mat: bpy.types.Material) -> None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def smooth_mesh(obj: bpy.types.Object) -> None:
    mesh = obj.data
    # Mark faces smooth, rely on Freestyle crease_angle for sharp lines & Cycles shading
    for p in mesh.polygons:
        p.use_smooth = False


def load_stl(stem: str, mat: bpy.types.Material, name: str | None = None, mirror_x: bool = False) -> bpy.types.Object:
    path = STL_DIR / f"{stem}.stl"
    if not path.exists():
        raise FileNotFoundError(f"Missing STL: {path}")
    bpy.ops.wm.stl_import(filepath=str(path), global_scale=1.0)
    obj = bpy.context.active_object
    # Bake mm -> m (and optional X-mirror) directly into mesh vertices so obj.scale stays (1,1,1)
    sx = -MM if mirror_x else MM
    obj.data.transform(Matrix.Diagonal((sx, MM, MM, 1.0)))
    if mirror_x:
        obj.data.flip_normals()
    obj.scale = (1.0, 1.0, 1.0)
    if name:
        obj.name = name
    assign_mat(obj, mat)
    return obj


# =============================================================================
# SIMPLE HARDWARE PRIMITIVES (BEARINGS, MOTOR, PCB, CF TUBE, BELT, LIPO)
# =============================================================================
def add_cylinder(name: str, r: float, h: float, loc=(0, 0, 0), rot=(0, 0, 0), segs: int = 48, mat=None) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        assign_mat(obj, mat)
    return obj


def add_box(name: str, size: tuple[float, float, float], loc=(0, 0, 0), rot=(0, 0, 0), mat=None) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if mat:
        assign_mat(obj, mat)
    return obj


def add_hollow_ring(name: str, r_out: float, r_in: float, h: float, mat, segs: int = 48) -> bpy.types.Object:
    bm = bmesh.new()
    top_out, top_in, bot_out, bot_in = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        top_out.append(bm.verts.new((r_out * ca, r_out * sa, h / 2)))
        top_in.append(bm.verts.new((r_in * ca, r_in * sa, h / 2)))
        bot_out.append(bm.verts.new((r_out * ca, r_out * sa, -h / 2)))
        bot_in.append(bm.verts.new((r_in * ca, r_in * sa, -h / 2)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((top_out[i], top_out[j], top_in[j], top_in[i]))
        bm.faces.new((bot_in[i], bot_in[j], bot_out[j], bot_out[i]))
        bm.faces.new((bot_out[i], bot_out[j], top_out[j], top_out[i]))
        bm.faces.new((top_in[i], top_in[j], bot_in[j], bot_in[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    assign_mat(obj, mat)
    return obj


def add_bearing(name: str, id_mm: float, od_mm: float, w_mm: float, mats: dict, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)) -> bpy.types.Object:
    empty = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(empty)
    empty.location = Vector(loc) * MM
    empty.rotation_euler = Euler(rot, "XYZ")
    if parent:
        empty.parent = parent

    r_in = (id_mm / 2.0) * MM
    r_out = (od_mm / 2.0) * MM
    r_mid1 = r_in + (r_out - r_in) * 0.28
    r_mid2 = r_out - (r_out - r_in) * 0.28
    h = w_mm * MM

    outer = add_hollow_ring(f"{name}_outer", r_out, r_mid2, h, mats["bearing_steel"])
    inner = add_hollow_ring(f"{name}_inner", r_mid1, r_in, h, mats["bearing_steel"])
    seal = add_hollow_ring(f"{name}_seal", r_mid2, r_mid1, h * 0.84, mats["bearing_seal"])
    for o in (outer, inner, seal):
        o.parent = empty
    return empty


def add_5008_motor(name: str, mats: dict, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)) -> bpy.types.Object:
    empty = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(empty)
    empty.location = Vector(loc) * MM
    empty.rotation_euler = Euler(rot, "XYZ")
    if parent:
        empty.parent = parent

    # Outer rotor bell (OD 58 mm, H 17 mm) + copper stator glimpse + rear shaft
    bell = add_hollow_ring(f"{name}_bell", 29.0 * MM, 25.0 * MM, 14.0 * MM, mats["motor_body"])
    bell.location = (0, 0, 10.0 * MM)
    cap = add_cylinder(f"{name}_cap", 29.0 * MM, 3.0 * MM, loc=(0, 0, 17.5 * MM), mat=mats["motor_body"])
    stator = add_cylinder(f"{name}_stator", 24.5 * MM, 10.0 * MM, loc=(0, 0, 8.0 * MM), mat=mats["copper"])
    base = add_cylinder(f"{name}_base", 22.0 * MM, 3.0 * MM, loc=(0, 0, 1.5 * MM), mat=mats["bearing_steel"])
    for o in (bell, cap, stator, base):
        o.parent = empty
    return empty


def add_xdrive_pcb(name: str, mats: dict, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)) -> bpy.types.Object:
    empty = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(empty)
    empty.location = Vector(loc) * MM
    empty.rotation_euler = Euler(rot, "XYZ")
    if parent:
        empty.parent = parent

    pcb = add_box(f"{name}_pcb", (63 * MM, 58 * MM, 1.8 * MM), mat=mats["pcb"])
    mcu = add_box(f"{name}_mcu", (10 * MM, 10 * MM, 1.4 * MM), loc=(0, 0, -1.5 * MM), mat=mats["bearing_seal"])
    cap1 = add_cylinder(f"{name}_cap1", 4.0 * MM, 8.0 * MM, loc=(-22 * MM, 18 * MM, -4.8 * MM), mat=mats["motor_body"])
    cap2 = add_cylinder(f"{name}_cap2", 4.0 * MM, 8.0 * MM, loc=(-22 * MM, 6 * MM, -4.8 * MM), mat=mats["motor_body"])
    usbc = add_box(f"{name}_usbc", (9 * MM, 7 * MM, 3.2 * MM), loc=(27 * MM, 0, -2.4 * MM), mat=mats["bearing_steel"])
    for o in (pcb, mcu, cap1, cap2, usbc):
        o.parent = empty
    return empty


def add_timing_belt(name: str, center_dist_mm: float, r_mm: float, width_mm: float, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)) -> bpy.types.Object:
    """Closed-loop timing belt wrapped around two pulleys at X=0 and X=center_dist."""
    bm = bmesh.new()
    segs = 24
    r_in = r_mm * MM
    r_out = (r_mm + 2.2) * MM
    cd = center_dist_mm * MM
    w = width_mm * MM
    pts_in, pts_out = [], []
    # Left semicircle around (0,0) from +90 to +270 deg
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * i / segs
        pts_in.append((r_in * math.cos(a), r_in * math.sin(a)))
        pts_out.append((r_out * math.cos(a), r_out * math.sin(a)))
    # Right semicircle around (cd,0) from -90 to +90 deg
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * i / segs
        pts_in.append((cd + r_in * math.cos(a), r_in * math.sin(a)))
        pts_out.append((cd + r_out * math.cos(a), r_out * math.sin(a)))

    n = len(pts_in)
    ti = [bm.verts.new((x, y, w / 2)) for x, y in pts_in]
    to = [bm.verts.new((x, y, w / 2)) for x, y in pts_out]
    bi = [bm.verts.new((x, y, -w / 2)) for x, y in pts_in]
    bo = [bm.verts.new((x, y, -w / 2)) for x, y in pts_out]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((to[i], to[j], ti[j], ti[i]))
        bm.faces.new((bi[i], bi[j], bo[j], bo[i]))
        bm.faces.new((bo[i], bo[j], to[j], to[i]))
        bm.faces.new((ti[i], ti[j], bi[j], bi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    assign_mat(obj, mat)
    obj.location = Vector(loc) * MM
    obj.rotation_euler = Euler(rot, "XYZ")
    if parent:
        obj.parent = parent
    return obj


def add_guide_line(name: str, p0_mm, p1_mm, mat, radius_mm: float = 0.55) -> bpy.types.Object:
    """Thin technical exploded-view alignment axis line."""
    v0 = Vector(p0_mm) * MM
    v1 = Vector(p1_mm) * MM
    diff = v1 - v0
    length = diff.length
    mid = (v0 + v1) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius_mm * MM, depth=length, location=mid)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = diff.normalized().to_track_quat("Z", "Y")
    assign_mat(obj, mat)
    return obj


# =============================================================================
# CAMERA FRAMING HELPER (AUTOMATIC ORTHOGRAPHIC ISOMETRIC FIT)
# =============================================================================
def setup_ortho_camera(
    azimuth_deg: float,
    elevation_deg: float,
    padding: float = 1.18,
    shift_x: float = 0.0,
    shift_y: float = 0.0,
) -> bpy.types.Object:
    bpy.context.view_layer.update()
    # Compute world-space bounding box of all mesh objects
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    corners = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        for c in obj.bound_box:
            wc = obj.matrix_world @ Vector(c)
            corners.append(wc)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)

    center = (min_v + max_v) * 0.5
    diag = (max_v - min_v).length
    dist = max(diag * 3.0, 0.5)

    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    cam_dir = Vector((
        math.cos(el) * math.cos(az),
        math.cos(el) * math.sin(az),
        math.sin(el),
    ))

    cam_data = bpy.data.cameras.new("IKEA_Cam")
    cam_data.type = "ORTHO"
    cam_data.clip_start = 0.001
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new("IKEA_Cam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = center + cam_dir * dist

    direction = (center - cam_obj.location).normalized()
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj
    bpy.context.view_layer.update()

    # Project all bbox corners into camera local XY to compute exact ortho_scale
    inv_m = cam_obj.matrix_world.inverted()
    xs, ys = [], []
    for wc in corners:
        lc = inv_m @ wc
        xs.append(lc.x)
        ys.append(lc.y)

    span_x = max(xs) - min(xs)
    span_y = max(ys) - min(ys)
    # Re-center camera target precisely on projected midpoint
    mid_x = 0.5 * (max(xs) + min(xs))
    mid_y = 0.5 * (max(ys) + min(ys))
    world_offset = cam_obj.matrix_world.to_3x3() @ Vector((mid_x, mid_y, 0.0))
    cam_obj.location += world_offset

    res_x = bpy.context.scene.render.resolution_x
    res_y = bpy.context.scene.render.resolution_y
    aspect = res_x / res_y
    # Blender ortho_scale is the width when aspect >= 1, height when aspect < 1
    if aspect >= 1.0:
        ortho_scale = max(span_x, span_y * aspect) * padding
    else:
        ortho_scale = max(span_y, span_x / aspect) * padding

    cam_data.ortho_scale = ortho_scale
    cam_data.shift_x = shift_x
    cam_data.shift_y = shift_y
    return cam_obj


def render_to_white_png(out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(".tmp.png")
    bpy.context.scene.render.filepath = str(tmp_path)
    bpy.ops.render.render(write_still=True)

    # Composite RGBA onto guaranteed pure #FFFFFF using Blender's image API or PIL
    # Blender's Python includes numpy; let's composite cleanly via bpy.data.images or raw
    img = bpy.data.images.load(str(tmp_path))
    w, h = img.size
    import numpy as np
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    rgb = px[:, :, :3]
    alpha = px[:, :, 3:4]
    comp = rgb * alpha + (1.0 - alpha) * 1.0
    comp_rgba = np.concatenate([comp, np.ones((h, w, 1), dtype=np.float32)], axis=2)

    out_img = bpy.data.images.new("CompWhite", width=w, height=h, alpha=False)
    out_img.pixels[:] = comp_rgba.ravel()
    out_img.filepath_raw = str(out_path)
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(img)
    bpy.data.images.remove(out_img)
    try:
        tmp_path.unlink()
    except OSError:
        pass
    print(f"  [RENDERED] {out_path.relative_to(REPO_ROOT)} ({w}x{h})", flush=True)


# =============================================================================
# 1. RENDER ALL 13 INDIVIDUAL STL PARTS (P01 - P13)
# =============================================================================
PART_VIEWS = {
    # stem: (azimuth_deg, elevation_deg, rot_xyz_deg, mat_key)
    "qdd_sun_gear": (42, 34, (0, 0, 0), "gear"),
    "qdd_planet_gear": (40, 38, (0, 0, 0), "gear"),
    "qdd_ring_housing": (48, 36, (0, 0, 0), "printed"),
    "qdd_planet_carrier": (38, 34, (0, 0, 0), "gear"),
    "qdd_motor_backplate": (45, 38, (0, 0, 0), "printed"),
    "hip_abad_bracket": (38, 28, (0, 0, 0), "printed"),
    "hip_pitch_yoke": (42, 30, (0, 0, 0), "printed"),
    "thigh_link_210mm": (52, 42, (0, 0, 15), "printed"),
    "shin_link_210mm": (55, 42, (0, 0, 18), "printed"),
    "foot_pad_tpu": (42, 26, (0, 0, 0), "tpu"),
    "chassis_tube_clamp": (44, 30, (0, 0, 0), "printed"),
    "electronics_battery_tray": (42, 32, (0, 0, 0), "printed"),
    "phase1_test_bench_stand": (40, 26, (90, 0, -25), "printed"),
}


def render_single_part(stem: str) -> None:
    az, el, rot_deg, mat_key = PART_VIEWS[stem]
    clear_scene()
    configure_ikea_renderer(width=760, height=580, samples=20, line_px=1.6)
    add_studio_lights()
    mats = get_mats()
    obj = load_stl(stem, mats[mat_key])
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    setup_ortho_camera(azimuth_deg=az, elevation_deg=el, padding=1.20)
    render_to_white_png(PARTS_OUT / f"{stem}.png")


# =============================================================================
# REUSABLE SUB-ASSEMBLY BUILDERS (FROM REAL STLS!)
# =============================================================================
def build_qdd_assembled(name: str, mats: dict, parent=None, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0), include_xdrive: bool = True) -> bpy.types.Object:
    """Assembled 9:1 QDD actuator: local Z=0 rear of housing, Z=42 front of housing, Z=44.5 carrier output."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = Vector(loc_mm) * MM
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if parent:
        root.parent = parent

    housing = load_stl("qdd_ring_housing", mats["printed"], f"{name}_housing")
    housing.parent = root

    carrier = load_stl("qdd_planet_carrier", mats["gear"], f"{name}_carrier")
    carrier.parent = root
    carrier.location = Vector((0, 0, 44.5)) * MM
    carrier.rotation_euler = Euler((math.pi, 0, 0), "XYZ")

    add_bearing(f"{name}_b6808", 40, 52, 7, mats, parent=root, loc=(0, 0, 38.5))

    back = load_stl("qdd_motor_backplate", mats["printed_alt"], f"{name}_backplate")
    back.parent = root
    back.location = Vector((0, 0, -5.5)) * MM

    if include_xdrive:
        add_xdrive_pcb(f"{name}_xdrive", mats, parent=root, loc=(0, 0, -10.5))

    return root


def build_leg_assembled(
    name: str,
    mats: dict,
    side_sign: float = 1.0,  # +1 for Left (FL/RL), -1 for Right (FR/RR)
    hip_pitch_deg: float = 38.0,
    knee_pitch_deg: float = -76.0,
    parent=None,
    loc_mm=(0, 0, 0),
    rot_deg=(0, 0, 0),
) -> bpy.types.Object:
    """Complete 3-DOF leg built from real STLs.
    Local origin = Ab/Ad QDD housing front face at Ab/Ad axis (pointing along +X toward Hip Pitch).
    Actually let's orient in robot frame:
      Origin = Ab/Ad axis at clamp face; Hip Pitch axis at (X=0, Y=side_sign*55, Z=0) approx.
    We build cleanly in hip_abad_bracket's frame and orient to robot coordinates!
    """
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = Vector(loc_mm) * MM
    root.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if parent:
        root.parent = parent

    # In robot frame: Ab/Ad axis along X, Hip Pitch axis along Y (outward = +Y for left, -Y for right)
    # In hip_abad_bracket STL: Ab/Ad axis along X (at Z=48, X=-54), Hip Pitch axis along Z (at X=0, Y=0)
    # Transform from bracket STL to robot frame (for Left leg, side_sign=+1):
    #   Map STL +X -> robot +X (forward), STL +Z -> robot +Y (left/outward), STL +Y -> robot -Z (down)
    #   Wait: rotating -90 deg around X maps:
    #     STL X -> +X
    #     STL Y -> -Z
    #     STL Z -> +Y
    #   Check right-hand rule: X x (-Z) = +Y -> Det = +1!
    #   In that rotated frame:
    #     Ab/Ad axis is at (Y=+48, Z=0), face at X=-54;
    #     Hip Pitch axis is at (X=0, Z=0) along Y!
    #   If we shift bracket by (X=+54, Y=-48, Z=0) after -90X rotation, then:
    #     Ab/Ad face is at (X=0, Y=0, Z=0)!
    #     Hip Pitch axis is at (X=+54, Y=+48, Z=0)!
    # For Right leg (side_sign=-1), mirror along Y (scale Y = -1 on a leg parent? Better: flip 180° around X
    # or mirror Y cleanly on bracket + yoke so knees still bend backward!).
    leg_frame = bpy.data.objects.new(f"{name}_frame", None)
    bpy.context.collection.objects.link(leg_frame)
    leg_frame.parent = root

    # Ab/Ad QDD sits with housing front at X=0 (body extends into X=-42..0)
    abad_qdd = build_qdd_assembled(f"{name}_abad_qdd", mats, parent=leg_frame, loc_mm=(-42.0, 0.0, 0.0), rot_deg=(0, 90, 0))

    # Bracket frame:
    # For Left leg (side_sign=+1): rot +90X maps STL (x,y,z) -> (x, -z, +y).
    #   Placed at (+54, +48, 0): Ab/Ad plate (STL -54,0,+48) lands at (0, 0, 0) FLUSH on Ab/Ad QDD!
    #   Hip Pitch flange (STL 0,0,0) lands at (+54, +48, 0) OUTWARD!
    #   Downward (-Z robot) is STL -Y (-90 deg); backward (-X robot) is STL -X (180 deg) -> thigh angle = -90 - hip_pitch_deg!
    # For Right leg (side_sign=-1): rot -90X maps STL (x,y,z) -> (x, +z, -y).
    #   Placed at (+54, -48, 0): Ab/Ad plate (STL -54,0,+48) lands at (0, 0, 0) FLUSH on Ab/Ad QDD!
    #   Hip Pitch flange (STL 0,0,0) lands at (+54, -48, 0) OUTWARD!
    #   Downward (-Z robot) is STL +Y (+90 deg); backward (-X robot) is STL -X (180 deg) -> thigh angle = +90 + hip_pitch_deg!
    brk_pivot = bpy.data.objects.new(f"{name}_brk_pivot", None)
    bpy.context.collection.objects.link(brk_pivot)
    brk_pivot.parent = leg_frame
    brk_pivot.location = Vector((54.0, side_sign * 48.0, 0.0)) * MM
    if side_sign > 0:
        brk_pivot.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    else:
        brk_pivot.rotation_euler = Euler((math.radians(-90.0), 0.0, 0.0), "XYZ")

    brk = load_stl("hip_abad_bracket", mats["printed"], f"{name}_bracket")
    brk.parent = brk_pivot

    # Hip Pitch QDD bolts to bracket Z=0 (body in Z>0? No, motor in Z<0 = OUTWARD, carrier output reaches into Z>0?
    # Wait: bracket base is Z=0..8, gussets/AbAd are in Z>0 (INWARD). So Hip Pitch QDD motor sits in Z>0 (inward, clearing X=-54!)
    # or Z<0 (outward). Putting motor in Z<0 keeps thigh/yoke cleanly on Z>0? No, if thigh is on Z<0 (OUTWARD), it clears the chassis!
    # So flip Hip Pitch QDD to bolt on Z=8 facing -Z (motor body INWARD at Z=8..50, carrier output OUTWARD at Z=-2.5)!
    # Check: Ab/Ad vertical plate is at X=-54..-46; QDD radius is 42 mm < 46 mm -> 4 mm clearance!
    hip_qdd = build_qdd_assembled(f"{name}_hip_qdd", mats, parent=brk_pivot, loc_mm=(0, 0, 50.0), rot_deg=(180, 0, 0))

    hip_rot = bpy.data.objects.new(f"{name}_hip_rot", None)
    bpy.context.collection.objects.link(hip_rot)
    hip_rot.parent = brk_pivot
    # Flip hip_rot 180X so yoke & thigh extend OUTWARD along -Z (STL -Z = outward +Y for Left, -Y for Right)!
    # After 180X flip: local +X = STL +X (+X robot), local +Y = STL -Y, local +Z = STL -Z (outward)!
    # For Left leg (brk rot +90X): STL -Y = robot -Z (downward) -> local +Y = downward (+90 deg)!
    #   Tilting thigh BACKWARD (-X) = rotating past +90 toward 180: +90 + hip_pitch_deg!
    # For Right leg (brk rot -90X): STL +Y = robot -Z (downward) -> local -Y = downward (-90 deg)!
    #   Tilting thigh BACKWARD (-X) = rotating past -90 toward -180: -90 - hip_pitch_deg!
    ang_hip = (90.0 + hip_pitch_deg) if side_sign > 0 else (-90.0 - hip_pitch_deg)
    hip_rot.rotation_euler = Euler((math.pi, 0, math.radians(-ang_hip)), "XYZ")

    yoke = load_stl("hip_pitch_yoke", mats["printed_alt"], f"{name}_yoke")
    yoke.parent = hip_rot

    thigh = load_stl("thigh_link_210mm", mats["printed"], f"{name}_thigh")
    thigh.parent = hip_rot
    thigh.location = Vector((0, 0, 13.15)) * MM

    # Knee QDD bolted to thigh knee flange at (210, 0, 13.15) with body INWARD (-Z in hip_rot)
    knee_qdd = build_qdd_assembled(f"{name}_knee_qdd", mats, parent=hip_rot, loc_mm=(210.0, 0.0, 13.15 - 42.0))

    # Knee timing belt visual accent (20T pulley on hip-side + 20T on knee + 480-3M-09 belt along outer thigh face)
    p1 = add_cylinder(f"{name}_pulley1", 9.6 * MM, 10.0 * MM, loc=(0, 0, 38.0 * MM), mat=mats["pulley"])
    p1.parent = hip_rot
    p2 = add_cylinder(f"{name}_pulley2", 9.6 * MM, 10.0 * MM, loc=(210.0 * MM, 0, 38.0 * MM), mat=mats["pulley"])
    p2.parent = hip_rot
    add_timing_belt(f"{name}_belt", 210.0, 9.6, 9.0, mats["belt"], parent=hip_rot, loc=(0, 0, 38.0))

    # Shin rotates around knee axis (210, 0) in hip_rot frame
    knee_rot = bpy.data.objects.new(f"{name}_knee_rot", None)
    bpy.context.collection.objects.link(knee_rot)
    knee_rot.parent = hip_rot
    knee_rot.location = Vector((210.0, 0.0, 13.15 + 10.0)) * MM
    ang_knee = knee_pitch_deg if side_sign > 0 else -knee_pitch_deg
    knee_rot.rotation_euler = Euler((0, 0, math.radians(ang_knee)), "XYZ")

    # Shin STL: body Z=0..14, neck Z=14..22.5. Flip 180X so neck reaches -Z into thigh bore, body sits Z=0..14!
    shin = load_stl("shin_link_210mm", mats["printed"], f"{name}_shin")
    shin.parent = knee_rot
    shin.location = Vector((0, 0, 14.0)) * MM
    shin.rotation_euler = Euler((math.pi, 0, 0), "XYZ")

    # Foot pad TPU on shin ankle tenon at X=188..210, Z_mid=7.0
    foot = load_stl("foot_pad_tpu", mats["tpu"], f"{name}_foot")
    foot.parent = knee_rot
    foot.location = Vector((188.0, 0.0, 7.0)) * MM
    foot.rotation_euler = Euler((0, math.radians(90.0), 0), "XYZ")

    return root


# =============================================================================
# 2. HERO & SUB-ASSEMBLY RENDERS (10 TECHNICAL ILLUSTRATIONS)
# =============================================================================
def build_full_robot_scene(mats: dict) -> None:
    """Assemble the complete 12-DOF quadruped from real STLs."""
    # Twin 16 mm OD x 460 mm CF longitudinal tubes at Y = +/- 65, Z = +52
    for tag, sy in (("L", 65.0), ("R", -65.0)):
        t = add_cylinder(f"CF_Tube_{tag}", 8.0 * MM, 460.0 * MM, loc=(0, sy * MM, 52.0 * MM), rot=(0, math.radians(90), 0), mat=mats["cf_tube"])

    # Central electronics & battery tray (STL saddles at Z=54 -> shift Z=-2 so saddles sit at Z=52)
    tray = load_stl("electronics_battery_tray", mats["printed_alt"], "Tray")
    tray.location = Vector((0, 0, -2.0)) * MM

    # 6S LiPo inside lower battery bay (150 x 54 x 42 mm)
    add_box("LiPo_6S", (150 * MM, 52 * MM, 40 * MM), loc=(0, 0, 24 * MM), mat=mats["lipo"])
    # Raspberry Pi 5 + cooler on upper deck
    add_box("Pi5_PCB", (85 * MM, 56 * MM, 2.0 * MM), loc=(-42 * MM, 0, 54 * MM), mat=mats["pcb"])
    add_box("Pi5_Cooler", (62 * MM, 42 * MM, 11 * MM), loc=(-42 * MM, 0, 60.5 * MM), mat=mats["bearing_steel"])
    # Teensy 4.1 + PDB on upper deck
    add_box("Teensy41", (61 * MM, 18 * MM, 2.0 * MM), loc=(48 * MM, -26 * MM, 53 * MM), mat=mats["pcb_blue"])
    add_box("CANPDB", (50 * MM, 50 * MM, 2.5 * MM), loc=(48 * MM, 20 * MM, 54 * MM), mat=mats["motor_body"])
    # Red E-stop button at rear deck
    add_cylinder("EStop_Base", 11 * MM, 10 * MM, loc=(-88 * MM, 0, 56 * MM), mat=mats["bearing_seal"])
    add_cylinder("EStop_Cap", 18 * MM, 8 * MM, loc=(-88 * MM, 0, 65 * MM), mat=mats["accent_orange"])

    # 4x Chassis Tube Clamps + 4x 3-DOF Legs!
    # Clamp STL: Ab/Ad at (0,0) along Z, CF tube at (-25, +52) along Z (Z=0..38)
    # Rotate (90X, 0, 90Z) -> STL +Z maps to robot +X, STL +X maps to robot +Y, STL +Y maps to robot +Z!
    # Wait: let's check rotation matrix for Euler((pi/2, 0, pi/2), 'XYZ'):
    #   Rx(90): (x, y, z) -> (x, -z, y)
    #   Rz(90) after Rx(90): (x, -z, y) -> (z, x, y)!!
    #   Check! STL (X, Y, Z) -> robot (Z, X, Y)!
    #   So STL tube (-25, +52, Z) -> robot (Z, -25, +52)!
    #   Place at robot (X = +146, Y = +90, Z = 0): tube sits at Y = 90 - 25 = +65, Z = +52! EXACT!
    #   For Right side (Y = -90): mirror STL X (scale X = -1) so STL (-25, +52) -> (+25, +52) -> robot Y = -90 + 25 = -65!
    #   And for Rear legs (X = -146): flip along X so Ab/Ad QDD faces backward (X=-146 -> Hip Pitch at X=-200)!
    corners = [
        # (name, x_clamp, y_abad, side_sign, front_sign)
        ("FL", +146.0, +90.0, +1.0, +1.0),
        ("FR", +146.0, -90.0, -1.0, +1.0),
        ("RL", -146.0, +90.0, +1.0, -1.0),
        ("RR", -146.0, -90.0, -1.0, -1.0),
    ]
    for cname, xc, ya, s_sign, f_sign in corners:
        need_mirror = (s_sign < 0) if f_sign > 0 else (s_sign > 0)
        clamp = load_stl("chassis_tube_clamp", mats["printed"], f"Clamp_{cname}", mirror_x=need_mirror)
        # Position clamp sleeve along CF tube inward of Ab/Ad face
        if f_sign > 0:
            clamp.location = Vector((xc - 38.0, ya, 0.0)) * MM
            clamp.rotation_euler = Euler((math.radians(90), 0, math.radians(90)), "XYZ")
            build_leg_assembled(
                f"Leg_{cname}", mats, side_sign=s_sign,
                hip_pitch_deg=36.0, knee_pitch_deg=-72.0,
                loc_mm=(xc, ya, 0.0), rot_deg=(0, 0, 0),
            )
        else:
            clamp.location = Vector((xc + 38.0, ya, 0.0)) * MM
            clamp.rotation_euler = Euler((math.radians(90), 0, math.radians(-90)), "XYZ")
            build_leg_assembled(
                f"Leg_{cname}", mats, side_sign=-s_sign,
                hip_pitch_deg=-36.0, knee_pitch_deg=+72.0,
                loc_mm=(xc, ya, 0.0), rot_deg=(0, 0, 180.0),
            )


def render_hero_robot() -> None:
    clear_scene()
    configure_ikea_renderer(width=1500, height=1020, samples=28, line_px=1.5)
    add_studio_lights()
    mats = get_mats()
    build_full_robot_scene(mats)
    setup_ortho_camera(azimuth_deg=38, elevation_deg=24, padding=1.14)
    render_to_white_png(ASM_OUT / "hero_robot.png")


def render_step_chassis_4legs() -> None:
    clear_scene()
    configure_ikea_renderer(width=1400, height=900, samples=26, line_px=1.45)
    add_studio_lights()
    mats = get_mats()
    build_full_robot_scene(mats)
    setup_ortho_camera(azimuth_deg=52, elevation_deg=44, padding=1.18)
    render_to_white_png(ASM_OUT / "step_chassis_4legs.png")


def render_step_qdd_bearings() -> None:
    """Step 5: Exploded view of pressing 6808-2RS into housing + dual 688-2RS into planet gears."""
    clear_scene()
    configure_ikea_renderer(width=1200, height=740, samples=24, line_px=1.6)
    add_studio_lights()
    mats = get_mats()

    # Left sub-group: Ring housing + 6808-2RS pressing in from top + carrier from bottom
    cx1 = -48.0
    housing = load_stl("qdd_ring_housing", mats["printed"], "Housing")
    housing.location = Vector((cx1, 0, 0)) * MM
    add_bearing("B6808", 40, 52, 7, mats, loc=(cx1, 0, 66.0))
    carrier = load_stl("qdd_planet_carrier", mats["gear"], "Carrier")
    carrier.location = Vector((cx1, 0, -28.0)) * MM
    carrier.rotation_euler = Euler((math.pi, 0, 0), "XYZ")
    add_guide_line("Axis_Main", (cx1, 0, -48), (cx1, 0, 78), mats["accent_blue"], 0.5)

    # Right sub-group: Planet gear + 2x stacked 688-2RS bearings pressing into bore
    cx2 = 42.0
    planet = load_stl("qdd_planet_gear", mats["gear"], "Planet")
    planet.location = Vector((cx2, 0, 12.0)) * MM
    planet.scale = (1.45, 1.45, 1.45)  # Slight detail scale for visual clarity
    add_bearing("B688_1", 8 * 1.45, 16 * 1.45, 5 * 1.45, mats, loc=(cx2, 0, 42.0))
    add_bearing("B688_2", 8 * 1.45, 16 * 1.45, 5 * 1.45, mats, loc=(cx2, 0, 58.0))
    add_guide_line("Axis_Planet", (cx2, 0, -2), (cx2, 0, 72), mats["accent_blue"], 0.45)

    setup_ortho_camera(azimuth_deg=42, elevation_deg=26, padding=1.18)
    render_to_white_png(ASM_OUT / "step_qdd_bearings.png")


def render_step_qdd_geartrain() -> None:
    """Step 6: Exploded planetary gear train along horizontal axis (5008 + sun + 3x planets + carrier + ring)."""
    clear_scene()
    configure_ikea_renderer(width=1300, height=700, samples=24, line_px=1.55)
    add_studio_lights()
    mats = get_mats()

    # Lay out exploded horizontally along +X (rotate parts +90Y so Z->+X)
    r90y = Euler((0, math.radians(90), 0), "XYZ")

    # 1. 5008 motor at X = -85
    add_5008_motor("Motor5008", mats, loc=(-95, 0, 0), rot=(0, math.radians(90), 0))

    # 2. Sun gear at X = -50
    sun = load_stl("qdd_sun_gear", mats["gear"], "SunGear")
    sun.location = Vector((-52, 0, 0)) * MM
    sun.rotation_euler = r90y

    # 3. 3x Planet gears with dual 688 bearings at X = -8
    orbit = 18.9
    for i in range(3):
        a = math.radians(i * 120.0 + 30.0)
        py, pz = orbit * math.cos(a), orbit * math.sin(a)
        pg = load_stl("qdd_planet_gear", mats["gear"], f"Planet_{i}")
        pg.location = Vector((-8, py, pz)) * MM
        pg.rotation_euler = r90y
        add_bearing(f"B688_{i}", 8, 16, 10, mats, loc=(-3, py, pz), rot=(0, math.radians(90), 0))

    # 4. Planet carrier at X = +48 (posts pointing -X toward planets!)
    carrier = load_stl("qdd_planet_carrier", mats["printed_alt"], "Carrier")
    carrier.location = Vector((58, 0, 0)) * MM
    carrier.rotation_euler = Euler((0, math.radians(-90), 0), "XYZ")

    # 5. Ring housing at X = +88
    housing = load_stl("qdd_ring_housing", mats["printed"], "Housing")
    housing.location = Vector((88, 0, 0)) * MM
    housing.rotation_euler = r90y

    add_guide_line("CenterAxis", (-100, 0, 0), (138, 0, 0), mats["accent_blue"], 0.45)

    setup_ortho_camera(azimuth_deg=55, elevation_deg=24, padding=1.15)
    render_to_white_png(ASM_OUT / "step_qdd_geartrain.png")


def render_step_qdd_closing() -> None:
    """Step 7: Rear 3/4 exploded view closing housing with 5008 motor, backplate & MKS XDrive Mini."""
    clear_scene()
    configure_ikea_renderer(width=1250, height=720, samples=24, line_px=1.55)
    add_studio_lights()
    mats = get_mats()

    r90y = Euler((0, math.radians(90), 0), "XYZ")

    # Assembled housing + carrier + 6808 on the right (+X)
    housing = load_stl("qdd_ring_housing", mats["printed"], "Housing")
    housing.location = Vector((36, 0, 0)) * MM
    housing.rotation_euler = r90y
    carrier = load_stl("qdd_planet_carrier", mats["gear"], "Carrier")
    carrier.location = Vector((36 + 44.5, 0, 0)) * MM
    carrier.rotation_euler = Euler((0, math.radians(-90), 0), "XYZ")
    add_bearing("B6808", 40, 52, 7, mats, loc=(36 + 38.5, 0, 0), rot=(0, math.radians(90), 0))

    # 5008 motor + sun gear sliding into rear
    add_5008_motor("Motor5008", mats, loc=(-12, 0, 0), rot=(0, math.radians(90), 0))
    sun = load_stl("qdd_sun_gear", mats["gear"], "Sun")
    sun.location = Vector((7, 0, 0)) * MM
    sun.rotation_euler = r90y

    # Motor backplate
    back = load_stl("qdd_motor_backplate", mats["printed_alt"], "Backplate")
    back.location = Vector((-48, 0, 0)) * MM
    back.rotation_euler = r90y

    # MKS XDrive Mini PCB
    add_xdrive_pcb("XDrive", mats, loc=(-82, 0, 0), rot=(0, math.radians(90), 0))

    add_guide_line("CloseAxis", (-92, 0, 0), (88, 0, 0), mats["accent_blue"], 0.45)

    setup_ortho_camera(azimuth_deg=128, elevation_deg=24, padding=1.16)
    render_to_white_png(ASM_OUT / "step_qdd_closing.png")


def render_step_leg_hip() -> None:
    """Step 9: Exploded Hip Module (Ab/Ad QDD -> hip_abad_bracket -> Hip Pitch QDD -> hip_pitch_yoke)."""
    clear_scene()
    configure_ikea_renderer(width=1250, height=740, samples=24, line_px=1.55)
    add_studio_lights()
    mats = get_mats()

    # Bracket oriented same as Left leg: rot +90X, Ab/Ad plate at (X=-54, Y=-48, Z=0), Hip flange at (0,0,0)
    brk = load_stl("hip_abad_bracket", mats["printed"], "Bracket")
    brk.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")

    # Ab/Ad QDD exploded along -X from bracket Ab/Ad face (X=-54, Y=-48, Z=0)
    build_qdd_assembled("AbAd_QDD", mats, loc_mm=(-138, -48, 0), rot_deg=(0, 90, 0))
    add_guide_line("Axis_AbAd", (-145, -48, 0), (-50, -48, 0), mats["accent_blue"], 0.5)

    # Hip Pitch QDD exploded along -Y (inward) from bracket Z=8
    build_qdd_assembled("Hip_QDD", mats, loc_mm=(0, -96, 0), rot_deg=(-90, 0, 0))
    # Hip Pitch Yoke exploded along +Y (outward) from bracket Z=0
    yoke = load_stl("hip_pitch_yoke", mats["printed_alt"], "Yoke")
    yoke.location = Vector((0, 48, 0)) * MM
    yoke.rotation_euler = Euler((math.radians(-90), 0, 0), "XYZ")
    add_guide_line("Axis_Hip", (0, -104, 0), (0, 96, 0), mats["accent_blue"], 0.5)

    setup_ortho_camera(azimuth_deg=42, elevation_deg=26, padding=1.18)
    render_to_white_png(ASM_OUT / "step_leg_hip.png")


def render_step_leg_lower() -> None:
    """Step 10: Exploded Lower Leg (Yoke + Thigh + Knee QDD + 20T Pulleys + 480-3M-09 Belt + Shin + TPU Foot)."""
    clear_scene()
    configure_ikea_renderer(width=1300, height=820, samples=24, line_px=1.5)
    add_studio_lights()
    mats = get_mats()

    # Yoke exploded above thigh hip end
    yoke = load_stl("hip_pitch_yoke", mats["printed_alt"], "Yoke")
    yoke.location = Vector((-45, 0, 0)) * MM

    # Thigh link flat in XY
    thigh = load_stl("thigh_link_210mm", mats["printed"], "Thigh")
    thigh.location = Vector((0, 0, 13.15)) * MM

    # Knee QDD exploded below thigh knee flange (X=210, Y=0, Z=-56)
    build_qdd_assembled("Knee_QDD", mats, loc_mm=(210, 0, -64))
    add_guide_line("Axis_Knee", (210, 0, -72), (210, 0, 108), mats["accent_blue"], 0.55)

    # 20T Drive & Driven Pulleys + 480-3M-09 belt exploded cleanly above thigh (Z=+62)
    add_cylinder("Pulley_Drive", 9.6 * MM, 10.0 * MM, loc=(0, 0, 62 * MM), mat=mats["pulley"])
    add_cylinder("Pulley_Driven", 9.6 * MM, 10.0 * MM, loc=(210 * MM, 0, 62 * MM), mat=mats["pulley"])
    add_timing_belt("Belt_480_3M", 210.0, 9.6, 9.0, mats["belt"], loc=(0, 0, 62))

    # Shin link angled forward from knee (exploded slightly up at Z=+88)
    shin = load_stl("shin_link_210mm", mats["printed"], "Shin")
    shin.location = Vector((210, 0, 102)) * MM
    shin.rotation_euler = Euler((math.pi, 0, math.radians(-118)), "XYZ")

    # TPU foot pad exploded off shin ankle tip!
    ang = math.radians(-118)
    tip_x = 210.0 + 235.0 * math.cos(ang)
    tip_y = 235.0 * math.sin(ang)
    foot = load_stl("foot_pad_tpu", mats["tpu"], "Foot")
    foot.location = Vector((tip_x, tip_y, 95)) * MM
    foot.rotation_euler = Euler((0, math.radians(90), ang), "XYZ")

    setup_ortho_camera(azimuth_deg=54, elevation_deg=36, padding=1.15)
    render_to_white_png(ASM_OUT / "step_leg_lower.png")


def render_step_phase1_bench() -> None:
    """Step 11: Phase 1 Desk-Clamp Test Stand on workbench edge with full 3-DOF FL leg hanging free."""
    clear_scene()
    configure_ikea_renderer(width=1300, height=880, samples=24, line_px=1.5)
    add_studio_lights()
    mats = get_mats()

    # Rotate phase1_test_bench_stand so desk is horizontal (XY) and tower stands vertical (+Z)!
    # In STL: desk top is Y=0, desk bottom is Y=-46, front face at X=+62, tower center at (X=62, Y=102, Z=46)
    # Rotating +90 around X maps: STL X->+X, STL Y->+Z (up!), STL Z->-Y!
    stand = load_stl("phase1_test_bench_stand", mats["printed_alt"], "BenchStand")
    stand.rotation_euler = Euler((math.radians(90), 0, 0), "XYZ")
    stand.location = Vector((0, 46, 0)) * MM  # Centers Z=46 on robot Y=0!

    # Workbench slab (thickness 32 mm, X = -190..0, Y = -95..+95, Z = -32..0)
    add_box("DeskSlab", (180 * MM, 190 * MM, 32 * MM), loc=(-90 * MM, 0, -16 * MM), mat=mats["desk"])
    # 2x M8 clamp bolts under lower jaw
    for by in (-24, 24):
        add_cylinder(f"M8_Bolt_{by}", 4.0 * MM, 55 * MM, loc=(-32 * MM, by * MM, -58 * MM), mat=mats["bearing_steel"])

    # Mount full 3-DOF FL leg onto stand front flange (X=+62, Y=0, Z=+102)!
    # Ab/Ad QDD housing backplate faces -X (bolted to stand at X=62 -> QDD housing occupies X=62..104 -> front face at X=104!)
    build_leg_assembled(
        "Phase1_FL_Leg", mats, side_sign=+1.0,
        hip_pitch_deg=34.0, knee_pitch_deg=-68.0,
        loc_mm=(104.0, 0.0, 102.0), rot_deg=(0, 0, 0),
    )

    # Benchtop Teensy 4.1 + SN65HVD230 on desk top deck
    add_box("Bench_Teensy", (61 * MM, 18 * MM, 3 * MM), loc=(10 * MM, 0, 16 * MM), mat=mats["pcb_blue"])

    setup_ortho_camera(azimuth_deg=44, elevation_deg=22, padding=1.15)
    render_to_white_png(ASM_OUT / "step_phase1_bench.png")


def render_step_chassis_frame() -> None:
    """Step 12: Exploded CF tubes + 4x chassis_tube_clamp (2 normal + 2 mirrored) + central electronics_battery_tray."""
    clear_scene()
    configure_ikea_renderer(width=1300, height=800, samples=24, line_px=1.55)
    add_studio_lights()
    mats = get_mats()

    # Twin 460 mm CF tubes
    for tag, sy in (("L", 65.0), ("R", -65.0)):
        add_cylinder(f"CF_Tube_{tag}", 8.0 * MM, 460.0 * MM, loc=(0, sy * MM, 52.0 * MM), rot=(0, math.radians(90), 0), mat=mats["cf_tube"])

    # Central tray exploded slightly downward so saddle alignment is crystal clear!
    tray = load_stl("electronics_battery_tray", mats["printed_alt"], "Tray")
    tray.location = Vector((0, 0, -48.0)) * MM
    add_guide_line("TrayGuideL", (0, 65, 6), (0, 65, 52), mats["accent_blue"], 0.5)
    add_guide_line("TrayGuideR", (0, -65, 6), (0, -65, 52), mats["accent_blue"], 0.5)

    # 4x clamps exploded outward along X off the tube ends
    corners = [
        ("FL", +258.0, +90.0, +1.0, +1.0),
        ("FR", +258.0, -90.0, -1.0, +1.0),
        ("RL", -258.0, +90.0, +1.0, -1.0),
        ("RR", -258.0, -90.0, -1.0, -1.0),
    ]
    for cname, xc, ya, s_sign, f_sign in corners:
        need_mirror = (s_sign < 0) if f_sign > 0 else (s_sign > 0)
        clamp = load_stl("chassis_tube_clamp", mats["printed"], f"Clamp_{cname}", mirror_x=need_mirror)
        if f_sign > 0:
            clamp.location = Vector((xc, ya, 0.0)) * MM
            clamp.rotation_euler = Euler((math.radians(90), 0, math.radians(90)), "XYZ")
        else:
            clamp.location = Vector((xc, ya, 0.0)) * MM
            clamp.rotation_euler = Euler((math.radians(90), 0, math.radians(-90)), "XYZ")

    add_guide_line("TubeAxisL", (-305, 65, 52), (305, 65, 52), mats["accent_blue"], 0.45)
    add_guide_line("TubeAxisR", (-305, -65, 52), (305, -65, 52), mats["accent_blue"], 0.45)

    setup_ortho_camera(azimuth_deg=42, elevation_deg=28, padding=1.15)
    render_to_white_png(ASM_OUT / "step_chassis_frame.png")


def render_step_electronics_bay() -> None:
    """Step 14: Central electronics_battery_tray with exploded 6S LiPo below + Pi 5, Teensy, CANPDB, IMU, E-stop above."""
    clear_scene()
    configure_ikea_renderer(width=1300, height=840, samples=24, line_px=1.55)
    add_studio_lights()
    mats = get_mats()

    tray = load_stl("electronics_battery_tray", mats["printed"], "Tray")

    # 6S LiPo sliding into lower bay from front (+X)
    add_box("LiPo_6S", (152 * MM, 54 * MM, 40 * MM), loc=(0, 0, -42 * MM), mat=mats["lipo"])
    add_guide_line("BatGuide", (0, 0, -22), (0, 0, 24), mats["accent_blue"], 0.5)

    # Raspberry Pi 5 + Official Active Cooler hovering above (-42, 0) standoffs
    add_box("Pi5_PCB", (85 * MM, 56 * MM, 2.0 * MM), loc=(-42 * MM, 0, 86 * MM), mat=mats["pcb"])
    add_box("Pi5_Cooler", (62 * MM, 42 * MM, 11 * MM), loc=(-42 * MM, 0, 93 * MM), mat=mats["bearing_steel"])
    add_cylinder("Pi5_Fan", 14 * MM, 3 * MM, loc=(-34 * MM, 0, 99 * MM), mat=mats["bearing_seal"])
    add_guide_line("PiGuide1", (-71, -24.5, 55), (-71, -24.5, 85), mats["accent_blue"], 0.4)
    add_guide_line("PiGuide2", (-13, 24.5, 55), (-13, 24.5, 85), mats["accent_blue"], 0.4)

    # MATEKSYS CANPDB + 2x 1000uF caps hovering above (+48, +20) standoffs
    add_box("CANPDB", (50 * MM, 50 * MM, 2.5 * MM), loc=(48 * MM, 20 * MM, 86 * MM), mat=mats["motor_body"])
    add_cylinder("Cap1", 6.5 * MM, 16 * MM, loc=(35 * MM, 32 * MM, 95 * MM), mat=mats["bearing_seal"])
    add_cylinder("Cap2", 6.5 * MM, 16 * MM, loc=(50 * MM, 32 * MM, 95 * MM), mat=mats["bearing_seal"])
    add_guide_line("PDBGuide", (48, 20, 55), (48, 20, 85), mats["accent_blue"], 0.4)

    # Teensy 4.1 + 2x SN65HVD230 hovering above (+48, -26) rails
    add_box("Teensy41", (61 * MM, 18 * MM, 2.2 * MM), loc=(48 * MM, -26 * MM, 84 * MM), mat=mats["pcb_blue"])
    add_box("XCVR1", (24 * MM, 11 * MM, 2.0 * MM), loc=(32 * MM, -48 * MM, 84 * MM), mat=mats["pcb"])
    add_box("XCVR2", (24 * MM, 11 * MM, 2.0 * MM), loc=(64 * MM, -48 * MM, 84 * MM), mat=mats["pcb"])

    # BNO086 IMU centered at (0, 0)
    add_box("BNO086", (25 * MM, 25 * MM, 2.0 * MM), loc=(4 * MM, 0, 88 * MM), mat=mats["accent_orange"])

    # 22 mm Mushroom E-Stop
    add_cylinder("EStop_Body", 11 * MM, 14 * MM, loc=(-88 * MM, 0, 74 * MM), mat=mats["bearing_seal"])
    add_cylinder("EStop_Cap", 18 * MM, 8 * MM, loc=(-88 * MM, 0, 86 * MM), mat=mats["accent_orange"])

    setup_ortho_camera(azimuth_deg=42, elevation_deg=30, padding=1.18)
    render_to_white_png(ASM_OUT / "step_electronics_bay.png")


ASSEMBLIES = {
    "hero_robot": render_hero_robot,
    "step_qdd_bearings": render_step_qdd_bearings,
    "step_qdd_geartrain": render_step_qdd_geartrain,
    "step_qdd_closing": render_step_qdd_closing,
    "step_leg_hip": render_step_leg_hip,
    "step_leg_lower": render_step_leg_lower,
    "step_phase1_bench": render_step_phase1_bench,
    "step_chassis_frame": render_step_chassis_frame,
    "step_chassis_4legs": render_step_chassis_4legs,
    "step_electronics_bay": render_step_electronics_bay,
}


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = None
    if "--only" in argv:
        idx = argv.index("--only")
        if idx + 1 < len(argv):
            only = [x.strip() for x in argv[idx + 1].split(",") if x.strip()]

    PARTS_OUT.mkdir(parents=True, exist_ok=True)
    ASM_OUT.mkdir(parents=True, exist_ok=True)

    run_parts = only is None or "parts" in only or any(k in PART_VIEWS for k in (only or []))
    run_asms = only is None or "assemblies" in only or any(k in ASSEMBLIES for k in (only or []))

    if run_parts:
        targets = list(PART_VIEWS.keys()) if (only is None or "parts" in only) else [k for k in only if k in PART_VIEWS]
        print(f"=== Rendering {len(targets)} STL parts ===")
        for stem in targets:
            render_single_part(stem)

    if run_asms:
        targets = list(ASSEMBLIES.keys()) if (only is None or "assemblies" in only) else [k for k in only if k in ASSEMBLIES]
        print(f"=== Rendering {len(targets)} STL assemblies ===")
        for name in targets:
            ASSEMBLIES[name]()

    print("ALL RENDERS COMPLETE!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
