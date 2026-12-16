"""Build the measured Australian Workshop Air Compressor (Peerless P14 55 L class) in Blender.

Target real-world envelope (glTF Y-up):
  1050 mm length (X) x 430 mm width (Z) x 770 mm height (Y),
  grounded at minY = 0, centred at X = 0, Z = 0.
11 separate named watertight parts ready for WHS hotspots.
"""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from math import cos, pi, radians, sin
from pathlib import Path
import sys
from time import perf_counter

import bmesh
import bpy
from mathutils import Matrix, Vector


OUT = Path(__file__).resolve().parent
AEST = timezone(timedelta(hours=10), "AEST")

TARGET_LEN_X = 1.050   # 1050 mm
TARGET_WID_Y = 0.430   # 430 mm (glTF Z)
TARGET_HGT_Z = 0.770   # 770 mm (glTF Y)

MAT = {}


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def reset():
    assert bpy.ops.wm.read_factory_settings(use_empty=True) == {"FINISHED"}
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def make_material(name, colour, rough, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, 1.0)
    mat.use_nodes = True
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def make_palette():
    MAT.clear()
    defs = {
        "red_enamel": ("Compressor Red Enamel", (0.58, 0.032, 0.025), 0.24, 0.12),
        "red_switch": ("Switch Red Plastic", (0.64, 0.045, 0.032), 0.34, 0.04),
        "black_motor": ("Motor Gloss Black", (0.025, 0.027, 0.030), 0.32, 0.25),
        "black_rubber": ("Tyre and Foot Rubber", (0.022, 0.024, 0.026), 0.76, 0.0),
        "black_handle": ("Tubular Handle Black", (0.020, 0.022, 0.025), 0.26, 0.20),
        "cast_iron": ("V-Twin Cast Iron", (0.065, 0.068, 0.072), 0.48, 0.55),
        "galv_steel": ("Galvanised Guard Steel", (0.52, 0.55, 0.58), 0.32, 0.82),
        "plate_steel": ("AS1210 Brushed Steel", (0.62, 0.65, 0.67), 0.26, 0.88),
        "brass": ("Machined Brass", (0.72, 0.50, 0.14), 0.26, 0.88),
        "copper": ("Copper Delivery Pipe", (0.68, 0.28, 0.14), 0.24, 0.90),
        "dial_white": ("Gauge White Face", (0.88, 0.89, 0.87), 0.38, 0.0),
        "dark_recess": ("Shadow Recess", (0.012, 0.014, 0.016), 0.82, 0.0),
    }
    for k, args in defs.items():
        MAT[k] = make_material(*args)


class PartBuilder:
    """Accumulate watertight solid primitives into a single named mesh object."""

    def __init__(self, name):
        self.name = name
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

    def cylinder(self, start, end, radius, mat_key, sides=24, smooth=True):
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

    def cone(self, start, end, r1, r2, mat_key, sides=24, smooth=True):
        a, b = Vector(start), Vector(end)
        vec = b - a
        bpy.ops.mesh.primitive_cone_add(
            vertices=sides, radius1=r1, radius2=r2, depth=vec.length,
            location=(a + b) * 0.5, rotation=vec.to_track_quat("Z", "Y").to_euler(),
        )
        obj = bpy.context.object
        if smooth and sides >= 12:
            for p in obj.data.polygons:
                p.use_smooth = abs(p.normal.z) < 0.98
        return self._add(obj, mat_key)

    def sphere(self, centre, radius, mat_key, segs=24, rings=14, scale=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=centre)
        obj = bpy.context.object
        if scale != (1, 1, 1):
            obj.data.transform(Matrix.Diagonal((*scale, 1.0)))
        for p in obj.data.polygons:
            p.use_smooth = True
        return self._add(obj, mat_key)

    def torus(self, centre, major_r, minor_r, mat_key, rot_mat=None, major_segs=32, minor_segs=12):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=major_segs, minor_segments=minor_segs,
            major_radius=major_r, minor_radius=minor_r, location=centre,
            rotation=rot_mat.to_euler() if rot_mat is not None else (0, 0, 0),
        )
        obj = bpy.context.object
        for p in obj.data.polygons:
            p.use_smooth = True
        return self._add(obj, mat_key)

    def tube(self, points, radius, mat_key, res_u=10, bevel_res=3, curved=True):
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

        # Ensure 100% outward normals & valid watertight topology
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.validate(verbose=False)
        obj.data.update()

        collection.objects.link(obj)
        for col in tuple(obj.users_collection):
            if col != collection:
                col.objects.unlink(obj)
        return obj


