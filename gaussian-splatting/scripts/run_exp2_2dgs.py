#!/usr/bin/env python3
"""
Experiment 2: Neural Surface Reconstruction — 2D Gaussian Splatting (gsplat 1.5.1 CUDA)
+ Open3D Scalable TSDF Mesh Extraction + OpenMVS 2048 px Photo Re-Texturing.

Reuses existing COLMAP undistorted PINHOLE camera poses and sparse points (read-only) from
runs/cup_01/photogrammetry_raw/dense/, trains 2D surfels with SH=3 + normal consistency +
depth distortion regularisation on RTX 3080 10 GB, fuses median depth maps into a smooth
TSDF surface mesh, re-textures from full-res 1920x1080 frames, and exports cup_neural_2dgs.glb.
"""

from __future__ import annotations

import json
import math
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image
from scipy.spatial import cKDTree
import torch
import torch.nn.functional as F
import trimesh

from gsplat.rendering import rasterization_2dgs
from gsplat.strategy import DefaultStrategy


ROOT = Path(__file__).resolve().parent
OPENMVS_DIR = ROOT / "tools" / "openmvs" / "vc17" / "x64" / "Release"


# ---------------------------------------------------------------------------
# Minimal COLMAP binary readers (PINHOLE cameras, images, points3D)
# ---------------------------------------------------------------------------

def qvec2rotmat(qvec: np.ndarray) -> np.ndarray:
    w, x, y, z = qvec
    return np.array(
        [
            [1 - 2 * y * y - 2 * z * z, 2 * x * y - 2 * z * w, 2 * x * z + 2 * y * w],
            [2 * x * y + 2 * z * w, 1 - 2 * x * x - 2 * z * z, 2 * y * z - 2 * x * w],
            [2 * x * z - 2 * y * w, 2 * y * z + 2 * x * w, 1 - 2 * x * x - 2 * y * y],
        ],
        dtype=np.float64,
    )


def read_colmap_cameras_bin(path: Path) -> dict[int, dict]:
    # model_id -> (name, num_params)
    models = {
        0: ("SIMPLE_PINHOLE", 3),
        1: ("PINHOLE", 4),
        2: ("SIMPLE_RADIAL", 4),
        3: ("RADIAL", 5),
        4: ("OPENCV", 8),
    }
    cams = {}
    with path.open("rb") as f:
        n_cams = struct.unpack("<Q", f.read(8))[0]
        for _ in range(n_cams):
            cam_id, model_id, width, height = struct.unpack("<iiQQ", f.read(24))
            model_name, n_params = models[model_id]
            params = struct.unpack(f"<{n_params}d", f.read(8 * n_params))
            cams[cam_id] = {
                "model": model_name,
                "width": int(width),
                "height": int(height),
                "params": list(params),
            }
    return cams


def read_colmap_images_bin(path: Path) -> list[dict]:
    imgs = []
    with path.open("rb") as f:
        n_imgs = struct.unpack("<Q", f.read(8))[0]
        for _ in range(n_imgs):
            img_id = struct.unpack("<i", f.read(4))[0]
            qvec = np.array(struct.unpack("<4d", f.read(32)), dtype=np.float64)
            tvec = np.array(struct.unpack("<3d", f.read(24)), dtype=np.float64)
            cam_id = struct.unpack("<i", f.read(4))[0]
            name_bytes = bytearray()
            while True:
                ch = f.read(1)
                if ch == b"\x00":
                    break
                name_bytes.extend(ch)
            name = name_bytes.decode("utf-8")
            n_pts2d = struct.unpack("<Q", f.read(8))[0]
            f.seek(n_pts2d * 24, 1)  # skip (x, y, point3D_id)
            R = qvec2rotmat(qvec)
            w2c = np.eye(4, dtype=np.float64)
            w2c[:3, :3] = R
            w2c[:3, 3] = tvec
            imgs.append({"id": img_id, "name": name, "cam_id": cam_id, "w2c": w2c})
    imgs.sort(key=lambda x: x["name"])
    return imgs


def read_colmap_points3d_bin(path: Path) -> tuple[np.ndarray, np.ndarray]:
    xyz_list = []
    rgb_list = []
    with path.open("rb") as f:
        n_pts = struct.unpack("<Q", f.read(8))[0]
        for _ in range(n_pts):
            _pid = struct.unpack("<Q", f.read(8))[0]
            xyz = struct.unpack("<3d", f.read(24))
            rgb = struct.unpack("<3B", f.read(3))
            _err = struct.unpack("<d", f.read(8))[0]
            track_len = struct.unpack("<Q", f.read(8))[0]
            f.seek(track_len * 8, 1)
            xyz_list.append(xyz)
            rgb_list.append(rgb)
    return (
        np.asarray(xyz_list, dtype=np.float32),
        np.asarray(rgb_list, dtype=np.float32) / 255.0,
    )


