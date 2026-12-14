"""Build and verify an original KX080-4-based study in background Blender."""

from datetime import datetime, timedelta, timezone
import json
from math import cos, pi, radians, sin, sqrt
from pathlib import Path
import struct
from time import perf_counter

import bpy
from mathutils import Matrix, Quaternion, Vector


OUTPUT = Path(__file__).resolve().parent
AEST = timezone(timedelta(hours=10), "AEST")
UPPER = Vector((0, 0, 0.675))
BOOM = Vector((-1.080, 0.328, 1.039))
ARM = Vector((-4.835, BOOM.y, 0.936))
BUCKET = ARM + Vector((sqrt(2.100 ** 2 - 0.565 ** 2), 0, -0.565))
PIVOTS = {"upper": UPPER, "boom": BOOM, "arm": ARM, "bucket": BUCKET}
PARENTS = {"upper": None, "boom": "upper", "arm": "boom", "bucket": "arm"}
DELTAS = {"upper": 8, "boom": -4, "arm": 5, "bucket": -6}


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def reset():
    assert bpy.ops.wm.read_factory_settings(use_empty=True) == {"FINISHED"}
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    return scene


def parent_at_world(obj, parent):
    if parent is not None:
        bpy.context.view_layer.update()
        world = obj.matrix_world.copy()
        obj.parent = parent
        obj.matrix_world = world
    return obj