def build_receiver_tank(col):
    p = PartBuilder("receiver_tank")
    y0, z0, r = -0.020, 0.258, 0.142
    x_rear, x_front = -0.383, 0.220
    # Main horizontal steel barrel + domed elliptical end caps
    p.cylinder((x_rear, y0, z0), (x_front, y0, z0), r, "red_enamel", sides=40)
    p.sphere((x_rear, y0, z0), r, "red_enamel", segs=36, rings=18, scale=(1.0, 1.0, 1.0))
    p.sphere((x_front, y0, z0), r, "red_enamel", segs=36, rings=18, scale=(1.0, 1.0, 1.0))
    # Subtle weld seam rings
    for xw in (x_rear, x_front):
        p.torus((xw, y0, z0), r, 0.0035, "red_enamel", Matrix.Rotation(pi / 2, 3, "Y"), 36, 8)
    # Front end inspection bung boss
    p.cylinder((x_front + r - 0.005, y0, z0), (x_front + r + 0.020, y0, z0), 0.022, "red_enamel", sides=20)
    p.cylinder((x_front + r + 0.018, y0, z0), (x_front + r + 0.024, y0, z0), 0.012, "dark_recess", sides=16)
    # Top mounting saddle plate & side skirts
    p.box((-0.098, y0, 0.448), (0.515, 0.190, 0.014), "red_enamel", bevel=0.003)
    for sy in (-0.088, 0.088):
        p.box((-0.098, y0 + sy, 0.415), (0.515, 0.014, 0.064), "red_enamel", bevel=0.002)
    # Oval access slot recesses on front skirt
    for sx in (-0.215, -0.015):
        p.box((sx, y0 - 0.094, 0.420), (0.082, 0.006, 0.022), "dark_recess", bevel=0.004)
    # Rear small grab loop
    p.tube([
        (-0.435, y0, z0 + 0.125),
        (-0.485, y0, z0 + 0.168),
        (-0.505, y0, z0 + 0.135),
        (-0.475, y0, z0 + 0.098),
    ], 0.008, "red_enamel", res_u=8, bevel_res=2)
    # Front handle mounting sleeves welded to tank
    for hy in (-0.145, 0.105):
        p.cylinder((0.235, hy, 0.362), (0.315, hy, 0.362), 0.021, "red_enamel", sides=16)
    return p.finish(col)


def build_compliance_plate(col):
    p = PartBuilder("compliance_plate")
    y_tank, z_tank, r = -0.020, 0.258, 0.142
    # Place curved/angled metallic AS1210 plate tightly against front-right tank wall
    ang = radians(-10.0)
    yc = y_tank - (r + 0.0025) * cos(ang)
    zc = z_tank + (r + 0.0025) * sin(ang)
    rot = Matrix.Rotation(ang, 3, "X")
    p.box((0.140, yc, zc), (0.115, 0.004, 0.068), "plate_steel", rot_mat=rot, bevel=0.001)
    # 4 corner rivets
    for dx in (-0.048, 0.048):
        for dz in (-0.025, 0.025):
            off = rot @ Vector((dx, -0.003, dz))
            p.sphere((0.140 + off.x, yc + off.y, zc + off.z), 0.003, "galv_steel", segs=10, rings=6)
    return p.finish(col)


