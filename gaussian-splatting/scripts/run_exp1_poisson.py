#!/usr/bin/env python3
"""
Experiment 1: Screened Poisson Watertight Surface Reconstruction + OpenMVS Re-Texturing.

Reuses the existing COLMAP/OpenMVS dense point cloud (read-only) from runs/cup_01/photogrammetry_raw/dense/,
runs COLMAP Screened Poisson reconstruction tuned to close glossy blank ceramic holes smoothly without
ballooning, removes tiny disconnected floater islands, re-projects 2048 px textures via OpenMVS TextureMesh
(with seam-leveling disabled to avoid the v2.4.0 black-patch bug), and exports cup_poisson.glb.
"""

from __future__ import annotations

import json
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh


ROOT = Path(__file__).resolve().parent
COLMAP_BIN = ROOT / "tools" / "colmap" / "bin" / "colmap.exe"
OPENMVS_DIR = ROOT / "tools" / "openmvs" / "vc17" / "x64" / "Release"


def run_step(name: str, cmd: list, cwd: Path, log_file: Path) -> float:
    print(f"\n=== [{name}] ===")
    print("CMD:", " ".join(str(c) for c in cmd))
    t0 = time.perf_counter()
    with log_file.open("w", encoding="utf-8", errors="replace") as lf:
        proc = subprocess.run([str(c) for c in cmd], cwd=str(cwd), stdout=lf, stderr=subprocess.STDOUT)
    elapsed = round(time.perf_counter() - t0, 2)
    print(f"[{name}] exit={proc.returncode} elapsed={elapsed}s")
    if proc.returncode != 0:
        tail = log_file.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
        raise RuntimeError(f"Stage '{name}' failed (code {proc.returncode}):\n" + "\n".join(tail))
    return elapsed


def strip_openmvs_ply_to_standard(src_ply: Path, dst_ply: Path) -> tuple[int, float]:
    """
    Parse OpenMVS binary_little_endian PLY (x,y,z,r,g,b,nx,ny,nz + view_indices + view_weights lists)
    and write a clean standard binary PLY (x,y,z,nx,ny,nz,red,green,blue) for COLMAP poisson_mesher.
    """
    t0 = time.perf_counter()
    with src_ply.open("rb") as f:
        header_lines = []
        num_verts = 0
        while True:
            line = f.readline()
            if not line:
                raise RuntimeError("Unexpected EOF in PLY header")
            s = line.decode("ascii", errors="replace").strip()
            header_lines.append(s)
            if s.startswith("element vertex "):
                num_verts = int(s.split()[-1])
            if s == "end_header":
                break

        raw = f.read()

    # Fixed prefix per vertex: 3 floats (12B) + 3 uint8 (3B) + 3 floats (12B) = 27 bytes
    # Followed by: uint8 count1 + count1 * uint32, uint8 count2 + count2 * float32
    out_arr = np.empty(
        num_verts,
        dtype=[
            ("x", "<f4"),
            ("y", "<f4"),
            ("z", "<f4"),
            ("nx", "<f4"),
            ("ny", "<f4"),
            ("nz", "<f4"),
            ("red", "u1"),
            ("green", "u1"),
            ("blue", "u1"),
        ],
    )

    mv = memoryview(raw)
    offset = 0
    unpack_prefix = struct.Struct("<fffBBBfff").unpack_from
    for i in range(num_verts):
        x, y, z, r, g, b, nx, ny, nz = unpack_prefix(mv, offset)
        offset += 27
        c1 = mv[offset]
        offset += 1 + c1 * 4
        c2 = mv[offset]
        offset += 1 + c2 * 4
        out_arr[i] = (x, y, z, nx, ny, nz, r, g, b)

    header = (
        "ply\n"
        "format binary_little_endian 1.0\n"
        f"element vertex {num_verts}\n"
        "property float x\n"
        "property float y\n"
        "property float z\n"
        "property float nx\n"
        "property float ny\n"
        "property float nz\n"
        "property uchar red\n"
        "property uchar green\n"
        "property uchar blue\n"
        "end_header\n"
    ).encode("ascii")

    with dst_ply.open("wb") as out:
        out.write(header)
        out.write(out_arr.tobytes())

    return num_verts, round(time.perf_counter() - t0, 2)