# ---------------------------------------------------------------------------
# Fast PyTorch SSIM loss
# ---------------------------------------------------------------------------

def _gaussian_window(window_size: int, sigma: float, channels: int, device: torch.device) -> torch.Tensor:
    coords = torch.arange(window_size, dtype=torch.float32, device=device) - window_size // 2
    g = torch.exp(-(coords ** 2) / (2 * sigma ** 2))
    g = g / g.sum()
    w2d = (g[:, None] * g[None, :]).unsqueeze(0).unsqueeze(0)
    return w2d.expand(channels, 1, window_size, window_size).contiguous()


def ssim_loss(img1: torch.Tensor, img2: torch.Tensor, window: torch.Tensor) -> torch.Tensor:
    # img1, img2: [1, C, H, W]
    c = img1.shape[1]
    pad = window.shape[-1] // 2
    mu1 = F.conv2d(img1, window, padding=pad, groups=c)
    mu2 = F.conv2d(img2, window, padding=pad, groups=c)
    mu1_sq, mu2_sq, mu1_mu2 = mu1 * mu1, mu2 * mu2, mu1 * mu2
    sigma1_sq = F.conv2d(img1 * img1, window, padding=pad, groups=c) - mu1_sq
    sigma2_sq = F.conv2d(img2 * img2, window, padding=pad, groups=c) - mu2_sq
    sigma12 = F.conv2d(img1 * img2, window, padding=pad, groups=c) - mu1_mu2
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    ssim_map = ((2 * mu1_mu2 + c1) * (2 * sigma12 + c2)) / (
        (mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2) + 1e-8
    )
    return 1.0 - ssim_map.mean()


def rgb_to_sh0(rgb: torch.Tensor) -> torch.Tensor:
    c0 = 0.28209479177387814
    return (rgb - 0.5) / c0


# ---------------------------------------------------------------------------
# Main 2DGS -> TSDF -> TextureMesh -> GLB pipeline
# ---------------------------------------------------------------------------

