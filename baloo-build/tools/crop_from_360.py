"""Project an undistorted rectilinear perspective crop from a 360-degree equirectangular panorama.

Usage:
    python baloo-build/tools/crop_from_360.py ^
        --in baloo-build/sample-rooms/carpentry_shop_01.jpg ^
        --out baloo-build/sample-rooms/lifted/panel_saw_crop.png ^
        --yaw -68 --pitch -13 --fov 52 --size 1024
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image


def equirect_to_perspective(img: Image.Image, yaw_deg: float, pitch_deg: float, fov_deg: float, size: int) -> Image.Image:
    src = np.asarray(img.convert("RGB"))
    sh, sw, _ = src.shape

    fov = math.radians(fov_deg)
    f = 0.5 * size / math.tan(fov * 0.5)

    u = np.linspace(-0.5 * size + 0.5, 0.5 * size - 0.5, size)
    v = np.linspace(0.5 * size - 0.5, -0.5 * size + 0.5, size)
    uu, vv = np.meshgrid(u, v)

    # Camera space ray (forward = +Z, right = +X, up = +Y)
    x = uu
    y = vv
    z = np.full_like(uu, f)
    norm = np.sqrt(x * x + y * y + z * z)
    x /= norm
    y /= norm
    z /= norm

    # Apply pitch (around X) then yaw (around Y)
    p = math.radians(pitch_deg)
    cp, sp = math.cos(p), math.sin(p)
    y1 = y * cp + z * sp
    z1 = -y * sp + z * cp
    x1 = x

    yw = math.radians(yaw_deg)
    cy, sy = math.cos(yw), math.sin(yw)
    x2 = x1 * cy + z1 * sy
    z2 = -x1 * sy + z1 * cy
    y2 = y1

    lon = np.arctan2(x2, z2)                    # [-pi, pi]
    lat = np.arcsin(np.clip(y2, -1.0, 1.0))     # [-pi/2, pi/2]

    px = ((lon / (2.0 * math.pi)) + 0.5) * (sw - 1)
    py = (0.5 - (lat / math.pi)) * (sh - 1)

    x0 = np.floor(px).astype(np.int32)
    y0 = np.floor(py).astype(np.int32)
    x1i = (x0 + 1) % sw
    y1i = np.clip(y0 + 1, 0, sh - 1)
    dx = (px - x0)[..., None]
    dy = (py - y0)[..., None]

    out = (
        src[y0, x0] * (1.0 - dx) * (1.0 - dy)
        + src[y0, x1i] * dx * (1.0 - dy)
        + src[y1i, x0] * (1.0 - dx) * dy
        + src[y1i, x1i] * dx * dy
    )
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--yaw", type=float, default=-68.0, help="Horizontal yaw in degrees (0 = centre of equirectangular)")
    p.add_argument("--pitch", type=float, default=-13.0, help="Vertical pitch in degrees (negative = look down)")
    p.add_argument("--fov", type=float, default=52.0, help="Field of view in degrees")
    p.add_argument("--size", type=int, default=1024, help="Output square pixel size")
    args = p.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(args.inp)
    crop = equirect_to_perspective(img, args.yaw, args.pitch, args.fov, args.size)
    crop.save(out_path)
    print(f"Saved rectilinear crop {out_path} ({crop.size[0]}x{crop.size[1]})")


if __name__ == "__main__":
    main()