def build_condensate_drain_valve(col):
    p = PartBuilder("condensate_drain_valve")
    x, y = 0.145, -0.020
    # Welded bung + brass hex body + vertical petcock + butterfly wing
    p.cylinder((x, y, 0.112), (x, y, 0.128), 0.016, "red_enamel", sides=16)
    p.cylinder((x, y, 0.095), (x, y, 0.114), 0.012, "brass", sides=6, smooth=False)
    p.cylinder((x, y, 0.078), (x, y, 0.096), 0.007, "brass", sides=14)
    p.box((x, y, 0.084), (0.032, 0.007, 0.008), "brass", bevel=0.001)
    return p.finish(col)


def build_electric_motor(col):
    p = PartBuilder("electric_motor")
    xc, yc, zc = -0.240, -0.020, 0.548
    r = 0.084
    # Main black stator housing (along Y so shaft faces +Y into belt guard!)
    # Wait: in reference photo, motor fan cowl faces front-left (-X / -Y) and belt shaft goes back (+Y)!
    # Let's orient motor shaft along Y so rear fan cowl is visible at front (-Y) and drive pulley is at rear (+Y)!
    p.cylinder((xc, yc - 0.085, zc), (xc, yc + 0.085, zc), r, "black_motor", sides=28)
    # Longitudinal cooling fins around motor body
    for i in range(16):
        a = 2 * pi * i / 16
        fx = xc + (r + 0.005) * cos(a)
        fz = zc + (r + 0.005) * sin(a)
        rot = Matrix.Rotation(-a, 3, "Y")
        p.box((fx, yc + 0.005, fz), (0.012, 0.135, 0.004), "black_motor", rot_mat=rot)
    # Rounded front fan cowl (-Y side) with recessed grille
    p.sphere((xc, yc - 0.082, zc), r * 0.98, "black_motor", segs=24, rings=12, scale=(1.0, 0.42, 1.0))
    p.cylinder((xc, yc - 0.118, zc), (xc, yc - 0.112, zc), r * 0.72, "dark_recess", sides=20)
    # Motor mounting feet bolted to saddle
    for sx in (-0.068, 0.068):
        p.box((xc + sx, yc, 0.466), (0.030, 0.140, 0.022), "black_motor", bevel=0.003)
    # Top terminal junction box
    p.box((xc, yc + 0.005, zc + r + 0.022), (0.105, 0.098, 0.048), "black_motor", bevel=0.004)
    p.box((xc, yc + 0.005, zc + r + 0.048), (0.112, 0.104, 0.009), "black_motor", bevel=0.002)
    # Drive shaft + small drive pulley inside belt guard (+Y)
    p.cylinder((xc, yc + 0.080, zc), (xc, 0.138, zc), 0.015, "plate_steel", sides=16)
    p.cylinder((xc, 0.112, zc), (xc, 0.140, zc), 0.048, "cast_iron", sides=24)
    # Coiled black power lead resting on saddle between motor and pump
    p.tube([
        (xc + 0.030, yc - 0.045, zc + r + 0.022),
        (xc + 0.085, yc - 0.085, zc + 0.020),
        (xc + 0.100, yc - 0.075, 0.468),
        (xc + 0.130, yc - 0.065, 0.466),
        (xc + 0.095, yc - 0.045, 0.466),
    ], 0.007, "black_rubber", res_u=10, bevel_res=2)
    return p.finish(col)