def main() -> int:
    device = torch.device("cuda")
    torch.manual_seed(42)
    np.random.seed(42)

    run_dir = ROOT / "runs" / "cup_01"
    dense_dir = run_dir / "photogrammetry_raw" / "dense"
    sparse_dir = dense_dir / "sparse"
    images_dir = dense_dir / "images"
    exp_dir = run_dir / "exp2_neural"
    logs_dir = exp_dir / "logs"
    out_dir = run_dir / "output"
    for d in (exp_dir, logs_dir, out_dir):
        d.mkdir(parents=True, exist_ok=True)

    t_total_start = time.perf_counter()
    timings: dict[str, float] = {}

    # 1. Load COLMAP undistorted PINHOLE scene (read-only)
    t0 = time.perf_counter()
    cams = read_colmap_cameras_bin(sparse_dir / "cameras.bin")
    imgs_meta = read_colmap_images_bin(sparse_dir / "images.bin")
    pts_xyz, pts_rgb = read_colmap_points3d_bin(sparse_dir / "points3D.bin")

    downscale = 2  # 1920x1080 -> 960x540 for fast training well within 10 GB VRAM
    train_images = []
    viewmats = []
    Ks = []
    cam_centers = []

    for meta in imgs_meta:
        cam = cams[meta["cam_id"]]
        fx, fy, cx, cy = cam["params"][:4]
        w_orig, h_orig = cam["width"], cam["height"]
        w, h = w_orig // downscale, h_orig // downscale
        sx, sy = w / w_orig, h / h_orig
        K = np.array([[fx * sx, 0.0, cx * sx], [0.0, fy * sy, cy * sy], [0.0, 0.0, 1.0]], dtype=np.float32)

        with Image.open(images_dir / meta["name"]) as im:
            im_rs = im.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
            arr = np.asarray(im_rs, dtype=np.float32) / 255.0

        train_images.append(torch.from_numpy(arr).to(device))
        viewmats.append(torch.from_numpy(meta["w2c"].astype(np.float32)).to(device))
        Ks.append(torch.from_numpy(K).to(device))

        c2w = np.linalg.inv(meta["w2c"])
        cam_centers.append(c2w[:3, 3])

    cam_centers = np.asarray(cam_centers, dtype=np.float32)
    scene_center = np.mean(cam_centers, axis=0)
    scene_scale = float(np.max(np.linalg.norm(cam_centers - scene_center, axis=1))) * 1.1
    timings["load_colmap_and_images"] = round(time.perf_counter() - t0, 2)
    print(f"Loaded {len(train_images)} images ({w}x{h}), {len(pts_xyz)} sparse points, scene_scale={scene_scale:.3f}")

    # 2. Initialise 2D Gaussian Splats from COLMAP sparse points
    t_train_start = time.perf_counter()
    tree = cKDTree(pts_xyz)
    dists, _ = tree.query(pts_xyz, k=4)
    avg_dist = np.clip(np.mean(dists[:, 1:], axis=1), 1e-4, scene_scale * 0.1)

    n_init = len(pts_xyz)
    sh_degree = 3
    sh_coeffs = (sh_degree + 1) ** 2

    means = torch.nn.Parameter(torch.from_numpy(pts_xyz).to(device))
    # Initialize scales: 2DGS uses 3 scale entries (x, y planar; z ignored/flat)
    init_scales = np.log(np.repeat(avg_dist[:, None], 3, axis=1).astype(np.float32))
    scales = torch.nn.Parameter(torch.from_numpy(init_scales).to(device))
    quats = torch.nn.Parameter(torch.randn(n_init, 4, device=device))
    opacities = torch.nn.Parameter(torch.logit(torch.full((n_init,), 0.15, device=device)))
    sh0 = torch.nn.Parameter(rgb_to_sh0(torch.from_numpy(pts_rgb).to(device)).unsqueeze(1))  # [N, 1, 3]
    shN = torch.nn.Parameter(torch.zeros(n_init, sh_coeffs - 1, 3, device=device))

    params = {
        "means": means,
        "scales": scales,
        "quats": quats,
        "opacities": opacities,
        "sh0": sh0,
        "shN": shN,
    }
    lrs = {
        "means": 1.6e-4 * scene_scale,
        "scales": 5e-3,
        "quats": 1e-3,
        "opacities": 5e-2,
        "sh0": 2.5e-3,
        "shN": 2.5e-3 / 20.0,
    }
    optimizers = {
        name: torch.optim.Adam([{"params": p, "lr": lrs[name], "name": name}], eps=1e-15)
        for name, p in params.items()
    }

    total_steps = 7000
    strategy = DefaultStrategy(
        prune_opa=0.005,
        grow_grad2d=0.0002,
        grow_scale3d=0.01,
        prune_scale3d=0.1,
        refine_start_iter=500,
        refine_stop_iter=5000,
        reset_every=2500,
        refine_every=100,
        key_for_gradient="gradient_2dgs",
        verbose=False,
    )
    strategy_state = strategy.initialize_state(scene_scale=scene_scale)
    ssim_win = _gaussian_window(11, 1.5, 3, device)
    bg = torch.zeros(1, 3, device=device)

    n_views = len(train_images)
    last_psnr = 0.0

    for step in range(total_steps):
        # Cosine LR decay for means
        lr_means = lrs["means"] * (0.01 ** (step / total_steps))
        optimizers["means"].param_groups[0]["lr"] = lr_means

        idx = int(np.random.randint(0, n_views))
        gt = train_images[idx]  # [H, W, 3]
        vm = viewmats[idx].unsqueeze(0)
        K = Ks[idx].unsqueeze(0)

        active_sh = min(step // 1000, sh_degree)
        colors_sh = torch.cat([params["sh0"], params["shN"]], dim=1)

        (
            render_rgbd,
            render_alphas,
            render_normals,
            normals_from_depth,
            render_distort,
            render_median,
            info,
        ) = rasterization_2dgs(
            means=params["means"],
            quats=params["quats"],
            scales=torch.exp(params["scales"]),
            opacities=torch.sigmoid(params["opacities"]),
            colors=colors_sh,
            viewmats=vm,
            Ks=K,
            width=w,
            height=h,
            sh_degree=active_sh,
            render_mode="RGB+ED",
            backgrounds=bg,
            distloss=True,
            depth_mode="expected",
        )

        strategy.step_pre_backward(params=params, optimizers=optimizers, state=strategy_state, step=step, info=info)

        pred_rgb = render_rgbd[0, :, :, :3].clamp(0.0, 1.0)
        l1 = F.l1_loss(pred_rgb, gt)
        l_ssim = ssim_loss(
            pred_rgb.permute(2, 0, 1).unsqueeze(0),
            gt.permute(2, 0, 1).unsqueeze(0),
            ssim_win,
        )
        loss = 0.8 * l1 + 0.2 * l_ssim

        # 2DGS geometry regularisation: normal consistency + gentle depth distortion
        if step >= 2000:
            n_surf = F.normalize(render_normals[0], dim=-1)
            n_depth = F.normalize(normals_from_depth, dim=-1)
            alpha_w = render_alphas[0, :, :, 0].detach()
            normal_err = (1.0 - (n_surf * n_depth).sum(dim=-1)) * alpha_w
            loss = loss + 0.05 * normal_err.mean()
            loss = loss + 0.01 * render_distort.mean()

        loss.backward()

        for opt in optimizers.values():
            opt.step()
            opt.zero_grad(set_to_none=True)

        strategy.step_post_backward(params=params, optimizers=optimizers, state=strategy_state, step=step, info=info)

        if (step + 1) % 1000 == 0 or step == total_steps - 1:
            mse = F.mse_loss(pred_rgb.detach(), gt).item()
            last_psnr = -10.0 * math.log10(max(mse, 1e-8))
            print(
                f"Step {step+1:4d}/{total_steps} | loss={loss.item():.4f} | PSNR={last_psnr:.2f} dB | "
                f"surfels={len(params['means']):,}"
            )

    timings["train_2dgs"] = round(time.perf_counter() - t_train_start, 2)
    final_surfels = int(len(params["means"]))

    # Save trained 2DGS checkpoint so TSDF extraction can be iterated without re-training
    ckpt_path = exp_dir / "model_2dgs.pt"
    torch.save({k: v.detach().cpu() for k, v in params.items()}, ckpt_path)

    # Save a side-by-side preview of view 0 (GT | 2DGS RGB | 2DGS Normals)
    with torch.no_grad():
        colors_sh = torch.cat([params["sh0"], params["shN"]], dim=1)
        r_rgbd, r_a, r_norm, _, _, r_med, _ = rasterization_2dgs(
            means=params["means"],
            quats=params["quats"],
            scales=torch.exp(params["scales"]),
            opacities=torch.sigmoid(params["opacities"]),
            colors=colors_sh,
            viewmats=viewmats[0].unsqueeze(0),
            Ks=Ks[0].unsqueeze(0),
            width=w,
            height=h,
            sh_degree=sh_degree,
            render_mode="RGB+ED",
            backgrounds=bg,
            distloss=False,
            depth_mode="median",
        )
        gt0 = (train_images[0].cpu().numpy() * 255).clip(0, 255).astype(np.uint8)
        rgb0 = (r_rgbd[0, :, :, :3].cpu().numpy() * 255).clip(0, 255).astype(np.uint8)
        nrm0 = ((F.normalize(r_norm[0], dim=-1).cpu().numpy() * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8)
        preview = np.concatenate([gt0, rgb0, nrm0], axis=1)
        preview_path = exp_dir / "preview_2dgs_gt_rgb_normal.jpg"
        Image.fromarray(preview).save(preview_path, quality=90)

    # 3. Open3D Uniform TSDF Fusion using 2DGS Median Depth Maps
    # (Using UniformTSDFVolume centred on the subject; ScalableTSDFVolume has a 0-vert bug in Open3D 0.20.0 Windows)
    t_tsdf = time.perf_counter()
    p_center = np.median(pts_xyz, axis=0)
    cam_dists = np.linalg.norm(cam_centers - p_center, axis=1)
    median_cam_dist = float(np.median(cam_dists))
    depth_trunc = median_cam_dist * 2.2
    tsdf_resolution = 384
    box_length = median_cam_dist * 1.6
    box_origin = (p_center - box_length * 0.5).astype(np.float64)
    voxel_length = box_length / tsdf_resolution
    sdf_trunc = voxel_length * 5.0
    print(
        f"UniformTSDF params: center={p_center.round(3).tolist()}, box_length={box_length:.3f}, "
        f"res={tsdf_resolution}, voxel={voxel_length:.4f}, sdf_trunc={sdf_trunc:.4f}, depth_trunc={depth_trunc:.3f}"
    )

    volume = o3d.pipelines.integration.UniformTSDFVolume(
        length=box_length,
        resolution=tsdf_resolution,
        sdf_trunc=sdf_trunc,
        color_type=o3d.pipelines.integration.TSDFVolumeColorType.RGB8,
        origin=box_origin,
    )

    with torch.no_grad():
        colors_sh = torch.cat([params["sh0"], params["shN"]], dim=1)
        for i in range(n_views):
            r_rgbd, r_a, _, _, _, r_med, _ = rasterization_2dgs(
                means=params["means"],
                quats=params["quats"],
                scales=torch.exp(params["scales"]),
                opacities=torch.sigmoid(params["opacities"]),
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
            # Zero out low-alpha background pixels so TSDF doesn't fuse empty space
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
            extrinsic = imgs_meta[i]["w2c"].astype(np.float64)
            volume.integrate(rgbd, intrinsic, extrinsic)

    mesh_o3d = volume.extract_triangle_mesh()
    mesh_o3d.compute_vertex_normals()

    # Keep main connected component(s) to remove floating background noise
    tri_clusters, cluster_n_tris, _ = mesh_o3d.cluster_connected_triangles()
    tri_clusters = np.asarray(tri_clusters)
    cluster_n_tris = np.asarray(cluster_n_tris)
    if len(cluster_n_tris) > 0:
        largest_cluster = int(np.argmax(cluster_n_tris))
        remove_mask = tri_clusters != largest_cluster
        mesh_o3d.remove_triangles_by_mask(remove_mask)
        mesh_o3d.remove_unreferenced_vertices()

    # Light Taubin smoothing (volume-preserving) to remove marching-cubes stair-stepping on glossy ceramic
    mesh_o3d = mesh_o3d.filter_smooth_taubin(number_of_iterations=3)
    mesh_o3d.compute_vertex_normals()

    tsdf_ply = exp_dir / "cup_2dgs_tsdf.ply"
    o3d.io.write_triangle_mesh(str(tsdf_ply), mesh_o3d)
    timings["tsdf_mesh_extraction"] = round(time.perf_counter() - t_tsdf, 2)

    tm_check = trimesh.load(str(tsdf_ply), force="mesh")
    edges_sorted = np.sort(tm_check.edges_sorted, axis=1)
    _, edge_counts = np.unique(edges_sorted, axis=0, return_counts=True)
    boundary_edges = int(np.sum(edge_counts == 1))
    mesh_stats = {
        "vertices": len(tm_check.vertices),
        "triangles": len(tm_check.faces),
        "watertight": bool(tm_check.is_watertight),
        "boundary_edges": boundary_edges,
        "final_2dgs_surfels": final_surfels,
        "final_psnr_db": round(last_psnr, 2),
    }
    print("2DGS TSDF Mesh stats:", json.dumps(mesh_stats, indent=2))

    # 4. Re-project full-res 2048 px textures from 1920x1080 frames via OpenMVS TextureMesh
    t_tex = time.perf_counter()
    raw_obj = exp_dir / "cup_neural_2dgs.obj"
    tex_log = logs_dir / "openmvs_texture_2dgs.log"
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
        proc = subprocess.run(tex_cmd, cwd=str(exp_dir), stdout=lf, stderr=subprocess.STDOUT)
    if proc.returncode != 0:
        raise RuntimeError(f"OpenMVS TextureMesh failed with code {proc.returncode}")
    timings["openmvs_texture_mesh"] = round(time.perf_counter() - t_tex, 2)

    # 5. Export GLB to runs/cup_01/output/cup_neural_2dgs.glb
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

    glb_path = out_dir / "cup_neural_2dgs.glb"
    glb_bytes = scene.export(file_type="glb")
    glb_path.write_bytes(glb_bytes)
    size_mb = round(len(glb_bytes) / (1024 * 1024), 3)
    timings["glb_export"] = round(time.perf_counter() - t_glb, 2)
    timings["exp2_total"] = round(time.perf_counter() - t_total_start, 2)

    report = {
        "experiment": "Experiment 2 — 2D Gaussian Splatting (gsplat 1.5.1 CUDA) + Open3D TSDF + OpenMVS 2048px Texture",
        "parameters": {
            "train_resolution": [w, h],
            "train_steps": total_steps,
            "sh_degree": sh_degree,
            "tsdf_voxel_length": round(voxel_length, 5),
            "tsdf_sdf_trunc": round(sdf_trunc, 5),
            "tsdf_depth_trunc": round(depth_trunc, 3),
            "taubin_smooth_iters": 3,
            "texture_max_size_px": 2048,
        },
        "mesh_stats": mesh_stats,
        "outputs": {
            "preview_image": str(preview_path),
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
    report_path = exp_dir / "exp2_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\n=== EXPERIMENT 2 COMPLETE ===")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
