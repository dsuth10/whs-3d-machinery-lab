"""Build and verify the original 8FG25-based study in background Blender."""

from datetime import datetime, timedelta, timezone
import json
from math import cos, pi, sin
from pathlib import Path
from time import perf_counter

import bpy
from mathutils import Matrix, Vector


OUTPUT = Path(__file__).resolve().parent
AEST = timezone(timedelta(hours=10), "AEST")
FORK_FACE = -1.255
TARGETS = {"overall_width": 1.150, "fork_face_to_rear": 2.620, "guard_height": 2.110}
ROOF_NAMES = {"overhead_guard_side_rail_left", "overhead_guard_side_rail_right", "overhead_guard_bars"}


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def reset():
    assert bpy.ops.wm.read_factory_settings(use_empty=True) == {"FINISHED"}
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def material(name, colour, roughness=0.4, metallic=0.0, glow=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if glow:
        shader.inputs["Emission Color"].default_value = mat.diffuse_color
        shader.inputs["Emission Strength"].default_value = glow
    return mat


def mesh_object(name, vertices, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


def bevel(obj, radius, segments=3):
    if radius == 0:
        return
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new("Edge radii", "BEVEL")
    modifier.width = radius
    modifier.segments = segments
    modifier.harden_normals = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def box(name, position, size, mat, radius=0.008, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.data.name = name
    obj.data.transform(Matrix.Diagonal((*size, 1)))
    obj.data.materials.append(mat)
    bevel(obj, radius)
    return obj


def cylinder(name, start, end, radius, mat, sides=24, edge=0.004):
    start, end = Vector(start), Vector(end)
    axis = end - start
    rotation = axis.to_track_quat("Z", "Y").to_euler()
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=sides, radius=radius, depth=axis.length,
        location=(start + end) / 2, rotation=rotation,
    )
    obj = bpy.context.object
    obj.name = name
    obj.data.name = name
    obj.data.materials.append(mat)
    bevel(obj, edge)
    for face in obj.data.polygons:
        face.use_smooth = abs(face.normal.z) < 0.99
    return obj


def beam(name, start, end, width, depth, mat):
    start, end = Vector(start), Vector(end)
    axis = end - start
    return box(name, (start + end) / 2, (width, depth, axis.length + 0.025),
               mat, 0.010, axis.to_track_quat("Z", "Y").to_euler())


def pipe(name, points, radius, mat):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 12
    data.bevel_resolution = 2
    data.bevel_depth = radius
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, coordinate in zip(spline.bezier_points, points):
        point.co = coordinate
        point.handle_left_type = point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    return bpy.context.object


def join(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = obj.data.name = name
    return obj


def rounded_outline(x0, x1, width, front, rear):
    corners = (
        (x1 - rear, width - rear, rear, 0),
        (x0 + front, width - front, front, 90),
        (x0 + front, -width + front, front, 180),
        (x1 - rear, -width + rear, rear, 270),
    )
    for x, y, radius, degrees in corners:
        for index in range(9):
            angle = (degrees + 90 * index / 8) * pi / 180
            yield x + radius * cos(angle), y + radius * sin(angle)


def casting(name, levels, mat):
    vertices = [(x, y, z) for z, x0, x1, width, front, rear in levels
                for x, y in rounded_outline(x0, x1, width, front, rear)]
    count = len(vertices) // len(levels)
    faces = [tuple(reversed(range(count)))]
    for ring in range(len(levels) - 1):
        for index in range(count):
            here = ring * count + index
            following = ring * count + (index + 1) % count
            faces.append((here, following, following + count, here + count))
    faces.append(tuple(range(len(vertices) - count, len(vertices))))
    obj = mesh_object(name, vertices, faces, mat)
    for face in list(obj.data.polygons)[1:-1]:
        face.use_smooth = True
    return obj


def revolve_y(name, centre, profile, mat, sides=64):
    x, y, z = centre
    vertices = [(x + radius * cos(2 * pi * index / sides),
                 y + offset, z + radius * sin(2 * pi * index / sides))
                for offset, radius in profile for index in range(sides)]
    faces = []
    for ring in range(len(profile)):
        for index in range(sides):
            a = ring * sides + index
            b = ring * sides + (index + 1) % sides
            c = ((ring + 1) % len(profile)) * sides + (index + 1) % sides
            d = ((ring + 1) % len(profile)) * sides + index
            faces.append((a, b, c, d))
    obj = mesh_object(name, vertices, faces, mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


class Blocks:
    """Batch small solid details with a shared material into a single node."""

    def __init__(self):
        self.vertices = []
        self.faces = []

    def add(self, position, size, rotation=Matrix.Identity(3)):
        offset = len(self.vertices)
        x, y, z = (value / 2 for value in size)
        corners = ((-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
                   (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))
        self.vertices.extend(Vector(position) + rotation @ Vector(corner) for corner in corners)
        faces = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
        self.faces.extend(tuple(offset + index for index in face) for face in faces)

    def mesh(self, name, mat):
        return mesh_object(name, self.vertices, self.faces, mat)


def wheel(axle, side, sign, x, radius, half_width, m):
    label = f"{axle}_{side}"
    y = sign * 0.415
    hub = radius * 0.53
    profile = (
        (-half_width * 0.77, hub), (-half_width * 0.99, hub * 1.10),
        (-half_width, radius * 0.82), (-half_width * 0.91, radius * 0.92),
        (-half_width * 0.70, radius * 0.982), (half_width * 0.70, radius * 0.982),
        (half_width * 0.91, radius * 0.92), (half_width, radius * 0.82),
        (half_width * 0.99, hub * 1.10), (half_width * 0.77, hub),
    )
    revolve_y(f"tyre_{label}", (x, y, radius), tuple(reversed(profile)), m["rubber"])
    tread = Blocks()
    for row, fraction in enumerate((-0.54, 0, 0.54)):
        for index in range(36):
            angle = 2 * pi * (index + (row % 2) * 0.5) / 36
            centre_radius = radius - 0.00852
            rotation = Matrix.Rotation(pi / 2 - angle, 3, "Y") @ Matrix.Rotation((row - 1) * 0.18, 3, "Z")
            tread.add((x + centre_radius * cos(angle), y + half_width * fraction,
                       radius + centre_radius * sin(angle)),
                      (0.035, half_width * 0.47, 0.016), rotation)
    tread.mesh(f"tread_{label}", m["tread"])
    outside = y + sign * (half_width - 0.015)
    cylinder(f"rim_{label}", (x, outside - sign * 0.065, radius),
             (x, outside, radius), hub, m["rim"], 48, 0.012)
    cylinder(f"hub_{label}", (x, outside - sign * 0.001, radius),
             (x, outside + sign * 0.011, radius), hub * 0.45, m["dark"], 32, 0.004)
    bolts = []
    for index in range(6):
        angle = index * pi / 3
        pin_x, pin_z = x + hub * 0.69 * cos(angle), radius + hub * 0.69 * sin(angle)
        bolts.append(cylinder(f"lug_{label}_{index}", (pin_x, outside, pin_z),
                              (pin_x, outside + sign * 0.010, pin_z), 0.014, m["steel"], 6, 0.001))
    join(f"wheel_fasteners_{label}", bolts)


def body(m):
    casting("counterweight", [
        (0.392, 0.51, 1.265, 0.473, 0.10, 0.17),
        (0.428, 0.47, 1.310, 0.510, 0.11, 0.19),
        (0.485, 0.46, 1.355, 0.535, 0.12, 0.22),
        (0.635, 0.46, 1.365, 0.550, 0.12, 0.22),
        (0.825, 0.47, 1.350, 0.553, 0.12, 0.21),
        (0.930, 0.48, 1.293, 0.540, 0.11, 0.18),
        (0.962, 0.51, 1.248, 0.495, 0.10, 0.15),
    ], m["orange"])
    casting("engine_hood", [
        (0.720, -0.04, 1.025, 0.460, 0.13, 0.18),
        (0.760, -0.06, 1.070, 0.490, 0.15, 0.21),
        (0.970, -0.06, 1.078, 0.488, 0.15, 0.20),
        (1.035, -0.015, 1.047, 0.443, 0.13, 0.17),
        (1.055, 0.018, 1.000, 0.415, 0.12, 0.15),
    ], m["panel"])
    box("chassis", (0.030, 0, 0.381), (2.21, 0.85, 0.43), m["dark"], 0.085)
    box("operator_floor", (-0.35, 0, 0.642), (0.83, 0.86, 0.085), m["tread"], 0.020)
    box("floor_mat", (-0.33, 0, 0.689), (0.64, 0.66, 0.016), m["rubber"], 0.010)
    box("front_cowl", (-0.69, 0, 0.755), (0.44, 0.89, 0.49), m["orange"], 0.075)
    box("dashboard", (-0.64, 0, 1.035), (0.32, 0.69, 0.205), m["dark"], 0.047, (0, -0.12, 0))
    box("instrument_cluster", (-0.634, -0.135, 1.148), (0.148, 0.228, 0.022), m["screen"], 0.009, (0, -0.12, 0))
    indicators = Blocks()
    for index in range(4):
        indicators.add((-0.620, -0.212 + index * 0.050, 1.169), (0.023, 0.022, 0.004))
    indicators.mesh("instrument_status_lights", m["ivory"])
    for side, sign in (("left", -1), ("right", 1)):
        box(f"side_step_{side}", (-0.31, sign * 0.476, 0.425), (0.51, 0.175, 0.106), m["dark"], 0.026)
        ribs = Blocks()
        for index in range(6):
            ribs.add((-0.502 + index * 0.077, sign * 0.500, 0.482), (0.025, 0.103, 0.010))
        ribs.mesh(f"step_grip_{side}", m["tread"])
        box(f"hood_vent_recess_{side}", (0.64, sign * 0.492, 0.884), (0.36, 0.020, 0.114), m["recess"], 0.018)
        slats = [
            box(f"vent_{side}_{index}", (0.523 + index * 0.060, sign * 0.504, 0.885),
                (0.024, 0.013, 0.079), m["trim"], 0.004, (0, -0.22, 0))
            for index in range(5)
        ]
        join(f"hood_vent_slats_{side}", slats)
        box(f"panel_fastener_{side}", (0.853, sign * 0.502, 0.876), (0.031, 0.013, 0.043), m["steel"], 0.008)
        box(f"rear_lamp_housing_{side}", (1.313, sign * 0.319, 0.793), (0.072, 0.155, 0.100), m["dark"], 0.022)
        box(f"rear_red_lamp_{side}", (1.350, sign * 0.343, 0.805), (0.024, 0.083, 0.055), m["red"], 0.008)
        box(f"rear_amber_lamp_{side}", (1.350, sign * 0.276, 0.805), (0.024, 0.042, 0.055), m["amber"], 0.008)
        wheel("front", side, sign, -0.790, 0.347, 0.160, m)
        wheel("rear", side, sign, 0.960, 0.265, 0.132, m)
    box("rear_tow_recess", (1.351, 0, 0.592), (0.026, 0.210, 0.095), m["recess"], 0.020)
    cylinder("tow_pin", (1.352, 0, 0.556), (1.352, 0, 0.627), 0.010, m["trim"], 16, 0.002)


def operator_station(m):
    for side, sign in (("left", -1), ("right", 1)):
        front_bottom = (-0.53, sign * 0.431, 0.704)
        front_top = (-0.65, sign * 0.440, 2.069)
        rear_bottom = (0.80, sign * 0.447, 0.985)
        rear_top = (0.665, sign * 0.440, 2.069)
        beam(f"overhead_guard_front_post_{side}", front_bottom, front_top, 0.073, 0.067, m["dark"])
        beam(f"overhead_guard_rear_post_{side}", rear_bottom, rear_top, 0.076, 0.070, m["dark"])
        box(f"overhead_guard_side_rail_{side}", (0.006, sign * 0.441, 2.066),
            (1.442, 0.081, 0.088), m["dark"], 0.016)
        pipe(f"assist_grip_{side}", [
            (-0.566, sign * 0.474, 1.135), (-0.492, sign * 0.500, 1.207),
            (-0.501, sign * 0.500, 1.455), (-0.596, sign * 0.474, 1.526),
        ], 0.016, m["trim"])
        box(f"task_lamp_housing_{side}", (-0.706, sign * 0.391, 1.966), (0.145, 0.150, 0.108), m["dark"], 0.023)
        box(f"task_lamp_lens_{side}", (-0.781, sign * 0.391, 1.969), (0.018, 0.120, 0.075), m["ivory"], 0.009)
    join("overhead_guard_bars", [
        box(f"roof_bar_{index}", (x, 0, 2.073), (width, 0.904, 0.072), m["dark"], 0.009)
        for index, (x, width) in enumerate((
            (-0.668, 0.084), (-0.475, 0.047), (-0.28, 0.047), (-0.085, 0.047),
            (0.110, 0.047), (0.305, 0.047), (0.500, 0.047), (0.680, 0.076),
        ))
    ])
    cylinder("beacon_mount", (0.53, 0.388, 2.106), (0.53, 0.388, 2.137), 0.064, m["dark"], 32)
    cylinder("beacon", (0.53, 0.388, 2.137), (0.53, 0.388, 2.229), 0.052, m["amber"], 36, 0.020)

    box("seat_slide", (0.28, -0.025, 1.062), (0.41, 0.43, 0.072), m["trim"], 0.015)
    box("seat_cushion", (0.28, -0.025, 1.158), (0.43, 0.455, 0.13), m["seat"], 0.045)
    box("seat_insert", (0.255, -0.025, 1.217), (0.286, 0.282, 0.027), m["seat_insert"], 0.010)
    box("seat_back", (0.484, -0.025, 1.396), (0.131, 0.440, 0.415), m["seat"], 0.055, (0, -0.13, 0))
    box("seat_back_insert", (0.417, -0.025, 1.396), (0.027, 0.287, 0.305), m["seat_insert"], 0.010, (0, -0.13, 0))
    join("seat_back_hinges", [
        beam(f"seat_hinge_{side}", (0.423, y, 1.093), (0.479, y, 1.278), 0.056, 0.038, m["trim"])
        for side, y in (("left", -0.194), ("right", 0.144))
    ])
    box("belt_retractor", (0.40, 0.226, 1.165), (0.087, 0.070, 0.107), m["dark"], 0.014)
    box("belt_buckle", (0.346, -0.263, 1.199), (0.073, 0.056, 0.086), m["dark"], 0.011, (0, -0.14, 0))
    box("belt_release", (0.342, -0.265, 1.244), (0.049, 0.035, 0.011), m["red"], 0.004)
    belt = [
        box("belt_webbing_cross", (0.350, -0.010, 1.239), (0.046, 0.345, 0.009), m["belt"], 0.003),
        box("belt_webbing_left", (0.350, -0.204, 1.229), (0.046, 0.087, 0.009), m["belt"], 0.003, (0.23, 0, 0)),
        box("belt_webbing_right", (0.370, 0.190, 1.224), (0.046, 0.095, 0.009), m["belt"], 0.003, (-0.38, 0, -0.13)),
    ]
    join("seat_belt_webbing", belt)

    cylinder("steering_column", (-0.61, -0.074, 1.042), (-0.414, -0.074, 1.303), 0.042, m["dark"])
    wheel_point = Vector((-0.410, -0.074, 1.315))
    wheel_rotation = Vector((0.46, 0, 1)).to_track_quat("Z", "Y").to_euler()
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12,
                                     location=wheel_point, rotation=wheel_rotation,
                                     major_radius=0.155, minor_radius=0.015)
    steering = bpy.context.object
    steering.name = "steering_wheel"
    steering.data.materials.append(m["rubber"])
    for face in steering.data.polygons:
        face.use_smooth = True
    rotation = wheel_rotation.to_matrix()
    spokes = []
    for index in range(3):
        angle = index * 2 * pi / 3
        centre = wheel_point + rotation @ Vector((0.080 * cos(angle), 0.080 * sin(angle), 0))
        spokes.append(box(f"steering_spoke_{index}", centre, (0.135, 0.028, 0.016),
                          m["dark"], 0.006, (rotation @ Matrix.Rotation(angle, 3, "Z")).to_euler()))
    join("steering_spokes", spokes)
    box("steering_horn_pad", wheel_point, (0.083, 0.072, 0.032), m["dark"], 0.010, wheel_rotation)
    box("hydraulic_console_pedestal", (-0.268, 0.333, 0.775), (0.149, 0.108, 0.232), m["dark"], 0.017)
    box("hydraulic_control_console", (-0.283, 0.304, 0.927), (0.279, 0.194, 0.159), m["dark"], 0.030)
    for index, x in enumerate((-0.382, -0.302, -0.222)):
        top = (x + 0.022, 0.316, 1.161 - index * 0.014)
        cylinder(f"hydraulic_lever_{index + 1}", (x, 0.300, 0.988), top, 0.009, m["steel"], 12, 0.001)
        box(f"hydraulic_grip_{index + 1}", top, (0.041, 0.060, 0.037), m["trim"], 0.010)
    for index, y in enumerate((-0.22, -0.053, 0.127)):
        box(f"pedal_{index + 1}", (-0.506, y, 0.742), (0.104, 0.102, 0.023),
            m["trim"], 0.008, (0, -0.24, 0))


def fork_prism(name, centre_y, profile, width, mat, radius):
    assert width > 0
    count = len(profile)
    vertices = [(x, y, z) for y in (centre_y - width / 2, centre_y + width / 2) for x, z in profile]
    faces = [tuple(range(count)), tuple(reversed(range(count, count * 2)))]
    faces.extend((index, index + count, (index + 1) % count + count, (index + 1) % count) for index in range(count))
    obj = mesh_object(name, vertices, faces, mat)
    bevel(obj, radius)


def mast(m):
    for side, sign in (("left", -1), ("right", 1)):
        y = sign * 0.323
        box(f"mast_outer_rail_{side}", (-1.059, sign * 0.358, 1.100), (0.150, 0.128, 1.939), m["dark"], 0.017)
        box(f"mast_inner_rail_{side}", (-1.116, sign * 0.270, 1.146), (0.084, 0.064, 1.819), m["trim"], 0.008)
        box(f"mast_guide_strip_{side}", (-1.144, sign * 0.244, 1.114), (0.021, 0.021, 1.704), m["steel"], 0.004)
        cylinder(f"lift_cylinder_{side}", (-1.015, sign * 0.211, 0.431),
                 (-1.015, sign * 0.211, 1.316), 0.051, m["dark"], 24)
        cylinder(f"lift_rod_{side}", (-1.015, sign * 0.211, 1.297),
                 (-1.015, sign * 0.211, 1.781), 0.025, m["steel"], 24)
        pipe(f"mast_hose_{side}", [(-0.75, sign * 0.33, 0.535), (-0.862, sign * 0.305, 0.722),
                                 (-0.896, sign * 0.254, 1.13), (-1.034, sign * 0.222, 1.292)],
             0.015, m["rubber"])
        chain_y = sign * 0.154
        plates = Blocks()
        for index in range(32):
            z = 0.695 + 0.035 * index
            for offset in (-0.014, 0.014):
                plates.add((-1.168, chain_y + offset, z), (0.035, 0.008, 0.031))
            plates.add((-1.174, chain_y, z), (0.019, 0.030, 0.013))
        plates.mesh(f"lift_chain_{side}", m["chain"])
        cylinder(f"lift_sheave_{side}", (-1.167, chain_y - 0.024, 1.818),
                 (-1.167, chain_y + 0.024, 1.818), 0.051, m["trim"], 24)
        fork_prism(f"fork_{side}_blade", y, [
            (-2.325, 0.141), (-1.195, 0.141), (-1.195, 0.203),
            (-2.093, 0.203), (-2.325, 0.157),
        ], 0.108, m["fork"], 0.006)
        fork_prism(f"fork_{side}_heel", y, [
            (FORK_FACE, 0.157), (-1.180, 0.157), (-1.180, 0.601),
            (-1.227, 0.601), (FORK_FACE, 0.548),
        ], 0.108, m["fork"], 0.008)
        box(f"fork_lock_{side}", (-1.217, y, 0.611), (0.055, 0.041, 0.074), m["trim"], 0.006)
    for index, z in enumerate((0.295, 0.535, 2.015)):
        box(f"mast_crossmember_{index + 1}", (-1.071, 0, z), (0.168, 0.801, 0.097), m["dark"], 0.015)
    box("fork_carriage_upper", (-1.18, 0, 0.534), (0.102, 0.889, 0.096), m["dark"], 0.013)
    box("fork_carriage_lower", (-1.18, 0, 0.371), (0.102, 0.889, 0.083), m["dark"], 0.012)
    bars = [box(f"backrest_upright_{index}", (-1.197, y, 0.777), (0.045, 0.042, 0.420), m["dark"], 0.006)
            for index, y in enumerate((-0.416, -0.207, 0, 0.207, 0.416))]
    bars.append(box("backrest_head", (-1.197, 0, 0.993), (0.052, 0.877, 0.058), m["dark"], 0.011))
    join("load_backrest", bars)


def fuel(m):
    cylinder("lpg_cylinder", (1.028, -0.401, 1.135), (1.028, 0.392, 1.135),
             0.147, m["bottle"], 64, 0.073)
    for index, y in enumerate((-0.238, 0.215)):
        revolve_y(f"lpg_band_{index + 1}", (1.028, y, 1.135),
                  ((-0.021, 0.145), (0.021, 0.145), (0.021, 0.151), (-0.021, 0.151)),
                  m["dark"])
        box(f"lpg_cradle_{index + 1}", (1.025, y, 0.999), (0.304, 0.090, 0.092), m["dark"], 0.021)
        box(f"lpg_band_latch_{index + 1}", (1.165, y, 1.178), (0.047, 0.060, 0.040), m["trim"], 0.007)
    cylinder("lpg_valve_guard", (1.028, 0.391, 1.135), (1.028, 0.454, 1.135), 0.070, m["trim"], 32, 0.012)
    cylinder("lpg_valve", (1.028, 0.453, 1.135), (1.028, 0.492, 1.135), 0.030, m["brass"], 16, 0.005)
    pipe("lpg_hose", [(1.028, 0.492, 1.135), (1.007, 0.521, 1.084),
                     (0.939, 0.498, 0.985), (0.888, 0.457, 0.956)], 0.013, m["rubber"])


def build():
    m = {
        "orange": material("Vermilion powder coat", (0.77, 0.093, 0.012), 0.32, 0.09),
        "panel": material("Warm orange enamel", (0.89, 0.137, 0.017), 0.31, 0.06),
        "dark": material("Graphite structural paint", (0.039, 0.053, 0.073), 0.37, 0.28),
        "trim": material("Satin gunmetal", (0.088, 0.107, 0.125), 0.39, 0.35),
        "recess": material("Deep shadow plastic", (0.014, 0.018, 0.024), 0.7),
        "rubber": material("Tyre and grip rubber", (0.019, 0.023, 0.027), 0.82),
        "tread": material("Tread compound", (0.030, 0.036, 0.042), 0.76),
        "rim": material("Silver painted wheel", (0.290, 0.326, 0.355), 0.38, 0.22),
        "steel": material("Bright machined steel", (0.336, 0.384, 0.432), 0.29, 0.58),
        "fork": material("Satin forged fork steel", (0.175, 0.202, 0.235), 0.39, 0.45),
        "chain": material("Oiled chain steel", (0.139, 0.116, 0.088), 0.31, 0.62),
        "seat": material("Black moulded vinyl", (0.036, 0.042, 0.050), 0.57),
        "seat_insert": material("Seat insert", (0.068, 0.078, 0.090), 0.68),
        "belt": material("Spice woven webbing", (0.38, 0.066, 0.019), 0.85),
        "screen": material("Blue-grey instrument lens", (0.060, 0.152, 0.202), 0.24, 0.17),
        "ivory": material("Warm task lens", (0.91, 0.829, 0.648), 0.23, 0.14, 0.19),
        "red": material("Ruby lamp lens", (0.57, 0.026, 0.016), 0.24, 0.15, 0.10),
        "amber": material("Amber lens", (0.96, 0.353, 0.024), 0.24, 0.12, 0.24),
        "bottle": material("Sage-silver LPG paint", (0.404, 0.474, 0.442), 0.38, 0.34),
        "brass": material("Valve brass", (0.466, 0.277, 0.084), 0.33, 0.53),
    }
    body(m)
    operator_station(m)
    mast(m)
    fuel(m)


def world_vertices(objects):
    return [obj.matrix_world @ vertex.co for obj in objects for vertex in obj.data.vertices]


def measurement(objects):
    all_points = world_vertices(objects.values())
    lower, upper = [tuple(fn(point[axis] for point in all_points) for axis in range(3))
                    for fn in (min, max)]
    roof = world_vertices([objects[name] for name in ROOF_NAMES])
    heel = world_vertices([objects["fork_left_heel"], objects["fork_right_heel"]])
    fork_face = min(point.x for point in heel)
    assert abs(fork_face - FORK_FACE) < 0.0001
    assert abs(lower[2]) < 0.001
    return {
        "overall_width": upper[1] - lower[1],
        "fork_face_to_rear": upper[0] - fork_face,
        "guard_height": max(point.z for point in roof) - lower[2],
        "overall_length_with_forks": upper[0] - lower[0],
        "overall_height_with_beacon": upper[2] - lower[2],
        "floor_z": lower[2],
        "fork_face_x": fork_face,
        "rear_x": upper[0],
    }


def anchors(scene):
    rays = {
        "fork_left_blade": ((-1.95, -0.323, 0.57), (0, 0, -1), 0.48),
        "tyre_front_left": ((-0.960, -0.75, 0.516), (0, 1, 0), 0.25),
        "mast_outer_rail_left": ((-1.056, -0.78, 1.66), (0, 1, 0), 0.47),
        "overhead_guard_side_rail_left": ((0.048, -0.75, 2.071), (0, 1, 0), 0.37),
        "seat_cushion": ((0.160, -0.205, 1.67), (0, 0, -1), 0.55),
        "counterweight": ((1.68, -0.145, 0.687), (-1, 0, 0), 0.42),
        "beacon": ((0.53, 0.388, 2.52), (0, 0, -1), 0.42),
        "side_step_left": ((-0.273, -0.79, 0.434), (0, 1, 0), 0.32),
    }
    graph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for name, (origin, direction, distance) in rays.items():
        hit, point, _, _, obj, _ = scene.ray_cast(graph, Vector(origin), Vector(direction), distance=distance)
        assert hit and obj.name == name, (name, obj.name if hit else None)
        result[name] = [round(value, 6) for value in (point.x, point.z, -point.y)]
    # Illustrative seated eye marker in the open operator bay.
    result["eye"] = [0.154, 1.700, 0.025]
    return result


def aim(obj, point):
    obj.rotation_euler = (point - obj.location).to_track_quat("-Z", "Y").to_euler()


def studio_light(name, position, power, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size = power, "DISK", size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    aim(obj, Vector((-0.25, 0, 0.92)))


def render(scene, points, filename, direction, pixels):
    start, started = perf_counter(), now()
    camera = scene.camera
    centre = Vector(tuple((min(p[axis] for p in points) + max(p[axis] for p in points)) / 2 for axis in range(3)))
    camera.location = centre + Vector(direction)
    aim(camera, centre)
    rotation = camera.rotation_euler.to_quaternion()
    right, up = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0))
    horizontal = [(point - centre).dot(right) for point in points]
    vertical = [(point - centre).dot(up) for point in points]
    camera.location += right * ((min(horizontal) + max(horizontal)) / 2)
    camera.location += up * ((min(vertical) + max(vertical)) / 2)
    camera.data.ortho_scale = 1.15 * max(max(horizontal) - min(horizontal), max(vertical) - min(vertical))
    scene.render.resolution_x = scene.render.resolution_y = pixels
    scene.render.filepath = str(OUTPUT / filename)
    assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
    print("TOYOTA_RENDER", json.dumps({
        "file": filename, "start": started, "end": now(), "seconds": round(perf_counter() - start, 3),
    }), flush=True)


def main():
    assert bpy.app.background and not bpy.data.filepath
    scene = reset()
    overall_start = perf_counter()
    started = now()
    build()
    mesh_objects = {obj.name: obj for obj in scene.objects}
    bpy.context.view_layer.update()
    before = measurement(mesh_objects)
    for name, target in TARGETS.items():
        assert abs(before[name] - target) <= 0.001, (name, before[name], target)
    build_end = now()
    export_start = perf_counter()
    path = OUTPUT / "toyota.glb"
    assert bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB") == {"FINISHED"}
    export_end, export_seconds = now(), perf_counter() - export_start
    scene = reset()
    verify_start, verify_started = perf_counter(), now()
    assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
    objects = {obj.name: obj for obj in scene.objects}
    assert all(obj.type == "MESH" for obj in objects.values())
    measured = measurement(objects)
    for name, value in before.items():
        assert abs(value - measured[name]) < 0.00001, (name, value, measured[name])
    anchor_data = anchors(scene)
    (OUTPUT / "anchors.json").write_text(json.dumps(anchor_data, indent=2) + "\n", encoding="utf-8")
    for obj in objects.values():
        obj.data.calc_loop_triangles()
    triangles = sum(len(obj.data.loop_triangles) for obj in objects.values())
    verify_end, verify_seconds = now(), perf_counter() - verify_start
    print("TOYOTA_GEOMETRY", json.dumps({
        "start": started, "build_end": build_end, "export_end": export_end,
        "export_seconds": round(export_seconds, 3),
        "verify_start": verify_started, "verify_end": verify_end, "verify_seconds": round(verify_seconds, 3),
        "measured_m": measured, "mesh_nodes": len(objects), "triangles": triangles,
        "materials": len(bpy.data.materials), "glb_bytes": path.stat().st_size,
    }), flush=True)

    scene.world = bpy.data.worlds.new("Studio")
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.22, 0.25, 0.31, 1)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.47
    camera = bpy.data.objects.new("Preview camera", bpy.data.cameras.new("Preview camera"))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    studio_light("Large key", (-3.4, -4.5, 5.9), 1300, 3.7)
    studio_light("Soft fill", (-2.4, 4.7, 4.0), 920, 4.7)
    studio_light("Rim", (3.5, 2.3, 5.4), 1650, 3.8)
    studio_light("Back panel fill", (4.0, -3.2, 3.0), 650, 3.8)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    points = world_vertices(objects.values())
    for filename, direction, pixels in (
        ("toyota.png", (-5.3, -7.25, 3.18), 960),
        ("toyota-side.png", (0, -8, 0), 768),
        ("toyota-front.png", (-8, 0, 0), 768),
        ("toyota-rear.png", (8, 0, 0), 768),
    ):
        render(scene, points, filename, direction, pixels)
    print("TOYOTA_FINISHED", now(), round(perf_counter() - overall_start, 3), flush=True)


if __name__ == "__main__":
    main()