def build_vtwin_pump(col):
    p = PartBuilder("vtwin_pump")
    xc, yc = 0.005, -0.020
    # Base flange + crankcase
    p.box((xc, yc, 0.464), (0.185, 0.165, 0.018), "cast_iron", bevel=0.003)
    p.box((xc, yc, 0.528), (0.165, 0.148, 0.115), "cast_iron", bevel=0.018)
    # Oil sight glass boss on front face
    p.cylinder((xc - 0.045, yc - 0.072, 0.495), (xc - 0.045, yc - 0.084, 0.495), 0.016, "plate_steel", sides=18)
    p.cylinder((xc - 0.045, yc - 0.083, 0.495), (xc - 0.045, yc - 0.086, 0.495), 0.010, "dark_recess", sides=16)
    # Oil filler cap on top centre of crankcase
    p.cylinder((xc, yc - 0.025, 0.580), (xc, yc - 0.025, 0.608), 0.012, "red_switch", sides=14)

    # Two V-twin finned cylinders (±35 deg in XZ plane)
    head_tops = []
    for sign in (-1, 1):
        ang = radians(sign * 35.0)
        dir_v = Vector((sin(ang), 0.0, cos(ang)))
        rot_v = Matrix.Rotation(ang, 3, "Y")
        base_pt = Vector((xc + sign * 0.048, yc, 0.565))
        top_pt = base_pt + dir_v * 0.125
        head_tops.append(top_pt)
        # Cylinder barrel
        p.cylinder(base_pt, top_pt, 0.042, "cast_iron", sides=20)
        # 6 cooling fins along each cylinder
        for k in range(6):
            fp = base_pt + dir_v * (0.016 + k * 0.017)
            p.box(fp, (0.112, 0.105, 0.006), "cast_iron", rot_mat=rot_v, bevel=0.001)
        # Cylinder head block
        head_c = top_pt + dir_v * 0.024
        p.box(head_c, (0.118, 0.112, 0.044), "cast_iron", rot_mat=rot_v, bevel=0.006)
        # Round black intake air filter mounted on front (-Y) of each head
        flt_c = head_c + Vector((0.0, -0.072, 0.005))
        p.cylinder(head_c + Vector((0.0, -0.048, 0.005)), flt_c + Vector((0.0, -0.032, 0.0)), 0.046, "black_motor", sides=24)
        p.cylinder(flt_c + Vector((0.0, -0.030, 0.0)), flt_c + Vector((0.0, -0.038, 0.0)), 0.007, "plate_steel", sides=10)

    # Arched black ribbed intercooler/breather tube bridging the two heads
    p.tube([
        head_tops[0] + Vector((0.0, 0.010, 0.035)),
        Vector((xc - 0.065, yc + 0.010, 0.742)),
        Vector((xc, yc + 0.010, 0.758)),
        Vector((xc + 0.065, yc + 0.010, 0.742)),
        head_tops[1] + Vector((0.0, 0.010, 0.035)),
    ], 0.013, "black_rubber", res_u=12, bevel_res=2)

    # Copper delivery pipe from right head down to brass check-valve on tank top
    p.tube([
        head_tops[1] + Vector((0.038, -0.010, 0.010)),
        Vector((0.155, -0.025, 0.640)),
        Vector((0.165, -0.030, 0.515)),
        Vector((0.140, -0.055, 0.435)),
        Vector((0.178, -0.055, 0.410)),
    ], 0.009, "copper", res_u=12, bevel_res=2)
    # Brass check valve fitting at tank entry
    p.cylinder((0.178, -0.055, 0.392), (0.178, -0.055, 0.422), 0.015, "brass", sides=6, smooth=False)

    # Rear crankshaft + large spoked flywheel/pulley inside belt guard (+Y)
    p.cylinder((xc, yc + 0.065, 0.548), (xc, 0.145, 0.548), 0.018, "plate_steel", sides=16)
    fly_y = 0.126
    p.torus((xc, fly_y, 0.548), 0.128, 0.016, "cast_iron", Matrix.Rotation(pi / 2, 3, "X"), 32, 10)
    p.cylinder((xc, fly_y - 0.015, 0.548), (xc, fly_y + 0.015, 0.548), 0.032, "cast_iron", sides=18)
    for i in range(5):
        a = 2 * pi * i / 5
        p.cylinder((xc, fly_y, 0.548), (xc + 0.124 * cos(a), fly_y, 0.548 + 0.124 * sin(a)), 0.010, "cast_iron", sides=10)

    # V-belt connecting motor pulley (x=-0.240, z=0.548, r=0.048) to flywheel (x=0.005, z=0.548, r=0.128)
    p.cylinder((-0.240, fly_y, 0.594), (0.005, fly_y, 0.674), 0.008, "black_rubber", sides=8)
    p.cylinder((-0.240, fly_y, 0.502), (0.005, fly_y, 0.422), 0.008, "black_rubber", sides=8)
    return p.finish(col)


