"""Build and texture the workshop drum burner / heater corner diorama in Blender 5.2.1.

Generates real PBR PNG image textures (albedo + metallic/roughness) packed directly
into workshop_burner.glb and workshop_burner.blend for faithful Three.js rendering.
"""

from hashlib import sha256
import json
from math import cos, pi, radians, sin
from pathlib import Path
from time import perf_counter

import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np


OUT = Path(__file__).resolve().parent
TEX_DIR = OUT / "textures"
MAT = {}


def reset():
    assert bpy.ops.wm.read_factory_settings(use_empty=True) == {"FINISHED"}
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


# --- Procedural numpy -> real PNG PBR texture generator ---

def _tileable_noise(h, w, freqs, seed=0):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    ys = np.linspace(0, 2 * pi, h, endpoint=False)[:, None]
    xs = np.linspace(0, 2 * pi, w, endpoint=False)[None, :]
    total_w = 0.0
    for f, amp in freqs:
        for _ in range(3):
            kx = rng.integers(1, f + 1)
            ky = rng.integers(1, f + 1)
            ph = rng.uniform(0, 2 * pi)
            out += amp * np.sin(kx * xs + ky * ys + ph)
            total_w += amp
    out = (out / max(total_w, 1e-6)) * 0.5 + 0.5
    # Add fine grain
    fine = rng.normal(0.0, 0.05, (h, w)).astype(np.float32)
    return np.clip(out + fine, 0.0, 1.0)


