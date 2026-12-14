"""Refine the reseeded forklift and verify the resulting calibration GLB."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
from time import perf_counter

import bmesh
import bpy
from mathutils import Matrix, Vector


OUTPUT = Path(__file__).resolve().parent
REFERENCE = OUTPUT.parent / "input" / "forklift.glb"
RESEED = OUTPUT.parent / "trellis" / "forklift-texture-512-reseed-20261212052408"
SOURCE = RESEED / "forklift-texture-512-reseed-20261212052408_00001_.glb"
AEST = timezone(timedelta(hours=10), "AEST")
REPLACEMENTS = {"fork_left_blade", "fork_right_blade", "beacon", "beacon_mount"}
GENERATED_PARTS = {"body_textured", "mast_and_backrest_textured", "overhead_guard_roof_textured"}


def now():
    return datetime.now(AEST).isoformat(timespec="milliseconds")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def empty_scene():
    assert bpy.ops.wm.read_factory_settings(use_empty=True) == {"FINISHED"}
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def import_meshes(path):
    original = set(bpy.context.scene.objects)
    assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
    imported = set(bpy.context.scene.objects) - original
    assert imported and all(obj.type == "MESH" for obj in imported)
    return {obj.name: obj for obj in imported}


def bounds(objects):
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ vertex.co for obj in objects for vertex in obj.data.vertices]
    lower = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
    upper = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
    return lower, upper


def aligned_copy(obj, target_lower, target_upper):
    lower, upper = bounds([obj])
    assert upper.x - lower.x > upper.z - lower.z > upper.y - lower.y
    scale = (target_upper.x - target_lower.x) / (upper.x - lower.x)
    translation = Vector((
        target_lower.x - scale * lower.x,
        ((target_lower.y + target_upper.y) - scale * (lower.y + upper.y)) / 2,
        target_lower.z - scale * lower.z,
    ))
    mesh = obj.data.copy()
    # Both assets have forks along -X and Z up in Blender. Bake the imported
    # node transform along with uniform scale and the metric origin.
    mesh.transform(Matrix.Translation(translation) @ Matrix.Scale(scale, 4) @ obj.matrix_world)
    mesh.update()
    return mesh, scale, tuple(translation)


def trim(mesh):
    work = bmesh.new()
    try:
        work.from_mesh(mesh)
        prior_faces = len(work.faces)
        # Slice ahead of the generated fork heels and above the roof rails.
        # The donor blades extend into the retained heels at their roots.
        for point, inward in (((-1.35, 0, 0), (1, 0, 0)), ((0, 0, 2.209), (0, 0, -1))):
            bmesh.ops.bisect_plane(
                work,
                geom=[*work.verts, *work.edges, *work.faces],
                dist=0.000001,
                plane_co=point,
                plane_no=inward,
                clear_inner=True,
            )
        bmesh.ops.triangulate(work, faces=[face for face in work.faces if len(face.verts) > 3])
        work.to_mesh(mesh)
        mesh.update()
        return prior_faces, len(mesh.polygons)
    finally:
        work.free()


def generated_components(mesh):
    uv_map = mesh.uv_layers.active
    assert uv_map is not None
    groups = defaultdict(list)
    position_keys = [tuple(round(axis, 6) for axis in vertex.co) for vertex in mesh.vertices]
    seen = set()
    duplicate_faces = 0
    degenerate_faces = 0
    for face in mesh.polygons:
        key = tuple(sorted(position_keys[index] for index in face.vertices))
        if len(set(key)) < 3 or face.area <= 1e-12:
            degenerate_faces += 1
            continue
        if key in seen:
            duplicate_faces += 1
            continue
        seen.add(key)
        x, y, z = face.center
        if x > -0.84 and z > 1.96:
            name = "overhead_guard_roof_textured"
        elif x < -0.88 and abs(y) < 0.52 and z > 0.64:
            name = "mast_and_backrest_textured"
        else:
            name = "body_textured"
        groups[name].append(face)

    assert set(groups) == GENERATED_PARTS
    parts = []
    for name, faces in groups.items():
        vertices = list(dict.fromkeys(index for face in faces for index in face.vertices))
        remap = {source: target for target, source in enumerate(vertices)}
        data = bpy.data.meshes.new(name)
        data.from_pydata(
            [mesh.vertices[index].co for index in vertices],
            [],
            [tuple(remap[index] for index in face.vertices) for face in faces],
        )
        for material in mesh.materials:
            data.materials.append(material)
        output_uv = data.uv_layers.new(name=uv_map.name)
        normals = []
        for target, source in zip(data.polygons, faces):
            target.material_index = source.material_index
            target.use_smooth = source.use_smooth
            for dest_index, source_index in zip(target.loop_indices, source.loop_indices):
                output_uv.uv[dest_index].vector = uv_map.uv[source_index].vector
                normals.append(mesh.corner_normals[source_index].vector.copy())
        data.normals_split_custom_set(normals)
        data.update()
        part = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(part)
        parts.append(part)
    return parts, duplicate_faces, degenerate_faces


def aim(obj, point):
    obj.rotation_euler = (point - obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, position, power, size, point):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    aim(obj, point)
    return obj


def preview(scene, parts, filename, side):
    started = now()
    start = perf_counter()
    lower, upper = bounds(parts)
    centre = (lower + upper) / 2
    camera = bpy.data.objects.new("Review camera", bpy.data.cameras.new("Review camera"))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    camera.location = centre + Vector((side * -5.65, side * -7.35, 3.30))
    aim(camera, centre)
    orientation = camera.rotation_euler.to_quaternion()
    right = orientation @ Vector((1, 0, 0))
    up = orientation @ Vector((0, 1, 0))
    points = [obj.matrix_world @ v.co - centre for obj in parts for v in obj.data.vertices]
    horizontal = [point.dot(right) for point in points]
    vertical = [point.dot(up) for point in points]
    camera.location += right * ((min(horizontal) + max(horizontal)) / 2)
    camera.location += up * ((min(vertical) + max(vertical)) / 2)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.16 * max(max(horizontal) - min(horizontal), max(vertical) - min(vertical))
    lights = [
        area("Key", (side * -4.0, side * -4.5, 6), 1100, 4, centre),
        area("Fill", (side * -1.0, side * 4, 3.8), 750, 4.5, centre),
        area("Rim", (side * 4.0, side * -0.5, 5.5), 1350, 3.5, centre),
    ]
    scene.render.filepath = str(OUTPUT / filename)
    assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
    for obj in [camera, *lights]:
        bpy.data.objects.remove(obj, do_unlink=True)
    return {"start": started, "end": now(), "seconds": round(perf_counter() - start, 3)}


def mesh_metrics(parts):
    lower, upper = bounds(parts)
    for obj in parts:
        obj.data.calc_loop_triangles()
    return {
        "dimensions_m": list(upper - lower),
        "floor_m": lower.z,
        "objects": len(parts),
        "vertices": sum(len(obj.data.vertices) for obj in parts),
        "triangles": sum(len(obj.data.loop_triangles) for obj in parts),
        "parts": {obj.name: len(obj.data.loop_triangles) for obj in parts},
    }


def main():
    assert bpy.app.background and not bpy.data.filepath
    source_hash, reference_hash = digest(SOURCE), digest(REFERENCE)
    recorded_hash = json.loads((RESEED / "run.json").read_text(encoding="utf-8-sig"))["glb_sha256"]
    assert source_hash == recorded_hash
    scene = empty_scene()
    started = now()
    start = perf_counter()
    reference = import_meshes(REFERENCE)
    target_lower, target_upper = bounds(reference.values())
    generated, = import_meshes(SOURCE).values()
    mesh, scale, translation = aligned_copy(generated, target_lower, target_upper)
    bpy.data.objects.remove(generated, do_unlink=True)
    before_trim, after_trim = trim(mesh)
    parts, duplicates, degenerates = generated_components(mesh)
    bpy.data.meshes.remove(mesh)

    for name, obj in reference.items():
        if name not in REPLACEMENTS:
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        if name.startswith("beacon"):
            # Centre both donor pieces at the removed lens, retaining the
            # reference stack height and seating the mount into the roof.
            obj.location += Vector((-0.015, 0.031, 0.0))
        parts.append(obj)

    model_end = now()
    model_seconds = perf_counter() - start
    model_metrics = mesh_metrics(parts)
    assert model_metrics["objects"] == 7
    assert abs(model_metrics["floor_m"]) < 1e-6
    for axis in range(3):
        assert abs(model_metrics["dimensions_m"][axis] - (target_upper - target_lower)[axis]) < 0.002

    # Export only the finished asset. Cameras and lights exist solely for PNGs.
    path = OUTPUT / "hybrid.glb"
    export_started = now()
    export_start = perf_counter()
    assert bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB") == {"FINISHED"}
    export_end = now()
    export_seconds = perf_counter() - export_start

    scene = empty_scene()
    verify_started = now()
    verify_start = perf_counter()
    reimported = import_meshes(path)
    assert set(reimported) == GENERATED_PARTS | REPLACEMENTS
    imported_metrics = mesh_metrics(list(reimported.values()))
    assert imported_metrics["parts"] == model_metrics["parts"]
    for actual, expected in zip(imported_metrics["dimensions_m"], model_metrics["dimensions_m"]):
        assert math.isclose(actual, expected, abs_tol=1e-5)
    generated_materials = {reimported[name].data.materials[0] for name in GENERATED_PARTS}
    assert len(generated_materials) == 1
    assert all(len(reimported[name].data.uv_layers) == 1 for name in GENERATED_PARTS)
    embedded = [image for image in bpy.data.images if image.packed_file]
    assert len(embedded) == 2 and all(tuple(image.size) == (1024, 1024) for image in embedded)
    for side in ("left", "right"):
        name = f"fork_{side}_blade"
        assert all(math.isclose(value, expected, abs_tol=1e-5)
                   for value, expected in zip(reimported[name].dimensions, (1.24, 0.12, 0.062)))
    verify_end = now()
    verify_seconds = perf_counter() - verify_start

    # Render the reimported asset so the previews check the delivered file.
    scene.world = bpy.data.worlds.new("Studio ambient light")
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.24, 0.24, 0.24, 1)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    front = preview(scene, list(reimported.values()), "hybrid.png", 1)
    rear = preview(scene, list(reimported.values()), "hybrid-back.png", -1)

    assert digest(SOURCE) == source_hash and digest(REFERENCE) == reference_hash
    report = {
        "start": started,
        "end": now(),
        "model_end": model_end,
        "model_seconds": round(model_seconds, 3),
        "export": [export_started, export_end, round(export_seconds, 3)],
        "reimport": [verify_started, verify_end, round(verify_seconds, 3)],
        "front": front,
        "rear": rear,
        "scale": scale,
        "translation_m": translation,
        "faces_before_trim": before_trim,
        "faces_after_trim": after_trim,
        "duplicate_faces_removed": duplicates,
        "degenerate_faces_removed": degenerates,
        "pre_export": model_metrics,
        "reimported": imported_metrics,
        "bytes": {name: (OUTPUT / name).stat().st_size for name in (
            "hybrid.glb", "hybrid.png", "hybrid-back.png",
        )},
        "source_sha256": source_hash,
        "reference_sha256": reference_hash,
    }
    print("HYBRID_RESULT", json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