def build_belt_guard(col):
    p = PartBuilder("belt_guard")
    x0, x1 = -0.305, 0.205
    y0, y1 = 0.072, 0.215   # hits exact Y_max = +0.215 (width 430 mm!)
    z0, z1 = 0.415, 0.770   # hits exact Z_max = +0.770 (height 770 mm!)
    rf = 0.007  # frame rod radius
    rw = 0.0028 # wire mesh rod radius

    # Outer rectangular cage perimeter frame (12 edges)
    corners = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    edges_idx = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    for i, j in edges_idx:
        p.cylinder(corners[i], corners[j], rf, "galv_steel", sides=8, smooth=False)

    # Back panel (+Y = y1 - rw) wire mesh grid
    yb = y1 - rw
    for k in range(1, 9):
        z = z0 + k * (z1 - z0) / 9
        p.cylinder((x0, yb, z), (x1, yb, z), rw, "galv_steel", sides=6, smooth=False)
    for k in range(1, 16):
        x = x0 + k * (x1 - x0) / 16
        p.cylinder((x, yb, z0), (x, yb, z1), rw, "galv_steel", sides=6, smooth=False)

    # Top panel (Z = z1 - rw) wires
    zt = z1 - rw
    for k in range(1, 4):
        y = y0 + k * (y1 - y0) / 4
        p.cylinder((x0, y, zt), (x1, y, zt), rw, "galv_steel", sides=6, smooth=False)
    for k in range(1, 16, 2):
        x = x0 + k * (x1 - x0) / 16
        p.cylinder((x, y0, zt), (x, y1, zt), rw, "galv_steel", sides=6, smooth=False)

    # Left & right end panels
    for xe in (x0 + rw, x1 - rw):
        for k in range(1, 9):
            z = z0 + k * (z1 - z0) / 9
            p.cylinder((xe, y0, z), (xe, y1, z), rw, "galv_steel", sides=6, smooth=False)
        for k in range(1, 4):
            y = y0 + k * (y1 - y0) / 4
            p.cylinder((xe, y, z0), (xe, y, z1), rw, "galv_steel", sides=6, smooth=False)

    # Mounting tabs down to saddle
    for xm in (-0.250, 0.145):
        p.box((xm, y0 + 0.015, z0 + 0.025), (0.024, 0.030, 0.050), "galv_steel")
    return p.finish(col)


def build_pressure_switch(col):
    p = PartBuilder("pressure_switch")
    xc, yc = 0.215, -0.020
    # Riser pipe from tank top
    p.cylinder((xc, yc, 0.395), (xc, yc, 0.515), 0.011, "brass", sides=14)
    # Red rectangular switch cover
    p.box((xc, yc, 0.562), (0.080, 0.082, 0.095), "red_switch", bevel=0.006)
    # Black top knob/button
    p.cylinder((xc, yc, 0.608), (xc, yc, 0.625), 0.012, "black_motor", sides=16)
    return p.finish(col)


def build_pressure_gauges(col):
    p = PartBuilder("pressure_gauges")
    xc, yc, zc = 0.215, -0.020, 0.488
    # Regulator manifold block
    p.box((xc + 0.015, yc, zc), (0.110, 0.048, 0.044), "cast_iron", bevel=0.005)
    # Dual brass gauges facing front (-Y)
    for gx in (xc - 0.018, xc + 0.048):
        p.cylinder((gx, yc - 0.020, zc), (gx, yc - 0.048, zc), 0.008, "brass", sides=12)
        p.cylinder((gx, yc - 0.046, zc), (gx, yc - 0.068, zc), 0.029, "brass", sides=24)
        p.cylinder((gx, yc - 0.066, zc), (gx, yc - 0.070, zc), 0.024, "dial_white", sides=24)
        # Black pointer needle
        p.box((gx + 0.004, yc - 0.0715, zc + 0.004), (0.018, 0.002, 0.003), "black_motor",
              rot_mat=Matrix.Rotation(radians(35), 3, "Y"))
        p.cylinder((gx, yc - 0.070, zc), (gx, yc - 0.073, zc), 0.0035, "black_motor", sides=10)
    return p.finish(col)


