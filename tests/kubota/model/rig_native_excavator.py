"""Create a native hydraulic rig, then verify and render it after reopening."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from math import radians
from pathlib import Path
import sys
from time import perf_counter

import bpy
from mathutils import Matrix, Vector


FOLDER = Path(__file__).resolve().parent
SOURCE = FOLDER / "Kubota-KX080-4.blend"
RIGGED = FOLDER / "Kubota-KX080-4-rigged.blend"
PREVIEW = FOLDER / "Kubota-KX080-4-rigged.png"
AEST = timezone(timedelta(hours=10), "AEST")
ORIGINALS = (
    "Kubota-KX080-4.blend", "Kubota-KX080-4.png", "native-notes.md",
    "build_native_excavator.py", "build_excavator.py", "excavator.glb",
    "excavator.png", "excavator-side.png", "notes.md",
)
CYLINDERS = ("boom", "arm", "bucket")
POSE = {"upper": (2, 8), "boom": (1, 4), "arm": (1, -5), "bucket": (1, 6)}
GAP_LIMIT_MM = 0.10


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def original_hashes():
    return {name: digest(FOLDER / name) for name in ORIGINALS}


def open_project(path):
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True, use_scripts=False) == {"FINISHED"}
    assert Path(bpy.data.filepath) == path
    bpy.context.view_layer.update()
    return bpy.context.scene


def on_parent(obj, parent, world):
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = parent.matrix_world.inverted() @ world


def pin_frame(group, name, parent, origin_pin, aim_pin, start, direction, track_axis):
    rotation = direction.to_track_quat("Z", "Y").to_matrix().to_4x4()
    desired = Matrix.Translation(start) @ rotation
    obj = bpy.data.objects.new(name, None)
    group.objects.link(obj)
    obj.empty_display_type = "ARROWS"
    obj.empty_display_size = 0.06
    on_parent(obj, parent, desired)

    follow = obj.constraints.new("COPY_LOCATION")
    follow.name = "Follow pin centre"
    follow.target = origin_pin
    follow.target_space = follow.owner_space = "WORLD"
    aim = obj.constraints.new("DAMPED_TRACK")
    aim.name = "Aim along the cylinder"
    aim.target = aim_pin
    aim.track_axis = track_axis
    obj.hide_set(True)
    return obj


def endpoints(obj):
    low = min(vertex.co.z for vertex in obj.data.vertices)
    high = max(vertex.co.z for vertex in obj.data.vertices)
    return (obj.matrix_world @ Vector((0, 0, low)), obj.matrix_world @ Vector((0, 0, high)))


def mounting_ears(scene, stem, pin, mate_point, transverse_offset, material_name):
    """Bridge two exposed rod clevises to their existing moving weldments."""
    group = bpy.data.collections["Arm" if stem == "arm" else "Bucket"]
    mat = bpy.data.materials[material_name]
    pin_world = pin.matrix_world.translation.copy()
    for hand, side in (("left", -1), ("right", 1)):
        offset = Vector((0, side * transverse_offset, 0))
        start, end = pin_world + offset, Vector(mate_point) + offset
        axis = end - start
        bpy.ops.mesh.primitive_cube_add(size=1, location=(start + end) / 2)
        ear = bpy.context.object
        ear.name = ear.data.name = f"{stem}_rod_pin_mount_{hand}"
        ear.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
        ear.data.transform(Matrix.Diagonal((0.084, 0.028, axis.length + 0.054, 1)))
        ear.data.materials.append(mat)
        bevel = ear.modifiers.new("Rounded mounting plate", "BEVEL")
        bevel.width = 0.012
        bevel.segments = 3
        bpy.ops.object.modifier_apply(modifier=bevel.name)
        bpy.context.view_layer.update()
        on_parent(ear, pin.parent, ear.matrix_world.copy())
        group.objects.link(ear)
        for old in tuple(ear.users_collection):
            if old != group:
                old.objects.unlink(ear)
        ear.select_set(False)
    bpy.context.view_layer.update()


def fit_cylinder(scene, group, name):
    prefix = f"{name}_cylinder"
    base_pin, rod_pin = (scene.objects[f"{prefix}_{end}_pin"] for end in ("base", "rod"))
    barrel, gland, rod, clevis = (scene.objects[f"{prefix}_{part}"] for part in ("barrel", "gland", "rod", "clevis"))
    parent = base_pin.parent
    base, end = base_pin.matrix_world.translation.copy(), rod_pin.matrix_world.translation.copy()
    direction = end - base
    poses = {obj: obj.matrix_world.copy() for obj in (barrel, gland, rod, clevis)}

    # Lengthen only the hidden end of the shaft, about its fixed distal tip.
    # The rod passes through the unchanged gland instead of opening a gap
    # as the pins move farther apart.
    low = min(vertex.co.z for vertex in rod.data.vertices)
    high = max(vertex.co.z for vertex in rod.data.vertices)
    factor = 1 + 0.18 * direction.length / (high - low)
    tip = Vector((0, 0, high))
    poses[rod] = poses[rod] @ Matrix.Translation(tip) @ Matrix.Diagonal((1, 1, factor, 1)) @ Matrix.Translation(-tip)

    fixed = pin_frame(group, f"{prefix}_barrel_frame", parent, base_pin, rod_pin, base, direction, "TRACK_Z")
    moving = pin_frame(group, f"{prefix}_rod_frame", parent, rod_pin, base_pin, end, direction, "TRACK_NEGATIVE_Z")
    bpy.context.view_layer.update()
    for frame, parts in ((fixed, (barrel, gland)), (moving, (rod, clevis))):
        for obj in parts:
            on_parent(obj, frame, poses[obj])
    bpy.context.view_layer.update()


def set_pose(scene, angles):
    for name, (axis, delta) in POSE.items():
        obj = scene.objects[name]
        obj.rotation_euler[axis] = radians(delta * angles.get(name, 0))
    bpy.context.view_layer.update()


def measure(scene):
    objects = bpy.data.collections["KX080-4 study"].all_objects
    points = [obj.matrix_world @ vertex.co for obj in objects if obj.type == "MESH"
              for vertex in obj.data.vertices]
    lower = [min(point[axis] for point in points) for axis in range(3)]
    upper = [max(point[axis] for point in points) for axis in range(3)]
    roof = scene.objects["cab_roof"]
    cab_top = max((roof.matrix_world @ vertex.co).z for vertex in roof.data.vertices)
    arm = scene.objects["arm"].matrix_world.translation
    bucket = scene.objects["bucket"].matrix_world.translation
    return {
        "width": upper[1] - lower[1], "cab_height": cab_top - lower[2],
        "arm_pin_distance": (bucket - arm).length, "folded_length": upper[0] - lower[0],
    }


def check_pins(scene):
    result = {}
    for name in CYLINDERS:
        prefix = f"{name}_cylinder"
        base = scene.objects[f"{prefix}_base_pin"].matrix_world.translation
        rod_pin = scene.objects[f"{prefix}_rod_pin"].matrix_world.translation
        rod = scene.objects[f"{prefix}_rod"]
        base_end, barrel_tip = endpoints(scene.objects[f"{prefix}_barrel"])
        _, gland_tip = endpoints(scene.objects[f"{prefix}_gland"])
        rod_inside, rod_end = endpoints(rod)
        direction = (rod_pin - base).normalized()
        gaps = {
            "base_mm": (base_end - base).length * 1000,
            "rod_mm": (rod_end - rod_pin).length * 1000,
            "clevis_mm": (scene.objects[f"{prefix}_clevis"].matrix_world.translation - rod_pin).length * 1000,
        }
        assert max(gaps.values()) < GAP_LIMIT_MM, (name, gaps)
        assert (gland_tip - barrel_tip).dot(direction) > 0
        insertion = (gland_tip - rod_inside).dot(direction) * 1000
        assert insertion > 10 and (rod_inside - base).dot(direction) > 0, (name, insertion)
        result[name] = {key: round(value, 6) for key, value in gaps.items()}
        result[name]["shaft_insertion_mm"] = round(insertion, 3)
    return result


def no_script_dependencies(scene):
    assert not bpy.data.libraries
    assert all(not text.use_module for text in bpy.data.texts)
    assert all(not obj.animation_data or not obj.animation_data.drivers for obj in scene.objects)


def build():
    hashes = original_hashes()
    started, timer = now(), perf_counter()
    scene = open_project(SOURCE)
    before = measure(scene)
    asset = bpy.data.collections["KX080-4 study"]
    group = bpy.data.collections.new("Hydraulic constraints")
    asset.children.link(group)
    for name in CYLINDERS:
        fit_cylinder(scene, group, name)
    mounting_ears(scene, "arm", scene.objects["arm_cylinder_rod_pin"], (-4.500, 0.328, 0.949),
                  0.063, "Warm orange painted panels")
    mounting_ears(scene, "bucket", scene.objects["bucket_cylinder_rod_pin"], (-2.972, 0.328, 0.473),
                  0.054, "Graphite cast iron")

    assert before == measure(scene)
    check_pins(scene)
    no_script_dependencies(scene)
    scene["hydraulics"] = "Three telescoping cylinders follow their pins using native constraints."
    text = bpy.data.texts["Start here - KX080-4"]
    text.clear()
    text.write(
        "KX080-4 teaching study with constrained hydraulics\n\n"
        "Select an empty in Joint controls and rotate its unlocked local axis.\n"
        "Example angles: upper Z +8, boom Y +4, arm Y -5, bucket Y +6 degrees.\n"
        "Alt-R resets a selected pivot to the folded reference pose.\n"
        "The boom, arm and bucket cylinders telescope as their pin distances change.\n"
        "Hoses, bucket links and the fixed blade cylinder remain illustrative.\n"
        "See rigged-notes.md for the tested poses and limits.\n"
    )
    for obj in scene.objects:
        obj.select_set(obj.name == "upper")
    bpy.context.view_layer.objects.active = scene.objects["upper"]
    scene.render.filepath = "//Kubota-KX080-4-rigged.png"
    bpy.context.preferences.filepaths.save_version = 0
    save_started = now()
    assert bpy.ops.wm.save_as_mainfile(filepath=str(RIGGED), compress=True) == {"FINISHED"}
    assert original_hashes() == hashes
    print("RIG_BUILD", json.dumps({
        "start": started, "save_start": save_started, "end": now(),
        "total_seconds": round(perf_counter() - timer, 3),
        "original_native_sha256": hashes[SOURCE.name], "original_hero_sha256": hashes["Kubota-KX080-4.png"],
        "rigged_sha256": digest(RIGGED), "blend_bytes": RIGGED.stat().st_size,
    }), flush=True)


def verify_render():
    hashes = original_hashes()
    saved_hash = digest(RIGGED)
    started, timer = now(), perf_counter()
    scene = open_project(RIGGED)
    opened = now()
    assert scene.cycles.device == "CPU"
    no_script_dependencies(scene)
    group = bpy.data.collections["Hydraulic constraints"]
    assert len(group.objects) == 6
    for name in CYLINDERS:
        prefix = f"{name}_cylinder"
        for label, origin, target, track_axis in (
            ("barrel", "base", "rod", "TRACK_Z"), ("rod", "rod", "base", "TRACK_NEGATIVE_Z"),
        ):
            frame = group.objects[f"{prefix}_{label}_frame"]
            follow, aim = frame.constraints
            assert follow.type == "COPY_LOCATION" and follow.target.name == f"{prefix}_{origin}_pin"
            assert aim.type == "DAMPED_TRACK" and aim.target.name == f"{prefix}_{target}_pin" and aim.track_axis == track_axis
    measured = measure(scene)
    for name, target in {"width": 2.2, "cab_height": 2.54, "arm_pin_distance": 2.1, "folded_length": 6.45}.items():
        assert abs(measured[name] - target) < 0.001

    tests = {"rest": {}}
    tests.update({name: {name: 1} for name in POSE})
    tests["combined"] = dict.fromkeys(POSE, 1)
    tests["reverse_combined"] = dict.fromkeys(POSE, -1)
    results = {}
    rest_pins = {name: scene.objects[f"{name}_cylinder_rod_pin"].matrix_world.translation.copy() for name in CYLINDERS}
    for name, angles in tests.items():
        set_pose(scene, angles)
        results[name] = check_pins(scene)
    set_pose(scene, tests["combined"])
    for name, original in rest_pins.items():
        assert (scene.objects[f"{name}_cylinder_rod_pin"].matrix_world.translation - original).length > 0.025

    verified = now()
    scene.render.filepath = str(PREVIEW)
    assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
    assert original_hashes() == hashes and digest(RIGGED) == saved_hash
    print("RIG_VERIFY", json.dumps({
        "start": started, "opened": opened, "render_start": verified,
        "end": now(), "total_seconds": round(perf_counter() - timer, 3),
        "rest_dimensions_m": measured, "pin_tests": results, "preview_bytes": PREVIEW.stat().st_size,
    }), flush=True)


if __name__ == "__main__":
    assert bpy.app.background and not bpy.data.filepath
    mode, = sys.argv[sys.argv.index("--") + 1:]
    {"build": build, "verify-render": verify_render}[mode]()