def marker(name, point, parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.075
    bpy.context.collection.objects.link(obj)
    obj.location = point
    return parent_at_world(obj, parent)


def material(name, colour, rough=0.4, metal=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*colour, alpha)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        mat.surface_render_method = "BLENDED"
    return mat


def mesh(name, vertices, faces, mat, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return parent_at_world(obj, parent)


def soften(obj, radius, segments=3):
    if radius:
        bpy.context.view_layer.objects.active = obj
        modifier = obj.modifiers.new("Edge radii", "BEVEL")
        modifier.width = radius
        modifier.segments = segments
        modifier.harden_normals = True
        bpy.ops.object.modifier_apply(modifier=modifier.name)


def box(name, point, size, mat, parent=None, edge=0.009, rotation=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=point)
    obj = bpy.context.object
    obj.name = obj.data.name = name
    obj.data.transform(Matrix.Diagonal((*size, 1)))
    if rotation is not None:
        obj.rotation_euler = rotation.to_euler()
    obj.data.materials.append(mat)
    soften(obj, edge)
    return parent_at_world(obj, parent)


def round_bar(name, start, finish, radius, mat, parent=None, sides=24, edge=0.003):
    start, finish = Vector(start), Vector(finish)
    axis = finish - start
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=sides, radius=radius, depth=axis.length,
        location=(start + finish) / 2, rotation=axis.to_track_quat("Z", "Y").to_euler(),
    )
    obj = bpy.context.object
    obj.name = obj.data.name = name
    obj.data.materials.append(mat)
    soften(obj, edge)
    for face in obj.data.polygons:
        face.use_smooth = abs(face.normal.z) < 0.99
    return parent_at_world(obj, parent)


def beam(name, start, finish, width, depth, mat, parent=None, edge=0.012):
    start, finish = Vector(start), Vector(finish)
    axis = finish - start
    return box(name, (start + finish) / 2, (width, depth, axis.length + 0.012),
               mat, parent, edge, axis.to_track_quat("Z", "Y").to_matrix())


def prism(name, profile, y, width, mat, parent=None, edge=0.009):
    pairs = list(zip(profile, profile[1:] + profile[:1]))
    if sum(x1 * z2 - x2 * z1 for (x1, z1), (x2, z2) in pairs) < 0:
        profile = list(reversed(profile))
    n = len(profile)
    vertices = [(x, side, z) for side in (y - width / 2, y + width / 2) for x, z in profile]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    faces.extend((i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n))
    obj = mesh(name, vertices, faces, mat)
    soften(obj, edge)
    return parent_at_world(obj, parent)


def pipe(name, points, radius, mat, parent):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 2
    data.resolution_u = 8
    data.use_fill_caps = True
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for control, point in zip(spline.bezier_points, points):
        control.co = point
        control.handle_left_type = control.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    return parent_at_world(bpy.context.object, parent)


class Blocks:
    """Batch small treads, vents and grilles into single material nodes."""

    def __init__(self):
        self.vertices, self.faces = [], []

    def add(self, point, size, rotation=Matrix.Identity(3)):
        offset = len(self.vertices)
        x, y, z = (v / 2 for v in size)
        corners = ((-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z),
                   (-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z))
        self.vertices.extend(Vector(point) + rotation @ Vector(corner) for corner in corners)
        faces = ((3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7))
        self.faces.extend(tuple(offset + i for i in face) for face in faces)

    def build(self, name, mat, parent):
        return mesh(name, self.vertices, self.faces, mat, parent)


def outline(x0, x1, y0, y1, front, rear):
    corners = ((x1-rear,y1-rear,rear,0), (x0+front,y1-front,front,90),
               (x0+front,y0+front,front,180), (x1-rear,y0+rear,rear,270))
    for x, y, rad, degrees in corners:
        for index in range(9):
            angle = radians(degrees + 90 * index / 8)
            yield x + rad * cos(angle), y + rad * sin(angle)


def casting(name, levels, mat, parent):
    vertices = [(x, y, z) for z,x0,x1,y0,y1,front,rear in levels
                for x,y in outline(x0,x1,y0,y1,front,rear)]
    n = len(vertices) // len(levels)
    faces = [tuple(reversed(range(n)))]
    for ring in range(len(levels)-1):
        for i in range(n):
            a, b = ring*n+i, ring*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    obj = mesh(name, vertices, faces, mat, parent)
    for face in list(obj.data.polygons)[1:-1]:
        face.use_smooth = True
    return obj


def capsule(radius):
    for x, start in ((0.97, -90), (-1.075, 90)):
        for i in range(25):
            angle = radians(start + 180 * i / 24)
            yield x + radius * cos(angle), 0.304 + radius * sin(angle)


def tread_belt(y, name, base, m):
    tracks = [list(capsule(radius)) for radius in (0.291, 0.242)]
    n = len(tracks[0])
    vertices = [(x, y + offset, z)
                for offset, curve in ((-0.212,tracks[0]), (0.212,tracks[0]),
                                      (-0.212,tracks[1]), (0.212,tracks[1]))
                for x,z in curve]
    faces = []
    for i in range(n):
        j = (i+1) % n
        faces.extend(((i,n+i,n+j,j), (2*n+i,2*n+j,3*n+j,3*n+i),
                      (i,j,2*n+j,2*n+i), (n+i,3*n+i,3*n+j,n+j)))
    mesh(f"rubber_track_{name}", vertices, faces, m["rubber"], base)
    tread = Blocks()
    for end, start in ((0.97, -90), (-1.075, 90)):
        for i in range(1, 11):
            angle = radians(start + 180 * i / 11)
            rotation = Matrix.Rotation(pi/2-angle, 3, "Y")
            for side in (-1, 1):
                tread.add((end+0.292*cos(angle), y+side*0.102, 0.304+0.292*sin(angle)),
                          (0.059,0.188,0.024), rotation @ Matrix.Rotation(side*0.12,3,"Z"))
    for i in range(25):
        x = -1.075 + (0.97+1.075)*i/24
        for side in (-1, 1):
            for z in (0.012, 0.596):
                tread.add((x, y+side*0.102, z), (0.058,0.188,0.024), Matrix.Rotation(side*0.12,3,"Z"))
    tread.build(f"chevron_tread_{name}", m["tread"], base)


def hydraulic(name, fixed, moving, carrier, follower, radius, m):
    fixed, moving = Vector(fixed), Vector(moving)
    axis = moving - fixed
    marker(f"{name}_base_pin", fixed, carrier)
    marker(f"{name}_rod_pin", moving, follower)
    round_bar(f"{name}_barrel", fixed, fixed + axis * 0.70, radius, m["charcoal"], carrier, 32)
    round_bar(f"{name}_gland", fixed + axis*0.68, fixed + axis*0.735, radius*1.065, m["iron"], carrier)
    round_bar(f"{name}_rod", fixed + axis*0.72, moving, radius*0.59, m["chrome"], carrier)
    endpoint = Vector((0, radius * 0.78, 0))
    round_bar(f"{name}_clevis", moving - endpoint, moving + endpoint, radius*0.84, m["iron"], carrier, 20)


def undercarriage(base, m):
    box("carbody", (-0.017,0,0.348), (2.305,1.55,0.31), m["charcoal"], base, 0.066)
    for side, sign in (("left",-1),("right",1)):
        y = sign*0.875
        tread_belt(y, side, base, m)
        box(f"track_frame_{side}", (-0.048,y,0.307), (1.83,0.335,0.224), m["iron"], base, 0.044)
        for x, r, name in ((-1.075,0.224,"idler"),(0.970,0.221,"drive_sprocket")):
            round_bar(f"{name}_{side}", (x,y-0.172,0.304),(x,y+0.172,0.304),r,m["iron"],base,48,0.010)
            outside = y+sign*0.172
            round_bar(f"{name}_hub_{side}",(x,outside,0.304),(x,outside+sign*0.018,0.304),r*0.59,m["trim"],base,32,0.008)
            fasteners = Blocks()
            for index in range(8):
                angle = index*pi/4
                fasteners.add((x+r*0.46*cos(angle),outside+sign*0.022,0.304+r*0.46*sin(angle)),(0.027,0.013,0.027))
            fasteners.build(f"{name}_fasteners_{side}",m["chrome"],base)
        for i in range(5):
            x=-0.729+i*0.34
            round_bar(f"track_roller_{side}_{i+1}",(x,y-0.155,0.162),(x,y+0.155,0.162),
                      0.113,m["iron"],base,20,0.004)
        beam(f"blade_push_arm_{side}",(0.15,sign*0.555,0.266),(1.359,sign*0.574,0.296),0.141,0.166,m["iron"],base)
    prism("dozer_blade", [(1.324,0.093),(1.454,0.093),(1.442,0.149),(1.400,0.242),
                          (1.364,0.365),(1.359,0.478),(1.401,0.558),(1.307,0.558),
                          (1.274,0.473),(1.269,0.364),(1.315,0.239)], 0,2.200,m["orange"],base,0.006)
    box("blade_cutting_edge",(1.413,0,0.113),(0.094,2.185,0.068),m["wear"],base,0.008)
    cutter_bolts = Blocks()
    for i in range(13):
        cutter_bolts.add((1.451,-0.986+i*0.1643,0.145),(0.012,0.039,0.030))
    cutter_bolts.build("blade_edge_fasteners",m["iron"],base)
    hydraulic("dozer_cylinder",(0.443,0,0.510),(1.305,0,0.365),base,base,0.066,m)
    round_bar("slew_bearing",(0,0,0.526),(0,0,0.720),0.575,m["iron"],base,64,0.011)
    round_bar("slew_bearing_seal",(0,0,0.647),(0,0,0.679),0.593,m["rubber"],base,64,0.004)


def house(upper, m):
    casting("upper_turntable_deck",[
        (0.681,-1.19,1.356,-0.953,0.963,0.20,0.62),(0.737,-1.245,1.435,-1.032,1.032,0.20,0.69),
        (0.803,-1.247,1.443,-1.041,1.042,0.20,0.69),(0.857,-1.222,1.414,-1.012,1.012,0.19,0.66),
    ],m["charcoal"],upper)
    casting("rear_counterweight",[
        (0.795,0.103,1.402,-0.963,1.021,0.19,0.60),(0.885,0.104,1.443,-1.030,1.049,0.19,0.68),
        (1.028,0.091,1.454,-1.044,1.049,0.20,0.69),(1.321,0.091,1.446,-1.036,1.044,0.21,0.68),
        (1.567,0.118,1.390,-0.968,0.987,0.19,0.61),(1.640,0.149,1.318,-0.885,0.908,0.17,0.53),
    ],m["orange"],upper)
    casting("engine_service_cowl",[
        (1.218,-0.985,1.278,0.079,1.031,0.13,0.35),(1.338,-1.009,1.340,0.053,1.035,0.13,0.36),
        (1.592,-0.754,1.333,0.040,1.009,0.15,0.34),(1.720,-0.519,1.242,0.068,0.955,0.15,0.29),
        (1.766,-0.420,1.117,0.100,0.898,0.14,0.23),
    ],m["orange_light"],upper)
    casting("engine_hood_top",[
        (1.736,-0.481,1.165,0.110,0.916,0.12,0.24),(1.770,-0.435,1.125,0.117,0.889,0.12,0.23),
        (1.792,-0.362,1.029,0.152,0.835,0.11,0.22),
    ],m["charcoal"],upper)
    box("side_vent_recess",(0.517,1.023,1.410),(0.592,0.034,0.247),m["recess"],upper,0.023)
    grille = Blocks()
    for i in range(10):
        grille.add((0.264+i*0.055,1.047,1.412),(0.020,0.016,0.203),Matrix.Rotation(-0.15,3,"Y"))
    grille.build("side_radiator_grille",m["iron"],upper)
    box("engine_panel_handle",(-0.340,1.021,1.425),(0.121,0.029,0.039),m["trim"],upper,0.009)
    box("rear_recess",(1.441,0.073,1.151),(0.027,0.571,0.189),m["recess"],upper,0.018)
    vents = Blocks()
    for i in range(5):
        vents.add((1.453,0.073,1.087+i*0.032),(0.011,0.516,0.013))
    vents.build("rear_vent_slats",m["iron"],upper)
    for side, sign in (("left",-1),("right",1)):
        box(f"tail_lamp_{side}",(1.343,sign*0.57,1.246),(0.049,0.114,0.078),m["red"],upper,0.012,
            Matrix.Rotation(-sign*0.43,3,"Z"))
    box("swing_bracket_lower",(-1.118,0.328,0.851),(0.335,0.430,0.260),m["orange"],upper,0.050)
    box("swing_bracket_upper",(-1.081,0.328,1.025),(0.298,0.405,0.172),m["orange_light"],upper,0.030)


def glazing(name, vertices, mat, upper):
    # A double-sided PBR pane, with the frame modelled separately.
    mesh(name, vertices, [(0,1,2,3)], mat, upper)


def cabin(upper, m):
    y0,y1=-0.943,-0.061
    box("cab_sill",(-0.343,-0.495,0.963),(1.286,0.894,0.253),m["orange"],upper,0.056)
    box("rubber_cab_floor",(-0.344,-0.495,1.085),(1.19,0.795,0.063),m["rubber"],upper,0.018)
    casting("cab_roof",[
        (2.405,-0.875,0.250,-0.964,-0.037,0.13,0.12),(2.461,-0.921,0.309,-0.981,-0.024,0.14,0.13),
        (2.522,-0.910,0.303,-0.970,-0.035,0.14,0.13),(2.540,-0.860,0.252,-0.925,-0.079,0.13,0.12),
    ],m["charcoal"],upper)
    for label,y in (("door",y0),("inner",y1)):
        beam(f"cab_front_pillar_{label}",(-0.965,y,1.098),(-0.846,y,2.427),0.077,0.070,m["charcoal"],upper)
        beam(f"cab_rear_pillar_{label}",(0.289,y,1.111),(0.226,y,2.427),0.081,0.065,m["charcoal"],upper)
        beam(f"cab_middle_pillar_{label}",(-0.096,y,1.103),(-0.122,y,2.425),0.062,0.057,m["charcoal"],upper)
        box(f"cab_belt_rail_{label}",(-0.352,y,1.535),(1.217,0.066,0.059),m["charcoal"],upper,0.009)
        glazing(f"side_glass_upper_{label}",[(-0.892,y,1.556),(-0.832,y,2.431),
                                           (-0.153,y,2.431),(-0.128,y,1.556)],m["glass"],upper)
        glazing(f"side_glass_rear_{label}",[(-0.114,y,1.559),(-0.128,y,2.427),
                                          (0.209,y,2.427),(0.251,y,1.559)],m["glass"],upper)
        glazing(f"side_glass_lower_{label}",[(-0.942,y,1.120),(-0.898,y,1.513),
                                           (-0.128,y,1.513),(-0.112,y,1.120)],m["glass"],upper)
    glazing("front_windscreen",[(-0.955,-0.907,1.146),(-0.850,-0.907,2.432),
                                 (-0.850,-0.096,2.432),(-0.955,-0.096,1.146)],m["glass"],upper)
    glazing("rear_cab_glass",[(0.267,-0.908,1.585),(0.223,-0.908,2.430),
                              (0.223,-0.096,2.430),(0.267,-0.096,1.585)],m["glass"],upper)
    box("rear_cab_lower_panel",(0.278,-0.501,1.339),(0.061,0.872,0.449),m["charcoal"],upper,0.024)
    box("rear_cab_window_rail",(0.264,-0.500,1.573),(0.064,0.870,0.050),m["charcoal"],upper)
    beam("windscreen_wiper",(-0.929,-0.678,1.322),(-0.872,-0.380,1.972),0.020,0.028,m["trim"],upper,0.004)
    beam("wiper_blade",(-0.882,-0.561,1.834),(-0.857,-0.362,2.133),0.029,0.027,m["rubber"],upper,0.004)
    box("cab_door_latch",(-0.190,-0.977,1.603),(0.109,0.028,0.041),m["trim"],upper,0.008)
    pipe("cab_entry_grip",[(-0.885,-0.965,1.173),(-0.819,-1.017,1.242),
                           (-0.779,-1.017,1.506),(-0.831,-0.963,1.587)],0.017,m["trim"],upper)
    box("cab_step",(-0.712,-0.964,0.763),(0.293,0.204,0.082),m["iron"],upper,0.012)
    box("operator_seat_base",(-0.173,-0.512,1.224),(0.422,0.434,0.220),m["trim"],upper,0.047)
    box("operator_seat",(-0.208,-0.511,1.375),(0.460,0.472,0.132),m["seat"],upper,0.044)
    box("operator_seat_back",(0.011,-0.513,1.622),(0.143,0.456,0.488),m["seat"],upper,0.052,
        Matrix.Rotation(-0.116,3,"Y"))
    for side, y in (("left",-0.787),("right",-0.233)):
        box(f"console_{side}",(-0.297,y,1.349),(0.261,0.146,0.214),m["charcoal"],upper,0.024)
        round_bar(f"joystick_{side}",(-0.352,y,1.430),(-0.402,y,1.589),0.020,m["iron"],upper,16)
        box(f"joystick_grip_{side}",(-0.407,y,1.601),(0.074,0.060,0.061),m["rubber"],upper,0.019)
    for i,y in enumerate((-0.575,-0.419)):
        box(f"travel_pedal_{i+1}",(-0.753,y,1.149),(0.153,0.118,0.021),m["tread"],upper,0.006,
            Matrix.Rotation(-0.22,3,"Y"))
        round_bar(f"travel_lever_{i+1}",(-0.745,y,1.139),(-0.726,y,1.618),0.014,m["trim"],upper,16)
    for i,y in enumerate((-0.773,-0.226)):
        box(f"cab_work_lamp_case_{i+1}",(-0.900,y,2.407),(0.124,0.150,0.096),m["charcoal"],upper,0.016)
        box(f"cab_work_lamp_lens_{i+1}",(-0.966,y,2.405),(0.021,0.116,0.066),m["lens"],upper,0.009)


def pin(name, origin, width, radius, parent, m):
    end = Vector((0,width/2,0))
    round_bar(f"{name}_boss",origin-end,origin+end,radius,m["orange_light"],parent,40,0.002)
    for side, sign in (("left",-1),("right",1)):
        here=origin+sign*end
        round_bar(f"{name}_cap_{side}",here,here+Vector((0,sign*0.021,0)),
                  radius*0.59,m["iron"],parent,24,0.004)
        round_bar(f"{name}_pin_{side}",here+Vector((0,sign*0.020,0)),
                  here+Vector((0,sign*0.029,0)),radius*0.32,m["chrome"],parent,16,0.002)


def linkage(rig, m):
    upper,boom,arm,bucket = (rig[name] for name in ("upper","boom","arm","bucket"))
    y=BOOM.y
    prism("boom_weldment",[
        (-0.977,0.966),(-0.956,1.137),(-1.360,1.445),(-1.673,1.710),(-2.182,2.019),
        (-2.661,2.218),(-2.975,2.265),(-3.210,2.185),(-3.656,1.871),(-4.230,1.411),
        (-4.857,1.077),(-4.963,0.988),(-4.945,0.869),(-4.817,0.829),(-4.682,0.903),
        (-4.058,1.182),(-3.446,1.622),(-3.060,1.884),(-2.807,1.950),(-2.430,1.817),
        (-1.919,1.566),(-1.534,1.279),(-1.218,0.990),
    ],y,0.307,m["orange"],boom,0.025)
    prism("arm_weldment",[
        (-4.934,0.970),(-4.909,1.062),(-4.757,1.047),(-4.427,0.959),(-4.278,0.868),
        (-3.908,0.740),(-3.493,0.648),(-3.088,0.516),(BUCKET.x+0.082,BUCKET.z+0.059),
        (BUCKET.x+0.083,BUCKET.z-0.051),(BUCKET.x-0.021,BUCKET.z-0.098),
        (-3.017,0.344),(-3.417,0.436),(-3.870,0.523),(-4.368,0.671),(-4.851,0.811),
    ],y,0.233,m["orange_light"],arm,0.019)
    pin("boom_foot",BOOM,0.399,0.142,upper,m)
    pin("arm_elbow",ARM,0.342,0.155,boom,m)
    pin("bucket_joint",BUCKET,0.336,0.093,arm,m)

    hydraulic("boom_cylinder",(-1.099,y,0.823),(-2.341,y,1.780),upper,boom,0.088,m)
    hydraulic("arm_cylinder",(-2.790,y,2.207),(-4.488,y,1.088),boom,arm,0.069,m)
    hydraulic("bucket_cylinder",(-4.549,y,0.763),(-3.076,y,0.330),arm,bucket,0.058,m)
    for index,offset in enumerate((-0.09,0.09)):
        hose_y=y+offset
        pipe(f"boom_hydraulic_hose_{index+1}",[(-1.103,hose_y,1.232),(-1.575,hose_y,1.654),
             (-2.391,hose_y,2.182),(-2.920,hose_y,2.331),(-3.401,hose_y,2.082),
             (-4.158,hose_y,1.543),(-4.766,hose_y,1.146)],0.020,m["rubber"],boom)
        pipe(f"arm_hydraulic_line_{index+1}",[(-4.751,hose_y,1.106),(-4.359,hose_y,0.975),
             (-3.804,hose_y,0.858),(-3.275,hose_y,0.712),(-2.972,hose_y,0.565)],0.015,m["rubber"],arm)
    box("boom_work_lamp_case",(-1.994,y-0.166,1.798),(0.133,0.100,0.109),m["charcoal"],boom,0.017)
    box("boom_work_lamp_lens",(-2.063,y-0.168,1.795),(0.020,0.076,0.077),m["lens"],boom,0.009)

    shell=[(-0.445,0.385),(-0.357,0.243),(-0.234,0.098),(-0.084,0.001),
           (0.091,-0.018),(0.233,0.047),(0.306,0.161),(0.297,0.305),(0.241,0.409)]
    inner=[(-0.426,0.400),(-0.337,0.268),(-0.205,0.132),(-0.075,0.040),
           (0.077,0.021),(0.201,0.075),(0.268,0.173),(0.260,0.287),(0.221,0.388)]
    def profile(points):
        return [(BUCKET.x+x,BUCKET.z+z) for x,z in points]
    prism("bucket_curved_shell",profile(shell+list(reversed(inner))),y,0.704,m["bucket"],bucket,0.009)
    cheek=shell+[(-0.084,0.463),(-0.302,0.439)]
    for name,sign in (("left",-1),("right",1)):
        prism(f"bucket_cheek_{name}",profile(cheek),y+sign*0.343,0.037,m["bucket"],bucket,0.012)
        prism(f"bucket_link_{name}",profile([(-0.087,-0.014),(0.125,-0.009),(0.206,0.183),
                                             (0.053,0.254),(-0.099,0.089)]),
              y+sign*0.116,0.041,m["iron"],bucket,0.009)
    edge=profile([(-0.466,0.362),(-0.426,0.351),(-0.388,0.413),(-0.433,0.437)])
    prism("bucket_cutting_edge",edge,y,0.726,m["wear"],bucket,0.007)
    for index in range(5):
        tooth=profile([(-0.414,0.371),(-0.370,0.422),(-0.533,0.504),
                       (-0.593,0.514),(-0.568,0.474)])
        prism(f"bucket_tooth_{index+1}",tooth,y-0.269+index*0.1345,0.094,m["wear"],bucket,0.007)
    for index in range(3):
        prism(f"bucket_wear_rib_{index+1}",profile([(-0.228,0.087),(-0.085,-0.023),
                                                    (0.096,-0.043),(0.227,0.023),
                                                    (0.217,0.049),(0.080,-0.010),
                                                    (-0.081,0.013),(-0.209,0.107)]),
              y-0.223+index*0.223,0.040,m["wear"],bucket,0.009)


def build():
    m = {
        "orange": material("Deep vermilion enamel",(0.78,0.101,0.016),0.32,0.09),
        "orange_light": material("Warm orange painted panels",(0.94,0.171,0.022),0.34,0.07),
        "charcoal": material("Blue-grey chassis paint",(0.046,0.061,0.073),0.40,0.33),
        "iron": material("Graphite cast iron",(0.090,0.103,0.111),0.44,0.41),
        "trim": material("Brushed fastener steel",(0.170,0.192,0.202),0.39,0.48),
        "chrome": material("Ground hydraulic steel",(0.444,0.472,0.498),0.26,0.63),
        "rubber": material("Track rubber",(0.024,0.028,0.032),0.86),
        "tread": material("Tread blocks",(0.039,0.045,0.049),0.80),
        "recess": material("Vent recess",(0.012,0.017,0.021),0.68),
        "seat": material("Graphite upholstery",(0.048,0.052,0.057),0.65),
        "glass": material("Slight blue-grey cab glass",(0.19,0.40,0.48),0.19,0.14,0.32),
        "lens": material("Warm work light lens",(0.91,0.834,0.715),0.26,0.10),
        "red": material("Rear marker lens",(0.62,0.028,0.021),0.25,0.1),
        "bucket": material("Warm grey ground-engaging steel",(0.162,0.142,0.113),0.51,0.43),
        "wear": material("Polished cutting edges",(0.282,0.249,0.198),0.41,0.52),
    }
    base=marker("undercarriage",(0,0,0))
    rig={}
    for name,point in PIVOTS.items():
        rig[name]=marker(name,point,rig.get(PARENTS[name]))
    undercarriage(base,m)
    house(rig["upper"],m)
    cabin(rig["upper"],m)
    linkage(rig,m)


def points_for(objects):
    bpy.context.view_layer.update()
    return [obj.matrix_world @ v.co for obj in objects for v in obj.data.vertices]


def dimensions(objects):
    points=points_for([o for o in objects.values() if o.type=="MESH"])
    lower=[min(p[i] for p in points) for i in range(3)]
    upper=[max(p[i] for p in points) for i in range(3)]
    cab=points_for([objects["cab_roof"]])
    return {"width":upper[1]-lower[1], "cab_height":max(p.z for p in cab)-lower[2],
            "arm_pin_distance":(objects["bucket"].matrix_world.translation-objects["arm"].matrix_world.translation).length,
            "folded_length":upper[0]-lower[0], "min_xyz":lower, "max_xyz":upper}


def gltf_axis(name):
    return Vector((0,1,0)) if name=="upper" else Vector((0,0,1))


def to_gltf(point):
    return Vector((point.x,point.z,-point.y))


def verify_raw_gltf(path):
    raw=path.read_bytes()
    assert struct.unpack_from("<4sII",raw)==(b"glTF",2,len(raw))
    length,kind=struct.unpack_from("<I4s",raw,12)
    assert kind==b"JSON"
    assert struct.unpack_from("<I4s",raw,20+length)==(len(raw)-28-length,b"BIN\0")
    doc=json.loads(raw[20:20+length])
    assert not doc.get("extensionsRequired") and all("uri" not in item for item in doc["buffers"])
    assert not doc.get("cameras") and not doc.get("images")
    assert any(mat.get("alphaMode")=="BLEND" for mat in doc["materials"])
    nodes={node["name"]:node for node in doc["nodes"]}
    parents={doc["nodes"][child]["name"]:node["name"] for node in nodes.values() for child in node.get("children",[])}
    local_origins={}
    for name,parent in PARENTS.items():
        node=nodes[name]
        assert parents.get(name)==parent and "mesh" not in node and "matrix" not in node
        assert tuple(node.get("rotation",(0,0,0,1)))==(0,0,0,1)
        assert tuple(node.get("scale",(1,1,1)))==(1,1,1)
        origin=Vector(node.get("translation",(0,0,0)))
        expected=to_gltf(PIVOTS[name]-(PIVOTS[parent] if parent else Vector((0,0,0))))
        assert (origin-expected).length<1e-5
        local_origins[name]={"translation_m":list(origin),"axis":list(gltf_axis(name)),"delta_deg":DELTAS[name]}
    return local_origins


def verify_pose(objects):
    witness={"upper":"cab_roof","boom":"arm","arm":"bucket","bucket":"bucket_tooth_3"}
    bpy.context.view_layer.update()
    baseline={name:objects[name].matrix_world.translation.copy() for name in PIVOTS}
    blade=objects["undercarriage"].matrix_world.copy()
    for name in PIVOTS:
        joint=objects[name]
        child=objects[witness[name]]
        if child.type=="MESH":
            child_point=lambda: child.matrix_world @ child.data.vertices[0].co
        else:
            child_point=lambda: child.matrix_world.translation.copy()
        before=child_point()
        rest=joint.rotation_quaternion.copy()
        axis=Vector((0,0,1)) if name=="upper" else Vector((0,-1,0))
        joint.rotation_mode="QUATERNION"
        joint.rotation_quaternion=rest @ Quaternion(axis,radians(DELTAS[name]))
        bpy.context.view_layer.update()
        assert (joint.matrix_world.translation-baseline[name]).length<1e-5
        assert (child_point()-before).length>0.025
        assert objects["undercarriage"].matrix_world==blade
        joint.rotation_quaternion=rest
        bpy.context.view_layer.update()
        assert (child_point()-before).length<1e-5
    for name in PIVOTS:
        axis=Vector((0,0,1)) if name=="upper" else Vector((0,-1,0))
        objects[name].rotation_quaternion=Quaternion(axis,radians(DELTAS[name]))
    bpy.context.view_layer.update()
    cylinder_endpoint_travel={}
    for link,parent in (("boom","upper"),("arm","boom"),("bucket","arm")):
        pin=objects[f"{link}_cylinder_rod_pin"]
        now_point=pin.matrix_world.translation.copy()
        old_world=pin.parent.matrix_world.copy()
        # Inspect the displacement of the pin caused by the joint's own
        # rotation, with the rest of the demonstration pose unchanged.
        old_rotation=objects[link].rotation_quaternion.copy()
        objects[link].rotation_quaternion=Quaternion()
        bpy.context.view_layer.update()
        cylinder_endpoint_travel[link]=round((now_point-pin.matrix_world.translation).length*1000,1)
        objects[link].rotation_quaternion=old_rotation
        bpy.context.view_layer.update()
        assert (pin.parent.matrix_world.translation-old_world.translation).length<1e-5
    for name in PIVOTS:
        objects[name].rotation_quaternion=Quaternion()
    bpy.context.view_layer.update()
    return cylinder_endpoint_travel


def aim(obj, target):
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()


def render(scene, points, filename, view, pixels):
    start,started=perf_counter(),now()
    camera=scene.camera
    centre=Vector(tuple((min(p[i] for p in points)+max(p[i] for p in points))/2 for i in range(3)))
    camera.location=centre+Vector(view)
    aim(camera,centre)
    rotation=camera.rotation_euler.to_quaternion()
    right,up=rotation@Vector((1,0,0)),rotation@Vector((0,1,0))
    horizontal=[(p-centre).dot(right) for p in points]
    vertical=[(p-centre).dot(up) for p in points]
    camera.location+=right*((min(horizontal)+max(horizontal))/2)
    camera.location+=up*((min(vertical)+max(vertical))/2)
    camera.data.ortho_scale=1.15*max(max(horizontal)-min(horizontal),
                                    (max(vertical)-min(vertical))*pixels[0]/pixels[1])
    scene.render.resolution_x,scene.render.resolution_y=pixels
    scene.render.filepath=str(OUTPUT/filename)
    assert bpy.ops.render.render(write_still=True)=={"FINISHED"}
    print("KUBOTA_RENDER",json.dumps({"name":filename,"start":started,"end":now(),"seconds":round(perf_counter()-start,3)}),flush=True)


def studio(scene):
    scene.world=bpy.data.worlds.new("Studio")
    light=scene.world.node_tree.nodes.get("Background")
    light.inputs["Color"].default_value=(0.25,0.29,0.34,1)
    light.inputs["Strength"].default_value=0.47
    camera=bpy.data.objects.new("Preview camera",bpy.data.cameras.new("Preview camera"))
    bpy.context.collection.objects.link(camera)
    scene.camera=camera
    camera.data.type="ORTHO"
    for name,position,power,size in (
        ("Key",(-4.8,-5.6,7.2),2100,4.8),("Fill",(-3.0,4.5,5.5),1625,5.1),
        ("Rear rim",(3.0,2.0,6.1),2500,4.2),("Side fill",(2.2,-5.0,3.3),940,4.4),
    ):
        data=bpy.data.lights.new(name,"AREA")
        data.energy,data.shape,data.size=power,"DISK",size
        obj=bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(obj)
        obj.location=position
        aim(obj,Vector((-1.3,0,0.95)))
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=32
    scene.cycles.use_denoising=True
    scene.render.film_transparent=True
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"


def main():
    assert bpy.app.background and not bpy.data.filepath
    scene=reset()
    start,started=perf_counter(),now()
    build()
    intended=dimensions(dict(scene.objects.items()))
    for metric,target in {"width":2.200,"cab_height":2.540,"arm_pin_distance":2.100,"folded_length":6.450}.items():
        assert abs(intended[metric]-target)<0.001,(metric,intended)
    build_end=now()
    path=OUTPUT/"excavator.glb"
    assert bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB")=={"FINISHED"}
    export_end=now()
    pivots=verify_raw_gltf(path)
    scene=reset()
    verify_start=now()
    assert bpy.ops.import_scene.gltf(filepath=str(path))=={"FINISHED"}
    objects=dict(scene.objects.items())
    for name,parent in PARENTS.items():
        assert objects[name].type=="EMPTY"
        assert objects[name].parent==(objects[parent] if parent else None)
    for name,point in PIVOTS.items():
        assert (objects[name].matrix_world.translation-point).length<1e-5
    assert objects["undercarriage"].parent is None
    observed=dimensions(objects)
    for key,value in intended.items():
        if isinstance(value,(float,int)):
            assert abs(observed[key]-value)<1e-5
    endpoint_travel=verify_pose(objects)
    meshes=[obj for obj in objects.values() if obj.type=="MESH"]
    for obj in meshes:
        obj.data.calc_loop_triangles()
    print("KUBOTA_MODEL",json.dumps({
        "start":started,"build_end":build_end,"export_end":export_end,
        "verify_start":verify_start,"verify_end":now(),"dimensions_m":observed,
        "pivots_gltf":pivots,"posed_cylinder_endpoint_travel_mm":endpoint_travel,
        "mesh_nodes":len(meshes),"nodes":len(objects),"triangles":sum(len(obj.data.loop_triangles) for obj in meshes),
        "materials":len(bpy.data.materials),"glb_bytes":path.stat().st_size,
    }),flush=True)
    studio(scene)
    points=points_for(meshes)
    render(scene,points,"excavator.png",(-5.8,-8.9,3.35),(960,960))
    render(scene,points,"excavator-side.png",(0,-9,0),(960,560))
    print("KUBOTA_FINISHED",now(),round(perf_counter()-start,3),flush=True)


if __name__=="__main__":
    main()