def build_safety_relief_valve(col):
    p = PartBuilder("safety_relief_valve")
    xc, yc, zc = 0.278, -0.020, 0.488
    # Brass tee & vertical safety relief valve + pull ring
    p.cylinder((xc, yc, zc), (xc, yc, zc + 0.072), 0.011, "brass", sides=16)
    p.cylinder((xc, yc, zc + 0.025), (xc, yc, zc + 0.040), 0.015, "brass", sides=6, smooth=False)
    p.torus((xc, yc, zc + 0.084), 0.013, 0.0025, "plate_steel", Matrix.Rotation(pi / 2, 3, "X"), 18, 8)
    # Dual brass quick-coupler air outlets pointing right (+X)
    for dy in (-0.018, 0.022):
        p.cylinder((xc, yc + dy, zc), (xc + 0.056, yc + dy, zc), 0.010, "brass", sides=16)
        p.cylinder((xc + 0.028, yc + dy, zc), (xc + 0.048, yc + dy, zc), 0.015, "brass", sides=18)
    return p.finish(col)


def build_wheels_and_feet(col):
    p = PartBuilder("wheels_and_feet")
    # Rear axle & two rubber wheels at X = -0.345, Z = 0.105 (bottom = 0.000!)
    wx, wz, wr = -0.345, 0.105, 0.105
    y_tank = -0.020
    # Axle shaft
    p.cylinder((wx, -0.205, wz), (wx, 0.165, wz), 0.012, "plate_steel", sides=16)
    # Red welded axle brackets from tank underside
    for by in (-0.115, 0.075):
        p.box((wx, by, 0.128), (0.042, 0.024, 0.068), "red_enamel", bevel=0.003)
    # Left (front, outer Y = -0.215!) and right (back, outer Y = +0.175) wheels
    for wy in (-0.190, 0.150):
        # Rubber tyre outer rim (radius 0.105 -> touches Z = 0.000!)
        p.torus((wx, wy, wz), wr - 0.024, 0.024, "black_rubber", Matrix.Rotation(pi / 2, 3, "X"), 32, 14)
        # Inner wheel hub & 5 spokes
        p.cylinder((wx, wy - 0.020, wz), (wx, wy + 0.020, wz), 0.026, "black_motor", sides=20)
        p.cylinder((wx, wy - 0.024, wz), (wx, wy + 0.024, wz), 0.014, "plate_steel", sides=16)
        for i in range(5):
            a = 2 * pi * i / 5
            p.cylinder((wx, wy, wz), (wx + (wr - 0.022) * cos(a), wy, wz + (wr - 0.022) * sin(a)), 0.009, "black_motor", sides=10)

    # Front red angled steel support brackets & black rubber anti-vibration feet (bottom = 0.000!)
    fx = 0.205
    for fy in (-0.110, 0.070):
        p.box((fx - 0.010, fy, 0.095), (0.044, 0.036, 0.105), "red_enamel",
              rot_mat=Matrix.Rotation(radians(-14), 3, "Y"), bevel=0.003)
        p.cone((fx, fy, 0.000), (fx, fy, 0.048), 0.024, 0.028, "black_rubber", sides=20)
    return p.finish(col)