def _save_png_image(name, rgba_float, srgb=True):
    """Create a Blender image from (H, W, 4) float32 array in [0, 1], save PNG, and pack."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    h, w, _ = rgba_float.shape
    img = bpy.data.images.new(name, width=w, height=h, alpha=False)
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    # Flip vertically for Blender bottom-left pixel order
    flat = np.clip(rgba_float[::-1, :, :], 0.0, 1.0).astype(np.float32).ravel()
    img.pixels.foreach_set(flat)
    path = TEX_DIR / f"{name}.png"
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def make_pbr_material(name, albedo_rgb, rough_map, metal_map):
    """Build Principled BSDF with real PNG baseColorTexture and glTF metallicRoughnessTexture."""
    h, w, _ = albedo_rgb.shape
    albedo_rgba = np.concatenate([albedo_rgb, np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    # glTF metallicRoughnessTexture: G = Roughness, B = Metallic
    mr_rgba = np.zeros((h, w, 4), dtype=np.float32)
    mr_rgba[:, :, 1] = np.clip(rough_map, 0.04, 1.0)
    mr_rgba[:, :, 2] = np.clip(metal_map, 0.0, 1.0)
    mr_rgba[:, :, 3] = 1.0

    img_col = _save_png_image(f"{name}_albedo", albedo_rgba, srgb=True)
    img_mr = _save_png_image(f"{name}_mr", mr_rgba, srgb=False)

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    tex_c = nt.nodes.new("ShaderNodeTexImage")
    tex_c.image = img_col
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])

    tex_mr = nt.nodes.new("ShaderNodeTexImage")
    tex_mr.image = img_mr
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.mode = "RGB"
    nt.links.new(tex_mr.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    return mat


def generate_textures():
    MAT.clear()
    NB = 512
    N = 256

    # 1. Weathered red brick wall with mortar joints and subtle soot variation
    n1 = _tileable_noise(NB, NB, [(2, 1.0), (5, 0.6), (12, 0.3)], seed=11)
    n2 = _tileable_noise(NB, NB, [(3, 1.0), (9, 0.5)], seed=12)
    rows, cols = 12, 6  # ~1m x 1m tile -> bricks ~166mm x 83mm
    yy, xx = np.mgrid[0:NB, 0:NB]
    row_f = (yy / NB) * rows
    row_i = np.floor(row_f).astype(np.int32)
    row_frac = row_f - row_i
    col_f = (xx / NB) * cols + (row_i % 2) * 0.5
    col_i = np.floor(col_f).astype(np.int32) % cols
    col_frac = col_f - np.floor(col_f)

    mortar = (row_frac < 0.11) | (row_frac > 0.94) | (col_frac < 0.055) | (col_frac > 0.965)
    # Per-brick colour variation
    rng = np.random.default_rng(101)
    brick_var = rng.uniform(-0.09, 0.09, (rows, cols)).astype(np.float32)
    b_shift = brick_var[row_i % rows, col_i]

    brick_r = np.clip(0.42 + b_shift + (n1 - 0.5) * 0.14, 0.18, 0.62)
    brick_g = np.clip(0.16 + b_shift * 0.55 + (n1 - 0.5) * 0.08, 0.06, 0.30)
    brick_b = np.clip(0.09 + b_shift * 0.35 + (n2 - 0.5) * 0.05, 0.04, 0.18)
    # Slight soot darkening patches
    soot = np.clip((n2 - 0.62) * 1.6, 0.0, 0.42)
    brick_r *= (1.0 - soot)
    brick_g *= (1.0 - soot)
    brick_b *= (1.0 - soot)

    mort_val = 0.36 + (n2 - 0.5) * 0.09
    alb = np.stack([
        np.where(mortar, mort_val * 0.96, brick_r),
        np.where(mortar, mort_val * 0.93, brick_g),
        np.where(mortar, mort_val * 0.87, brick_b),
    ], axis=-1).astype(np.float32)
    rough = np.where(mortar, 0.94, 0.82 + (n1 - 0.5) * 0.12).astype(np.float32)
    metal = np.zeros((NB, NB), dtype=np.float32)
    MAT["brick_wall"] = make_pbr_material("brick_wall", alb, rough, metal)

    # 2. Pale mottled concrete/rendered left wall
    c1 = _tileable_noise(N, N, [(2, 1.0), (6, 0.6), (14, 0.25)], seed=21)
    c2 = _tileable_noise(N, N, [(4, 1.0), (10, 0.4)], seed=22)
    base_c = 0.62 + (c1 - 0.5) * 0.16 + (c2 - 0.5) * 0.08
    alb = np.stack([base_c * 0.98, base_c * 0.97, base_c * 0.93], axis=-1).astype(np.float32)
    rough = np.clip(0.84 + (c2 - 0.5) * 0.16, 0.68, 0.98).astype(np.float32)
    MAT["concrete_wall"] = make_pbr_material("concrete_wall", alb, rough, np.zeros((N, N), dtype=np.float32))

    # 3. Worn workshop concrete floor
    f1 = _tileable_noise(N, N, [(2, 1.0), (5, 0.7), (14, 0.35)], seed=31)
    f2 = _tileable_noise(N, N, [(3, 1.0), (11, 0.5)], seed=32)
    base_f = 0.42 + (f1 - 0.5) * 0.16 + (f2 - 0.5) * 0.08
    alb = np.stack([base_f * 0.98, base_f * 0.97, base_f * 0.94], axis=-1).astype(np.float32)
    rough = np.clip(0.80 + (f2 - 0.5) * 0.20, 0.62, 0.96).astype(np.float32)
    MAT["concrete_floor"] = make_pbr_material("concrete_floor", alb, rough, np.zeros((N, N), dtype=np.float32))

    # 4. Soot-blackened weathered drum steel with subtle rust/heat wear
    s1 = _tileable_noise(N, N, [(2, 1.0), (6, 0.7), (16, 0.35)], seed=41)
    s2 = _tileable_noise(N, N, [(3, 1.0), (9, 0.6)], seed=42)
    rust_mask = np.clip((s2 - 0.64) * 3.0, 0.0, 0.55)
    steel_v = 0.11 + (s1 - 0.5) * 0.07
    alb = np.stack([
        steel_v * (1.0 - rust_mask) + 0.30 * rust_mask,
        steel_v * (1.0 - rust_mask) + 0.14 * rust_mask,
        steel_v * (1.0 - rust_mask) + 0.08 * rust_mask,
    ], axis=-1).astype(np.float32)
    rough = np.clip(0.62 + rust_mask * 0.28 + (s1 - 0.5) * 0.12, 0.42, 0.92).astype(np.float32)
    metal = np.clip(0.55 * (1.0 - rust_mask * 0.8), 0.10, 0.70).astype(np.float32)
    MAT["soot_steel"] = make_pbr_material("soot_steel", alb, rough, metal)

    # 5. Galvanised / dark weathered flue duct steel
    g1 = _tileable_noise(N, N, [(2, 1.0), (7, 0.7), (18, 0.4)], seed=51)
    g2 = _tileable_noise(N, N, [(4, 1.0), (12, 0.5)], seed=52)
    galv_v = 0.34 + (g1 - 0.5) * 0.14 + (g2 - 0.5) * 0.08
    alb = np.stack([galv_v * 0.98, galv_v * 0.99, galv_v * 1.01], axis=-1).astype(np.float32)
    rough = np.clip(0.46 + (g2 - 0.5) * 0.22, 0.28, 0.78).astype(np.float32)
    metal = np.clip(0.76 + (g1 - 0.5) * 0.16, 0.55, 0.90).astype(np.float32)
    MAT["galv_flue"] = make_pbr_material("galv_flue", alb, rough, metal)

    # 6. Weathered red painted steel (wall conduit pipe & blower motor accent)
    r1 = _tileable_noise(N, N, [(3, 1.0), (9, 0.5)], seed=61)
    alb = np.stack([
        np.clip(0.54 + (r1 - 0.5) * 0.12, 0.35, 0.70),
        np.clip(0.08 + (r1 - 0.5) * 0.04, 0.04, 0.15),
        np.clip(0.06 + (r1 - 0.5) * 0.03, 0.03, 0.12),
    ], axis=-1).astype(np.float32)
    rough = np.clip(0.42 + (r1 - 0.5) * 0.16, 0.26, 0.65).astype(np.float32)
    metal = np.full((N, N), 0.18, dtype=np.float32)
    MAT["red_paint"] = make_pbr_material("red_paint", alb, rough, metal)

    # 7. Dark flue interior / ash chute pale weathered zinc
    z1 = _tileable_noise(N, N, [(3, 1.0), (10, 0.5)], seed=71)
    zv = 0.50 + (z1 - 0.5) * 0.14
    alb = np.stack([zv * 0.98, zv * 0.96, zv * 0.90], axis=-1).astype(np.float32)
    rough = np.clip(0.68 + (z1 - 0.5) * 0.16, 0.50, 0.88).astype(np.float32)
    metal = np.full((N, N), 0.35, dtype=np.float32)
    MAT["ash_chute_metal"] = make_pbr_material("ash_chute_metal", alb, rough, metal)


# --- Geometry builder with clean tri-planar/box UV projection ---

def apply_box_uvs(mesh_data, uv_scale=1.0):
    """Assign clean world-space tri-planar box UVs to every face loop."""
    bm = bmesh.new()
    bm.from_mesh(mesh_data)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * uv_scale, co.y * uv_scale
            elif ax >= ay and ax >= az:
                u, v = co.y * uv_scale, co.z * uv_scale
            else:
                u, v = co.x * uv_scale, co.z * uv_scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh_data)
    bm.free()


class PartBuilder:
    def __init__(self, name, uv_scale=1.0):
        self.name = name
        self.uv_scale = uv_scale
        self.objs = []

    def _add(self, obj, mat_key):
        obj.data.materials.clear()
        obj.data.materials.append(MAT[mat_key])
        self.objs.append(obj)
        return obj

    def box(self, centre, size, mat_key, rot_mat=None, bevel=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre)
        obj = bpy.context.object
        obj.data.transform(Matrix.Diagonal((*size, 1.0)))
        if rot_mat is not None:
            obj.rotation_euler = rot_mat.to_euler()
        if bevel > 0:
            mod = obj.modifiers.new("Bevel", "BEVEL")
            mod.width = bevel
            mod.segments = 2
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
        return self._add(obj, mat_key)

    def cylinder(self, start, end, radius, mat_key, sides=28, smooth=True):
        a, b = Vector(start), Vector(end)
        vec = b - a
        if vec.length < 1e-6:
            return None
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=sides, radius=radius, depth=vec.length,
            location=(a + b) * 0.5, rotation=vec.to_track_quat("Z", "Y").to_euler(),
        )
        obj = bpy.context.object
        if smooth and sides >= 12:
            for p in obj.data.polygons:
                p.use_smooth = abs(p.normal.z) < 0.98
        return self._add(obj, mat_key)

    def torus(self, centre, major_r, minor_r, mat_key, rot_mat=None, major_segs=32, minor_segs=10):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=major_segs, minor_segments=minor_segs,
            major_radius=major_r, minor_radius=minor_r, location=centre,
            rotation=rot_mat.to_euler() if rot_mat is not None else (0, 0, 0),
        )
        obj = bpy.context.object
        for p in obj.data.polygons:
            p.use_smooth = True
        return self._add(obj, mat_key)

    def tube(self, points, radius, mat_key, res_u=12, bevel_res=4, curved=True):
        data = bpy.data.curves.new(f"{self.name}_tube", "CURVE")
        data.dimensions = "3D"
        data.bevel_depth = radius
        data.bevel_resolution = bevel_res
        data.resolution_u = res_u
        data.use_fill_caps = True
        spline = data.splines.new("BEZIER" if curved else "POLY")
        if curved:
            spline.bezier_points.add(len(points) - 1)
            for bp, pt in zip(spline.bezier_points, points):
                bp.co = pt
                bp.handle_left_type = bp.handle_right_type = "AUTO"
        else:
            spline.points.add(len(points) - 1)
            for sp, pt in zip(spline.points, points):
                sp.co = (*pt, 1.0)
        obj = bpy.data.objects.new(f"{self.name}_tube", data)
        bpy.context.scene.collection.objects.link(obj)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target="MESH")
        mesh_obj = bpy.context.object
        for p in mesh_obj.data.polygons:
            p.use_smooth = True
        return self._add(mesh_obj, mat_key)

    def finish(self, collection):
        assert self.objs, f"No primitives in {self.name}"
        bpy.ops.object.select_all(action="DESELECT")
        for o in self.objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = self.objs[0]
        if len(self.objs) > 1:
            bpy.ops.object.join()
        obj = bpy.context.object
        obj.name = self.name
        obj.data.name = self.name
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        apply_box_uvs(obj.data, self.uv_scale)
        obj.data.validate(verbose=False)
        obj.data.update()

        collection.objects.link(obj)
        for col in tuple(obj.users_collection):
            if col != collection:
                col.objects.unlink(obj)
        return obj


# --- Scene layout constants (Blender metric, Z up, front = -Y, back brick wall = +Y) ---
FLOOR_THICK = 0.08
WALL_H = 2.10
BRICK_Y_FRONT = 0.50
BRICK_Y_BACK = 0.73   # 0.23 m thick
LEFT_X_OUTER = -1.10
LEFT_X_INNER = -0.92  # 0.18 m thick
RIGHT_X = 1.10        # 2.20 m wide
FRONT_Y = -0.47       # 1.20 m deep (-0.47 to +0.73)

# Rectangular through-hole in brick_back_wall (upper-left)
HOLE_X0, HOLE_X1 = -0.78, -0.52   # 260 mm wide
HOLE_Z0, HOLE_Z1 = 1.60, 1.86     # 260 mm tall

# Drum burner centre
DRUM_X, DRUM_Y = 0.42, 0.06
DRUM_R = 0.31         # 620 mm dia
DRUM_Z0 = FLOOR_THICK # 0.08
DRUM_Z1 = FLOOR_THICK + 0.78  # 0.86


def build_brick_back_wall(col):
    """2.20 m wide x 2.10 m tall x 0.23 m thick brick wall with genuine rectangular through-hole."""
    p = PartBuilder("brick_back_wall", uv_scale=1.0)
    yc = 0.5 * (BRICK_Y_FRONT + BRICK_Y_BACK)
    dy = BRICK_Y_BACK - BRICK_Y_FRONT
    # 1. Lower section below hole (full width from LEFT_X_INNER to RIGHT_X)
    x_l, x_r = LEFT_X_INNER, RIGHT_X
    p.box((0.5 * (x_l + x_r), yc, 0.5 * (FLOOR_THICK + HOLE_Z0)),
          (x_r - x_l, dy, HOLE_Z0 - FLOOR_THICK), "brick_wall")
    # 2. Upper lintel section above hole
    p.box((0.5 * (x_l + x_r), yc, 0.5 * (HOLE_Z1 + WALL_H)),
          (x_r - x_l, dy, WALL_H - HOLE_Z1), "brick_wall")
    # 3. Left pier beside hole
    p.box((0.5 * (x_l + HOLE_X0), yc, 0.5 * (HOLE_Z0 + HOLE_Z1)),
          (HOLE_X0 - x_l, dy, HOLE_Z1 - HOLE_Z0), "brick_wall")
    # 4. Right main section beside hole
    p.box((0.5 * (HOLE_X1 + x_r), yc, 0.5 * (HOLE_Z0 + HOLE_Z1)),
          (x_r - HOLE_X1, dy, HOLE_Z1 - HOLE_Z0), "brick_wall")
    return p.finish(col)


def build_concrete_left_wall(col):
    """1.20 m deep x 2.10 m tall x 0.18 m thick pale mottled concrete return wall."""
    p = PartBuilder("concrete_left_wall", uv_scale=0.8)
    p.box((0.5 * (LEFT_X_OUTER + LEFT_X_INNER), 0.5 * (FRONT_Y + BRICK_Y_BACK), 0.5 * (FLOOR_THICK + WALL_H)),
          (LEFT_X_INNER - LEFT_X_OUTER, BRICK_Y_BACK - FRONT_Y, WALL_H - FLOOR_THICK), "concrete_wall")
    return p.finish(col)


def build_concrete_floor(col):
    """2.20 m x 1.20 m x 0.08 m worn concrete floor grounded at Z = 0."""
    p = PartBuilder("concrete_floor", uv_scale=0.8)
    p.box((0.5 * (LEFT_X_OUTER + RIGHT_X), 0.5 * (FRONT_Y + BRICK_Y_BACK), 0.5 * FLOOR_THICK),
          (RIGHT_X - LEFT_X_OUTER, BRICK_Y_BACK - FRONT_Y, FLOOR_THICK), "concrete_floor")
    return p.finish(col)


def build_burner_drum(col):
    """Weathered charcoal/soot-blackened steel drum with rim beads, hatch & base ring."""
    p = PartBuilder("burner_drum", uv_scale=1.6)
    # Short base ring resting on concrete floor
    p.cylinder((DRUM_X, DRUM_Y, DRUM_Z0), (DRUM_X, DRUM_Y, DRUM_Z0 + 0.045), DRUM_R - 0.015, "soot_steel", sides=36)
    # Main cylindrical drum shell
    p.cylinder((DRUM_X, DRUM_Y, DRUM_Z0 + 0.035), (DRUM_X, DRUM_Y, DRUM_Z1 - 0.025), DRUM_R, "soot_steel", sides=40)
    # Rolled rim beads (bottom, mid-rib, top)
    for zb in (DRUM_Z0 + 0.045, DRUM_Z0 + 0.39, DRUM_Z1 - 0.028):
        p.torus((DRUM_X, DRUM_Y, zb), DRUM_R + 0.002, 0.011, "soot_steel", major_segs=36, minor_segs=8)
    # Front firebox loading hatch door + hinges + latch handle
    hy = DRUM_Y - DRUM_R - 0.004
    hz = DRUM_Z0 + 0.44
    p.box((DRUM_X, hy, hz), (0.24, 0.022, 0.22), "soot_steel", bevel=0.004)
    # Hinges on left of hatch
    for dz in (-0.07, 0.07):
        p.cylinder((DRUM_X - 0.125, hy - 0.006, hz + dz - 0.018),
                   (DRUM_X - 0.125, hy - 0.006, hz + dz + 0.018), 0.009, "galv_flue", sides=12)
    # Latch handle on right of hatch
    p.box((DRUM_X + 0.125, hy - 0.012, hz), (0.045, 0.014, 0.018), "galv_flue", bevel=0.002)
    return p.finish(col)


def build_burner_top_lid(col):
    """Bevelled steel top lid with raised central flue outlet collar."""
    p = PartBuilder("burner_top_lid", uv_scale=1.8)
    # Slightly overhanging bevelled top lid
    p.cylinder((DRUM_X, DRUM_Y, DRUM_Z1 - 0.025), (DRUM_X, DRUM_Y, DRUM_Z1 + 0.005), DRUM_R + 0.014, "soot_steel", sides=40)
    p.cylinder((DRUM_X, DRUM_Y, DRUM_Z1 + 0.002), (DRUM_X, DRUM_Y, DRUM_Z1 + 0.018), DRUM_R - 0.006, "ash_chute_metal", sides=36)
    # Raised central flue collar
    p.cylinder((DRUM_X, DRUM_Y, DRUM_Z1 + 0.010), (DRUM_X, DRUM_Y, DRUM_Z1 + 0.105), 0.086, "galv_flue", sides=28)
    p.torus((DRUM_X, DRUM_Y, DRUM_Z1 + 0.020), 0.092, 0.009, "soot_steel", major_segs=28, minor_segs=8)
    return p.finish(col)


def build_firebox_chute_and_door(col):
    """Bottom front-right ash/air-intake opening with angled metal chute projecting onto the floor."""
    p = PartBuilder("firebox_chute_and_door", uv_scale=2.0)
    cx = DRUM_X + 0.075
    cy_start = DRUM_Y - DRUM_R + 0.02
    # Lower firebox intake frame
    p.box((cx, cy_start - 0.025, DRUM_Z0 + 0.135), (0.145, 0.055, 0.115), "soot_steel", bevel=0.003)
    # Angled sheet-metal chute projecting forward onto floor (Z = FLOOR_THICK)
    ang = radians(34.0)
    rot_x = Matrix.Rotation(ang, 3, "X")
    # Chute floor & two raised side walls
    chute_mid = Vector((cx + 0.02, cy_start - 0.145, DRUM_Z0 + 0.078))
    p.box(chute_mid, (0.125, 0.275, 0.010), "ash_chute_metal", rot_mat=rot_x, bevel=0.002)
    for sx in (-0.058, 0.058):
        off = rot_x @ Vector((sx, 0.0, 0.018))
        p.box(chute_mid + off, (0.010, 0.275, 0.036), "ash_chute_metal", rot_mat=rot_x, bevel=0.001)
    return p.finish(col)


def build_flue_horizontal_duct(col):
    """90 deg elbow out of burner collar + straight sloped ~0.95 m duct with concentric seam rings."""
    p = PartBuilder("flue_horizontal_duct", uv_scale=1.8)
    r = 0.075  # 150 mm diameter
    # 90 deg elbow from burner collar top up into horizontal start
    p_start = Vector((DRUM_X - 0.14, DRUM_Y + 0.05, 1.075))
    p_end = Vector((-0.56, 0.24, 1.130))
    p.tube([
        (DRUM_X, DRUM_Y, DRUM_Z1 + 0.085),
        (DRUM_X - 0.01, DRUM_Y + 0.01, 1.035),
        (DRUM_X - 0.07, DRUM_Y + 0.03, 1.070),
        tuple(p_start),
    ], r, "galv_flue", res_u=12, bevel_res=5, curved=True)
    # Straight sloped horizontal duct segment
    p.cylinder(p_start, p_end, r, "galv_flue", sides=28)
    # Concentric seam / coupling rings aligned to exact duct axis
    axis = (p_end - p_start).normalized()
    ring_rot = axis.to_track_quat("Z", "Y").to_matrix()
    for t in (0.12, 0.50, 0.86):
        pt = p_start.lerp(p_end, t)
        p.torus(pt, r + 0.004, 0.007, "soot_steel", ring_rot, 28, 8)
    return p.finish(col)


def build_flue_blower_housing(col):
    """Centrifugal extractor/damper scroll housing near left corner with bolted flanges & red lower accent."""
    p = PartBuilder("flue_blower_housing", uv_scale=2.0)
    bx, by, bz = -0.66, 0.24, 1.14
    # Inlet flange collar (+X side meeting horizontal duct)
    p.cylinder((-0.56, by, 1.130), (-0.53, by, 1.130), 0.102, "soot_steel", sides=24)
    # Scroll / volute cylindrical drum body
    p.cylinder((bx, by - 0.095, bz), (bx, by + 0.095, bz), 0.148, "galv_flue", sides=28)
    p.cylinder((bx, by - 0.108, bz), (bx, by + 0.108, bz), 0.105, "soot_steel", sides=24)
    # Outlet transition collar going upward (+Z)
    p.cylinder((bx, by, bz + 0.10), (bx, by, bz + 0.21), 0.088, "galv_flue", sides=24)
    p.cylinder((bx, by, bz + 0.195), (bx, by, bz + 0.225), 0.112, "soot_steel", sides=24)
    # Red-painted lower motor / damper bracket accent (visible in photo!)
    p.cylinder((bx + 0.04, by - 0.075, bz - 0.125), (bx + 0.04, by + 0.085, bz - 0.125), 0.068, "red_paint", sides=22)
    p.box((bx + 0.02, by + 0.02, bz - 0.105), (0.14, 0.12, 0.075), "red_paint", bevel=0.005)
    # Heavy dark steel mounting bracket back to brick wall (+Y)
    p.box((bx, 0.5 * (by + BRICK_Y_FRONT), bz + 0.04), (0.18, BRICK_Y_FRONT - by, 0.12), "soot_steel", bevel=0.004)
    p.box((bx, BRICK_Y_FRONT - 0.010, bz + 0.04), (0.24, 0.020, 0.18), "soot_steel", bevel=0.003)
    return p.finish(col)


def build_flue_vertical_riser(col):
    """Vertical flanged steel riser from blower housing up to upper elbow."""
    p = PartBuilder("flue_vertical_riser", uv_scale=1.8)
    rx, ry = -0.66, 0.24
    r = 0.078
    # Main vertical riser pipe
    p.cylinder((rx, ry, 1.355), (rx, ry, 1.685), r, "soot_steel", sides=28)
    # Mid bolted flange ring
    p.cylinder((rx, ry, 1.475), (rx, ry, 1.505), 0.114, "galv_flue", sides=24)
    # 6 flange bolts around ring
    for i in range(6):
        a = 2 * pi * i / 6
        p.cylinder((rx + 0.098 * cos(a), ry + 0.098 * sin(a), 1.468),
                   (rx + 0.098 * cos(a), ry + 0.098 * sin(a), 1.512), 0.007, "soot_steel", sides=8)
    # Upper coupling band
    p.torus((rx, ry, 1.64), r + 0.006, 0.008, "galv_flue", major_segs=24, minor_segs=8)
    return p.finish(col)


def build_flue_wall_penetration(col):
    """Upper 90 deg dark steel elbow passing cleanly through the rectangular brick wall hole."""
    p = PartBuilder("flue_wall_penetration", uv_scale=1.8)
    rx, ry = -0.66, 0.24
    hole_cx = 0.5 * (HOLE_X0 + HOLE_X1)  # -0.65
    hole_cz = 0.5 * (HOLE_Z0 + HOLE_Z1)  #  1.73
    r = 0.076  # 152 mm dia -> leaves ~54 mm clearance inside 260x260 mm brick hole!
    pts = [
        (rx, ry, 1.650),
        (rx, ry + 0.02, hole_cz - 0.01),
        (hole_cx, ry + 0.12, hole_cz),
        (hole_cx, BRICK_Y_FRONT + 0.06, hole_cz),
        (hole_cx, BRICK_Y_BACK + 0.06, hole_cz),
    ]
    p.tube(pts, r, "soot_steel", res_u=14, bevel_res=5, curved=True)
    # Steel collar flange ring near wall entry (leaving clear view into rectangular masonry hole)
    p.torus((hole_cx, BRICK_Y_FRONT - 0.035, hole_cz), r + 0.010, 0.011, "galv_flue",
            Matrix.Rotation(pi / 2, 3, "X"), 28, 8)
    return p.finish(col)


def build_red_wall_pipe(col):
    """Red-painted steel conduit pipe mounted across the brick wall above the flue duct with saddle clips."""
    p = PartBuilder("red_wall_pipe", uv_scale=2.0)
    y_pipe = BRICK_Y_FRONT - 0.032
    p0 = Vector((-0.44, y_pipe, 1.46))
    p1 = Vector((1.02, y_pipe, 1.60))
    p.cylinder(p0, p1, 0.018, "red_paint", sides=18)
    # End coupling cap on right
    p.cylinder(p1 - (p1 - p0).normalized() * 0.04, p1 + (p1 - p0).normalized() * 0.02, 0.024, "red_paint", sides=18)
    # 3 steel saddle clips anchored to brick wall
    for t in (0.15, 0.52, 0.86):
        pt = p0.lerp(p1, t)
        p.torus(pt, 0.022, 0.005, "soot_steel", Matrix.Rotation(pi / 2, 3, "Y"), 16, 6)
        p.box((pt.x, 0.5 * (y_pipe + BRICK_Y_FRONT), pt.z), (0.022, BRICK_Y_FRONT - y_pipe, 0.052), "soot_steel")
    return p.finish(col)


def setup_studio_and_render(parts):
    scene = bpy.context.scene
    bpy.context.view_layer.update()

    world = bpy.data.worlds.new("WorkshopStudio")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.72, 0.74, 0.76, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    scene.world = world

    def add_light(name, loc, target, energy, color, size, size_y=None):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.color, d.size = energy, color, size
        if size_y is not None:
            d.shape = "RECTANGLE"
            d.size_y = size_y
        o = bpy.data.objects.new(name, d)
        scene.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o

    lights = [
        add_light("Key", (1.6, -2.6, 2.4), (-0.05, 0.25, 1.05), 420, (1.0, 0.96, 0.90), 2.2, 1.8),
        add_light("Fill", (-1.2, -2.4, 1.8), (0.05, 0.35, 1.15), 240, (0.92, 0.96, 1.0), 2.5, 2.0),
        add_light("PenetrationFill", (-0.15, -1.0, 1.75), (-0.65, 0.52, 1.73), 90, (1.0, 0.98, 0.95), 0.9, 0.9),
    ]

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 38.0
    cam_d.sensor_width = 36.0
    cam = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.10

    shots = [
        # Matching reference photo angle (front slightly right looking at corner + full burner & ash chute)
        ("workshop_burner_front.png", (0.22, -3.25, 1.14), (-0.05, 0.22, 0.96), 36.0),
        # 3/4 elevated isometric-style view showing full diorama depth, floor, walls & ducting
        ("workshop_burner_iso.png", (2.25, -2.55, 2.45), (-0.08, 0.22, 0.92), 36.0),
        # Close-up of flue elbow penetrating the rectangular brick wall hole
        ("workshop_burner_closeup_penetration.png", (-0.10, -0.58, 1.62), (-0.65, 0.48, 1.72), 45.0),
    ]

    rendered = []
    for fname, loc, tgt, lens in shots:
        cam.data.lens = lens
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        out_png = OUT / fname
        scene.render.filepath = str(out_png)
        assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
        rendered.append(str(out_png))
        print(f"RENDERED {fname} ({out_png.stat().st_size} bytes)", flush=True)

    return rendered


def main():
    t0 = perf_counter()
    scene = reset()
    generate_textures()

    col = bpy.data.collections.new("Workshop Burner Diorama")
    scene.collection.children.link(col)

    parts = [
        build_brick_back_wall(col),
        build_concrete_left_wall(col),
        build_concrete_floor(col),
        build_burner_drum(col),
        build_burner_top_lid(col),
        build_firebox_chute_and_door(col),
        build_flue_horizontal_duct(col),
        build_flue_blower_housing(col),
        build_flue_vertical_riser(col),
        build_flue_wall_penetration(col),
        build_red_wall_pipe(col),
    ]
    bpy.context.view_layer.update()

    # Ground at Z = 0, centre X = 0, Y = 0
    pts = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
    cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    min_z = min(p.z for p in pts)
    shift = Matrix.Translation((-cx, -cy, -min_z))
    for o in parts:
        o.data.transform(shift)
        o.data.update()

    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    dims_blender_mm = [
        round((max(p.x for p in pts) - min(p.x for p in pts)) * 1000.0, 2),
        round((max(p.y for p in pts) - min(p.y for p in pts)) * 1000.0, 2),
        round((max(p.z for p in pts) - min(p.z for p in pts)) * 1000.0, 2),
    ]
    part_tris = {}
    for o in parts:
        o.data.calc_loop_triangles()
        part_tris[o.name] = len(o.data.loop_triangles)
    total_tris = sum(part_tris.values())

    # Export uncompressed self-contained GLB with packed PNG PBR textures
    glb_path = OUT / "workshop_burner.glb"
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    assert bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
        export_animations=False,
    ) == {"FINISHED"}
    glb_bytes = glb_path.stat().st_size
    glb_sha = sha256(glb_path.read_bytes()).hexdigest()
    assert glb_bytes < 4 * 1024 * 1024, f"GLB exceeds 4 MB: {glb_bytes}"

    # Render the 3 studio views (keeping studio lights/camera in saved .blend for convenience)
    build_s = round(perf_counter() - t0, 3)
    rendered = setup_studio_and_render(parts)

    # Save native .blend with packed textures
    bpy.context.preferences.filepaths.save_version = 0
    blend_path = OUT / "workshop_burner.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True) == {"FINISHED"}

    summary = {
        "build_elapsed_s": build_s,
        "total_elapsed_s": round(perf_counter() - t0, 3),
        "glb_path": str(glb_path),
        "glb_bytes": glb_bytes,
        "glb_sha256": glb_sha,
        "blend_path": str(blend_path),
        "blend_bytes": blend_path.stat().st_size,
        "total_tris": total_tris,
        "part_tris": part_tris,
        "dimensions_gltf_xyz_mm": [dims_blender_mm[0], dims_blender_mm[2], dims_blender_mm[1]],
        "grounded_min_y_mm": round(min(p.z for p in pts) * 1000.0, 4),
        "renders": rendered,
    }
    print("BURNER_BUILT", json.dumps(summary), flush=True)


if __name__ == "__main__":
    assert bpy.app.background
    main()
