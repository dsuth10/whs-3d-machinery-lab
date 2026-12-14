"""Build and render an original forklift calibration asset in Blender."""

import json
import math
from pathlib import Path
import time
from datetime import datetime, timedelta, timezone

import bpy
from mathutils import Vector


OUTPUT = Path(__file__).resolve().parent
AEST = timezone(timedelta(hours=10), "AEST")


def material(name, colour, roughness=0.45, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, 1.0)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return mat


def finish(obj, name, mat, bevel):
    obj.name = name
    obj.data.name = name
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Rounded edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
        modifier.harden_normals = True
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    return obj


def box(name, position, size, mat, bevel=0.012, rotation_y=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler.y = rotation_y
    return finish(obj, name, mat, bevel)


def wheel(name, position, radius, width, mat, bevel):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48, radius=radius, depth=width, location=position,
        rotation=(math.pi / 2, 0, 0),
    )
    obj = finish(bpy.context.object, name, mat, bevel)
    for face in obj.data.polygons:
        face.use_smooth = abs(face.normal.z) < 0.99
    return obj


def model():
    orange = material("Safety orange paint", (0.88, 0.17, 0.019), 0.36)
    dark = material("Charcoal painted steel", (0.039, 0.049, 0.060), 0.41, 0.22)
    tyre = material("Black rubber", (0.012, 0.015, 0.019), 0.81)
    steel = material("Fork steel", (0.17, 0.19, 0.22), 0.38, 0.42)
    hub = material("Wheel hub", (0.26, 0.28, 0.30), 0.42, 0.26)
    seat = material("Seat upholstery", (0.024, 0.029, 0.033), 0.67)
    amber = material("Amber beacon", (0.95, 0.30, 0.025), 0.26)
    red = material("Rear lamp", (0.64, 0.035, 0.024), 0.30)

    box("chassis", (0.07, 0, 0.42), (2.38, 0.95, 0.44), dark, 0.09)
    box("counterweight", (0.98, 0, 0.65), (0.84, 1.15, 0.62), orange, 0.17)
    box("engine_cover", (0.62, 0, 0.86), (0.94, 1.08, 0.42), orange, 0.08)
    box("operator_floor", (-0.35, 0, 0.65), (0.88, 0.95, 0.13), dark, 0.026)
    box("front_bonnet", (-0.72, 0, 0.71), (0.49, 1.02, 0.40), orange, 0.065)
    box("dashboard", (-0.59, 0, 0.96), (0.25, 0.56, 0.28), dark, 0.036)
    box("seat_cushion", (0.36, 0, 1.14), (0.41, 0.48, 0.12), seat, 0.046)
    box("seat_back", (0.55, 0, 1.31), (0.10, 0.46, 0.36), seat, 0.043, -0.12)
    box("steering_column", (-0.39, 0, 1.13), (0.065, 0.065, 0.28), dark, 0.009, 0.38)
    bpy.ops.mesh.primitive_torus_add(
        major_segments=36, minor_segments=12, location=(-0.33, 0, 1.27),
        rotation=(0, 0.51, 0), major_radius=0.145, minor_radius=0.016,
    )
    steering = finish(bpy.context.object, "steering_wheel", dark, 0)
    for face in steering.data.polygons:
        face.use_smooth = True
    box("steering_spoke", (-0.33, 0, 1.27), (0.030, 0.28, 0.023), dark)

    for side, sign in (("left", -1), ("right", 1)):
        for axle, x, radius, width in (
            ("front", -0.79, 0.365, 0.245),
            ("rear", 0.92, 0.275, 0.205),
        ):
            name = f"{axle}_{side}"
            wheel(f"tyre_{name}", (x, sign * 0.51, radius), radius, width, tyre, 0.036)
            outer = 0.51 + width / 2
            wheel(f"rim_{name}", (x, sign * outer, radius), radius * 0.58, 0.035, hub, 0.013)
            wheel(f"hub_{name}", (x, sign * (outer + 0.018), radius), radius * 0.24, 0.029, dark, 0.009)
        box(f"side_step_{side}", (-0.24, sign * 0.51, 0.45), (0.43, 0.15, 0.08), dark)
        box(f"rear_lamp_{side}", (1.375, sign * 0.38, 0.72), (0.035, 0.13, 0.073), red, 0.015)
        box(f"overhead_guard_front_post_{side}", (-0.61, sign * 0.47, 1.48),
            (0.075, 0.075, 1.34), dark, 0.012, 0.10)
        box(f"overhead_guard_rear_post_{side}", (0.76, sign * 0.47, 1.56),
            (0.076, 0.076, 1.21), dark, 0.012, -0.09)
        box(f"overhead_guard_side_rail_{side}", (0.065, sign * 0.47, 2.14),
            (1.46, 0.083, 0.085), dark, 0.016)
        box(f"mast_outer_rail_{side}", (-1.045, sign * 0.36, 1.11),
            (0.15, 0.12, 1.96), dark, 0.015)
        box(f"mast_inner_rail_{side}", (-1.125, sign * 0.25, 1.13),
            (0.095, 0.073, 1.88), steel, 0.009)
        box(f"fork_{side}_heel", (-1.24, sign * 0.34, 0.37),
            (0.104, 0.12, 0.43), steel, 0.012)
        box(f"fork_{side}_blade", (-1.81, sign * 0.34, 0.185),
            (1.24, 0.12, 0.062), steel, 0.011)

    for index, x in enumerate((-0.64, -0.39, -0.14, 0.11, 0.36, 0.61, 0.77)):
        box(f"overhead_guard_crossbar_{index + 1}", (x, 0, 2.14),
            (0.053, 1.01, 0.071), dark, 0.010)
    box("beacon_mount", (0.61, 0.40, 2.194), (0.13, 0.13, 0.048), dark, 0.015)
    box("beacon", (0.61, 0.40, 2.25), (0.11, 0.11, 0.08), amber, 0.024)
    box("mast_top_crossmember", (-1.04, 0, 2.065), (0.16, 0.82, 0.084), dark)
    box("mast_lower_crossmember", (-1.06, 0, 0.36), (0.15, 0.81, 0.10), dark)
    box("fork_carriage_upper", (-1.20, 0, 0.56), (0.105, 0.96, 0.099), dark)
    box("fork_carriage_lower", (-1.20, 0, 0.37), (0.105, 0.96, 0.082), dark)
    for index, y in enumerate((-0.39, -0.19, 0, 0.19, 0.39)):
        box(f"load_backrest_bar_{index + 1}", (-1.19, y, 0.83),
            (0.043, 0.037, 0.53), dark, 0.007)
    box("load_backrest_top", (-1.19, 0, 1.085), (0.052, 0.85, 0.061), dark, 0.009)
    for index, x in enumerate((0.68, 0.77, 0.86, 0.95)):
        box(f"side_vent_{index + 1}", (x, -0.543, 0.91), (0.032, 0.016, 0.13),
            dark, 0.006, -0.24)


