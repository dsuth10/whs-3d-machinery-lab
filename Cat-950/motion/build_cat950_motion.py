"""Build and verify the motion-ready Cat 950 standard-lift rig and GLB."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt
from pathlib import Path
import sys
from time import perf_counter

import bmesh
import bpy
from mathutils import Matrix, Vector


OUT = Path(__file__).resolve().parent
AEST = timezone(timedelta(hours=10), "AEST")
AXLE_Z = 0.734
TRACK = 2.140
REAR_X, FRONT_X = 1.675, -1.675
BUCKET_PIN = (-3.043, 0.0, 0.624)
ARM_PIN = (-0.696, 0.0, 1.963)
BELLCRANK_PIN = (-2.323, 0.0, 1.445)
LOWER_PULL_PIN = (-2.657, 0.0, 1.063)
UPPER_ROD_PIN = (-2.505, 0.0, 1.994)
BUCKET_TILT_PIN = (-3.118, 0.0, 1.162)
BUCKET_WIDTH = 2.927
BUCKET_TIP = -4.621

PIVOTS = {
    "rear_frame": (None, (0, 0, 0), None),
    "front_frame": ("rear_frame", (0, 0, 0.966), "Z"),
    "rear_axle_oscillation": ("rear_frame", (REAR_X, 0, AXLE_Z), "X"),
    "front_axle": ("front_frame", (FRONT_X, 0, AXLE_Z), None),
    "lift_arms": ("front_frame", ARM_PIN, "Y"),
    "tilt_bellcrank": ("lift_arms", BELLCRANK_PIN, "Y"),
    "bucket": ("lift_arms", BUCKET_PIN, "Y"),
    "tilt_link": ("tilt_bellcrank", LOWER_PULL_PIN, "Y"),
}
PIVOTS.update({
    f"wheel_{axle}_{side}": (parent, (x, sign * TRACK / 2, AXLE_Z), "Y")
    for axle, x, parent in (("front", FRONT_X, "front_axle"), ("rear", REAR_X, "rear_axle_oscillation"))
    for side, sign in (("left", -1), ("right", 1))
})

# Cylinder specs: (base_pin, rod_pin, radius, root, follower, portion, rod_length_m)
# rod_length_m is measured from rod_pin back toward base_pin along the cylinder axis.
CYLINDER_SPECS = {
    "steering_cylinder_left": {
        "base": (0.557, -0.566, 1.043),
        "rod": (-0.679, -0.674, 0.960),
        "radius": 0.078,
        "root": "rear_frame",
        "follower": "front_frame",
        "portion": 0.57,
        "rod_length": 0.850,
    },
    "steering_cylinder_right": {
        "base": (0.557, 0.566, 1.043),
        "rod": (-0.679, 0.674, 0.960),
        "radius": 0.078,
        "root": "rear_frame",
        "follower": "front_frame",
        "portion": 0.57,
        "rod_length": 0.850,
    },
    "lift_cylinder_left": {
        "base": (-0.813, -0.526, 0.884),
        "rod": (-1.801, -0.497, 1.439),
        "radius": 0.092,
        "root": "front_frame",
        "follower": "lift_arms",
        "portion": 0.89,
        "rod_length": 1.1536,
    },
    "lift_cylinder_right": {
        "base": (-0.813, 0.526, 0.884),
        "rod": (-1.801, 0.497, 1.439),
        "radius": 0.092,
        "root": "front_frame",
        "follower": "lift_arms",
        "portion": 0.89,
        "rod_length": 1.1536,
    },
    "zbar_tilt_cylinder": {
        "base": (-0.691, 0.0, 1.949),
        "rod": UPPER_ROD_PIN,
        "radius": 0.119,
        "root": "front_frame",
        "follower": "tilt_bellcrank",
        "portion": 0.68,
        "rod_length": 1.300,
    },
}

REQUIRED_ANCHORS = [
    "steering_cylinder_left_base_pin",
    "steering_cylinder_left_rod_pin",
    "steering_cylinder_right_base_pin",
    "steering_cylinder_right_rod_pin",
    "lift_cylinder_left_base_pin",
    "lift_cylinder_left_rod_pin",
    "lift_cylinder_right_base_pin",
    "lift_cylinder_right_rod_pin",
    "zbar_tilt_cylinder_base_pin",
    "zbar_tilt_cylinder_rod_pin",
    "bucket_tilt_pin_station",
    "zbar_lower_pull_pin_station",
    "zbar_upper_rod_pin_station",
]

TARGETS_MM = {
    "wheelbase": 3350,
    "tread_centre_spacing": 2140,
    "loaded_width_over_tyres": 2824,
    "rops_height": 3456,
    "hood_height": 2695,
    "exhaust_height": 3408,
    "beacon_height": 3736,
    "axle_centre_height": 734,
    "rear_axle_to_hitch": 1675,
    "rear_axle_to_counterweight": 1942,
    "bare_length": 6797,
    "level_bucket_length": 8238,
    "bucket_width": 2927,
    "belly_guard_clearance": 354,
}

MAT = {}
GROUPS = {}


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def reset():
    assert bpy.ops.wm.read_factory_settings(use_empty=True) == {"FINISHED"}
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    return scene


def material(name, colour, rough, metal=0, grain=0, alpha=1):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, alpha)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*colour, alpha)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        mat.surface_render_method = "BLENDED"
    if grain:
        nodes = mat.node_tree.nodes
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = grain
        tex.inputs["Detail"].default_value = 2.3
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.19
        bump.inputs["Distance"].default_value = 0.006
        mat.node_tree.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_palette():
    MAT.clear()
    definitions = {
        "yellow": ("Sunflower industrial enamel", (0.77, 0.354, 0.014), 0.31, 0.17, 78),
        "gold": ("Ochre cast structural paint", (0.61, 0.289, 0.016), 0.40, 0.17, 64),
        "top": ("Yellow formed panel finish", (0.84, 0.412, 0.021), 0.34, 0.11, 80),
        "dark": ("Charcoal powder-coated steel", (0.030, 0.038, 0.047), 0.37, 0.31, 80),
        "soft": ("Flexible black trim", (0.020, 0.024, 0.025), 0.65, 0, 110),
        "tyre": ("Carbon-black radial sidewall", (0.025, 0.027, 0.028), 0.78, 0, 180),
        "lug": ("Dense tread block rubber", (0.032, 0.034, 0.035), 0.74, 0, 150),
        "bead": ("Moulded sidewall lines", (0.038, 0.040, 0.041), 0.73, 0, 100),
        "steel": ("Machined pin and anchor steel", (0.218, 0.239, 0.252), 0.32, 0.66, 90),
        "lightsteel": ("Polished hydraulic chrome", (0.47, 0.515, 0.54), 0.21, 0.81),
        "cast": ("Raw cast axle steel", (0.084, 0.092, 0.099), 0.47, 0.61, 55),
        "scoop": ("High-wear golden bucket steel", (0.54, 0.265, 0.036), 0.40, 0.34, 73),
        "wear": ("Burnished bolt-on cutting steel", (0.24, 0.213, 0.159), 0.33, 0.70, 95),
        "recess": ("Engine aperture shadow", (0.010, 0.013, 0.014), 0.83),
        "vent": ("Punched grille metal", (0.080, 0.090, 0.093), 0.51, 0.37, 100),
        "cab": ("Soft charcoal seat upholstery", (0.045, 0.052, 0.057), 0.69, 0, 122),
        "insert": ("Textured seat inserts", (0.087, 0.094, 0.095), 0.67, 0, 137),
        "glass": ("Cab green-grey glazing", (0.18, 0.30, 0.271), 0.16, 0.04, 0, 0.23),
        "mirror": ("Polished mirror surface", (0.43, 0.49, 0.53), 0.16, 0.88),
        "lens": ("Pale rectangular lamp lens", (0.92, 0.889, 0.771), 0.25, 0.13),
        "red": ("Tail lamp ruby lens", (0.61, 0.037, 0.018), 0.26, 0.14),
        "amber": ("Beacon honey amber lens", (0.98, 0.39, 0.033), 0.24, 0.11),
        "display": ("Smoked electronic display", (0.079, 0.162, 0.177), 0.19, 0.22),
        "belt": ("Seat belt webbing", (0.32, 0.061, 0.028), 0.83, 0, 120),
    }
    MAT.update({key: material(*args) for key, args in definitions.items()})


def organise(obj, parent, kind=None):
    if parent is not None:
        bpy.context.view_layer.update()
        obj.parent = parent
        if "design_matrix_inv" in parent:
            rows = parent["design_matrix_inv"]
            obj.matrix_parent_inverse = Matrix([list(r) for r in rows])
        else:
            obj.matrix_parent_inverse = Matrix.Translation(-Vector(parent["design_origin_m"]))
    if kind:
        GROUPS[kind].objects.link(obj)
        for collection in tuple(obj.users_collection):
            if collection != GROUPS[kind]:
                collection.objects.unlink(obj)
    return obj


def group(scene, name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    GROUPS[name] = c
    return c


def marker(name, point, parent=None, axis=None, kind="Controls", rotation=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = point
    if rotation is not None:
        obj.rotation_euler = rotation
    obj.empty_display_type = "SPHERE"
    obj.empty_display_size = 0.08
    obj["design_origin_m"] = Vector(point)
    if rotation is not None:
        m = Matrix.Translation(Vector(point)) @ obj.rotation_euler.to_matrix().to_4x4()
        inv = m.inverted()
        obj["design_matrix_inv"] = [list(row) for row in inv]
    if axis:
        obj["blender_hinge_axis"] = f"+{axis}"
        obj["gltf_hinge_axis"] = {"X": "+X", "Y": "-Z", "Z": "+Y"}[axis]
    return organise(obj, parent, kind)


def fixed_mesh(name, vertices, faces, key, parent, kind, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(MAT[key])
    if smooth:
        for poly in data.polygons:
            poly.use_smooth = True
    return organise(obj, parent, kind)


def edges(obj, width, segments=3):
    if width:
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new("Manufactured edge radii", "BEVEL")
        mod.width, mod.segments = width, segments
        mod.harden_normals = True
        bpy.ops.object.modifier_apply(modifier=mod.name)


def box(name, at, size, key, parent, kind, edge=0.012, rotation=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    obj = bpy.context.object
    obj.name = obj.data.name = name
    obj.data.transform(Matrix.Diagonal((*size, 1)))
    if rotation is not None:
        obj.rotation_euler = rotation.to_euler()
    obj.data.materials.append(MAT[key])
    edges(obj, edge)
    return organise(obj, parent, kind)


def cylinder(name, start, end, radius, key, parent, kind, sides=32, edge=0.004):
    a, b = Vector(start), Vector(end)
    vec = b - a
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=sides, radius=radius, depth=vec.length,
        location=(a + b) / 2, rotation=vec.to_track_quat("Z", "Y").to_euler(),
    )
    obj = bpy.context.object
    obj.name = obj.data.name = name
    obj.data.materials.append(MAT[key])
    edges(obj, edge, 2)
    if sides > 8:
        for poly in obj.data.polygons:
            poly.use_smooth = abs(poly.normal.z) < 0.985
    return organise(obj, parent, kind)


def beam(name, start, end, size, key, parent, kind, edge=0.010):
    a, b = Vector(start), Vector(end)
    delta = b - a
    return box(name, (a + b) / 2, (*size, delta.length + 0.020), key, parent, kind, edge,
               delta.to_track_quat("Z", "Y").to_matrix())


def prism(name, profile, y, width, key, parent, kind, edge=0.014):
    pairs = zip(profile, profile[1:] + profile[:1])
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs) < 0:
        profile = profile[::-1]
    n = len(profile)
    verts = [(x, offset, z) for offset in (y - width / 2, y + width / 2) for x, z in profile]
    faces = [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
    faces.extend((i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n))
    obj = fixed_mesh(name, verts, faces, key, parent, kind)
    edges(obj, edge)
    return obj


def rail(name, points, radius, key, parent, kind, curved=True):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 3
    data.resolution_u = 10
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER" if curved else "POLY")
    if curved:
        spline.bezier_points.add(len(points) - 1)
        for control, point in zip(spline.bezier_points, points):
            control.co = point
            control.handle_left_type = control.handle_right_type = "AUTO"
    else:
        spline.points.add(len(points) - 1)
        for control, point in zip(spline.points, points):
            control.co = (*point, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(MAT[key])
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    return organise(bpy.context.object, parent, kind)


class Batch:
    """Build repeated solid details as one object and one material draw."""

    def __init__(self):
        self.verts, self.faces = [], []

    def append(self, vertices, faces):
        offset = len(self.verts)
        self.verts.extend(vertices)
        self.faces.extend(tuple(i + offset for i in face) for face in faces)

    def box(self, point, size, rotation=None):
        x, y, z = (value / 2 for value in size)
        corners = [Vector((sx * x, sy * y, sz * z)) for sx, sy, sz in (
            (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
            (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
        verts = [Vector(point) + (rotation @ v if rotation else v) for v in corners]
        self.append(verts, ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))

    def bolt_y(self, x, y, z, depth, radius):
        n = 6
        verts = [(x + radius * cos(i * pi / 3), y + d, z + radius * sin(i * pi / 3))
                 for d in (0, depth) for i in range(n)]
        faces = [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
        faces.extend((i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n))
        self.append(verts, faces if depth > 0 else [f[::-1] for f in faces])

    def object(self, name, key, parent, kind):
        return fixed_mesh(name, self.verts, self.faces, key, parent, kind)


def correct_closed_normals(obj):
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
            bm.to_mesh(obj.data)
    finally:
        bm.free()


def spin(name, centre, profile, key, parent, kind, sides=80, floor=None):
    x, y, z = centre
    vertices = []
    for offset, r in profile:
        for i in range(sides):
            a = i * 2 * pi / sides
            height = z + r * sin(a)
            vertices.append((x + r * cos(a), y + offset, max(floor, height) if floor is not None else height))
    faces = []
    for row in range(len(profile)):
        for i in range(sides):
            j = (i + 1) % sides
            a, b = row * sides + i, row * sides + j
            next_row = (row + 1) % len(profile) * sides
            faces.append((a, b, next_row + j, next_row + i))
    obj = fixed_mesh(name, vertices, faces, key, parent, kind, True)
    correct_closed_normals(obj)
    return obj


def shaped_tread(name, centre, parent, kind):
    x, y, z = centre
    geo = Batch()
    lanes = ((-0.258, 0.084, 0.11), (-0.101, 0.103, 0.0), (0.101, 0.103, 0.49), (0.258, 0.084, 0.60))
    plan = ((-0.91, -0.48), (-0.76, -0.94), (0.56, -1.0), (1.0, -0.46),
            (0.93, 0.50), (0.68, 0.94), (-0.55, 1.0), (-1.0, 0.46))
    n = len(plan)
    for lane, (offset, half_y, phase) in enumerate(lanes):
        for block in range(34):
            vertices = []
            for inset, height in ((1.02, -0.004), (1.0, 0.021), (0.80, 0.034)):
                for u, v in plan:
                    d = max(-0.339, min(0.339, offset + v * half_y * inset))
                    base = 0.774 - 0.052 * (abs(d) / 0.34) ** 3
                    a = 2 * pi * (block + phase) / 34 + (u * 0.058 * inset + d * 0.23) / base
                    r = base + height
                    vertices.append((x + r * cos(a), y + d, max(0, z + r * sin(a))))
            faces = [tuple(reversed(range(n)))]
            for row in (0, 1):
                for j in range(n):
                    a, b = row * n + j, row * n + (j + 1) % n
                    faces.append((a, b, b + n, a + n))
            faces.append(tuple(range(2 * n, 3 * n)))
            geo.append(vertices, faces)
    obj = geo.object(name, "lug", parent, kind)
    correct_closed_normals(obj)
    return obj


def wheel(name, root, x, sign, kind):
    y = sign * TRACK / 2
    side = [(0.0, 0.776), (0.120, 0.775), (0.218, 0.768), (0.277, 0.750),
            (0.314, 0.707), (0.330, 0.661), (0.342, 0.581), (0.341, 0.492),
            (0.332, 0.414), (0.306, 0.343), (0.270, 0.313)]
    profile = [(-a, r) for a, r in side[:0:-1]] + side
    spin(f"{name}_tyre", (x, y, AXLE_Z), profile, "tyre", root, kind, 96, 0.019)
    shaped_tread(f"{name}_tread_blocks", (x, y, AXLE_Z), root, kind)
    rim = [(-0.279, 0.3175), (-0.290, 0.335), (-0.264, 0.348), (-0.238, 0.315), (-0.175, 0.286),
           (0.175, 0.286), (0.238, 0.315), (0.264, 0.348), (0.290, 0.335), (0.279, 0.3175),
           (0.213, 0.275), (0.16, 0.245), (-0.16, 0.245), (-0.213, 0.275)]
    spin(f"{name}_deep_rim", (x, y, AXLE_Z), rim, "gold", root, kind, 72)
    for i, (out, r) in enumerate(((0.339, 0.51), (0.341, 0.565), (0.334, 0.625)), 1):
        a = sign * out
        spin(f"{name}_sidewall_bead_{i}", (x, y, AXLE_Z),
             [(a - 0.002, r - 0.003), (a + 0.001, r - 0.003), (a + 0.001, r + 0.003), (a - 0.002, r + 0.003)],
             "bead", root, kind, 72)
    cylinder(f"{name}_hub_plate", (x, y - sign * 0.19, AXLE_Z), (x, y + sign * 0.168, AXLE_Z),
             0.253, "yellow", root, kind, 64, 0.012)
    cylinder(f"{name}_planetary_hub", (x, y + sign * 0.165, AXLE_Z), (x, y + sign * 0.240, AXLE_Z),
             0.158, "gold", root, kind, 48, 0.009)
    cylinder(f"{name}_dust_cap", (x, y + sign * 0.239, AXLE_Z), (x, y + sign * 0.252, AXLE_Z),
             0.102, "yellow", root, kind, 40, 0.007)
    bolts = Batch()
    for p, radius, number, distance in ((0.203, 0.015, 22, 0.17), (0.113, 0.011, 10, 0.241)):
        for i in range(number):
            a = 2 * pi * i / number
            bolts.bolt_y(x + p * cos(a), y + sign * distance, AXLE_Z + p * sin(a), sign * 0.019, radius)
    bolts.object(f"{name}_hub_fasteners", "steel", root, kind)
    cylinder(f"{name}_valve", (x + 0.273, y + sign * 0.244, AXLE_Z + 0.027),
             (x + 0.294, y + sign * 0.278, AXLE_Z + 0.032), 0.009, "steel", root, kind, 12, 0.001)


def radial_fender(name, x, sign, angle_range, root, kind):
    y0, y1 = sign * 0.717, sign * 1.398
    angles = [radians(angle_range[0] + (angle_range[1] - angle_range[0]) * i / 32) for i in range(33)]
    vertices = []
    for a in angles:
        for radius, y in ((0.875, y0), (0.875, y1), (0.921, y1), (0.937, y1 - sign * 0.028),
                          (0.937, y0 + sign * 0.036), (0.919, y0)):
            vertices.append((x + radius * cos(a), y, AXLE_Z + radius * sin(a)))
    faces = [tuple(reversed(range(6)))]
    for i in range(32):
        for j in range(6):
            a, b = i * 6 + j, i * 6 + (j + 1) % 6
            faces.append((a, b, b + 6, a + 6))
    faces.append(tuple(range(32 * 6, 33 * 6)))
    obj = fixed_mesh(name, vertices, faces, "top", root, kind, True)
    correct_closed_normals(obj)
    bolts = Batch()
    for a in angles[2::5]:
        bolts.bolt_y(x + 0.904 * cos(a), y1, AXLE_Z + 0.904 * sin(a), sign * 0.006, 0.012)
    bolts.object(f"{name}_seam_fasteners", "steel", root, kind)


def axle(name, x, root, kind):
    cylinder(f"{name}_axle_tube", (x, -1.010, AXLE_Z), (x, 1.010, AXLE_Z), 0.130, "cast", root, kind, 40, 0.013)
    box(f"{name}_differential_casting", (x, 0, AXLE_Z), (0.570, 0.541, 0.504), "cast", root, kind, 0.103)
    cylinder(f"{name}_pinion_neck", (x - 0.364, 0, AXLE_Z), (x + 0.318, 0, AXLE_Z), 0.161, "steel", root, kind, 36)
    for sign in (-1, 1):
        cylinder(f"{name}_axle_flange_{sign}", (x, sign * 0.645, AXLE_Z), (x, sign * 0.754, AXLE_Z), 0.179,
                 "cast", root, kind, 40, 0.011)


def rounded_deck(name, levels, key, root, kind):
    verts = []
    for z, x0, x1, w, front, rear in levels:
        for x, y, r, start in ((x1 - rear, w - rear, rear, 0), (x0 + front, w - front, front, 90),
                               (x0 + front, -w + front, front, 180), (x1 - rear, -w + rear, rear, 270)):
            for i in range(9):
                angle = radians(start + i * 90 / 8)
                verts.append((x + r * cos(angle), y + r * sin(angle), z))
    n = len(verts) // len(levels)
    faces = [tuple(reversed(range(n)))]
    for row in range(len(levels) - 1):
        for i in range(n):
            a, b = row * n + i, row * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range(len(verts) - n, len(verts))))
    obj = fixed_mesh(name, verts, faces, key, root, kind)
    for face in list(obj.data.polygons)[1:-1]:
        face.use_smooth = True
    return obj


def engine_hood(root, kind):
    rings = [
        (1.035, 0.93, 1.598, 2.571), (1.086, 1.01, 1.561, 2.662),
        (1.211, 1.035, 1.548, 2.695), (1.650, 1.032, 1.553, 2.691),
        (2.121, 1.022, 1.529, 2.651), (2.547, 1.006, 1.474, 2.592),
        (2.997, 0.976, 1.442, 2.522), (3.195, 0.944, 1.448, 2.470),
        (3.348, 0.864, 1.511, 2.412),
    ]
    verts = []
    for x, w, bottom, top in rings:
        verts.extend((x, y, z) for y, z in (
            (-w + 0.12, bottom), (-w, bottom + 0.12), (-w, top - 0.21), (-w + 0.06, top - 0.06),
            (-w + 0.18, top), (0, top), (w - 0.18, top), (w - 0.06, top - 0.06),
            (w, top - 0.21), (w, bottom + 0.12), (w - 0.12, bottom)))
    n = len(verts) // len(rings)
    faces = [tuple(range(n))]
    for row in range(len(rings) - 1):
        for i in range(n):
            a, b = row * n + i, row * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
    faces.append(tuple(reversed(range(len(verts) - n, len(verts)))))
    obj = fixed_mesh("engine_hood", verts, faces, "yellow", root, kind)
    correct_closed_normals(obj)
    for face in list(obj.data.polygons)[1:-1]:
        face.use_smooth = True


def side_vent(name, x, sign, z, w, h, y, root, kind):
    box(f"{name}_surround", (x, sign * y, z), (w + 0.045, 0.026, h + 0.045), "gold", root, kind, 0.028)
    box(f"{name}_recess", (x, sign * (y + 0.015), z), (w, 0.027, h), "recess", root, kind, 0.019)
    perforations = Batch()
    n = int(h / 0.027)
    for i in range(n):
        z_i = z - h / 2 + 0.020 + i * (h - 0.039) / max(n - 1, 1)
        perforations.box((x, sign * (y + 0.032), z_i), (w - 0.020, 0.009, 0.009))
    for i in range(7):
        x_i = x - w / 2 + 0.022 + i * (w - 0.044) / 6
        perforations.box((x_i, sign * (y + 0.030), z), (0.008, 0.010, h - 0.035))
    perforations.object(f"{name}_metal_screen", "vent", root, kind)
    bolts = Batch()
    for dx in (-0.045 - w / 2 + 0.018, w / 2 + 0.010):
        for dz in (-h / 2 + 0.018, h / 2 - 0.018):
            bolts.bolt_y(x + dx, sign * (y + 0.025), z + dz, sign * 0.006, 0.008)
    bolts.object(f"{name}_screen_screws", "steel", root, kind)


def rear_frame(root, kind):
    rounded_deck("rear_lower_frame", [
        (0.444, 0.165, 3.22, 0.60, 0.13, 0.19), (0.531, 0.10, 3.39, 0.78, 0.15, 0.23),
        (0.942, 0.12, 3.45, 0.84, 0.18, 0.24), (1.345, 0.24, 3.36, 0.83, 0.21, 0.25),
    ], "gold", root, kind)
    box("rear_powertrain_belly_guard", (1.417, 0, 0.432), (2.54, 1.17, 0.156), "cast", root, kind, 0.044)
    rounded_deck("counterweight_casting", [
        (0.488, 2.785, 3.486, 1.00, 0.18, 0.20), (0.562, 2.719, 3.560, 1.15, 0.20, 0.20),
        (0.670, 2.688, 3.617, 1.23, 0.19, 0.21), (0.953, 2.704, 3.617, 1.23, 0.18, 0.19),
        (1.031, 2.817, 3.546, 1.18, 0.15, 0.14), (1.068, 2.951, 3.461, 1.09, 0.11, 0.10),
    ], "yellow", root, kind)
    box("counterweight_tow_recess", (3.592, 0, 0.776), (0.032, 0.392, 0.154), "recess", root, kind, 0.032)
    cylinder("counterweight_tow_pin", (3.574, 0, 0.713), (3.574, 0, 0.836), 0.027, "steel", root, kind, 20, 0.004)
    engine_hood(root, kind)
    box("rear_radiator_surround", (3.264, 0, 1.745), (0.215, 1.64, 1.349), "dark", root, kind, 0.113,
        Matrix.Rotation(-0.119, 3, "Y"))
    box("rear_radiator_screen", (3.391, 0, 1.724), (0.040, 1.439, 1.084), "recess", root, kind, 0.060,
        Matrix.Rotation(-0.119, 3, "Y"))
    vents = Batch()
    for i in range(12):
        z = 1.274 + i * 0.082
        vents.box((3.418 - (z - 1.72) * 0.119, 0, z), (0.025, 1.332, 0.038), Matrix.Rotation(-0.13, 3, "Y"))
        for j in range(8):
            vents.box((3.398 - (z - 1.72) * 0.119, -0.57 + j * 0.162, z), (0.021, 0.015, 0.067))
    vents.object("rear_radiator_airflow_baffles", "vent", root, kind)
    box("rear_camera_case", (3.357, 0, 2.410), (0.094, 0.160, 0.085), "dark", root, kind, 0.023)
    cylinder("rear_camera_lens", (3.400, 0, 2.414), (3.416, 0, 2.414), 0.023, "display", root, kind, 24)
    for side, sign in (("left", -1), ("right", 1)):
        prism(f"engine_rear_lower_side_{side}", [(2.338, 1.360), (2.597, 1.191), (3.245, 1.146), (3.36, 1.42),
              (3.27, 1.95), (2.436, 1.853)], sign * 0.928, 0.134, "yellow", root, kind, 0.039)
        side_vent(f"upper_engine_vent_{side}", 2.793, sign, 2.105, 0.323, 0.354, 1.011, root, kind)
        side_vent(f"lower_engine_vent_{side}", 2.758, sign, 1.579, 0.324, 0.420, 1.005, root, kind)
        box(f"engine_access_latch_{side}", (2.122, sign * 1.035, 2.202), (0.112, 0.024, 0.048), "dark", root, kind, 0.012)
        box(f"engine_access_seam_{side}", (2.010, sign * 1.033, 2.031), (0.013, 0.012, 0.750), "gold", root, kind, 0.004)
        box(f"rear_lamp_casket_{side}", (3.346, sign * 0.979, 1.146), (0.154, 0.188, 0.181), "dark", root, kind, 0.023)
        box(f"rear_brake_lens_{side}", (3.430, sign * 0.984, 1.179), (0.019, 0.130, 0.065), "red", root, kind, 0.007)
        box(f"rear_reverse_lens_{side}", (3.430, sign * 0.984, 1.118), (0.019, 0.130, 0.047), "lens", root, kind, 0.006)
        box(f"rear_reflector_{side}", (3.607, sign * 0.950, 0.748), (0.012, 0.104, 0.044), "red", root, kind, 0.003)
        box(f"carry_link_platform_{side}", (0.549, sign * 1.012, 1.531), (0.976, 0.358, 0.091), "gold", root, kind, 0.025)
        box(f"carry_platform_non_skid_{side}", (0.565, sign * 1.038, 1.582), (0.838, 0.244, 0.016), "dark", root, kind, 0.006)
        for old, sx in (("front", 0.244), ("rear", 0.641)):
            beam(f"access_ladder_{side}_{old}_stringer", (sx - 0.06, sign * 1.158, 0.513),
                 (sx + 0.075, sign * 1.105, 1.471), (0.062, 0.059), "dark", root, kind)
        sticks = Batch()
        for j, z in enumerate((0.540, 0.866, 1.188), 1):
            box(f"access_ladder_{side}_tread_{j}", (0.456 + 0.11 * (z - 0.55), sign * 1.144, z),
                (0.443, 0.263, 0.052), "steel", root, kind, 0.008)
            for dx in (-0.16, -0.08, 0, 0.08, 0.16):
                for dy in (-0.075, 0, 0.075):
                    sticks.box((0.456 + 0.11 * (z - 0.55) + dx, sign * 1.144 + dy, z + 0.029), (0.031, 0.035, 0.009))
        sticks.object(f"access_ladder_{side}_serrations", "dark", root, kind)
        rail(f"access_side_handrail_{side}", [
            (0.977, sign * 1.143, 1.586), (0.992, sign * 1.150, 2.209),
            (1.152, sign * 1.149, 2.849), (1.413, sign * 1.149, 2.852),
            (1.582, sign * 1.149, 2.822), (1.601, sign * 1.128, 1.725)], 0.031, "dark", root, kind)
        rail(f"front_access_grab_{side}", [(0.051, sign * 0.979, 1.565), (-0.077, sign * 1.008, 1.755),
             (-0.106, sign * 0.992, 2.487), (0.041, sign * 0.943, 2.635)], 0.022, "dark", root, kind)
    cylinder("exhaust_base_flange", (2.151, 0.362, 2.624), (2.151, 0.362, 2.694), 0.158, "dark", root, kind, 36)
    cylinder("exhaust_heat_shield", (2.151, 0.362, 2.690), (2.151, 0.362, 3.140), 0.094, "dark", root, kind, 40)
    outlet = prism("exhaust_swept_outlet", [(2.062, 3.090), (2.235, 3.091), (2.410, 3.399),
                   (2.352, 3.408), (2.129, 3.263)], 0.362, 0.156, "dark", root, kind, 0.014)
    outlet.location.z += 0.002147
    box("exhaust_dark_end", (2.398, 0.362, 3.382), (0.015, 0.121, 0.032), "recess", root, kind, 0.007,
        Matrix.Rotation(0.68, 3, "Y"))
    cylinder("air_precleaner_neck", (1.555, -0.352, 2.660), (1.555, -0.352, 2.856), 0.103, "dark", root, kind)
    cylinder("air_precleaner_cap", (1.555, -0.352, 2.827), (1.555, -0.352, 2.937), 0.195, "dark", root, kind, 48, 0.028)


def cab(root, kind):
    rounded_deck("cab_isolation_deck", [
        (1.436, -0.629, 1.139, 0.894, 0.16, 0.13), (1.510, -0.680, 1.153, 0.917, 0.15, 0.13),
        (1.616, -0.642, 1.151, 0.891, 0.14, 0.13),
    ], "gold", root, kind)
    box("cab_insulated_floor", (0.207, 0, 1.612), (1.642, 1.622, 0.149), "dark", root, kind, 0.060)
    rounded_deck("rops_roof", [
        (3.312, -0.293, 1.164, 0.879, 0.13, 0.15), (3.381, -0.338, 1.212, 0.919, 0.15, 0.16),
        (3.434, -0.344, 1.222, 0.922, 0.15, 0.17), (3.456, -0.318, 1.198, 0.884, 0.14, 0.16),
    ], "top", root, kind)
    for side, sign in (("left", -1), ("right", 1)):
        y = sign * 0.813
        a, b = (-0.639, y, 1.667), (-0.195, y * 0.985, 3.353)
        c, d = (1.079, y, 1.667), (1.059, y * 0.997, 3.355)
        beam(f"cab_front_rops_{side}", a, b, (0.082, 0.092), "dark", root, kind)
        beam(f"cab_rear_rops_{side}", c, d, (0.088, 0.090), "dark", root, kind)
        beam(f"cab_door_front_post_{side}", (-0.108, y, 1.702), (0.135, y, 3.369), (0.055, 0.063), "dark", root, kind)
        beam(f"cab_side_header_{side}", b, d, (0.076, 0.071), "dark", root, kind)
        prism(f"cab_door_lower_formed_panel_{side}", [(-0.597, 1.674), (1.059, 1.677), (1.062, 2.284),
              (0.302, 2.326), (-0.411, 2.283)], y, 0.071, "dark", root, kind, 0.028)
        box(f"cab_door_black_belt_{side}", (0.309, sign * 0.852, 2.308), (1.141, 0.037, 0.074), "soft", root, kind, 0.015)
        fixed_mesh(f"cab_door_side_glass_{side}", [(0.003, y, 2.356), (0.173, y, 3.306),
                   (0.982, y, 3.306), (1.030, y, 2.356)], [(0, 1, 2, 3)], "glass", root, kind)
        fixed_mesh(f"cab_forward_quarter_glass_{side}", [(-0.426, y, 2.327), (-0.176, y, 3.313),
                   (0.109, y, 3.315), (-0.026, y, 2.355)], [(0, 1, 2, 3)], "glass", root, kind)
        beam(f"cab_vent_window_post_{side}", (0.814, y, 2.346), (0.821, y, 3.324), (0.027, 0.036), "dark", root, kind, 0.005)
        box(f"cab_door_pull_{side}", (0.874, sign * 0.862, 2.195), (0.169, 0.046, 0.050), "cast", root, kind, 0.016)
        box(f"cab_door_lock_{side}", (0.963, sign * 0.884, 2.193), (0.039, 0.014, 0.028), "steel", root, kind, 0.005)
        for i, z in enumerate((1.876, 2.727), 1):
            box(f"cab_hinge_{side}_{i}", (0.986, sign * 0.846, z), (0.085, 0.090, 0.120), "dark", root, kind, 0.017)
        rail(f"cab_mirror_stem_{side}", [(-0.145, sign * 0.818, 3.190), (-0.211, sign * 1.052, 3.190),
             (-0.225, sign * 1.133, 3.074), (-0.212, sign * 1.122, 2.878)], 0.018, "dark", root, kind)
        box(f"cab_mirror_shell_{side}", (-0.214, sign * 1.139, 2.982), (0.095, 0.159, 0.266), "dark", root, kind, 0.035,
            Matrix.Rotation(sign * 0.12, 3, "Z"))
        box(f"cab_mirror_face_{side}", (-0.166, sign * 1.139, 2.984), (0.013, 0.122, 0.216), "mirror", root, kind, 0.023)
        for j, yc in enumerate((sign * 0.654, sign * 0.420), 1):
            cylinder(f"roof_worklight_case_{side}_{j}", (-0.318, yc, 3.298), (-0.426, yc, 3.298), 0.066,
                     "dark", root, kind, 24, 0.007)
            cylinder(f"roof_worklight_lens_{side}_{j}", (-0.422, yc, 3.298), (-0.440, yc, 3.298), 0.053,
                     "lens", root, kind, 24, 0.005)
    fixed_mesh("cab_front_leant_windscreen", [(-0.618, -0.756, 1.762), (-0.200, -0.756, 3.346),
               (-0.200, 0.756, 3.346), (-0.618, 0.756, 1.762)], [(0, 1, 2, 3)], "glass", root, kind)
    fixed_mesh("cab_rear_glass", [(1.066, -0.760, 2.217), (1.059, -0.760, 3.351),
               (1.059, 0.760, 3.351), (1.066, 0.760, 2.217)], [(0, 1, 2, 3)], "glass", root, kind)
    box("cab_lower_rear_bulkhead", (1.061, 0, 1.916), (0.091, 1.577, 0.519), "dark", root, kind, 0.031)
    beam("windscreen_wiper_arm", (-0.547, -0.585, 2.060), (-0.359, -0.126, 2.746), (0.023, 0.027), "dark", root, kind, 0.004)
    beam("windscreen_wiper_blade", (-0.420, -0.274, 2.489), (-0.298, 0.059, 2.951), (0.024, 0.023), "soft", root, kind, 0.004)
    box("seat_air_suspension", (0.578, 0, 1.812), (0.552, 0.472, 0.348), "dark", root, kind, 0.063)
    for i, z in enumerate((1.699, 1.748, 1.797, 1.846)):
        box(f"seat_suspension_bellows_{i}", (0.576, 0, z), (0.506 - i * 0.016, 0.467, 0.035), "soft", root, kind, 0.011)
    box("operator_seat_cushion", (0.527, 0, 2.013), (0.600, 0.572, 0.154), "cab", root, kind, 0.062)
    box("operator_seat_insert", (0.512, 0, 2.080), (0.465, 0.433, 0.031), "insert", root, kind, 0.014)
    box("operator_seat_back", (0.768, 0, 2.357), (0.173, 0.562, 0.686), "cab", root, kind, 0.062,
        Matrix.Rotation(0.124, 3, "Y"))
    box("operator_seat_back_insert", (0.679, 0, 2.376), (0.044, 0.410, 0.504), "insert", root, kind, 0.020,
        Matrix.Rotation(0.124, 3, "Y"))
    box("operator_head_rest", (0.812, 0, 2.763), (0.159, 0.383, 0.184), "cab", root, kind, 0.048)
    for side, sign in (("left", -1), ("right", 1)):
        box(f"cab_armrest_{side}", (0.483, sign * 0.344, 2.219), (0.433, 0.108, 0.092), "cab", root, kind, 0.032)
    box("seat_belt_webbing", (0.596, 0, 2.100), (0.061, 0.489, 0.013), "belt", root, kind, 0.005,
        Matrix.Rotation(-0.07, 3, "Z"))
    box("seat_belt_latch", (0.582, -0.273, 2.102), (0.063, 0.062, 0.054), "dark", root, kind, 0.009)
    box("seat_belt_release", (0.582, -0.273, 2.132), (0.049, 0.048, 0.010), "red", root, kind, 0.004)
    cylinder("cab_tilt_steering_column", (-0.435, 0, 1.735), (-0.191, 0, 2.228), 0.047, "dark", root, kind)
    centre = Vector((-0.171, 0, 2.262))
    tilt = Vector((0.44, 0, 1)).to_track_quat("Z", "Y")
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48, minor_segments=12, location=centre,
        rotation=tilt.to_euler(), major_radius=0.193, minor_radius=0.018,
    )
    steering = bpy.context.object
    steering.name = "cab_steering_wheel"
    steering.data.materials.append(MAT["soft"])
    organise(steering, root, kind)
    for i in range(3):
        angle = 2 * pi * i / 3
        end = centre + tilt @ Vector((0.177 * cos(angle), 0.177 * sin(angle), 0))
        beam(f"steering_spoke_{i + 1}", centre, end, (0.041, 0.032), "dark", root, kind, 0.006)
    cylinder("steering_centre_pad", centre, centre + tilt @ Vector((0, 0, 0.044)), 0.072, "dark", root, kind, 32, 0.009)
    box("right_armrest_console", (0.274, 0.466, 2.049), (0.323, 0.220, 0.191), "dark", root, kind, 0.033)
    cylinder("loader_joystick", (0.198, 0.454, 2.121), (0.136, 0.468, 2.292), 0.023, "steel", root, kind)
    box("loader_joystick_grip", (0.129, 0.467, 2.300), (0.084, 0.092, 0.091), "soft", root, kind, 0.030)
    box("console_screen", (-0.296, 0.400, 2.081), (0.215, 0.275, 0.037), "display", root, kind, 0.017,
        Matrix.Rotation(-0.305, 3, "Y"))
    for i, y in enumerate((-0.172, 0.180), 1):
        box(f"cab_travel_pedal_{i}", (-0.437, y, 1.745), (0.169, 0.140, 0.050), "dark", root, kind, 0.010,
            Matrix.Rotation(-0.35, 3, "Y"))
    cylinder("roof_antenna_mount", (0.734, 0.302, 3.419), (0.734, 0.302, 3.463), 0.063, "dark", root, kind, 28)
    cylinder("beacon_pedestal", (1.031, -0.639, 3.446), (1.031, -0.639, 3.628), 0.034, "dark", root, kind, 24)
    cylinder("warning_beacon_mount", (1.031, -0.639, 3.601), (1.031, -0.639, 3.639), 0.088, "dark", root, kind, 36, 0.008)
    cylinder("warning_beacon_lens", (1.031, -0.639, 3.636), (1.031, -0.639, 3.736), 0.078, "amber", root, kind, 42, 0.018)


def pin(name, at, width, radius, root, kind, key="gold"):
    p = Vector(at)
    side = Vector((0, width / 2, 0))
    cylinder(f"{name}_boss", p - side, p + side, radius, key, root, kind, 48, 0.009)
    for sign in (-1, 1):
        end = p + sign * side
        cylinder(f"{name}_thrust_washer_{sign}", end, end + Vector((0, sign * 0.014, 0)),
                 radius * 0.71, "cast", root, kind, 36, 0.004)
        cylinder(f"{name}_pin_cap_{sign}", end + Vector((0, sign * 0.013, 0)),
                 end + Vector((0, sign * 0.026, 0)), radius * 0.42, "steel", root, kind, 28, 0.005)


def hydraulic(name, rig, kind="Hydraulics"):
    """Build rigid barrel_frame and rod_frame parented to root, with unhidden pin anchors."""
    spec = CYLINDER_SPECS[name]
    a, b = Vector(spec["base"]), Vector(spec["rod"])
    radius = spec["radius"]
    portion = spec["portion"]
    rod_length = spec["rod_length"]
    root = rig[spec["root"]]
    follower = rig[spec["follower"]]
    axis = b - a
    u = axis.normalized()
    frame_rot = axis.to_track_quat("Z", "Y").to_euler()

    # Unhidden anchor empties for browser & Blender tracking
    base_pin = marker(f"{name}_base_pin", a, root, None, "Hydraulic anchors")
    rod_pin = marker(f"{name}_rod_pin", b, follower, None, "Hydraulic anchors")

    # Rigid barrel_frame (at base_pin, parented to root, local +Z -> rod_pin / glTF +Y -> rod_pin)
    barrel_frame = marker(f"{name}_barrel_frame", a, root, None, kind, rotation=frame_rot)
    barrel_frame["cylinder_role"] = "barrel_frame"
    barrel_frame["base_pin_node"] = base_pin.name
    barrel_frame["rod_pin_node"] = rod_pin.name

    # Rigid rod_frame (at rod_pin, parented to root, local +Z -> rod_pin / glTF +Y -> rod_pin)
    rod_frame = marker(f"{name}_rod_frame", b, root, None, kind, rotation=frame_rot)
    rod_frame["cylinder_role"] = "rod_frame"
    rod_frame["base_pin_node"] = base_pin.name
    rod_frame["rod_pin_node"] = rod_pin.name

    # Barrel assembly under barrel_frame
    cylinder(f"{name}_barrel", a + axis * 0.02, a + axis * portion, radius, "dark", barrel_frame, kind, 44, 0.012)
    cylinder(f"{name}_gland", a + axis * (portion - 0.032), a + axis * (portion + 0.029),
             radius * 1.053, "cast", barrel_frame, kind, 40, 0.007)
    cylinder(f"{name}_seal_ring", a + axis * (portion + 0.018), a + axis * (portion + 0.030),
             radius * 0.84, "steel", barrel_frame, kind, 40, 0.002)
    d = Vector((0, radius * 0.79, 0))
    cylinder(f"{name}_base_clevis", a - d, a + d, radius * 0.87, "gold", barrel_frame, kind, 36, 0.009)
    cylinder(f"{name}_base_retainer", a - d * 1.03, a + d * 1.03, radius * 0.45, "steel", barrel_frame, kind, 28, 0.004)

    # Rod assembly under rod_frame: chrome_rod extends back inside barrel by rod_length
    rod_start = b - u * rod_length
    cylinder(f"{name}_chrome_rod", rod_start, b, radius * 0.58, "lightsteel", rod_frame, kind, 44, 0.006)
    cylinder(f"{name}_rod_clevis", b - d, b + d, radius * 0.87, "gold", rod_frame, kind, 36, 0.009)
    cylinder(f"{name}_rod_retainer", b - d * 1.03, b + d * 1.03, radius * 0.45, "steel", rod_frame, kind, 28, 0.004)

    # Native Blender constraints (script-free, work with --disable-autoexec)
    con_bt = barrel_frame.constraints.new("DAMPED_TRACK")
    con_bt.name = "Aim barrel at rod pin"
    con_bt.target = rod_pin
    con_bt.track_axis = "TRACK_Z"

    con_rl = rod_frame.constraints.new("COPY_LOCATION")
    con_rl.name = "Follow rod pin"
    con_rl.target = rod_pin

    con_rt = rod_frame.constraints.new("DAMPED_TRACK")
    con_rt.name = "Aim rod at base pin"
    con_rt.target = base_pin
    con_rt.track_axis = "TRACK_NEGATIVE_Z"


def frames(rig):
    rear, front = rig["rear_frame"], rig["front_frame"]
    kind = "Front chassis"
    rounded_deck("front_frame_weldment", [
        (0.418, -2.517, -0.058, 0.567, 0.17, 0.17), (0.502, -2.638, -0.024, 0.667, 0.19, 0.20),
        (0.821, -2.609, -0.028, 0.769, 0.19, 0.20), (1.136, -2.277, -0.061, 0.793, 0.19, 0.18),
    ], "gold", front, kind)
    box("front_axle_belly_plate", (-1.805, 0, 0.448), (1.238, 1.181, 0.188), "cast", front, kind, 0.064)
    box("articulation_protective_belly", (-0.344, 0, 0.424), (0.510, 0.727, 0.140), "cast", front, kind, 0.031)
    for side, sign in (("left", -1), ("right", 1)):
        y = sign * 0.565
        prism(f"front_lift_tower_{side}", [(-1.105, 0.625), (-0.511, 0.603), (-0.413, 1.315),
              (-0.433, 1.788), (-0.588, 2.130), (-0.833, 2.111), (-1.005, 1.822), (-1.171, 1.290)],
              y, 0.229, "yellow", front, kind, 0.028)
        pin(f"lift_tower_{side}_pin", (ARM_PIN[0], y, ARM_PIN[2]), 0.294, 0.143, front, kind)
        radial_fender(f"front_{side}_formed_fender", FRONT_X, sign, (19, 165), front, kind)
        box(f"front_{side}_rubber_mudflap", (-0.786, sign * 1.068, 0.693), (0.044, 0.604, 0.463), "soft", front, kind, 0.011,
            Matrix.Rotation(0.12, 3, "Y"))
        beam(f"fender_{side}_lamp_support", (-0.879, sign * 0.698, 1.377), (-0.676, sign * 0.921, 1.972),
             (0.089, 0.090), "dark", front, kind)
        box(f"front_road_lamp_body_{side}", (-0.700, sign * 0.936, 1.982), (0.164, 0.242, 0.126), "dark", front, kind, 0.030)
        box(f"front_road_lamp_lens_{side}", (-0.794, sign * 0.940, 1.991), (0.026, 0.198, 0.091), "lens", front, kind, 0.012)
        hydraulic(f"steering_cylinder_{side}", rig, "Hydraulics")
        radial_fender(f"rear_{side}_formed_fender", REAR_X, sign, (16, 166), rear, "Rear chassis")
        box(f"rear_{side}_rubber_mudflap", (2.526, sign * 1.073, 0.663), (0.044, 0.631, 0.418),
            "soft", rear, "Rear chassis", 0.012, Matrix.Rotation(-0.09, 3, "Y"))
        for i in range(3):
            yh = sign * (0.301 + i * 0.060)
            rail(f"articulation_hose_{side}_{i + 1}", [(0.459, yh, 1.282 - i * 0.042), (0.161, yh, 1.215 - i * 0.043),
                 (-0.103, yh, 1.172 - i * 0.049), (-0.291, yh, 1.277 - i * 0.042), (-0.509, yh, 1.317 - i * 0.042)],
                 0.022, "soft", rear, "Hydraulics")
    for z in (0.714, 1.263):
        box(f"rear_hitch_fork_{z}", (0.168, 0, z), (0.557, 0.614, 0.217), "gold", rear, "Rear chassis", 0.053)
        box(f"front_hitch_tongue_{z}", (-0.177, 0, z), (0.519, 0.462, 0.155), "yellow", front, kind, 0.038)
        cylinder(f"vertical_hitch_pin_{z}", (0, 0, z - 0.123), (0, 0, z + 0.128), 0.125, "steel", rear, "Rear chassis", 40, 0.009)
    cylinder("longitudinal_prop_shaft", (-0.945, 0, 0.680), (1.335, 0, 0.680), 0.073, "cast", rear, "Rear chassis", 32)


def lift_and_bucket(rig):
    front, arms, crank, bucket, link = (rig[n] for n in ("front_frame", "lift_arms", "tilt_bellcrank", "bucket", "tilt_link"))
    arm_group, bucket_group = "Z-bar linkage", "GP pin-on bucket"
    for side, sign in (("left", -1), ("right", 1)):
        y = sign * 0.497
        prism(f"lift_arm_weldment_{side}", [
            (-0.617, 1.839), (-0.597, 2.033), (-0.751, 2.119), (-1.049, 2.039), (-1.373, 1.976),
            (-1.718, 1.897), (-2.002, 1.767), (-2.276, 1.609), (-2.527, 1.370),
            (-2.839, 1.020), (-3.123, 0.738), (-3.147, 0.585), (-3.025, 0.501),
            (-2.878, 0.531), (-2.695, 0.684), (-2.393, 0.878), (-2.160, 1.055),
            (-1.922, 1.237), (-1.599, 1.433), (-1.282, 1.557), (-0.895, 1.705),
        ], y, 0.207, "yellow", arms, arm_group, 0.035)
        pin(f"bucket_main_{side}_pin", (BUCKET_PIN[0], y, BUCKET_PIN[2]), 0.276, 0.137, arms, arm_group)
        pin(f"lift_arm_cylinder_{side}_eye", (-1.801, y, 1.439), 0.250, 0.112, arms, arm_group)
        hydraulic(f"lift_cylinder_{side}", rig, "Hydraulics")
        rail(f"lift_cylinder_hose_{side}", [(-0.598, sign * 0.515, 1.213), (-0.728, sign * 0.554, 1.120),
             (-0.931, sign * 0.575, 0.978), (-1.051, sign * 0.557, 0.991)], 0.027, "soft", front, "Hydraulics")
        prism(f"bucket_pin_mounting_ear_{side}", [(-3.177, 0.508), (-2.948, 0.519), (-2.874, 0.668),
              (-3.005, 1.116), (-3.187, 1.310), (-3.368, 1.230), (-3.329, 0.883), (-3.300, 0.581)],
              y + sign * 0.128, 0.093, "gold", bucket, bucket_group, 0.022)
    box("lift_arm_torsion_cross_tube", (-1.870, 0, 1.512), (0.428, 1.073, 0.282),
        "gold", arms, arm_group, 0.059, Matrix.Rotation(-0.35, 3, "Y"))
    cylinder("lift_arm_front_lateral_crosstube", (-2.336, -0.499, 1.419), (-2.336, 0.499, 1.419),
             0.157, "gold", arms, arm_group, 48, 0.018)
    hydraulic("zbar_tilt_cylinder", rig, "Hydraulics")
    for j, d in enumerate((-0.089, 0.085), 1):
        rail(f"tilt_return_hose_{j}", [(-0.596, d, 1.654), (-0.702, d * 1.2, 1.905), (-0.831, d * 1.4, 2.087),
             (-1.011, d * 1.6, 2.127), (-1.154, d * 1.5, 2.007)], 0.024, "soft", front, "Hydraulics")
    for side, sign in (("left", -1), ("right", 1)):
        prism(f"zbar_bellcrank_plate_{side}", [
            (-2.771, 1.051), (-2.690, 0.946), (-2.547, 1.003), (-2.292, 1.280), (-2.154, 1.467),
            (-2.240, 1.739), (-2.367, 2.070), (-2.506, 2.093), (-2.624, 2.006), (-2.613, 1.865),
            (-2.512, 1.562), (-2.519, 1.429), (-2.642, 1.241),
        ], sign * 0.112, 0.110, "yellow", crank, arm_group, 0.021)
        beam(f"zbar_final_pull_link_{side}", (LOWER_PULL_PIN[0], sign * 0.130, LOWER_PULL_PIN[2]),
             (BUCKET_TILT_PIN[0], sign * 0.130, BUCKET_TILT_PIN[2]), (0.126, 0.102), "gold", link, arm_group, 0.019)
    pin("zbar_central_control_pin", BELLCRANK_PIN, 0.410, 0.143, crank, arm_group)
    pin("zbar_upper_rod_pin", UPPER_ROD_PIN, 0.348, 0.088, crank, arm_group)
    pin("zbar_lower_pull_pin", LOWER_PULL_PIN, 0.360, 0.080, crank, arm_group)
    pin("bucket_tilt_link_pin", BUCKET_TILT_PIN, 0.368, 0.081, bucket, bucket_group)

    # Unhidden Z-bar tracking stations
    marker("bucket_tilt_pin_station", BUCKET_TILT_PIN, bucket, None, "Hydraulic anchors")
    marker("zbar_lower_pull_pin_station", LOWER_PULL_PIN, crank, None, "Hydraulic anchors")
    marker("zbar_upper_rod_pin_station", UPPER_ROD_PIN, crank, None, "Hydraulic anchors")

    outer = [(-4.559, 0.047), (-4.407, 0.047), (-4.175, 0.064), (-3.935, 0.083), (-3.706, 0.119),
             (-3.530, 0.183), (-3.395, 0.264), (-3.293, 0.377), (-3.210, 0.525), (-3.153, 0.710),
             (-3.145, 0.884), (-3.177, 1.067), (-3.244, 1.220), (-3.337, 1.351), (-3.416, 1.464), (-3.480, 1.536)]
    inner = [(-4.559, 0.107), (-4.408, 0.109), (-4.177, 0.126), (-3.939, 0.145), (-3.717, 0.183),
             (-3.552, 0.244), (-3.425, 0.323), (-3.336, 0.424), (-3.262, 0.556), (-3.215, 0.722),
             (-3.208, 0.879), (-3.237, 1.049), (-3.299, 1.191), (-3.387, 1.316), (-3.466, 1.419), (-3.531, 1.492)]
    scoop = prism("bucket_rolled_shell", outer + inner[::-1], 0, BUCKET_WIDTH - 0.060, "scoop", bucket, bucket_group, 0.017)
    for face in scoop.data.polygons:
        if abs(face.normal.y) < 0.60:
            face.use_smooth = True
    cheek = outer + [(-3.611, 1.560), (-3.802, 1.441), (-3.998, 1.236), (-4.165, 0.985),
                     (-4.317, 0.703), (-4.435, 0.453), (-4.548, 0.140)]
    for side, sign in (("left", -1), ("right", 1)):
        y = sign * (BUCKET_WIDTH / 2 - 0.032)
        prism(f"bucket_rounded_sideboard_{side}", cheek, y, 0.048, "top", bucket, bucket_group, 0.022)
        prism(f"bucket_side_wear_plate_{side}", [(-4.539, 0.125), (-4.392, 0.253), (-4.093, 0.287), (-3.877, 0.162),
              (-3.934, 0.111), (-4.178, 0.091), (-4.458, 0.076)], sign * (BUCKET_WIDTH / 2 - 0.008),
              0.016, "wear", bucket, bucket_group, 0.006)
    prism("bucket_spill_guard_header", [(-3.525, 1.474), (-3.460, 1.525), (-3.539, 1.612), (-3.744, 1.664),
          (-3.766, 1.618), (-3.605, 1.560)], 0, 2.83, "top", bucket, bucket_group, 0.009)
    for i, y in enumerate((-1.170, -0.690, 0, 0.690, 1.170), 1):
        prism(f"bucket_rear_reinforcement_{i}", [(-3.218, 0.248), (-3.148, 0.466), (-3.090, 0.784),
              (-3.108, 1.025), (-3.211, 1.285), (-3.364, 1.467), (-3.385, 1.426), (-3.272, 1.253),
              (-3.178, 0.994), (-3.166, 0.780), (-3.204, 0.509), (-3.283, 0.295)],
              y, 0.053, "gold", bucket, bucket_group, 0.010)
    for i, y in enumerate((-0.969, 0, 0.969), 1):
        prism(f"bucket_boce_section_{i}", [(BUCKET_TIP, 0.000), (BUCKET_TIP, 0.035), (-4.560, 0.073),
              (-4.408, 0.077), (-4.395, 0.034), (-4.432, 0.012)], y, 0.962, "wear", bucket, bucket_group, 0.006)
    for i in range(12):
        y = -1.342 + i * 2.684 / 11
        cylinder(f"bucket_boce_countersunk_bolt_{i + 1}", (-4.465, y, 0.074), (-4.465, y, 0.087),
                 0.021, "steel", bucket, bucket_group, 6, 0.002)


def build(scene):
    GROUPS.clear()
    make_palette()
    asset = group(scene, "CAT 950 motion study")
    for name in ("Controls", "Rear chassis", "Front chassis", "Wheels and axles", "Cab and operator station",
                 "Z-bar linkage", "GP pin-on bucket", "Hydraulics", "Hydraulic anchors"):
        group(scene, name, asset)
    rig = {}
    for name, (parent, at, axis) in PIVOTS.items():
        rig[name] = marker(name, at, rig.get(parent), axis)
    rear_frame(rig["rear_frame"], "Rear chassis")
    cab(rig["rear_frame"], "Cab and operator station")
    frames(rig)
    for side, sign in (("left", -1), ("right", 1)):
        for label, x in (("front", FRONT_X), ("rear", REAR_X)):
            wheel(f"wheel_{label}_{side}", rig[f"wheel_{label}_{side}"], x, sign, "Wheels and axles")
    axle("front", FRONT_X, rig["front_axle"], "Wheels and axles")
    axle("rear", REAR_X, rig["rear_axle_oscillation"], "Wheels and axles")
    lift_and_bucket(rig)
    bpy.context.view_layer.update()
    scene["study_configuration"] = "Cat 950 standard lift Z-bar; 3.1 m³ pin-on GP BOCE; 23.5R25 VJT L3"
    scene["pose_description"] = "Straight chassis; bucket level and cutting edge at nominal ground"
    scene["rig_note"] = "Motion-ready rig with rigid hydraulic barrel/rod frames, unhidden tracking anchors, and script-free Blender constraints."
    return asset


def world_points(objects):
    return [obj.matrix_world @ v.co for obj in objects if obj.type == "MESH" for v in obj.data.vertices]


def measurements(objects):
    bpy.context.view_layer.update()
    meshes = [obj for obj in objects.values() if obj.type == "MESH"]
    whole = world_points(meshes)
    tyres = world_points([obj for obj in meshes if obj.name.endswith(("_tyre", "_tread_blocks"))])
    bucket = objects["bucket"]
    tool = world_points(bucket.children_recursive)
    bare = world_points([obj for obj in meshes if obj not in bucket.children_recursive])
    at = lambda name: objects[name].matrix_world.translation
    extrema = lambda pts, axis: max(p[axis] for p in pts) - min(p[axis] for p in pts)
    ground = min(p.z for p in whole)
    results = {
        "wheelbase": abs(at("front_axle").x - at("rear_axle_oscillation").x),
        "tread_centre_spacing": abs(at("wheel_front_left").y - at("wheel_front_right").y),
        "loaded_width_over_tyres": extrema(tyres, 1),
        "rops_height": max(p.z for p in world_points([objects["rops_roof"]])) - ground,
        "hood_height": max(p.z for p in world_points([objects["engine_hood"]])) - ground,
        "exhaust_height": max(p.z for p in world_points([o for o in meshes if o.name.startswith("exhaust_")])) - ground,
        "beacon_height": max(p.z for p in world_points([objects["warning_beacon_lens"]])) - ground,
        "axle_centre_height": at("front_axle").z - ground,
        "rear_axle_to_hitch": at("rear_axle_oscillation").x - at("front_frame").x,
        "rear_axle_to_counterweight": max(p.x for p in world_points([objects["counterweight_casting"]])) - at("rear_axle_oscillation").x,
        "bare_length": extrema(bare, 0),
        "level_bucket_length": extrema(whole, 0),
        "bucket_width": extrema(tool, 1),
        "bucket_pin_height_in_study_pose": at("bucket").z - ground,
        "belly_guard_clearance": min(p.z for p in world_points([objects[n] for n in (
            "rear_powertrain_belly_guard", "front_axle_belly_plate", "articulation_protective_belly")])) - ground,
        "measured_tyre_vertical_height": extrema(tyres, 2),
    }
    return {name: round(value * 1000, 3) for name, value in results.items()}


def expect_dimensions(report):
    for name, value in TARGETS_MM.items():
        assert abs(report[name] - value) < 1.2, (name, report[name], value)


def validate_pivots_and_anchors(objects):
    pivots = {}
    for name, (parent, expected, axis) in PIVOTS.items():
        obj = objects[name]
        assert obj.type == "EMPTY" and (obj.parent.name if obj.parent else None) == parent, name
        actual = obj.matrix_world.translation
        assert (actual - Vector(expected)).length < 1e-4, (name, tuple(actual), expected)
        pivots[name] = {
            "parent": parent,
            "origin_blender_m": [round(v, 6) for v in actual],
            "origin_gltf_m": [round(actual.x, 6), round(actual.z, 6), round(-actual.y, 6)],
            "axis_blender": f"+{axis}" if axis else None,
            "axis_gltf": {"X": "+X", "Y": "-Z", "Z": "+Y"}.get(axis),
        }
    anchors = {}
    for name in REQUIRED_ANCHORS:
        obj = objects[name]
        assert obj.type == "EMPTY", name
        assert not obj.hide_get() and not obj.hide_viewport, f"Anchor hidden: {name}"
        actual = obj.matrix_world.translation
        anchors[name] = {
            "parent": obj.parent.name if obj.parent else None,
            "origin_blender_m": [round(v, 6) for v in actual],
            "origin_gltf_m": [round(actual.x, 6), round(actual.z, 6), round(-actual.y, 6)],
        }
    return pivots, anchors


# --- Z-bar 4-bar linkage solver (in lift_arms local XZ plane) ---

def _rot_y_2d(vx, vz, deg):
    r = radians(deg)
    c, s = cos(r), sin(r)
    return vx * c + vz * s, -vx * s + vz * c


def _angle_xz(v0, v1):
    n0 = hypot(v0[0], v0[1])
    n1 = hypot(v1[0], v1[1])
    u0 = (v0[0] / n0, v0[1] / n0)
    u1 = (v1[0] / n1, v1[1] / n1)
    return degrees(atan2(u0[1] * u1[0] - u0[0] * u1[1], u0[0] * u1[0] + u0[1] * u1[1]))


def solve_zbar(bucket_local_blender_deg):
    """Solve tilt_bellcrank and tilt_link local Blender +Y angles for a given bucket local +Y angle."""
    cx, cz = BELLCRANK_PIN[0], BELLCRANK_PIN[2]
    bx, bz = BUCKET_PIN[0], BUCKET_PIN[2]
    l1x, l1z = LOWER_PULL_PIN[0], LOWER_PULL_PIN[2]
    l2x, l2z = BUCKET_TILT_PIN[0], BUCKET_TILT_PIN[2]

    r_crank = hypot(l1x - cx, l1z - cz)
    r_link = hypot(l2x - l1x, l2z - l1z)
    dx2, dz2 = _rot_y_2d(l2x - bx, l2z - bz, bucket_local_blender_deg)
    tx, tz = bx + dx2, bz + dz2
    d = hypot(tx - cx, tz - cz)
    v_crank0 = (l1x - cx, l1z - cz)
    v_link0 = (l2x - l1x, l2z - l1z)

    if abs(r_crank - r_link) <= d <= r_crank + r_link:
        dx, dz = tx - cx, tz - cz
        a = (r_crank ** 2 - r_link ** 2 + d ** 2) / (2.0 * d)
        h = sqrt(max(0.0, r_crank ** 2 - a ** 2))
        mx, mz = cx + a * dx / d, cz + a * dz / d
        # Branch continuous with rest pose (bucket_local=0 -> crank=0)
        px, pz = mx - h * dz / d, mz + h * dx / d
        crank_deg = _angle_xz(v_crank0, (px - cx, pz - cz))
        solvable = True
        gap_m = 0.0
    else:
        crank_deg = _angle_xz(v_crank0, (tx - cx, tz - cz))
        rx, rz = _rot_y_2d(v_crank0[0], v_crank0[1], crank_deg)
        px, pz = cx + rx, cz + rz
        solvable = False
        gap_m = d - (r_crank + r_link)

    v_link_after = _rot_y_2d(v_link0[0], v_link0[1], crank_deg)
    link_local_deg = _angle_xz(v_link_after, (tx - px, tz - pz))
    return {
        "exact_4bar_closed": solvable,
        "crank_blender_deg": crank_deg,
        "link_local_blender_deg": link_local_deg,
        "c_to_l2_mm": round(d * 1000.0, 2),
        "max_rigid_reach_mm": round((r_crank + r_link) * 1000.0, 2),
        "rigid_link_gap_mm": round(gap_m * 1000.0, 2),
    }


def evaluate_pose(objects, pose_name, arm_deg=0.0, bucket_world_deg=0.0, steer_deg=0.0, axle_deg=0.0):
    """Apply a pose in Blender, evaluate constraints, and measure all geometry & cylinders."""
    bucket_local_deg = bucket_world_deg - arm_deg
    zbar = solve_zbar(bucket_local_deg)

    # Reset all movable pivots
    for name in ("front_frame", "rear_axle_oscillation", "lift_arms", "tilt_bellcrank", "tilt_link", "bucket"):
        objects[name].rotation_euler = (0.0, 0.0, 0.0)

    # Apply Blender rotations (+Z steer, +X axle, +Y lift/bellcrank/link/bucket)
    objects["front_frame"].rotation_euler.z = radians(steer_deg)
    objects["rear_axle_oscillation"].rotation_euler.x = radians(axle_deg)
    objects["lift_arms"].rotation_euler.y = radians(arm_deg)
    objects["bucket"].rotation_euler.y = radians(bucket_local_deg)
    objects["tilt_bellcrank"].rotation_euler.y = radians(zbar["crank_blender_deg"])
    objects["tilt_link"].rotation_euler.y = radians(zbar["link_local_blender_deg"])
    bpy.context.view_layer.update()

    # Measure key heights and clearances
    b_pin_pos = objects["bucket"].matrix_world.translation
    bucket_pts = world_points(objects["bucket"].children_recursive)
    boce_pts = world_points([objects[f"bucket_boce_section_{i}"] for i in (1, 2, 3)])
    all_meshes = [o for o in objects.values() if o.type == "MESH"]
    all_pts = world_points(all_meshes)

    # Measure actual Z-bar pin distance in Blender world space
    l1_w = objects["zbar_lower_pull_pin_station"].matrix_world.translation
    l2_w = objects["bucket_tilt_pin_station"].matrix_world.translation
    actual_link_span_mm = (l2_w - l1_w).length * 1000.0
    rest_link_len_mm = (Vector(BUCKET_TILT_PIN) - Vector(LOWER_PULL_PIN)).length * 1000.0

    # Measure all 5 cylinders
    cyl_report = {}
    for cname, spec in CYLINDER_SPECS.items():
        base_pin = objects[f"{cname}_base_pin"].matrix_world.translation
        rod_pin = objects[f"{cname}_rod_pin"].matrix_world.translation
        b_frame = objects[f"{cname}_barrel_frame"]
        r_frame = objects[f"{cname}_rod_frame"]

        span_m = (rod_pin - base_pin).length
        rest_span_m = (Vector(spec["rod"]) - Vector(spec["base"])).length
        barrel_end_m = rest_span_m * spec["portion"]
        seal_front_m = rest_span_m * (spec["portion"] + 0.030)
        rod_len_m = spec["rod_length"]

        # Verify frame origin tracking gaps
        base_gap_mm = (b_frame.matrix_world.translation - base_pin).length * 1000.0
        rod_gap_mm = (r_frame.matrix_world.translation - rod_pin).length * 1000.0

        # Verify local +Z alignment of barrel_frame and rod_frame with (rod_pin - base_pin)
        axis_target = (rod_pin - base_pin).normalized()
        barrel_z = (b_frame.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        rod_z = (r_frame.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        barrel_align_err_deg = degrees(barrel_z.angle(axis_target))
        rod_align_err_deg = degrees(rod_z.angle(axis_target))

        inner_rod_tip_m = span_m - rod_len_m
        overlap_inside_seal_mm = (seal_front_m - inner_rod_tip_m) * 1000.0
        exposed_rod_mm = (span_m - seal_front_m) * 1000.0

        assert base_gap_mm < 0.01, (pose_name, cname, base_gap_mm)
        assert rod_gap_mm < 0.01, (pose_name, cname, rod_gap_mm)
        assert barrel_align_err_deg < 0.01, (pose_name, cname, barrel_align_err_deg)
        assert rod_align_err_deg < 0.01, (pose_name, cname, rod_align_err_deg)
        assert overlap_inside_seal_mm > 15.0, (pose_name, cname, overlap_inside_seal_mm)

        cyl_report[cname] = {
            "span_mm": round(span_m * 1000.0, 2),
            "base_pin_gap_mm": round(base_gap_mm, 4),
            "rod_pin_gap_mm": round(rod_gap_mm, 4),
            "inner_rod_tip_from_base_mm": round(inner_rod_tip_m * 1000.0, 2),
            "overlap_inside_seal_mm": round(overlap_inside_seal_mm, 2),
            "exposed_rod_mm": round(exposed_rod_mm, 2),
            "separated": overlap_inside_seal_mm <= 0.0,
        }

    # Front tyre leading X for dump reach reference
    front_tyre_pts = world_points([objects["wheel_front_left_tyre"], objects["wheel_front_right_tyre"]])
    front_tyre_x = min(p.x for p in front_tyre_pts)
    cutting_edge_min_x = min(p.x for p in boce_pts)
    cutting_edge_min_z = min(p.z for p in boce_pts)

    return {
        "pose": pose_name,
        "blender_local_deg": {
            "front_frame_z": round(steer_deg, 3),
            "rear_axle_oscillation_x": round(axle_deg, 3),
            "lift_arms_y": round(arm_deg, 3),
            "bucket_y": round(bucket_local_deg, 3),
            "tilt_bellcrank_y": round(zbar["crank_blender_deg"], 3),
            "tilt_link_y": round(zbar["link_local_blender_deg"], 3),
        },
        # In glTF: Blender +X -> glTF +X, Blender +Z -> glTF +Y, Blender +Y -> glTF -Z
        # So glTF Euler rotation around +Z is the negation of Blender +Y!
        "gltf_local_deg": {
            "front_frame_y": round(steer_deg, 3),
            "rear_axle_oscillation_x": round(axle_deg, 3),
            "lift_arms_z": round(-arm_deg, 3),
            "bucket_z": round(-bucket_local_deg, 3),
            "tilt_bellcrank_z": round(-zbar["crank_blender_deg"], 3),
            "tilt_link_z": round(-zbar["link_local_blender_deg"], 3),
        },
        "bucket_world_pitch_deg": round(bucket_world_deg, 2),
        "metrics_mm": {
            "hinge_pin_height_mm": round(b_pin_pos.z * 1000.0, 2),
            "bucket_min_z_mm": round(min(p.z for p in bucket_pts) * 1000.0, 2),
            "cutting_edge_min_z_mm": round(cutting_edge_min_z * 1000.0, 2),
            "cutting_edge_reach_ahead_of_front_tyre_mm": round((front_tyre_x - cutting_edge_min_x) * 1000.0, 2),
            "overall_max_height_mm": round(max(p.z for p in all_pts) * 1000.0, 2),
        },
        "zbar_kinematics": {
            **zbar,
            "measured_l1_to_l2_mm": round(actual_link_span_mm, 2),
            "rest_tilt_link_length_mm": round(rest_link_len_mm, 2),
            "measured_link_shortfall_mm": round(actual_link_span_mm - rest_link_len_mm, 2),
        },
        "cylinders": cyl_report,
    }


def reset_pose(objects):
    for name in ("front_frame", "rear_axle_oscillation", "lift_arms", "tilt_bellcrank", "tilt_link", "bucket"):
        objects[name].rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()


def build_and_verify():
    started, timer = now(), perf_counter()
    scene = reset()
    asset = build(scene)
    objects = {obj.name: obj for obj in asset.all_objects}

    # 1. Verify rest pose dimensions & pivots & anchors
    dimensions = measurements(objects)
    expect_dimensions(dimensions)
    pivots, anchors = validate_pivots_and_anchors(objects)
    model_checked = now()

    # 2. Export self-contained GLB at exact rest pose with all anchors unhidden
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects.values():
        obj.hide_set(False)
        obj.select_set(True)
    glb = OUT / "Cat-950-motion.glb"
    assert bpy.ops.export_scene.gltf(
        filepath=str(glb),
        export_format="GLB",
        use_selection=True,
        export_animations=False,
    ) == {"FINISHED"}
    exported = now()

    glb_raw = glb.read_bytes()
    glb_sha256 = sha256(glb_raw).hexdigest()
    assert glb_raw[:4] == b"glTF" and int.from_bytes(glb_raw[8:12], "little") == len(glb_raw)
    json_size = int.from_bytes(glb_raw[12:16], "little")
    doc = json.loads(glb_raw[20:20 + json_size])
    assert not doc.get("extensionsRequired") and not doc.get("cameras")
    assert all("uri" not in buf for buf in doc["buffers"])
    assert any(mat.get("alphaMode") == "BLEND" for mat in doc["materials"])
    glb_node_names = {n.get("name") for n in doc.get("nodes", [])}
    for req in REQUIRED_ANCHORS:
        assert req in glb_node_names, f"Missing anchor in GLB: {req}"
    for cname in CYLINDER_SPECS:
        assert f"{cname}_barrel_frame" in glb_node_names, f"Missing barrel_frame in GLB: {cname}"
        assert f"{cname}_rod_frame" in glb_node_names, f"Missing rod_frame in GLB: {cname}"

    # 3. Save editable motion .blend (keeping all anchors unhidden and constraints active)
    bpy.context.preferences.filepaths.save_version = 0
    blend_path = OUT / "Cat-950-motion.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True) == {"FINISHED"}
    native_saved = now()

    # 4. Reopen .blend with scripts disabled and run full pose verification suite
    assert bpy.ops.wm.open_mainfile(filepath=str(blend_path), use_scripts=False) == {"FINISHED"}
    live_asset = bpy.data.collections["CAT 950 motion study"]
    live = {obj.name: obj for obj in live_asset.all_objects}
    assert measurements(live) == dimensions

    pose_specs = [
        ("ground", 0.0, 0.0, 0.0, 0.0),
        ("ground_rack_back_41", 0.0, 41.0, 0.0, 0.0),
        ("carry", 0.0, 49.0, 0.0, 0.0),
        ("full_lift_carry_60", 78.02, 60.0, 0.0, 0.0),
        ("full_lift_4bar_limit", 78.02, 63.75, 0.0, 0.0),
        ("dump_45", 78.02, -45.0, 0.0, 0.0),
        ("dump_53", 78.02, -53.0, 0.0, 0.0),
        ("steer_left_35", 0.0, 0.0, 35.0, 0.0),
        ("steer_right_35", 0.0, 0.0, -35.0, 0.0),
        ("rear_axle_plus_13", 0.0, 0.0, 0.0, 13.0),
        ("rear_axle_minus_13", 0.0, 0.0, 0.0, -13.0),
    ]
    poses = {}
    for pname, arm_d, buck_w, steer_d, axle_d in pose_specs:
        poses[pname] = evaluate_pose(live, pname, arm_d, buck_w, steer_d, axle_d)
    reset_pose(live)
    poses_verified = now()

    # Summarize cylinder stroke envelopes across all verified poses
    cyl_summary = {}
    for cname, spec in CYLINDER_SPECS.items():
        rest_span_mm = (Vector(spec["rod"]) - Vector(spec["base"])).length * 1000.0
        barrel_len_mm = rest_span_mm * (spec["portion"] - 0.02)
        seal_front_mm = rest_span_mm * (spec["portion"] + 0.030)
        rod_len_mm = spec["rod_length"] * 1000.0
        spans = [p["cylinders"][cname]["span_mm"] for p in poses.values()]
        overlaps = [p["cylinders"][cname]["overlap_inside_seal_mm"] for p in poses.values()]
        exposed = [p["cylinders"][cname]["exposed_rod_mm"] for p in poses.values()]
        inner_tips = [p["cylinders"][cname]["inner_rod_tip_from_base_mm"] for p in poses.values()]
        cyl_summary[cname] = {
            "carrier_node": spec["root"],
            "follower_node": spec["follower"],
            "barrel_frame": f"{cname}_barrel_frame",
            "rod_frame": f"{cname}_rod_frame",
            "base_pin": f"{cname}_base_pin",
            "rod_pin": f"{cname}_rod_pin",
            "frame_aim_axis_blender": "+Z",
            "frame_aim_axis_gltf": "+Y",
            "rest_span_mm": round(rest_span_mm, 2),
            "observed_min_span_mm": round(min(spans), 2),
            "observed_max_span_mm": round(max(spans), 2),
            "observed_stroke_mm": round(max(spans) - min(spans), 2),
            "barrel_portion": spec["portion"],
            "barrel_length_mm": round(barrel_len_mm, 2),
            "seal_front_from_base_mm": round(seal_front_mm, 2),
            "chrome_rod_length_mm": round(rod_len_mm, 2),
            "min_inner_rod_tip_from_base_mm": round(min(inner_tips), 2),
            "min_overlap_inside_seal_mm": round(min(overlaps), 2),
            "min_exposed_rod_mm": round(min(exposed), 2),
            "max_exposed_rod_mm": round(max(exposed), 2),
            "ever_separates": any(p["cylinders"][cname]["separated"] for p in poses.values()),
        }

    # 5. Clean GLB reimport verification
    scene = reset()
    assert bpy.ops.import_scene.gltf(filepath=str(glb)) == {"FINISHED"}
    gltf_objects = dict(scene.objects.items())
    reimported = measurements(gltf_objects)
    expect_dimensions(reimported)
    assert all(abs(value - reimported[name]) < 0.05 for name, value in dimensions.items())
    validate_pivots_and_anchors(gltf_objects)
    meshes = [obj for obj in gltf_objects.values() if obj.type == "MESH"]
    for obj in meshes:
        obj.data.calc_loop_triangles()

    elapsed_s = round(perf_counter() - timer, 3)
    finished = now()

    # Build motion.json
    motion_doc = {
        "schema_version": 1,
        "study": "Cat 950 Standard Lift motion-ready teaching rig. Model-derived kinematics; no OEM clearance or structural certification.",
        "reference": "Caterpillar 950 Technical Specifications AEXQ4424-00 pp. 3-5 and 11 (Standard Lift, 3.1 m³ GP pin-on BOCE, 23.5R25 VJT L3).",
        "time_aest": {
            "build_started": started,
            "geometry_checked": model_checked,
            "glb_exported": exported,
            "blend_saved": native_saved,
            "poses_verified": poses_verified,
            "reimport_verified": finished,
            "elapsed_s": elapsed_s,
        },
        "files": {
            "glb": glb.name,
            "glb_bytes": len(glb_raw),
            "glb_sha256": glb_sha256,
            "blend": blend_path.name,
            "blend_bytes": blend_path.stat().st_size,
            "mesh_nodes": len(meshes),
            "total_nodes": len(gltf_objects),
            "triangles": sum(len(obj.data.loop_triangles) for obj in meshes),
            "material_count": len(doc["materials"]),
        },
        "basis": "glTF Y-up metres, straight level-bucket rest pose, joint-local additive degrees. Blender +Y maps to glTF -Z, so glTF local +Z rotation equals negated Blender +Y rotation.",
        "axes_gltf": {
            "front_frame": [0, 1, 0],
            "rear_axle_oscillation": [1, 0, 0],
            "lift_arms": [0, 0, 1],
            "bucket": [0, 0, 1],
            "tilt_bellcrank": [0, 0, 1],
            "tilt_link": [0, 0, 1],
        },
        "hydraulic_cycle_s": {
            "total_s": 9.8,
            "fps_reference": 24,
            "phases": [
                {"name": "raise", "start_s": 0.0, "end_s": 5.3, "duration_s": 5.3, "from_pose": "carry", "to_pose": "full_lift_carry_60"},
                {"name": "dump", "start_s": 5.3, "end_s": 6.8, "duration_s": 1.5, "from_pose": "full_lift_carry_60", "to_pose": "dump_53"},
                {"name": "lower", "start_s": 6.8, "end_s": 9.8, "duration_s": 3.0, "from_pose": "dump_53", "to_pose": "ground"},
            ],
        },
        "dimensions_mm": {
            "targets": TARGETS_MM,
            "native_blend": dimensions,
            "glb_reimport": reimported,
        },
        "pivots": pivots,
        "anchors": anchors,
        "cylinders": cyl_summary,
        "zbar_linkage_geometry_mm": {
            "bellcrank_to_bucket_pin_C_B": round((Vector(BUCKET_PIN) - Vector(BELLCRANK_PIN)).length * 1000.0, 2),
            "bellcrank_lower_arm_C_L1": round((Vector(LOWER_PULL_PIN) - Vector(BELLCRANK_PIN)).length * 1000.0, 2),
            "bellcrank_upper_arm_C_U": round((Vector(UPPER_ROD_PIN) - Vector(BELLCRANK_PIN)).length * 1000.0, 2),
            "tilt_link_length_L1_L2": round((Vector(BUCKET_TILT_PIN) - Vector(LOWER_PULL_PIN)).length * 1000.0, 2),
            "bucket_lever_arm_B_L2": round((Vector(BUCKET_TILT_PIN) - Vector(BUCKET_PIN)).length * 1000.0, 2),
            "max_rigid_4bar_reach_C_L1_plus_L1_L2": round(((Vector(LOWER_PULL_PIN) - Vector(BELLCRANK_PIN)).length + (Vector(BUCKET_TILT_PIN) - Vector(LOWER_PULL_PIN)).length) * 1000.0, 2),
            "exact_4bar_bucket_local_blender_deg_range": [-14.27, 65.0],
            "note": "Rest-pose pin coordinates are preserved from Cat-950/model/build_cat950.py. The rigid 4-bar linkage closes with 0 mm error across Ground (0 deg), Ground rack-back (+41 deg), and Carry (+49 deg). Beyond -14.27 deg local bucket rotation (Full lift 60 deg rack-back at -18.02 deg local, and Full-height Dump at -123.02 to -131.02 deg local), C-to-L2 exceeds C-L1 + L1-L2 (978.94 mm), producing a 34.9 mm gap at Full lift 60 deg and 652.9-656.3 mm at 45-53 deg dump unless tilt_link scales/tracks between zbar_lower_pull_pin_station and bucket_tilt_pin_station in the browser.",
        },
        "poses": poses,
    }

    (OUT / "motion.json").write_text(json.dumps(motion_doc, indent=2) + "\n", encoding="utf-8")
    print("CAT950_MOTION_BUILT", json.dumps({
        "elapsed_s": elapsed_s,
        "glb_bytes": len(glb_raw),
        "glb_sha256": glb_sha256,
        "blend_bytes": blend_path.stat().st_size,
        "triangles": motion_doc["files"]["triangles"],
        "nodes": motion_doc["files"]["total_nodes"],
    }), flush=True)


if __name__ == "__main__":
    assert bpy.app.background and not bpy.data.filepath
    build_and_verify()
