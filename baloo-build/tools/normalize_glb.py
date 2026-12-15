"""Headless Blender normaliser for Baloo Build 3D .glb assets.

Usage (run via Sol | Blender or headless Blender CLI):
    blender -b --factory-startup -P baloo-build/tools/normalize_glb.py -- ^
        --in raw_scan.obj --out clean_asset.glb --max-tris 60000

Performs:
1. Imports .glb / .gltf / .obj / .fbx cleanly.
2. Joins mesh objects, strips tiny disconnected photogrammetry debris islands (< 1% of largest component).
3. Applies transforms, converts to metric right-handed Y-up on glTF export, centres X=0, Z=0, rests minZ (Blender up) on 0 -> minY=0 in glTF.
4. Recalculates consistent outward normals and sets use_backface_culling = True (doubleSided: false) for reliable Three.js Raycaster pinning & back-face occlusion.
5. Decimates to target triangle ceiling (default 60,000 tris) while preserving UVs.
6. Exports uncompressed .glb (zero WASM Draco dependency for strict Totara LMS CSP) and prints JSON QA stats.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Normalise a 3D scan or model into a Baloo Build-ready .glb.")
    p.add_argument("--in", dest="inp", required=True, help="Input .glb, .gltf, .obj, or .fbx path")
    p.add_argument("--out", dest="out", required=True, help="Output normalised .glb path")
    p.add_argument("--max-tris", type=int, default=60000, help="Target triangle ceiling (default: 60000)")
    p.add_argument("--max-tex-size", type=int, default=2048, help="Downscale embedded textures above this pixel size (0 = keep original; default: 2048)")
    p.add_argument("--double-sided", action="store_true", help="Keep materials double-sided (useful for non-watertight shells)")
    p.add_argument("--scale", type=float, default=1.0, help="Optional uniform metric scale multiplier")
    p.add_argument("--strip-debris-ratio", type=float, default=0.01, help="Drop disconnected islands smaller than this fraction of largest island")
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_model(path: Path):
    ext = path.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    else:
        raise ValueError(f"Unsupported input format: {ext}")


def strip_small_islands(mesh_obj, min_ratio: float):
    if min_ratio <= 0:
        return
    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)
    bm.faces.ensure_lookup_table()
    visited = set()
    islands = []
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]
        comp = []
        visited.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for edge in cur.edges:
                for linked in edge.link_faces:
                    if linked.index not in visited:
                        visited.add(linked.index)
                        stack.append(linked)
        islands.append(comp)
    if len(islands) <= 1:
        bm.free()
        return
    largest = max(len(c) for c in islands)
    cutoff = max(4, int(largest * min_ratio))
    to_delete = [f for c in islands if len(c) < cutoff for f in c]
    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="FACES")
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
    bm.free()


def recalc_outward_normals(mesh_obj):
    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh_obj.data)
    mesh_obj.data.update()
    bm.free()


def count_tris(mesh_obj) -> int:
    mesh_obj.data.calc_loop_triangles()
    return len(mesh_obj.data.loop_triangles)


def main():
    args = parse_args()
    inp = Path(args.inp).resolve()
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    clear_scene()
    import_model(inp)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("No mesh objects found in input file.")

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = "BalooInspectionObject"

    if abs(args.scale - 1.0) > 1e-6:
        obj.scale = (obj.scale.x * args.scale, obj.scale.y * args.scale, obj.scale.z * args.scale)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    strip_small_islands(obj, args.strip_debris_ratio)
    recalc_outward_normals(obj)

    # Centre X/Y and rest minZ on 0 (Blender Z-up exports as glTF Y-up minY=0)
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    xs = [v.x for v in verts]
    ys = [v.y for v in verts]
    zs = [v.z for v in verts]
    cx = (min(xs) + max(xs)) * 0.5
    cy = (min(ys) + max(ys)) * 0.5
    min_z = min(zs)
    obj.location = Vector((-cx, -cy, -min_z))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Decimate if above triangle ceiling
    tris_before = count_tris(obj)
    if tris_before > args.max_tris:
        ratio = max(0.02, args.max_tris / float(tris_before))
        mod = obj.modifiers.new(name="BalooDecimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=mod.name)
        recalc_outward_normals(obj)

    # Enforce backface culling unless --double-sided is requested
    for mat in obj.data.materials:
        if mat:
            mat.use_backface_culling = not args.double_sided

    # Downscale oversized 4K/8K scanner textures to stay within <15 MB Totara SCORM budget
    resized_textures = 0
    if args.max_tex_size and args.max_tex_size > 0:
        for img in bpy.data.images:
            w, h = img.size[0], img.size[1]
            longest = max(w, h)
            if longest > args.max_tex_size and w > 0 and h > 0:
                s = args.max_tex_size / float(longest)
                img.scale(max(1, int(round(w * s))), max(1, int(round(h * s))))
                img.pack()
                resized_textures += 1

    tris_after = count_tris(obj)

    # Export uncompressed .glb (zero WASM Draco required in Totara LMS; JPEG textures when --max-tex-size > 0)
    export_kwargs = dict(
        filepath=str(out),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_draco_mesh_compression_enable=False,
    )
    if args.max_tex_size and args.max_tex_size > 0:
        export_kwargs["export_image_format"] = "JPEG"
        export_kwargs["export_image_quality"] = 85
    bpy.ops.export_scene.gltf(**export_kwargs)

    verts_final = [v.co for v in obj.data.vertices]
    dims = [
        round(max(v.x for v in verts_final) - min(v.x for v in verts_final), 4),
        round(max(v.z for v in verts_final) - min(v.z for v in verts_final), 4),  # glTF Y height
        round(max(v.y for v in verts_final) - min(v.y for v in verts_final), 4),
    ]
    summary = {
        "input": str(inp),
        "output": str(out),
        "bytes": out.stat().st_size,
        "trisBefore": tris_before,
        "trisAfter": tris_after,
        "dimensionsMetresXYZ": dims,
        "groundedMinY": 0.0,
        "backfaceCulling": not args.double_sided,
        "maxTexSize": args.max_tex_size,
        "resizedTextures": resized_textures,
        "dracoCompressed": False,
    }
    print("BALOO_NORMALIZE_JSON:" + json.dumps(summary))


if __name__ == "__main__":
    main()