def build_push_handle(col):
    p = PartBuilder("push_handle")
    # Black tubular U-handle emerging from sleeves at X=0.275, sweeping forward to X_max = +0.525
    r = 0.015
    y_front, y_back = -0.145, 0.105
    pts = [
        (0.275, y_front, 0.362),
        (0.355, y_front, 0.372),
        (0.455, y_front, 0.560),
        (0.510, y_front + 0.020, 0.688),
        (0.510, y_back - 0.020, 0.688),
        (0.455, y_back, 0.560),
        (0.355, y_back, 0.372),
        (0.275, y_back, 0.362),
    ]
    p.tube(pts, r, "black_handle", res_u=14, bevel_res=3, curved=True)
    return p.finish(col)


def render_studio_pair(mesh_objs, prefix):
    """Render matching 960x720 3/4 front and 3/4 back studio previews on clean light-grey sweep."""
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in mesh_objs for v in o.data.vertices]
    centre = Vector((
        0.5 * (min(p.x for p in pts) + max(p.x for p in pts)),
        0.5 * (min(p.y for p in pts) + max(p.y for p in pts)),
        0.5 * (min(p.z for p in pts) + max(p.z for p in pts)),
    ))
    span = max(
        max(p.x for p in pts) - min(p.x for p in pts),
        max(p.y for p in pts) - min(p.y for p in pts),
        max(p.z for p in pts) - min(p.z for p in pts),
    )

    world = bpy.data.worlds.new(f"Studio_{prefix}")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.78, 0.80, 0.82, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world

    def add_light(name, offset, energy, color, size):
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.color, d.size = energy, color, size
        o = bpy.data.objects.new(name, d)
        scene.collection.objects.link(o)
        o.location = centre + Vector(offset) * span
        o.rotation_euler = (centre - o.location).to_track_quat("-Z", "Y").to_euler()
        return o

    lights = [
        add_light("Key", (-2.2, -2.6, 2.2), 180 * span * span, (1.0, 0.99, 0.97), 2.2 * span),
        add_light("Fill", (2.6, 2.2, 1.8), 130 * span * span, (0.95, 0.98, 1.0), 2.5 * span),
        add_light("Top", (0.0, 0.0, 3.0), 90 * span * span, (1.0, 1.0, 1.0), 2.5 * span),
    ]

    min_z = min(p.z for p in pts)
    bpy.ops.mesh.primitive_plane_add(size=14.0 * span, location=(centre.x, centre.y, min_z))
    floor = bpy.context.object
    fmat = bpy.data.materials.new(f"Floor_{prefix}")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.76, 0.78, 0.80, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    floor.data.materials.append(fmat)

    cam_d = bpy.data.cameras.new(f"Cam_{prefix}")
    cam_d.lens = 50.0
    cam_d.sensor_width = 36.0
    cam = bpy.data.objects.new(f"Cam_{prefix}", cam_d)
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
    scene.view_settings.exposure = -0.15

    paths = []
    for suffix, vdir in (("front", (0.42, -0.88, 0.24)), ("back", (-0.42, 0.88, 0.24))):
        v = Vector(vdir).normalized()
        u = Vector((0, 0, 1))
        right = u.cross(v).normalized()
        up = v.cross(right).normalized()
        rot = Matrix(((right.x, up.x, v.x), (right.y, up.y, v.y), (right.z, up.z, v.z)))
        rs = [p.dot(right) for p in pts]
        us = [p.dot(up) for p in pts]
        vs = [p.dot(v) for p in pts]
        target = right * (0.5 * (min(rs) + max(rs))) + up * (0.5 * (min(us) + max(us))) + v * (0.5 * (min(vs) + max(vs)))
        tan_x = (36.0 / (2.0 * 50.0)) * 0.78
        tan_y = tan_x / (960 / 720)
        d_req = 0.5
        for p in pts:
            rel = p - target
            d_req = max(d_req, rel.dot(v) + abs(rel.dot(right)) / tan_x, rel.dot(v) + abs(rel.dot(up)) / tan_y)
        cam.location = target + v * d_req
        cam.rotation_euler = rot.to_euler()
        bpy.context.view_layer.update()
        out_png = OUT / f"{prefix}_{suffix}.png"
        scene.render.filepath = str(out_png)
        assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
        paths.append(out_png)
        print(f"RENDERED {out_png.name} ({out_png.stat().st_size} bytes)", flush=True)

    for obj in [floor, cam, *lights]:
        bpy.data.objects.remove(obj, do_unlink=True)
    return paths