def clean_poisson_floaters(in_ply: Path, out_ply: Path, min_component_ratio: float = 0.02) -> dict:
    """Remove tiny disconnected floater islands while keeping main surface(s)."""
    t0 = time.perf_counter()
    mesh = trimesh.load(str(in_ply), force="mesh")
    orig_v, orig_f = len(mesh.vertices), len(mesh.faces)
    orig_watertight = bool(mesh.is_watertight)

    comps = mesh.split(only_watertight=False)
    total_faces = sum(len(c.faces) for c in comps)
    kept = [c for c in comps if len(c.faces) >= max(500, int(total_faces * min_component_ratio))]
    if not kept:
        kept = [max(comps, key=lambda c: len(c.faces))]

    cleaned = trimesh.util.concatenate(kept) if len(kept) > 1 else kept[0]
    cleaned.export(str(out_ply))

    # Count boundary edges (edges shared by only 1 face -> indicates open holes/boundary)
    edges_sorted = np.sort(cleaned.edges_sorted, axis=1)
    _, counts = np.unique(edges_sorted, axis=0, return_counts=True)
    boundary_edges = int(np.sum(counts == 1))

    return {
        "orig_vertices": orig_v,
        "orig_triangles": orig_f,
        "orig_watertight": orig_watertight,
        "orig_components": len(comps),
        "kept_components": len(kept),
        "cleaned_vertices": len(cleaned.vertices),
        "cleaned_triangles": len(cleaned.faces),
        "cleaned_watertight": bool(cleaned.is_watertight),
        "boundary_edges": boundary_edges,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def main() -> int:
    run_dir = ROOT / "runs" / "cup_01"
    dense_dir = run_dir / "photogrammetry_raw" / "dense"
    exp_dir = run_dir / "exp1_poisson"
    logs_dir = exp_dir / "logs"
    out_dir = run_dir / "output"

    for d in (exp_dir, logs_dir, out_dir):
        d.mkdir(parents=True, exist_ok=True)

    t_total_start = time.perf_counter()
    timings: dict[str, float] = {}

    # 1. Strip OpenMVS view lists into clean standard binary PLY for COLMAP poisson_mesher
    src_ply = dense_dir / "scene_dense.ply"
    clean_ply = exp_dir / "dense_points_std.ply"
    print(f"Converting {src_ply.name} -> {clean_ply.name} ...")
    num_pts, timings["ply_convert"] = strip_openmvs_ply_to_standard(src_ply, clean_ply)
    print(f"Converted {num_pts:,} oriented points in {timings['ply_convert']}s")

    # 2. COLMAP Screened Poisson Reconstruction
    # depth=10 gives smooth surfaces that bridge glossy white ceramic holes without lumpy rim noise;
    # trim=5 keeps blank ceramic sides closed while trimming far-out ballooning shell.
    poisson_raw_ply = exp_dir / "cup_poisson_raw.ply"
    timings["colmap_poisson_mesher"] = run_step(
        "COLMAP Screened Poisson (depth=10, trim=5, point_weight=1)",
        [
            COLMAP_BIN,
            "poisson_mesher",
            "--input_path",
            clean_ply,
            "--output_path",
            poisson_raw_ply,
            "--PoissonMeshing.depth",
            "10",
            "--PoissonMeshing.trim",
            "5",
            "--PoissonMeshing.point_weight",
            "1",
            "--PoissonMeshing.num_threads",
            "-1",
        ],
        cwd=exp_dir,
        log_file=logs_dir / "01_colmap_poisson.log",
    )

    # 3. Clean tiny disconnected floater islands
    poisson_clean_ply = exp_dir / "cup_poisson_clean.ply"
    mesh_stats = clean_poisson_floaters(poisson_raw_ply, poisson_clean_ply)
    timings["floater_cleanup"] = mesh_stats["elapsed_s"]
    print("Poisson mesh stats:", json.dumps(mesh_stats, indent=2))

    # 4. Re-project textures with OpenMVS TextureMesh (seam leveling off to avoid v2.4.0 black-patch bug)
    raw_obj = exp_dir / "cup_poisson.obj"
    timings["openmvs_texture_mesh"] = run_step(
        "OpenMVS TextureMesh (OBJ, 2048px, seam-leveling=0)",
        [
            OPENMVS_DIR / "TextureMesh.exe",
            "-w",
            dense_dir,
            "-i",
            "scene_dense.mvs",
            "-m",
            poisson_clean_ply,
            "-o",
            raw_obj,
            "--export-type",
            "obj",
            "--resolution-level",
            "0",
            "--max-texture-size",
            "2048",
            "--global-seam-leveling",
            "0",
            "--local-seam-leveling",
            "0",
        ],
        cwd=exp_dir,
        log_file=logs_dir / "02_openmvs_texture.log",
    )

    # 5. Export GLB to runs/cup_01/output/cup_poisson.glb (< 15 MB, <= 2048 px textures)
    t_glb = time.perf_counter()
    scene = trimesh.load(str(raw_obj), force="scene")
    total_v, total_f = 0, 0
    tex_dims = []
    for geom in scene.geometry.values():
        if isinstance(geom, trimesh.Trimesh):
            total_v += len(geom.vertices)
            total_f += len(geom.faces)
            mat = getattr(geom.visual, "material", None)
            if mat is not None and getattr(mat, "image", None) is not None:
                img: Image.Image = mat.image
                if max(img.size) > 2048:
                    img = img.copy()
                    img.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
                    mat.image = img
                tex_dims.append(list(mat.image.size))

    glb_path = out_dir / "cup_poisson.glb"
    glb_bytes = scene.export(file_type="glb")
    glb_path.write_bytes(glb_bytes)
    size_mb = round(len(glb_bytes) / (1024 * 1024), 3)
    timings["glb_export"] = round(time.perf_counter() - t_glb, 2)
    timings["exp1_total"] = round(time.perf_counter() - t_total_start, 2)

    report = {
        "experiment": "Experiment 1 — Screened Poisson Reconstruction + OpenMVS Re-Texture",
        "parameters": {
            "source_dense_cloud": str(src_ply),
            "point_count": num_pts,
            "poisson_depth": 10,
            "poisson_trim": 5,
            "poisson_point_weight": 1,
            "texture_max_size_px": 2048,
            "global_seam_leveling": 0,
            "local_seam_leveling": 0,
        },
        "mesh_stats": mesh_stats,
        "outputs": {
            "raw_poisson_ply": str(poisson_raw_ply),
            "raw_obj": str(raw_obj),
            "final_glb": str(glb_path),
            "glb_size_mb": size_mb,
            "glb_vertices": total_v,
            "glb_triangles": total_f,
            "texture_dimensions_px": tex_dims,
        },
        "timings_s": timings,
    }
    report_path = exp_dir / "exp1_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== EXPERIMENT 1 COMPLETE ===")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
