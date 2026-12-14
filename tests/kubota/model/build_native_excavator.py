"""Build the native study or reopen, verify and render it in a fresh process."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from math import radians
from pathlib import Path
import runpy
import sys
from time import perf_counter

import bpy
from mathutils import Vector


DIRECTORY = Path(__file__).resolve().parent
NATIVE = DIRECTORY / "Kubota-KX080-4.blend"
HERO = DIRECTORY / "Kubota-KX080-4.png"
SOURCE = runpy.run_path(str(DIRECTORY / "build_excavator.py"))
AEST = timezone(timedelta(hours=10), "AEST")
ORIGINALS = ("build_excavator.py", "excavator.glb", "excavator.png", "excavator-side.png", "notes.md")
CONTROLS = {
    "upper": (2, 8, 0.22, (0.94, 0.57, 0.16), "cab_roof"),
    "boom": (1, 4, 0.17, (0.25, 0.77, 0.95), "arm"),
    "arm": (1, -5, 0.15, (0.35, 0.85, 0.48), "bucket"),
    "bucket": (1, 6, 0.13, (0.90, 0.50, 0.25), "bucket_tooth_3"),
}
GROUPS = {
    "undercarriage": "Undercarriage and blade",
    "upper": "Upper body and cab",
    "boom": "Boom",
    "arm": "Arm",
    "bucket": "Bucket",
}


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def originals():
    return {name: digest(DIRECTORY / name) for name in ORIGINALS}


def collection(name, parent):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


def move_to(obj, group):
    group.objects.link(obj)
    for existing in tuple(obj.users_collection):
        if existing != group:
            existing.objects.unlink(obj)


def organise(scene, objects):
    asset = collection("KX080-4 study", scene.collection)
    controls = collection("Joint controls", asset)
    geometry = collection("Editable geometry", asset)
    markers = collection("Hydraulic pin markers", asset)
    groups = {root: collection(name, geometry) for root, name in GROUPS.items()}

    for obj in objects.values():
        if obj.name in CONTROLS:
            move_to(obj, controls)
        elif obj.type == "EMPTY" and obj.name != "undercarriage":
            move_to(obj, markers)
            obj.hide_set(True)
        else:
            root = obj
            while root.name not in groups:
                root = root.parent
            move_to(obj, groups[root.name])

    for name, (axis, delta, radius, colour, _) in CONTROLS.items():
        obj = objects[name]
        obj.empty_display_type = "SPHERE" if name != "upper" else "CIRCLE"
        obj.empty_display_size = radius
        obj.show_in_front = True
        obj.color = (*colour, 1)
        obj.rotation_mode = "XYZ"
        obj.lock_rotation = tuple(index != axis for index in range(3))
        obj.lock_location = obj.lock_scale = (True, True, True)
        obj["test_delta_degrees"] = delta
        obj.id_properties_ui("test_delta_degrees").update(
            description=f"Illustrative rotation about local {'XYZ'[axis]}, in degrees",
        )

    objects["undercarriage"].empty_display_size = 0.11
    for group in list(scene.collection.children):
        if group != asset and not group.objects and not group.children:
            bpy.data.collections.remove(group)


def frame(camera, points, direction, aspect, margin, lift=0):
    centre = Vector(tuple((min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)))
    camera.location = centre + Vector(direction)
    SOURCE["aim"](camera, centre)
    rotation = camera.rotation_euler.to_quaternion()
    right = rotation @ Vector((1, 0, 0))
    up = rotation @ Vector((0, 1, 0))
    horizontal = [(p - centre).dot(right) for p in points]
    vertical = [(p - centre).dot(up) for p in points]
    camera.location += right * ((min(horizontal) + max(horizontal)) / 2)
    camera.location += up * ((min(vertical) + max(vertical)) / 2 + lift)
    camera.data.ortho_scale = margin * max(
        max(horizontal) - min(horizontal),
        (max(vertical) - min(vertical)) * aspect,
    )
    return centre


def studio(scene, points):
    SOURCE["studio"](scene)
    lights = {obj.name: obj for obj in scene.objects if obj.type == "LIGHT"}
    lights["Key"].data.energy = 1700
    lights["Fill"].data.energy = 1225
    lights["Rear rim"].data.energy = 2100
    lights["Side fill"].data.energy = 580
    hero = scene.camera
    hero.name = hero.data.name = "Hero camera"
    centre = frame(hero, points, (-4.1, -9.1, 3.55), 1600 / 960, 1.16, -0.13)

    side = bpy.data.objects.new("Side inspection camera", bpy.data.cameras.new("Side inspection camera"))
    scene.collection.objects.link(side)
    side.data.type = "ORTHO"
    frame(side, points, (0, -10, 0), 1600 / 960, 1.13)

    floor_mat = SOURCE["material"]("Studio slate backdrop", (0.155, 0.197, 0.238), 0.70)
    floor = SOURCE["mesh"](
        "Studio ground", [(-100, -100, -0.012), (100, -100, -0.012),
                          (100, 100, -0.012), (-100, 100, -0.012)],
        [(0, 1, 2, 3)], floor_mat,
    )
    group = collection("Inspection studio", scene.collection)
    for obj in (hero, side, floor, *lights.values()):
        move_to(obj, group)
        obj.hide_set(True)

    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.12
    scene.cycles.device = "CPU"
    scene.cycles.samples = 80
    scene.cycles.adaptive_threshold = 0.015
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = "//Kubota-KX080-4.png"
    return hero, centre


def setup_viewport(scene, hero, centre):
    bpy.ops.object.select_all(action="DESELECT")
    scene.transform_orientation_slots[0].type = "LOCAL"
    upper = scene.objects["upper"]
    upper.select_set(True)
    bpy.context.view_layer.objects.active = upper
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.region_3d.view_location = centre
            space.region_3d.view_rotation = hero.rotation_euler.to_quaternion()
            space.region_3d.view_distance = 9.2
            space.region_3d.view_perspective = "ORTHO"
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"
            space.overlay.show_floor = False
            space.overlay.show_axis_x = False
            space.overlay.show_axis_y = False
            space.overlay.show_relationship_lines = False
            space.show_gizmo_object_rotate = True


def build():
    preserved = originals()
    scene = SOURCE["reset"]()
    started = now()
    start = perf_counter()
    SOURCE["build"]()
    objects = dict(scene.objects.items())
    points = SOURCE["points_for"]([obj for obj in objects.values() if obj.type == "MESH"])
    organise(scene, objects)
    hero, centre = studio(scene, points)
    setup_viewport(scene, hero, centre)
    scene["model_scope"] = "Original KX080-4-based study in the folded reference pose"
    scene["rotation_controls"] = "Select upper (local Z), boom, arm or bucket (local Y) in Joint controls"
    scene["hydraulics"] = "Static folded-pose cylinder meshes. Pin markers are available for re-linking."
    help_text = bpy.data.texts.new("Start here - KX080-4")
    help_text.write(
        "KX080-4 teaching study\n\n"
        "Select an empty in Joint controls and rotate its unlocked axis.\n"
        "Example local Blender angles: upper Z +8, boom Y +4, arm Y -5, bucket Y +6 degrees.\n"
        "Alt-R resets a selected pivot to the folded reference pose.\n"
        "The backdrop, lights and cameras are hidden in the viewport but still render.\n"
        "Hydraulics are posed static geometry. See native-notes.md for details.\n"
    )
    bpy.context.preferences.filepaths.save_version = 0
    save_start = now()
    assert bpy.ops.wm.save_as_mainfile(filepath=str(NATIVE), compress=True) == {"FINISHED"}
    assert originals() == preserved
    print("NATIVE_BUILD", json.dumps({
        "start": started, "save_start": save_start, "save_end": now(),
        "seconds": round(perf_counter() - start, 3), "bytes": NATIVE.stat().st_size,
        "original_sha256": preserved, "native_sha256": digest(NATIVE),
    }), flush=True)


def verify_controls(objects):
    positions = SOURCE["PIVOTS"]
    hierarchy = SOURCE["PARENTS"]
    blade = objects["dozer_blade"].matrix_world.copy()
    tracks = objects["rubber_track_left"].matrix_world.copy()
    travel_mm = {}
    for name, (axis, delta, _, _, witness) in CONTROLS.items():
        obj = objects[name]
        child = objects[witness]
        assert obj.type == "EMPTY" and obj.parent == objects.get(hierarchy[name])
        assert obj.lock_location[:] == (True, True, True) and obj.lock_scale[:] == (True, True, True)
        assert obj.lock_rotation[:] == tuple(index != axis for index in range(3))
        assert (obj.matrix_world.translation - positions[name]).length < 1e-5
        assert obj.rotation_mode == "XYZ" and obj.rotation_euler.to_quaternion().angle < 1e-6
        offset = child.data.vertices[0].co if child.type == "MESH" else Vector((0, 0, 0))
        baseline = child.matrix_world @ offset
        obj.rotation_euler[axis] = radians(delta)
        bpy.context.view_layer.update()
        assert (obj.matrix_world.translation - positions[name]).length < 1e-5
        travel_mm[name] = round(((child.matrix_world @ offset) - baseline).length * 1000, 2)
        assert travel_mm[name] > 25
        assert objects["dozer_blade"].matrix_world == blade
        assert objects["rubber_track_left"].matrix_world == tracks
        obj.rotation_euler[axis] = 0
        bpy.context.view_layer.update()
        assert ((child.matrix_world @ offset) - baseline).length < 1e-5
    return travel_mm


def verify_render():
    preserved = originals()
    native_hash = digest(NATIVE)
    started, start = now(), perf_counter()
    assert bpy.ops.wm.open_mainfile(filepath=str(NATIVE), load_ui=True) == {"FINISHED"}
    opened = now()
    scene = bpy.context.scene
    assert Path(bpy.data.filepath) == NATIVE
    assert scene.camera.name == "Hero camera" and scene.camera.data.type == "ORTHO"
    assert scene.transform_orientation_slots[0].type == "LOCAL"
    assert bpy.data.objects["Side inspection camera"].data.type == "ORTHO"
    assert scene.render.engine == "CYCLES" and scene.cycles.device == "CPU"
    assert scene.cycles.samples == 80
    asset = bpy.data.collections["KX080-4 study"]
    objects = {obj.name: obj for obj in asset.all_objects}
    assert {obj.name for obj in bpy.data.collections["Joint controls"].objects} == set(CONTROLS)
    assert set(GROUPS.values()) == {group.name for group in bpy.data.collections["Editable geometry"].children}
    assert set(asset.children.keys()) == {"Joint controls", "Editable geometry", "Hydraulic pin markers"}
    assert {obj.type for obj in objects.values()} == {"MESH", "EMPTY"}
    assert len([obj for obj in objects.values() if obj.type == "MESH"]) == 145
    materials = {mat for obj in objects.values() if obj.type == "MESH" for mat in obj.data.materials}
    assert len(materials) == 15 and all(mat.node_tree is not None for mat in materials)
    measured = SOURCE["dimensions"](objects)
    for key, target in {"width": 2.2, "cab_height": 2.54, "arm_pin_distance": 2.1, "folded_length": 6.45}.items():
        assert abs(measured[key] - target) < 0.001
    bpy.context.view_layer.update()
    travels = verify_controls(objects)
    view = next(space for screen in bpy.data.screens if screen.name == "Layout"
                for area in screen.areas for space in [area.spaces.active] if space.type == "VIEW_3D")
    assert view.region_3d.view_perspective == "ORTHO" and view.shading.color_type == "MATERIAL"
    assert scene.render.resolution_x == 1600 and scene.render.resolution_y == 960
    verified = now()
    scene.render.filepath = str(HERO)
    assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
    assert originals() == preserved and digest(NATIVE) == native_hash
    print("NATIVE_VERIFY", json.dumps({
        "start": started, "opened": opened, "verified_and_render_start": verified,
        "render_end": now(), "seconds": round(perf_counter() - start, 3),
        "dimensions_m": measured, "witness_travel_mm": travels, "hero_bytes": HERO.stat().st_size,
        "original_sha256": preserved, "native_sha256": native_hash,
    }), flush=True)


if __name__ == "__main__":
    assert bpy.app.background and not bpy.data.filepath
    mode, = sys.argv[sys.argv.index("--") + 1:]
    {"build": build, "verify-render": verify_render}[mode]()
