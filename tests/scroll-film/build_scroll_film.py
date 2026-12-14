"""Build the safety props and two scroll-film shots in background Blender."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from math import cos, pi, radians, sin
from pathlib import Path
import sys
from time import perf_counter

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
MODEL = HERE.parent / "toyota" / "model" / "toyota.glb"
AEST = timezone(timedelta(hours=10), "AEST")
PROPS = {
    "cone": ("Traffic cone", (0.390, 0.390, 0.720)),
    "bollard": ("Protective bollard", (0.300, 0.300, 1.090)),
    "rail": ("Steel barrier rail", (2.400, 0.420, 1.120)),
}
SHOTS = {"hero": ("scroll-film.blend", "frames", 84),
         "detail": ("detail.blend", "detail", 64)}


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    return scene


def materials():
    return {
        "orange": finish("Cone orange polymer", (0.94, 0.137, 0.018), 0.39),
        "rubber": finish("Moulded charcoal rubber", (0.024, 0.027, 0.030), 0.78),
        "tape": finish("Cone reflective tape", (0.84, 0.858, 0.830), 0.27, 0.17),
        "yellow": finish("Golden yellow powder coat", (0.92, 0.52, 0.021), 0.36, 0.16),
        "black": finish("Satin black hazard coating", (0.023, 0.029, 0.036), 0.37, 0.16),
        "steel": finish("Satin galvanised steel", (0.244, 0.298, 0.333), 0.34, 0.60),
        "iron": finish("Graphite steel baseplate", (0.068, 0.083, 0.094), 0.44, 0.48),
        "bolt": finish("Bright zinc fasteners", (0.408, 0.438, 0.452), 0.30, 0.65),
    }


def finish(name, colour, roughness, metal=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def mesh(name, vertices, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def bevel(obj, radius, segments=3):
    if radius:
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new("Soft machined edges", "BEVEL")
        mod.width, mod.segments = radius, segments
        mod.harden_normals = True
        bpy.ops.object.modifier_apply(modifier=mod.name)


def box(name, at, size, mat, edge=0.006, yaw=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=(0, 0, yaw))
    obj = bpy.context.object
    obj.name = obj.data.name = name
    obj.data.transform(Matrix.Diagonal((*size, 1)))
    obj.data.materials.append(mat)
    bevel(obj, edge)
    return obj


def bar(name, start, end, radius, mat, sides=32, edge=0.003):
    start, end = Vector(start), Vector(end)
    axis = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=axis.length,
        location=(start + end) / 2, rotation=axis.to_track_quat("Z", "Y").to_euler())
    obj = bpy.context.object
    obj.name = obj.data.name = name
    obj.data.materials.append(mat)
    bevel(obj, edge, 2)
    if sides > 8:
        for face in obj.data.polygons:
            face.use_smooth = abs(face.normal.z) < 0.99
    return obj


def lathe(name, radii, mat, sides=64):
    verts = [(r * cos(i * 2 * pi / sides), r * sin(i * 2 * pi / sides), z)
             for z, r in radii for i in range(sides)]
    faces = [tuple(reversed(range(sides)))]
    for ring in range(len(radii) - 1):
        for i in range(sides):
            a, b = ring * sides + i, ring * sides + (i + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces.append(tuple(range(len(verts) - sides, len(verts))))
    obj = mesh(name, verts, faces, mat)
    for face in list(obj.data.polygons)[1:-1]:
        face.use_smooth = True
    return obj


def fasteners(prefix, centre, z, xs, ys, m):
    x0, y0 = centre
    for i, (x, y) in enumerate(( (x0 + x, y0 + y) for x in xs for y in ys), 1):
        bar(f"{prefix} washer {i}", (x,y,z), (x,y,z+0.004), 0.016, m["bolt"], 16, 0.001)
        bar(f"{prefix} hex bolt {i}", (x,y,z+0.004), (x,y,z+0.018), 0.012, m["bolt"], 6, 0.001)


def cone(m):
    box("Weighted recycled rubber foot", (0,0,0.026), (0.390,0.390,0.052), m["rubber"], 0.021)
    box("Moulded orange foot insert", (0,0,0.054), (0.327,0.327,0.019), m["orange"], 0.016)
    lathe("Tapered cone with recessed stacking mouth",
          [(0.052,0.149),(0.072,0.150),(0.091,0.143),(0.693,0.043),
           (0.713,0.039),(0.720,0.034),(0.720,0.024),(0.710,0.022),(0.680,0.024)], m["orange"])
    lathe("Dark recessed mouth", [(0.679,0.023),(0.682,0.024)], m["rubber"])
    for i,(low,high) in enumerate(((0.254,0.355),(0.426,0.522)),1):
        radius = lambda z: 0.143 + (z-0.091) * (0.043-0.143)/(0.693-0.091)
        lathe(f"Reflective band {i}", [(low,radius(low)+0.0017),(high,radius(high)+0.0017)], m["tape"])
    for sx in (-1,1):
        for sy in (-1,1):
            box(f"Foot mould detail {sx} {sy}", (0.161*sx,0.161*sy,0.053),
                (0.034,0.029,0.007), m["rubber"], 0.002, sx*sy*pi/4)


def bollard(m):
    box("Bollard welded baseplate", (0,0,0.015), (0.300,0.300,0.030), m["iron"], 0.009)
    fasteners("Bollard", (0,0), 0.030, (-0.106,0.106), (-0.106,0.106), m)
    lathe("Bollard yellow tubular steel", [(0.029,0.103),(0.047,0.106),
        (0.080,0.099),(1.032,0.097),(1.059,0.096),(1.083,0.079),(1.090,0.063)], m["yellow"])
    lathe("Lower weld collar", [(0.030,0.111),(0.044,0.111),(0.062,0.103)], m["iron"])
    for i, height in enumerate((0.32,0.57,0.82), 1):
        vertices = []
        sides = 96
        for offset in (-0.058,0.058):
            for step in range(sides):
                angle = 2*pi*step/sides
                z = height + 0.065*cos(angle-0.52) + offset
                vertices.append((0.100*cos(angle),0.100*sin(angle),z))
        faces = [(j,(j+1)%sides,(j+1)%sides+sides,j+sides) for j in range(sides)]
        obj = mesh(f"Diagonal black hazard band {i}", vertices, faces, m["black"])
        for face in obj.data.polygons:
            face.use_smooth = True


def rail(m):
    for side, x in (("left",-1.06),("right",1.06)):
        box(f"Rail {side} anchor plate", (x,0,0.014), (0.280,0.420,0.028), m["iron"], 0.011)
        box(f"Rail {side} box post", (x,0,0.552), (0.114,0.130,1.049), m["steel"], 0.012)
        box(f"Rail {side} post shoe", (x,0,0.056), (0.145,0.170,0.059), m["steel"], 0.009)
        fasteners(f"Rail {side}", (x,0), 0.028, (-0.086,0.086), (-0.151,0.151), m)
        for j, z in enumerate((0.555,0.994),1):
            box(f"Rail {side} tube bracket {j}", (x,-0.039,z), (0.171,0.110,0.156), m["iron"], 0.009)
            for offset in (-0.048,0.048):
                bar(f"Rail {side} bracket bolt {j} {offset}", (x+offset,-0.099,z),
                    (x+offset,-0.110,z), 0.011, m["bolt"], 6, 0.001)
    box("Upper galvanised rectangular rail", (0,0,1.062), (2.400,0.148,0.116), m["steel"], 0.015)
    box("Lower galvanised rectangular rail", (0,0,0.555), (2.354,0.142,0.103), m["steel"], 0.014)
    for i, x in enumerate((-1.144,1.144),1):
        box(f"Rail yellow visibility end {i}", (x,0,1.063), (0.070,0.153,0.112), m["yellow"], 0.011)


def relocate(obj, collection):
    collection.objects.link(obj)
    for previous in tuple(obj.users_collection):
        if previous != collection:
            previous.objects.unlink(obj)


def select(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)


def dimensions(objects):
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ v.co for obj in objects if obj.type == "MESH" for v in obj.data.vertices]
    extents = [max(p[i] for p in points) - min(p[i] for p in points) for i in range(3)]
    return [round(x, 6) for x in extents], min(p.z for p in points)


def save(path):
    bpy.context.preferences.filepaths.save_version = 0
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True) == {"FINISHED"}


def build_assets():
    reset()
    palette = materials()
    for index, (key, (label, size)) in enumerate(PROPS.items()):
        original = set(bpy.context.scene.objects)
        {"cone":cone,"bollard":bollard,"rail":rail}[key](palette)
        props = set(bpy.context.scene.objects) - original
        collection = bpy.data.collections.new(label)
        bpy.context.scene.collection.children.link(collection)
        root = bpy.data.objects.new(label, None)
        collection.objects.link(root)
        for obj in props:
            relocate(obj, collection)
            obj.parent = root
        measured, floor = dimensions(props)
        assert all(abs(a-b)<0.001 for a,b in zip(measured,size)) and abs(floor)<0.001, (key,measured,floor)
        select([root,*props])
        path = HERE / f"{key}.glb"
        assert bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True) == {"FINISHED"}
        collection.instance_offset = (0,0,0)
        root.location.x = index * 3
    save(HERE / "safety-assets.blend")


def verify_assets():
    results = {}
    for key,(label,size) in PROPS.items():
        scene = reset()
        path = HERE / f"{key}.glb"
        raw = path.read_bytes()
        assert raw[:4] == b"glTF" and int.from_bytes(raw[8:12],"little") == len(raw)
        assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
        meshes = [obj for obj in scene.objects if obj.type=="MESH"]
        measured,floor = dimensions(meshes)
        root = scene.objects[label]
        assert root.type=="EMPTY" and all(obj.parent==root for obj in meshes)
        assert all(abs(a-b)<0.001 for a,b in zip(measured,size)) and abs(floor)<0.001
        for obj in meshes:
            obj.data.calc_loop_triangles()
        results[key] = {"dimensions_mm":[round(x*1000,3) for x in measured],
                        "meshes":len(meshes),"triangles":sum(len(o.data.loop_triangles) for o in meshes),
                        "bytes":len(raw)}
    (HERE/"asset-checks.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    print("ASSETS_VERIFIED",json.dumps(results),flush=True)


def prop(key, name, location, yaw=0, scale=1):
    size = len(bpy.context.scene.objects)
    assert bpy.ops.import_scene.gltf(filepath=str(HERE / f"{key}.glb")) == {"FINISHED"}
    root, = [obj for obj in bpy.context.selected_objects if obj.type=="EMPTY" and obj.parent is None]
    assert len(bpy.context.scene.objects) > size
    root.name, root.location, root.rotation_euler.z = name, location, yaw
    root.scale = (scale,)*3
    group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    for obj in (root,*root.children_recursive):
        relocate(obj,group)
    return root


def import_forklift():
    before = set(bpy.context.scene.objects)
    assert bpy.ops.import_scene.gltf(filepath=str(MODEL)) == {"FINISHED"}
    objects = [obj for obj in set(bpy.context.scene.objects) - before if obj.type == "MESH"]
    assert len(objects) == 125
    group = bpy.data.collections.new("8FG25 forklift")
    bpy.context.scene.collection.children.link(group)
    for obj in objects:
        relocate(obj, group)
    return objects


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, position, target, power, colour, size, width=None):
    data = bpy.data.lights.new(name,"AREA")
    data.energy, data.color, data.size = power, colour, size
    if width is not None:
        data.shape = "RECTANGLE"
        data.size_y = width
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    aim(obj,target)
    return obj


def studio(scene, renderer):
    scene.world = bpy.data.worlds.new("Charcoal studio world")
    node = scene.world.node_tree.nodes.get("Background")
    node.inputs["Color"].default_value = (0.082,0.102,0.135,1)
    node.inputs["Strength"].default_value = 0.21
    charcoal = finish("Slate concrete", (0.043,0.052,0.066), 0.60, 0.08)
    nodes = charcoal.node_tree.nodes
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 185
    noise.inputs["Detail"].default_value = 2
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.012
    charcoal.node_tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    charcoal.node_tree.links.new(bump.outputs["Normal"],nodes.get("Principled BSDF").inputs["Normal"])
    studio_profile = [(-90,-0.001),(12,-0.001)]
    studio_profile.extend((12 + 3.5*sin(radians(angle)), 3.5*(1-cos(radians(angle)))-0.001)
                          for angle in range(5,91,5))
    studio_profile.append((15.5,25))
    backdrop = mesh("Continuous charcoal cyclorama",
        [(x,y,z) for x in (-100,100) for y,z in studio_profile],
        [(i,len(studio_profile)+i,len(studio_profile)+i+1,i+1) for i in range(len(studio_profile)-1)],
        charcoal)
    for face in backdrop.data.polygons:
        face.use_smooth = True
    scene.render.engine = "BLENDER_EEVEE" if renderer=="eevee" else "CYCLES"
    if renderer=="eevee":
        scene.eevee.taa_render_samples = 32
    else:
        scene.cycles.device = "CPU"
        scene.cycles.samples = 8
        scene.cycles.use_denoising = True
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.32
    scene.render.resolution_x,scene.render.resolution_y = 1280,720
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.quality = 90


def striping(position, count, variant):
    yellow = finish(f"{variant} muted lane paint", (0.31,0.18,0.035), 0.78)
    dark = finish(f"{variant} charcoal lane paint", (0.022,0.026,0.033), 0.85)
    for j in range(count):
        x,y = position
        point = (x + j*0.22, y, 0.003)
        box(f"{variant} diagonal floor hatch {j+1}", point, (0.137,0.53,0.004), yellow if j%2==0 else dark,
            0, -0.42)
    x,y = position
    for offset in (-0.313,0.313):
        box(f"{variant} lane outline {offset}", (x+0.11*(count-1),y+offset,0.002),
            (0.22*count,0.026,0.003), yellow, 0)


def key(obj, field, frame):
    obj.keyframe_insert(data_path=field, frame=frame)


def animation_camera(scene, entries):
    data = bpy.data.cameras.new("Scroll camera")
    camera = bpy.data.objects.new("Scroll camera",data)
    target = bpy.data.objects.new("Camera aim",None)
    for obj in (camera,target):
        bpy.context.collection.objects.link(obj)
    target.empty_display_size = 0.17
    tracking = camera.constraints.new("TRACK_TO")
    tracking.target, tracking.track_axis, tracking.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
    scene.camera = camera
    data.clip_end = 250
    for frame,position,point,lens,shift in entries:
        camera.location, target.location = position, point
        data.lens,data.shift_x = lens,shift
        key(camera,"location",frame)
        key(target,"location",frame)
        key(data,"lens",frame)
        key(data,"shift_x",frame)
    return camera


def sweep(light, entries):
    for frame,position,target,energy in entries:
        light.location = position
        aim(light,target)
        light.data.energy = energy
        key(light,"location",frame)
        key(light,"rotation_euler",frame)
        key(light.data,"energy",frame)


def hero(scene):
    forklift = import_forklift()
    prop("cone","Outer lane cone A",(-2.12,0.94,0),scale=0.93)
    prop("cone","Outer lane cone B",(2.18,-0.67,0),scale=0.83)
    prop("bollard","Right protective bollard",(2.02,0.47,0))
    prop("bollard","Far protective bollard",(-0.59,2.31,0),scale=0.90)
    prop("rail","Rear protective rail",(0.20,2.72,0),yaw=-0.12)
    striping((0.84,-0.89),7,"Forklift safety zone")
    area("Cool large key",(-3.2,-3.8,4.0),(-0.4,0,0.95),710,(0.60,0.76,1.0),4.0,2.3)
    area("Amber studio rim",(0.35,3.2,3.1),(-0.05,0,1.3),1150,(1.0,0.47,0.17),3.2,1.2)
    area("High blue separation",(1.64,-0.22,4.4),(1.0,0.2,0.25),460,(0.57,0.72,1.0),2.5,2.0)
    area("Soft wheel fill",(-4.6,0.3,1.5),(-0.9,0,0.7),115,(0.71,0.79,1.0),2.5)
    camera = animation_camera(scene,[
        (1,(-5.4,-6.0,1.72),(-0.50,0,1.06),42,-0.246),
        (23,(-4.70,-5.77,1.82),(-0.41,0,1.12),43,-0.243),
        (47,(-3.61,-5.35,1.99),(-0.19,0,1.30),43,-0.217),
        (66,(-2.68,-4.80,2.21),(0.02,0,1.64),43,-0.194),
        (84,(-1.93,-4.34,2.49),(0.12,0,1.78),44,-0.177),
    ])
    return camera, forklift


def detail(scene):
    cones = []
    for index,(x,y,scale) in enumerate(((-0.55,0.57,1.0),(0.24,0.74,0.95),
                                       (1.04,0.77,0.92),(1.83,0.86,0.87)),1):
        cones.append(prop("cone",f"Tracking cone {index}",(x,y,0),scale=scale))
    bollard = prop("bollard","Tracking striped bollard",(2.57,0.83,0))
    rail = prop("rail","Tracking guard rail",(3.12,1.42,0),yaw=1.25)
    striping((-0.57,-0.06),14,"Pedestrian buffer")
    area("Close blue key",(-0.5,-2.0,2.7),(0.75,0.58,0.55),350,(0.61,0.75,1.0),2.2,1.4)
    area("Steel blue rail edge",(3.35,2.7,2.20),(2.6,1.0,0.68),480,(0.58,0.71,1.0),2.3,1.0)
    light = area("Moving amber highlight",(-0.8,2.55,1.7),(-0.5,0.57,0.55),335,(1.0,0.46,0.16),1.28,0.36)
    sweep(light,[
        (1,(-0.98,2.38,1.47),(-0.55,0.57,0.46),310),
        (23,(0.52,2.51,1.92),(0.77,0.66,0.60),425),
        (43,(1.69,2.59,1.68),(1.9,0.74,0.76),460),
        (64,(3.12,2.32,1.61),(2.58,0.72,0.67),525),
    ])
    camera = animation_camera(scene,[
        (1,(-2.73,-2.28,0.77),(-0.08,0.65,0.52),45,-0.232),
        (22,(-1.85,-2.24,0.77),(0.59,0.73,0.57),44,-0.229),
        (44,(-0.56,-2.05,0.83),(1.78,0.88,0.66),44,-0.225),
        (64,(0.58,-1.96,0.91),(2.66,1.02,0.69),45,-0.222),
    ])
    return camera,[obj for root in [*cones,bollard,rail] for obj in root.children_recursive if obj.type=="MESH"]


def framing(scene,camera,objects,frames):
    bounds = []
    for frame in frames:
        scene.frame_set(frame)
        bbox = [world_to_camera_view(scene,camera,obj.matrix_world @ Vector(p))
                for obj in objects for p in obj.bound_box]
        bounds.append({"frame":frame,"bounds_xy":[round(fn(p[i] for p in bbox),4)
                       for i in range(2) for fn in (min,max)]})
    return bounds


def build_shot(name, renderer):
    started = now()
    source_hash = hashlib.file_digest(MODEL.open("rb"),"sha256").hexdigest()
    scene = reset()
    studio(scene,renderer)
    camera,subjects = {"hero":hero,"detail":detail}[name](scene)
    blend,folder,count = SHOTS[name]
    scene.name = "Forklift to overhead guard" if name=="hero" else "Cones to barrier"
    scene.frame_start,scene.frame_end = 1,count
    scene.render.filepath = f"//{folder}/frame_"
    scene["source_toyota_sha256"] = source_hash
    sampled = framing(scene,camera,subjects,(1,count//2,count))
    scene.frame_set(1)
    save(HERE/blend)
    print("SHOT_BUILT",name,started,now(),json.dumps(sampled),flush=True)


def render_sequence(name, requested):
    blend,folder,count = SHOTS[name]
    assert requested and all(1<=frame<=count for frame in requested)
    bpy.ops.wm.open_mainfile(filepath=str(HERE/blend),use_scripts=False)
    scene = bpy.context.scene
    start = perf_counter()
    print("RENDER_START",name,requested[0],requested[-1],now(),scene.render.engine,flush=True)
    for frame in requested:
        t = perf_counter()
        scene.frame_set(frame)
        scene.render.filepath = str(HERE/folder/f"frame_{frame:04d}.jpg")
        assert bpy.ops.render.render(write_still=True)=={"FINISHED"}
        print("FRAME_READY",name,frame,round(perf_counter()-t,3),now(),flush=True)
    print("RENDER_FINISHED",name,len(requested),round(perf_counter()-start,3),now(),flush=True)


def verify_shot(name):
    blend,folder,count = SHOTS[name]
    assert bpy.ops.wm.open_mainfile(filepath=str(HERE/blend),use_scripts=False)=={"FINISHED"}
    scene = bpy.context.scene
    camera = scene.camera
    camera_keys = (1,23,47,66,84) if name=="hero" else (1,22,44,64)
    assert (scene.frame_start,scene.frame_end,scene.render.resolution_x,scene.render.resolution_y)==(1,count,1280,720)

    def verify_keys(owner, expected, paths):
        data = owner.animation_data
        curves = data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves
        assert set(paths) <= {curve.data_path for curve in curves}
        for curve in curves:
            if curve.data_path in paths:
                actual = tuple(round(point.co.x) for point in curve.keyframe_points)
                assert actual==expected, (owner.name,curve.data_path,actual)

    verify_keys(camera,camera_keys,["location"])
    verify_keys(camera.data,camera_keys,["lens","shift_x"])
    verify_keys(camera.constraints[0].target,camera_keys,["location"])
    if name=="detail":
        sweep_light = scene.objects["Moving amber highlight"]
        verify_keys(sweep_light,(1,23,43,64),["location","rotation_euler"])
        verify_keys(sweep_light.data,(1,23,43,64),["energy"])
    else:
        with MODEL.open("rb") as stream:
            assert scene["source_toyota_sha256"] == hashlib.file_digest(stream,"sha256").hexdigest()
    print("SHOT_VERIFIED",name,"frames",count,"camera_keys",camera_keys,flush=True)


if __name__=="__main__":
    assert bpy.app.background and not bpy.data.filepath
    action,*arguments = sys.argv[sys.argv.index("--")+1:]
    if action=="assets":
        build_assets()
        verify_assets()
    elif action=="build":
        build_shot(*arguments)
    elif action=="render":
        render_sequence(arguments[0],list(range(int(arguments[1]),int(arguments[2])+1)))
    elif action=="sample":
        render_sequence(arguments[0],list(map(int,arguments[1:])))
    elif action=="verify":
        verify_shot(arguments[0])
    else:
        raise ValueError(action)
