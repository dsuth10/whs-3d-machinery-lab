"""Render 10 studio turntable + top/bottom PNGs of Kubota KX080-4 without modifying motion.blend."""

from math import cos, radians, sin, tan
from pathlib import Path
from time import perf_counter
import json

import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parent.parent
BLEND = ROOT / "tests" / "kubota" / "corrected" / "motion.blend"
OUT = Path(__file__).resolve().parent


def machine_points():
    col = bpy.data.collections.get("KX080-4 study")
    if col is not None:
        meshes = [o for o in col.all_objects if o.type == "MESH" and not o.hide_render]
    else:
        meshes = [o for o in bpy.data.objects if o.type == "MESH" and "studio" not in o.name.lower() and not o.hide_render]
    pts = []
    for obj in meshes:
        mw = obj.matrix_world
        for v in obj.data.vertices:
            pts.append(mw @ v.co)
    return pts


def make_area_light(name, loc, target, energy, colour, size, size_y=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.color = colour
    data.size = size
    if size_y is not None:
        data.shape = "RECTANGLE"
        data.size_y = size_y
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return obj


def frame_camera(cam, pts, view_dir, up_hint, fill=0.80):
    """Position camera along view_dir (from target toward camera) so all pts fit within fill of 1280x960."""
    v = Vector(view_dir).normalized()
    u = Vector(up_hint).normalized()
    right = u.cross(v).normalized()
    up = v.cross(right).normalized()

    # Camera looks along -v, with +X=right, +Y=up, +Z=v
    rot = Matrix((
        (right.x, up.x, v.x),
        (right.y, up.y, v.y),
        (right.z, up.z, v.z),
    ))

    # Project all vertices into (right, up, v) coordinates
    rs = [p.dot(right) for p in pts]
    us = [p.dot(up) for p in pts]
    vs = [p.dot(v) for p in pts]

    cx = 0.5 * (min(rs) + max(rs))
    cy = 0.5 * (min(us) + max(us))
    cz = 0.5 * (min(vs) + max(vs))
    target = right * cx + up * cy + v * cz

    # Exact perspective fit using sensor/focal length
    scene = bpy.context.scene
    aspect = scene.render.resolution_x / scene.render.resolution_y
    # Horizontal FOV from sensor_width and lens
    fov_x = 2.0 * (cam.data.sensor_width / (2.0 * cam.data.lens))
    # tan(fov_x / 2) = sensor_width / (2 * lens)
    tan_x = (cam.data.sensor_width / (2.0 * cam.data.lens)) * fill
    tan_y = tan_x / aspect

    # Required distance d along v from target so every point satisfies |dx|/(d - dz) <= tan_x and |dy|/(d - dz) <= tan_y
    d_req = 1.0
    for p in pts:
        rel = p - target
        dx = abs(rel.dot(right))
        dy = abs(rel.dot(up))
        dz = rel.dot(v)
        d_req = max(d_req, dz + dx / tan_x, dz + dy / tan_y)

    cam.location = target + v * d_req
    cam.rotation_euler = rot.to_euler()
    return target, d_req


def main():
    t0 = perf_counter()
    assert bpy.ops.wm.open_mainfile(filepath=str(BLEND), use_scripts=False) == {"FINISHED"}
    scene = bpy.context.scene
    bpy.context.view_layer.update()

    # Clean neutral light-grey studio world
    world = bpy.data.worlds.new("Clean Studio Light Grey")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.76, 0.78, 0.80, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world

    # Soft neutral matte floor for shots 01-09 (hidden for 10-bottom)
    studio_floor = bpy.data.objects.get("Studio ground")
    if studio_floor is not None:
        mat = bpy.data.materials.new("Studio Light Grey Floor")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.74, 0.76, 0.78, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.88
        bsdf.inputs["Metallic"].default_value = 0.0
        studio_floor.data.materials.clear()
        studio_floor.data.materials.append(mat)
        studio_floor.hide_render = False

    # Replace existing lights with balanced studio rig for all-around clarity
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            obj.hide_render = True

    pts = machine_points()
    assert pts, "No machine vertices found"
    centre = Vector((
        0.5 * (min(p.x for p in pts) + max(p.x for p in pts)),
        0.5 * (min(p.y for p in pts) + max(p.y for p in pts)),
        0.5 * (min(p.z for p in pts) + max(p.z for p in pts)),
    ))

    make_area_light("Studio_Key", centre + Vector((-6.0, -5.0, 6.5)), centre, 1600, (1.0, 0.99, 0.97), 6.0, 4.5)
    make_area_light("Studio_Fill", centre + Vector((5.5, 5.5, 5.5)), centre, 1100, (0.95, 0.98, 1.0), 6.5, 5.0)
    make_area_light("Studio_Top", centre + Vector((0.0, 0.0, 8.0)), centre, 850, (1.0, 1.0, 1.0), 7.0, 5.0)
    make_area_light("Studio_Rim", centre + Vector((6.0, -5.0, 4.0)), centre, 700, (1.0, 0.98, 0.95), 5.0, 4.0)
    under_light = make_area_light("Studio_Under_Fill", centre + Vector((0.0, 0.0, -5.5)), centre, 1400, (0.98, 0.99, 1.0), 7.5, 5.5)
    under_light.hide_render = True

    # Camera setup
    cam_data = bpy.data.cameras.new("Turntable_Cam")
    cam_data.lens = 50.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 250.0
    cam = bpy.data.objects.new("Turntable_Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Fast crisp CPU Cycles render settings
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.15

    elev = radians(15.0)
    ce, se = cos(elev), sin(elev)

    # Machine front is -X, right is +Y, rear is +X, left is -Y
    shots = [
        ("01-front.png",       (-1.0 * ce,  0.0 * ce, se), (0, 0, 1), True,  False),
        ("02-front-right.png", (-0.7071 * ce,  0.7071 * ce, se), (0, 0, 1), True,  False),
        ("03-right.png",       ( 0.0 * ce,  1.0 * ce, se), (0, 0, 1), True,  False),
        ("04-rear-right.png",  ( 0.7071 * ce,  0.7071 * ce, se), (0, 0, 1), True,  False),
        ("05-rear.png",        ( 1.0 * ce,  0.0 * ce, se), (0, 0, 1), True,  False),
        ("06-rear-left.png",   ( 0.7071 * ce, -0.7071 * ce, se), (0, 0, 1), True,  False),
        ("07-left.png",        ( 0.0 * ce, -1.0 * ce, se), (0, 0, 1), True,  False),
        ("08-front-left.png",  (-0.7071 * ce, -0.7071 * ce, se), (0, 0, 1), True,  False),
        ("09-top.png",         ( 0.0,  0.0,  1.0), (0, 1, 0), True,  False),
        ("10-bottom.png",      ( 0.0,  0.0, -1.0), (0, 1, 0), False, True),
    ]

    results = []
    for filename, vdir, up_hint, show_floor, use_under in shots:
        if studio_floor is not None:
            studio_floor.hide_render = not show_floor
        under_light.hide_render = not use_under

        frame_camera(cam, pts, vdir, up_hint, fill=0.80)
        bpy.context.view_layer.update()

        out_path = OUT / filename
        scene.render.filepath = str(out_path)
        ts = perf_counter()
        assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
        dt = round(perf_counter() - ts, 2)
        results.append({
            "file": str(out_path),
            "bytes": out_path.stat().st_size,
            "width": 1280,
            "height": 960,
            "elapsed_s": dt,
        })
        print(f"RENDERED {filename} ({dt}s, {out_path.stat().st_size} bytes)", flush=True)

    total_s = round(perf_counter() - t0, 2)
    print("TURNTABLE_DONE", json.dumps({"total_s": total_s, "renders": results}), flush=True)


if __name__ == "__main__":
    main()
