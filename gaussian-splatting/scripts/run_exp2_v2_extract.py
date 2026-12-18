#!/usr/bin/env python3
r"""
Experiment 2 v2 — Fast High-Res TSDF Re-Extraction & Clean Outward Normal Fix
from the already-trained 2DGS checkpoint (runs/cup_01/exp2_neural/model_2dgs.pt).

Key fixes over v1:
- Tightly centres UniformTSDFVolume on the camera-ray-intersection mug centre
  (box_length=3.2, resolution=512 -> voxel=0.00625, sdf_trunc=0.025 = 4x voxel),
  preventing inner/outer ceramic wall interference and keeping the mug handle solid.
- Cleans duplicate/degenerate/non-manifold geometry, keeps the largest connected
  component, and enforces coherent outward triangle winding verified against COLMAP
  camera positions before OpenMVS TextureMesh.
- Exports C:\Users\dsuth\Documents\Code Projects\Photography\runs\cup_01\output\cup_neural_2dgs_v2.glb.
r"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image
from scipy.spatial import cKDTree
import torch
import trimesh

from gsplat.rendering import rasterization_2dgs

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from run_exp2_2dgs import read_colmap_cameras_bin, read_colmap_images_bin

OPENMVS_DIR = ROOT / "tools" / "openmvs" / "vc17" / "x64" / "Release"


def compute_mug_center_from_cameras(imgs_meta: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    origins, dirs = [], []
    for im in imgs_meta:
        c2w = np.linalg.inv(im["w2c"])
        origins.append(c2w[:3, 3])
        dirs.append(c2w[:3, 2])
    origins = np.asarray(origins, dtype=np.float64)
    dirs = np.asarray(dirs, dtype=np.float64)
    A = np.zeros((3, 3), dtype=np.float64)
    b = np.zeros(3, dtype=np.float64)
    for o, d in zip(origins, dirs):
        P = np.eye(3) - np.outer(d, d)
        A += P
        b += P @ o
    center = np.linalg.solve(A, b)
    return center, origins


def main() -> int:
    t_total = time.perf_counter()
    timings: dict[str, float] = {}
    device = torch.device("cuda")

    run_dir = ROOT / "runs" / "cup_01"
    dense_dir = run_dir / "photogrammetry_raw" / "dense"
    sparse_dir = dense_dir / "sparse"
    exp_dir = run_dir / "exp2_neural"
    v2_dir = exp_dir / "v2"
    out_dir = run_dir / "output"
    v2_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load trained 2DGS checkpoint + COLMAP cameras (read-only)
    t0 = time.perf_counter()
    ckpt = torch.load(exp_dir / "model_2dgs.pt", map_location=device, weights_only=True)
    means = ckpt["means"]
    scales = torch.exp(ckpt["scales"])
    quats = ckpt["quats"]
    opacities = torch.sigmoid(ckpt["opacities"])
    colors_sh = torch.cat([ckpt["sh0"], ckpt["shN"]], dim=1)
    sh_degree = 3

    cams = read_colmap_cameras_bin(sparse_dir / "cameras.bin")
    imgs_meta = read_colmap_images_bin(sparse_dir / "images.bin")
    mug_center, cam_centers = compute_mug_center_from_cameras(imgs_meta)
    median_cam_dist = float(np.median(np.linalg.norm(cam_centers - mug_center, axis=1)))

    downscale = 2
    viewmats, Ks = [], []
    for meta in imgs_meta:
        cam = cams[meta["cam_id"]]
        fx, fy, cx, cy = cam["params"][:4]
        w_orig, h_orig = cam["width"], cam["height"]
        w, h = w_orig // downscale, h_orig // downscale
        sx, sy = w / w_orig, h / h_orig
        K = np.array([[fx * sx, 0.0, cx * sx], [0.0, fy * sy, cy * sy], [0.0, 0.0, 1.0]], dtype=np.float32)
        viewmats.append(torch.from_numpy(meta["w2c"].astype(np.float32)).to(device))
        Ks.append(torch.from_numpy(K).to(device))

    timings["load_ckpt_and_cams"] = round(time.perf_counter() - t0, 2)
    print(f"Loaded {len(means):,} surfels, mug_center={mug_center.round(3).tolist()}, median_cam_dist={median_cam_dist:.3f}")

    # 2. High-res tight-box UniformTSDFVolume around mug + immediate benchtop
    t_tsdf = time.perf_counter()
    box_length = 3.2
    tsdf_resolution = 512
    voxel_length = box_length / tsdf_resolution  # 0.00625 (~0.62 mm)
    sdf_trunc = voxel_length * 4.0               # 0.025 (~2.5 mm, thinner than 4-5 mm mug wall!)
    depth_trunc = median_cam_dist * 1.8
    box_origin = (mug_center - box_length * 0.5).astype(np.float64)
    print(f"Tight UniformTSDF: box={box_length}, res={tsdf_resolution}, voxel={voxel_length:.5f}, sdf_trunc={sdf_trunc:.5f}")

    volume = o3d.pipelines.integration.UniformTSDFVolume(
        length=box_length,
        resolution=tsdf_resolution,
        sdf_trunc=sdf_trunc,
        color_type=o3d.pipelines.integration.TSDFVolumeColorType.RGB8,
        origin=box_origin,
    )

    bg = torch.zeros(1, 3, device=device)
    with torch.no_grad():
        for i in range(len(imgs_meta)):
            r_rgbd, r_a, _, _, _, r_med, _ = rasterization_2dgs(
                means=means,
                quats=quats,
                scales=scales,
                opacities=opacities,
                colors=colors_sh,
                viewmats=viewmats[i].unsqueeze(0),
                Ks=Ks[i].unsqueeze(0),
                width=w,
                height=h,
                sh_degree=sh_degree,
                render_mode="RGB+ED",
                backgrounds=bg,
                distloss=False,
                depth_mode="median",
            )
            rgb_np = (r_rgbd[0, :, :, :3].cpu().numpy() * 255.0).clip(0, 255).astype(np.uint8)
            depth_np = r_med[0, :, :, 0].cpu().numpy().astype(np.float32)
            alpha_np = r_a[0, :, :, 0].cpu().numpy()
            depth_np[alpha_np < 0.5] = 0.0
            depth_np[~np.isfinite(depth_np)] = 0.0

            o3d_color = o3d.geometry.Image(np.ascontiguousarray(rgb_np))
            o3d_depth = o3d.geometry.Image(np.ascontiguousarray(depth_np))
            rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
                o3d_color,
                o3d_depth,
                depth_scale=1.0,
                depth_trunc=depth_trunc,
                convert_rgb_to_intensity=False,
            )
            K_np = Ks[i].cpu().numpy()
            intrinsic = o3d.camera.PinholeCameraIntrinsic(
                w, h, float(K_np[0, 0]), float(K_np[1, 1]), float(K_np[0, 2]), float(K_np[1, 2])
            )
            volume.integrate(rgbd, intrinsic, imgs_meta[i]["w2c"].astype(np.float64))

    mesh_o3d = volume.extract_triangle_mesh()

    # 3. Topology & Normal Cleanup (manifold, largest component, coherent outward winding)
    mesh_o3d.remove_duplicated_vertices()
    mesh_o3d.remove_duplicated_triangles()
    mesh_o3d.remove_degenerate_triangles()
    mesh_o3d.remove_non_manifold_edges()

    tri_clusters, cluster_n_tris, _ = mesh_o3d.cluster_connected_triangles()
    tri_clusters = np.asarray(tri_clusters)
    cluster_n_tris = np.asarray(cluster_n_tris)
    if len(cluster_n_tris) > 0:
        largest = int(np.argmax(cluster_n_tris))
        mesh_o3d.remove_triangles_by_mask(tri_clusters != largest)
        mesh_o3d.remove_unreferenced_vertices()

    # Light volume-preserving Taubin smooth
    mesh_o3d = mesh_o3d.filter_smooth_taubin(number_of_iterations=2)
    mesh_o3d.orient_triangles()
    mesh_o3d.compute_vertex_normals()

    # Verify outward winding against COLMAP cameras; flip if majority point inward
    verts = np.asarray(mesh_o3d.vertices)
    tris = np.asarray(mesh_o3d.triangles)
    tri_centers = verts[tris].mean(axis=1)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    fn /= (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12)

    cam_tree = cKDTree(cam_centers)
    _, nn = cam_tree.query(tri_centers)
    to_cam = cam_centers[nn] - tri_centers
    to_cam /= (np.linalg.norm(to_cam, axis=1, keepdims=True) + 1e-12)
    outward_ratio = float((np.sum(fn * to_cam, axis=1) > 0).mean())
    flipped = False
    if outward_ratio < 0.5:
        tris = tris[:, [0, 2, 1]]
        mesh_o3d.triangles = o3d.utility.Vector3iVector(tris)
        mesh_o3d.compute_vertex_normals()
        outward_ratio = 1.0 - outward_ratio
        flipped = True

    tsdf_ply = v2_dir / "cup_2dgs_tsdf_v2.ply"
    o3d.io.write_triangle_mesh(str(tsdf_ply), mesh_o3d)
    timings["tsdf_extract_and_clean"] = round(time.perf_counter() - t_tsdf, 2)

    # Audit boundary edges (total + inside mug zone r<0.8)
    tm = trimesh.load(str(tsdf_ply), force="mesh")
    edges = np.sort(tm.edges_sorted, axis=1)
    u_edges, counts = np.unique(edges, axis=0, return_counts=True)
    b_edges = u_edges[counts == 1]
    b_mid = 0.5 * (tm.vertices[b_edges[:, 0]] + tm.vertices[b_edges[:, 1]])
    b_mug = int((np.linalg.norm(b_mid - mug_center, axis=1) < 0.8).sum())

    mesh_stats = {
        "vertices": len(tm.vertices),
        "triangles": len(tm.faces),
        "is_edge_manifold": bool(mesh_o3d.is_edge_manifold()),
        "is_orientable": bool(mesh_o3d.is_orientable()),
        "is_winding_consistent": bool(tm.is_winding_consistent),
        "outward_normal_pct": round(outward_ratio * 100.0, 2),
        "winding_flipped": flipped,
        "boundary_edges_total": int(len(b_edges)),
        "boundary_edges_mug_zone": b_mug,
    }
    print("v2 TSDF Mesh stats:", json.dumps(mesh_stats, indent=2))

    # Render 4-view diagnostic of v2 TSDF mesh around mug
    keep = np.linalg.norm(tm.triangles_center - mug_center, axis=1) < 1.0
    sub = tm.submesh([keep], append=True)
    sv = sub.vertices
    sc = sub.visual.vertex_colors[:, :3]
    def render_pts(angle_deg: float, size: int = 400) -> np.ndarray:
        th = np.radians(angle_deg)
        R = np.array([[np.cos(th), 0, np.sin(th)], [0, 1, 0], [-np.sin(th), 0, np.cos(th)]])
        p = (sv - mug_center) @ R.T
        img = np.full((size, size, 3), 30, dtype=np.uint8)
        scale = size * 0.42
        u = (p[:, 0] * scale + size * 0.5).astype(int)
        v_px = (p[:, 1] * scale + size * 0.5).astype(int)
        for idx in np.argsort(-p[:, 2]):
            x, y = u[idx], v_px[idx]
            if 1 <= x < size - 1 and 1 <= y < size - 1:
                img[y - 1 : y + 2, x - 1 : x + 2] = sc[idx]
        return img
    diag_path = v2_dir / "diag_tsdf_v2_4views.jpg"
    Image.fromarray(np.concatenate([render_pts(a) for a in (0, 90, 180, 270)], axis=1)).save(diag_path, quality=90)

    # 4. Re-project crisp 2048 px photo textures with OpenMVS TextureMesh
    t_tex = time.perf_counter()
    raw_obj = v2_dir / "cup_neural_2dgs_v2.obj"
    tex_log = v2_dir / "openmvs_texture_v2.log"
    tex_cmd = [
        str(OPENMVS_DIR / "TextureMesh.exe"),
        "-w",
        str(dense_dir),
        "-i",
        "scene_dense.mvs",
        "-m",
        str(tsdf_ply),
        "-o",
        str(raw_obj),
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
    ]
    with tex_log.open("w", encoding="utf-8", errors="replace") as lf:
        proc = subprocess.run(tex_cmd, cwd=str(v2_dir), stdout=lf, stderr=subprocess.STDOUT)
    if proc.returncode != 0:
        raise RuntimeError(f"OpenMVS TextureMesh failed with code {proc.returncode}")
    timings["openmvs_texture_mesh"] = round(time.perf_counter() - t_tex, 2)

    # 5. Export GLB to runs/cup_01/output/cup_neural_2dgs_v2.glb
    t_glb = time.perf_counter()
    scene = trimesh.load(str(raw_obj), force="scene")
    glb_v, glb_f = 0, 0
    tex_dims = []
    for geom in scene.geometry.values():
        if isinstance(geom, trimesh.Trimesh):
            glb_v += len(geom.vertices)
            glb_f += len(geom.faces)
            mat = getattr(geom.visual, "material", None)
            if mat is not None and getattr(mat, "image", None) is not None:
                img: Image.Image = mat.image
                if max(img.size) > 2048:
                    img = img.copy()
                    img.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
                    mat.image = img
                tex_dims.append(list(mat.image.size))

    glb_path = out_dir / "cup_neural_2dgs_v2.glb"
    glb_bytes = scene.export(file_type="glb")
    glb_path.write_bytes(glb_bytes)
    size_mb = round(len(glb_bytes) / (1024 * 1024), 3)
    timings["glb_export"] = round(time.perf_counter() - t_glb, 2)
    timings["v2_total"] = round(time.perf_counter() - t_total, 2)

    report = {
        "experiment": "Experiment 2 v2 — Tight High-Res UniformTSDF (512^3, sdf_trunc=0.025) + Coherent Outward Normals + OpenMVS 2048px Texture",
        "parameters": {
            "box_length": box_length,
            "tsdf_resolution": tsdf_resolution,
            "voxel_length": round(voxel_length, 5),
            "sdf_trunc": round(sdf_trunc, 5),
            "taubin_smooth_iters": 2,
        },
        "mesh_stats": mesh_stats,
        "outputs": {
            "diag_4views": str(diag_path),
            "raw_tsdf_ply": str(tsdf_ply),
            "raw_obj": str(raw_obj),
            "final_glb": str(glb_path),
            "glb_size_mb": size_mb,
            "glb_vertices": glb_v,
            "glb_triangles": glb_f,
            "texture_dimensions_px": tex_dims,
        },
        "timings_s": timings,
    }
    report_path = v2_dir / "exp2_v2_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== EXPERIMENT 2 v2 COMPLETE ===")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