def main():
    t0 = perf_counter()
    scene = reset()
    make_palette()
    col = bpy.data.collections.new("Workshop Air Compressor")
    scene.collection.children.link(col)

    parts = [
        build_receiver_tank(col),
        build_compliance_plate(col),
        build_condensate_drain_valve(col),
        build_electric_motor(col),
        build_vtwin_pump(col),
        build_belt_guard(col),
        build_pressure_switch(col),
        build_pressure_gauges(col),
        build_safety_relief_valve(col),
        build_wheels_and_feet(col),
        build_push_handle(col),
    ]
    bpy.context.view_layer.update()

    # Exact normalisation: centre X=0, Y=0, ground minZ=0, and scale cleanly to exact target dimensions
    pts = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    bx0, bx1 = min(p.x for p in pts), max(p.x for p in pts)
    by0, by1 = min(p.y for p in pts), max(p.y for p in pts)
    bz0, bz1 = min(p.z for p in pts), max(p.z for p in pts)

    sx = TARGET_LEN_X / (bx1 - bx0)
    sy = TARGET_WID_Y / (by1 - by0)
    sz = TARGET_HGT_Z / (bz1 - bz0)
    cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
    xform = Matrix.Diagonal((sx, sy, sz, 1.0)) @ Matrix.Translation((-cx, -cy, -bz0))
    for o in parts:
        o.data.transform(xform)
        o.data.update()

    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    dims_blender_mm = [
        round((max(p.x for p in pts) - min(p.x for p in pts)) * 1000.0, 2),
        round((max(p.y for p in pts) - min(p.y for p in pts)) * 1000.0, 2),
        round((max(p.z for p in pts) - min(p.z for p in pts)) * 1000.0, 2),
    ]
    min_z_mm = round(min(p.z for p in pts) * 1000.0, 4)

    # Check triangle counts
    part_tris = {}
    for o in parts:
        o.data.calc_loop_triangles()
        part_tris[o.name] = len(o.data.loop_triangles)
    total_tris = sum(part_tris.values())
    assert total_tris < 50000, f"Exceeded 50k tris: {total_tris}"

    # Export uncompressed GLB (Y-up, grounded minY=0)
    glb_path = OUT / "compressor_blender.glb"
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    assert bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_draco_mesh_compression_enable=False,
        export_animations=False,
    ) == {"FINISHED"}
    glb_bytes = glb_path.stat().st_size
    glb_sha = sha256(glb_path.read_bytes()).hexdigest()
    assert glb_bytes < 5 * 1024 * 1024, f"GLB exceeds 5 MB: {glb_bytes}"

    # Save native .blend
    bpy.context.preferences.filepaths.save_version = 0
    blend_path = OUT / "compressor_blender.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True) == {"FINISHED"}
    build_s = round(perf_counter() - t0, 3)

    # Render Blender 3/4 front and back studio previews
    render_studio_pair(parts, "compressor_blender")

    # Render untouched ComfyUI TRELLIS.2 GLB with matching studio setup
    trellis_glb = OUT.parent / "comfyui" / "compressor_trellis2_raw.glb"
    reset()
    bpy.ops.import_scene.gltf(filepath=str(trellis_glb))
    bpy.context.view_layer.update()
    t_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    render_studio_pair(t_meshes, "compressor_trellis2")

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
        "grounded_min_y_mm": min_z_mm,
        "scale_adjustments": [round(sx, 4), round(sy, 4), round(sz, 4)],
    }
    print("COMPRESSOR_BUILT", json.dumps(summary), flush=True)


if __name__ == "__main__":
    assert bpy.app.background
    main()
