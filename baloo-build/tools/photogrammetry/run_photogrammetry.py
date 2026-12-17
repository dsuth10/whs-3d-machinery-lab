#!/usr/bin/env python3
"""
Automated Free Local Photogrammetry Pipeline (Track A: COLMAP CUDA + OpenMVS -> GLB).

Runs end-to-end Structure-from-Motion (COLMAP 4.2.1 CUDA), Dense MVS Reconstruction,
Meshing, Mesh Refinement, and Texturing (OpenMVS 2.4.0), preserves all raw outputs
untouched, and exports a web-ready textured GLB (< 15 MB, <= 2048 px textures).

Usage:
    python run_photogrammetry.py --frames runs/cup_01/frames_sharp --run-dir runs/cup_01 --name cup_free_auto
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image
import trimesh


ROOT_DIR = Path(__file__).resolve().parent
COLMAP_BIN = ROOT_DIR / "tools" / "colmap" / "bin" / "colmap.exe"
OPENMVS_DIR = ROOT_DIR / "tools" / "openmvs" / "vc17" / "x64" / "Release"


def run_step(name: str, cmd: list[str], cwd: Path, log_file: Path) -> float:
    """Execute a subprocess stage, capture output to log_file, and return elapsed seconds."""
    print(f"\n=== [{name}] ===")
    print("CMD:", " ".join(str(c) for c in cmd))
    t0 = time.perf_counter()
    with log_file.open("w", encoding="utf-8", errors="replace") as lf:
        proc = subprocess.run(
            [str(c) for c in cmd],
            cwd=str(cwd),
            stdout=lf,
            stderr=subprocess.STDOUT,
        )
    elapsed = time.perf_counter() - t0
    print(f"[{name}] exit={proc.returncode} elapsed={elapsed:.2f}s (log: {log_file.name})")
    if proc.returncode != 0:
        tail = log_file.read_text(encoding="utf-8", errors="replace").splitlines()[-30:]
        raise RuntimeError(
            f"Stage '{name}' failed with code {proc.returncode}.\nLast log lines:\n" + "\n".join(tail)
        )
    return round(elapsed, 2)


def pick_largest_sparse_model(sparse_dir: Path) -> Path:
    """Select the COLMAP sparse model subfolder with the largest images.bin."""
    candidates = [p for p in sparse_dir.iterdir() if p.is_dir() and (p / "images.bin").is_file()]
    if not candidates:
        raise RuntimeError(f"No valid COLMAP sparse models found in {sparse_dir}")
    return max(candidates, key=lambda p: (p / "images.bin").stat().st_size)


def parse_colmap_stats(model_dir: Path, log_file: Path) -> dict:
    """Run colmap model_analyzer to extract registered image and 3D point counts."""
    res = subprocess.run(
        [str(COLMAP_BIN), "model_analyzer", "--path", str(model_dir)],
        capture_output=True,
        text=True,
    )
    out = (res.stdout or "") + "\n" + (res.stderr or "")
    log_file.write_text(out, encoding="utf-8", errors="replace")
    stats: dict[str, object] = {}
    for line in out.splitlines():
        for key, label in [
            ("cameras", "Cameras:"),
            ("images", "Images:"),
            ("registered_images", "Registered images:"),
            ("points_3d", "Points:"),
            ("observations", "Observations:"),
            ("mean_track_length", "Mean track length:"),
            ("mean_reprojection_error_px", "Mean reprojection error:"),
        ]:
            if label in line:
                val = line.split(label, 1)[1].strip().split()[0]
                try:
                    stats[key] = int(val) if val.isdigit() else round(float(val.rstrip("px")), 4)
                except ValueError:
                    stats[key] = val
    return stats


def export_glb_from_obj(
    obj_path: Path,
    glb_path: Path,
    max_tex_size: int = 2048,
    max_glb_mb: float = 15.0,
) -> dict:
    """Convert raw textured OBJ to GLB with texture size <= max_tex_size and target < max_glb_mb."""
    t0 = time.perf_counter()
    glb_path.parent.mkdir(parents=True, exist_ok=True)

    loaded = trimesh.load(str(obj_path), force="scene")
    if isinstance(loaded, trimesh.Trimesh):
        scene = trimesh.Scene([loaded])
    else:
        scene = loaded

    total_verts = 0
    total_faces = 0
    tex_sizes = []

    for geom in scene.geometry.values():
        if isinstance(geom, trimesh.Trimesh):
            total_verts += len(geom.vertices)
            total_faces += len(geom.faces)
            mat = getattr(geom.visual, "material", None)
            if mat is not None and getattr(mat, "image", None) is not None:
                img: Image.Image = mat.image
                if max(img.size) > max_tex_size:
                    img = img.copy()
                    img.thumbnail((max_tex_size, max_tex_size), Image.Resampling.LANCZOS)
                    mat.image = img
                tex_sizes.append(list(mat.image.size))

    # First attempt: standard GLB export
    glb_bytes = scene.export(file_type="glb")
    glb_path.write_bytes(glb_bytes)
    size_mb = len(glb_bytes) / (1024 * 1024)

    # If GLB exceeds max_glb_mb, re-export with JPEG texture compression or downscaled texture
    if size_mb > max_glb_mb:
        for scale_px in (2048, 1024):
            for geom in scene.geometry.values():
                mat = getattr(geom.visual, "material", None)
                if mat is not None and getattr(mat, "image", None) is not None:
                    img = mat.image.convert("RGB")
                    if max(img.size) > scale_px:
                        img.thumbnail((scale_px, scale_px), Image.Resampling.LANCZOS)
                    # Convert to PBRMaterial so trimesh embeds cleanly
                    mat.image = img
            glb_bytes = scene.export(file_type="glb")
            glb_path.write_bytes(glb_bytes)
            size_mb = len(glb_bytes) / (1024 * 1024)
            if size_mb <= max_glb_mb:
                break

    bounds = scene.bounds.tolist() if scene.bounds is not None else None
    extents = scene.extents.tolist() if scene.extents is not None else None
    elapsed = round(time.perf_counter() - t0, 2)

    return {
        "glb_path": str(glb_path.resolve()),
        "glb_size_bytes": len(glb_bytes),
        "glb_size_mb": round(size_mb, 3),
        "vertices": total_verts,
        "triangles": total_faces,
        "texture_dimensions_px": tex_sizes,
        "bounds": bounds,
        "extents": extents,
        "export_time_s": elapsed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run automated COLMAP CUDA + OpenMVS photogrammetry pipeline.")
    parser.add_argument("--frames", type=Path, required=True, help="Input directory of sharp JPEG frames")
    parser.add_argument("--run-dir", type=Path, required=True, help="Run directory (e.g. runs/cup_01)")
    parser.add_argument("--name", type=str, default="cup_free_auto", help="Output GLB base name")
    parser.add_argument("--max-texture-size", type=int, default=2048, help="Max texture size in px (default: 2048)")
    parser.add_argument("--max-glb-mb", type=float, default=15.0, help="Target max GLB size in MB (default: 15.0)")
    parser.add_argument("--resume", action="store_true", help="Skip already-completed stages if their output exists")
    args = parser.parse_args()

    frames_dir = args.frames.resolve()
    run_dir = args.run_dir.resolve()
    raw_dir = run_dir / "photogrammetry_raw"
    logs_dir = raw_dir / "logs"
    sparse_dir = raw_dir / "sparse"
    dense_dir = raw_dir / "dense"
    output_dir = run_dir / "output"
    db_path = raw_dir / "database.db"

    for d in (raw_dir, logs_dir, sparse_dir, dense_dir, output_dir):
        d.mkdir(parents=True, exist_ok=True)

    if not args.resume and db_path.exists():
        db_path.unlink()

    if not COLMAP_BIN.is_file():
        raise FileNotFoundError(f"COLMAP binary not found at {COLMAP_BIN}")

    t_pipeline_start = time.perf_counter()
    timings: dict[str, float] = {}

    if not (args.resume and (dense_dir / "scene_dense_mesh.ply").is_file()):
        # 1. COLMAP Feature Extraction (CUDA)
        timings["colmap_feature_extractor"] = run_step(
            "COLMAP Feature Extraction (CUDA)",
            [
                COLMAP_BIN,
                "feature_extractor",
                "--database_path",
                db_path,
                "--image_path",
                frames_dir,
                "--ImageReader.single_camera",
                "1",
                "--ImageReader.camera_model",
                "OPENCV",
                "--FeatureExtraction.use_gpu",
                "1",
                "--SiftExtraction.max_num_features",
                "8192",
            ],
            cwd=raw_dir,
            log_file=logs_dir / "01_colmap_feature_extractor.log",
        )

        # 2. COLMAP Exhaustive Matcher (CUDA + guided matching)
        timings["colmap_exhaustive_matcher"] = run_step(
            "COLMAP Exhaustive Matcher (CUDA)",
            [
                COLMAP_BIN,
                "exhaustive_matcher",
                "--database_path",
                db_path,
                "--FeatureMatching.use_gpu",
                "1",
                "--FeatureMatching.guided_matching",
                "1",
            ],
            cwd=raw_dir,
            log_file=logs_dir / "02_colmap_exhaustive_matcher.log",
        )

        # 3. COLMAP Sparse Mapper
        timings["colmap_mapper"] = run_step(
            "COLMAP Sparse Mapper",
            [
                COLMAP_BIN,
                "mapper",
                "--database_path",
                db_path,
                "--image_path",
                frames_dir,
                "--output_path",
                sparse_dir,
            ],
            cwd=raw_dir,
            log_file=logs_dir / "03_colmap_mapper.log",
        )

    best_sparse = pick_largest_sparse_model(sparse_dir)
    sfm_stats = parse_colmap_stats(best_sparse, logs_dir / "03b_colmap_model_analyzer.log")
    print("COLMAP SfM stats:", json.dumps(sfm_stats))

    if not (args.resume and (dense_dir / "scene_dense_mesh.ply").is_file()):
        # 4. COLMAP Image Undistorter (PINHOLE output for OpenMVS)
        timings["colmap_image_undistorter"] = run_step(
            "COLMAP Image Undistorter",
            [
                COLMAP_BIN,
                "image_undistorter",
                "--image_path",
                frames_dir,
                "--input_path",
                best_sparse,
                "--output_path",
                dense_dir,
                "--output_type",
                "COLMAP",
                "--max_image_size",
                "1920",
            ],
            cwd=raw_dir,
            log_file=logs_dir / "04_colmap_image_undistorter.log",
        )

        # 5. OpenMVS InterfaceCOLMAP
        timings["openmvs_interface_colmap"] = run_step(
            "OpenMVS InterfaceCOLMAP",
            [
                OPENMVS_DIR / "InterfaceCOLMAP.exe",
                "-w",
                dense_dir,
                "-i",
                dense_dir,
                "-o",
                "scene.mvs",
                "--image-folder",
                "images",
            ],
            cwd=dense_dir,
            log_file=logs_dir / "05_openmvs_interface.log",
        )

        # 6. OpenMVS DensifyPointCloud
        timings["openmvs_densify"] = run_step(
            "OpenMVS DensifyPointCloud",
            [
                OPENMVS_DIR / "DensifyPointCloud.exe",
                "-w",
                dense_dir,
                "-i",
                "scene.mvs",
                "-o",
                "scene_dense.mvs",
                "--resolution-level",
                "1",
                "--number-views",
                "6",
            ],
            cwd=dense_dir,
            log_file=logs_dir / "06_openmvs_densify.log",
        )

        # 7. OpenMVS ReconstructMesh
        timings["openmvs_reconstruct_mesh"] = run_step(
            "OpenMVS ReconstructMesh",
            [
                OPENMVS_DIR / "ReconstructMesh.exe",
                "-w",
                dense_dir,
                "-i",
                "scene_dense.mvs",
                "-o",
                "scene_dense_mesh.ply",
            ],
            cwd=dense_dir,
            log_file=logs_dir / "07_openmvs_reconstruct_mesh.log",
        )

    # 8. OpenMVS RefineMesh
    timings["openmvs_refine_mesh"] = run_step(
        "OpenMVS RefineMesh",
        [
            OPENMVS_DIR / "RefineMesh.exe",
            "-w",
            dense_dir,
            "-i",
            "scene_dense.mvs",
            "-m",
            "scene_dense_mesh.ply",
            "-o",
            "scene_dense_mesh_refine.ply",
            "--resolution-level",
            "1",
        ],
        cwd=dense_dir,
        log_file=logs_dir / "08_openmvs_refine_mesh.log",
    )

    # 9. OpenMVS TextureMesh (raw OBJ + PNG texture <= 2048 px)
    raw_obj = dense_dir / "scene_textured.obj"
    timings["openmvs_texture_mesh"] = run_step(
        "OpenMVS TextureMesh (OBJ)",
        [
            OPENMVS_DIR / "TextureMesh.exe",
            "-w",
            dense_dir,
            "-i",
            "scene_dense.mvs",
            "-m",
            "scene_dense_mesh_refine.ply",
            "-o",
            "scene_textured.obj",
            "--export-type",
            "obj",
            "--resolution-level",
            "0",
            "--max-texture-size",
            str(args.max_texture_size),
            "--global-seam-leveling",
            "0",
            "--local-seam-leveling",
            "0",
        ],
        cwd=dense_dir,
        log_file=logs_dir / "09_openmvs_texture_mesh.log",
    )

    # Also export OpenMVS native GLB directly for reference
    raw_glb = dense_dir / "scene_textured_openmvs.glb"
    timings["openmvs_texture_mesh_glb"] = run_step(
        "OpenMVS TextureMesh (Native GLB)",
        [
            OPENMVS_DIR / "TextureMesh.exe",
            "-w",
            dense_dir,
            "-i",
            "scene_dense.mvs",
            "-m",
            "scene_dense_mesh_refine.ply",
            "-o",
            "scene_textured_openmvs.glb",
            "--export-type",
            "glb",
            "--resolution-level",
            "0",
            "--max-texture-size",
            str(args.max_texture_size),
            "--global-seam-leveling",
            "0",
            "--local-seam-leveling",
            "0",
        ],
        cwd=dense_dir,
        log_file=logs_dir / "09b_openmvs_texture_mesh_glb.log",
    )

    # 10. Package / validate final GLB in output/
    out_glb = output_dir / f"{args.name}.glb"
    glb_info = export_glb_from_obj(
        obj_path=raw_obj,
        glb_path=out_glb,
        max_tex_size=args.max_texture_size,
        max_glb_mb=args.max_glb_mb,
    )
    timings["glb_export_and_audit"] = glb_info["export_time_s"]
    timings["total_reconstruction_s"] = round(time.perf_counter() - t_pipeline_start, 2)

    # List raw texture files produced by OpenMVS
    raw_textures = []
    for tex in sorted(dense_dir.glob("scene_textured*.png")) + sorted(dense_dir.glob("scene_textured*.jpg")):
        with Image.open(tex) as im:
            raw_textures.append(
                {
                    "file": str(tex),
                    "dimensions_px": list(im.size),
                    "size_mb": round(tex.stat().st_size / (1024 * 1024), 3),
                }
            )

    report = {
        "pipeline": "COLMAP 4.2.1 (CUDA) + OpenMVS 2.4.0",
        "input_frames_dir": str(frames_dir),
        "input_frame_count": len(list(frames_dir.glob("*.jpg"))),
        "sfm_stats": sfm_stats,
        "raw_outputs": {
            "raw_obj": str(raw_obj),
            "raw_mtl": str(dense_dir / "scene_textured.mtl"),
            "raw_openmvs_glb": str(raw_glb),
            "raw_openmvs_glb_mb": round(raw_glb.stat().st_size / (1024 * 1024), 3) if raw_glb.is_file() else None,
            "raw_textures": raw_textures,
        },
        "final_glb": glb_info,
        "timings_s": timings,
    }

    report_path = run_dir / "track_a_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== TRACK A COMPLETE ===")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