def bounds(objects):
    bpy.context.view_layer.update()
    corners = [obj.matrix_world @ Vector(point) for obj in objects for point in obj.bound_box]
    minimum = Vector(tuple(min(point[i] for point in corners) for i in range(3)))
    maximum = Vector(tuple(max(point[i] for point in corners) for i in range(3)))
    return corners, maximum - minimum


def point_at(obj, target):
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(name, position, power, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    point_at(obj, Vector((0, 0, 0.9)))


def render(scene, corners):
    camera = bpy.data.objects.new("Reference camera", bpy.data.cameras.new("Reference camera"))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    camera.location = (-5.65, -7.35, 4.30)
    point_at(camera, Vector((0, 0, 1.0)))
    rotation = camera.rotation_euler.to_quaternion()
    right = rotation @ Vector((1, 0, 0))
    up = rotation @ Vector((0, 1, 0))
    horizontal = [(point - camera.location).dot(right) for point in corners]
    vertical = [(point - camera.location).dot(up) for point in corners]
    camera.location += right * ((min(horizontal) + max(horizontal)) / 2)
    camera.location += up * ((min(vertical) + max(vertical)) / 2)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.18 * max(max(horizontal) - min(horizontal), max(vertical) - min(vertical))
    light("Key", (-4.0, -4.5, 6.0), 1100, 4.0)
    light("Fill", (-1.0, 4.0, 3.8), 750, 4.5)
    light("Rim", (4.0, -0.5, 5.5), 1350, 3.5)
    scene.world = bpy.data.worlds.new("Studio ambient light")
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.24, 0.24, 0.24, 1.0)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(OUTPUT / "forklift.png")
    bpy.ops.render.render(write_still=True)
    print("PNG_READY", scene.render.filepath, flush=True)


def main():
    assert bpy.app.background, "Run in an isolated background Blender process."
    assert bpy.ops.wm.read_factory_settings(use_empty=True) == {"FINISHED"}
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    started = datetime.now(AEST)
    build_start = time.perf_counter()
    model()
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    corners, dimensions = bounds(meshes)
    build_seconds = time.perf_counter() - build_start
    render_start = time.perf_counter()
    render(scene, corners)
    png_ready = datetime.now(AEST)
    render_seconds = time.perf_counter() - render_start
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
        obj.data.calc_loop_triangles()
    path = OUTPUT / "forklift.glb"
    export_start = time.perf_counter()
    assert bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", use_selection=True,
    ) == {"FINISHED"}
    export_seconds = time.perf_counter() - export_start
    report = {
        "start_aest": started.isoformat(timespec="seconds"),
        "png_ready_aest": png_ready.isoformat(timespec="seconds"),
        "glb_ready_aest": datetime.now(AEST).isoformat(timespec="seconds"),
        "build_seconds": round(build_seconds, 3),
        "render_seconds": round(render_seconds, 3),
        "export_seconds": round(export_seconds, 3),
        "length_width_height_m": [round(value, 4) for value in dimensions],
        "mesh_objects": len(meshes),
        "triangles": sum(len(obj.data.loop_triangles) for obj in meshes),
        "png_bytes": (OUTPUT / "forklift.png").stat().st_size,
        "glb_bytes": path.stat().st_size,
    }
    print("CALIBRATION_RESULT", json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
