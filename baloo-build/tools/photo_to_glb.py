"""Baloo Build — Local Photo-to-Single-3D-Object (.glb) CLI Pipeline Wrapper.

Supports deterministic non-AI photogrammetry engines on Windows:
  1. RealityScan Desktop Windows CLI (formerly RealityCapture — free for non-commercial govt / < $1M USD)
  2. Meshroom (AliceVision, MPL-2.0 open-source)
  3. normalize-only (normalise any existing .glb / .obj / .fbx directly via headless Blender)

Examples:
  python baloo-build/tools/photo_to_glb.py --engine realityscan --photos ./my_photos --out ./out/item.glb
  python baloo-build/tools/photo_to_glb.py --engine meshroom --photos ./my_photos --out ./out/item.glb
  python baloo-build/tools/photo_to_glb.py --engine normalize-only --in ./raw.glb --out ./out/item.glb
"""
import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
NORMALIZE_SCRIPT = TOOLS_DIR / "normalize_glb.py"


def find_exe(env_key: str, candidates: list[str]) -> str | None:
    if os.environ.get(env_key):
        return os.environ[env_key]
    for c in candidates:
        p = Path(c)
        if p.is_file():
            return str(p)
        w = shutil.which(c)
        if w:
            return w
    return None


def run_realityscan(photos_dir: Path, raw_out: Path, max_tris: int):
    exe = find_exe("REALITYSCAN_EXE", [
        r"C:\Program Files\Capturing Reality\RealityCapture\RealityCapture.exe",
        r"C:\Program Files\Epic Games\RealityScan\RealityScan.exe",
        "RealityScan.exe",
        "RealityCapture.exe",
    ])
    if not exe:
        raise RuntimeError(
            "RealityScan / RealityCapture CLI not found. Install RealityScan Desktop or set REALITYSCAN_EXE."
        )
    cmd = [
        exe, "-headless", "-newScene",
        "-addFolder", str(photos_dir),
        "-align",
        "-setReconstructionRegionAuto",
        "-calculateNormalModel",
        "-simplify", str(max_tris),
        "-unwrap",
        "-calculateTexture",
        "-exportModel", "Model 1", str(raw_out),
        "-quit",
    ]
    print("Running RealityScan CLI:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def run_meshroom(photos_dir: Path, work_dir: Path) -> Path:
    exe = find_exe("MESHROOM_BATCH", [
        r"C:\Program Files\Meshroom\meshroom_batch.exe",
        "meshroom_batch.exe",
        "meshroom_batch",
    ])
    if not exe:
        raise RuntimeError(
            "Meshroom (meshroom_batch) not found. Download portable Meshroom (MPL-2.0) or set MESHROOM_BATCH."
        )
    out_dir = work_dir / "meshroom_out"
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [exe, "--input", str(photos_dir), "--output", str(out_dir)]
    print("Running Meshroom CLI:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    objs = sorted(out_dir.rglob("*.obj"))
    if not objs:
        raise RuntimeError(f"Meshroom finished but no .obj found in {out_dir}")
    return objs[0]


def run_blender_normalise(raw_model: Path, final_glb: Path, max_tris: int, scale: float, max_tex_size: int = 2048, double_sided: bool = False):
    blender = find_exe("BLENDER_EXE", [
        r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
        "blender.exe",
        "blender",
    ])
    if not blender:
        raise RuntimeError("Blender CLI not found. Install Blender or set BLENDER_EXE.")
    cmd = [
        blender, "-b", "--factory-startup",
        "-P", str(NORMALIZE_SCRIPT), "--",
        "--in", str(raw_model),
        "--out", str(final_glb),
        "--max-tris", str(max_tris),
        "--max-tex-size", str(max_tex_size),
        "--scale", str(scale),
    ]
    if double_sided:
        cmd.append("--double-sided")
    print("Running headless Blender normaliser:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main():
    p = argparse.ArgumentParser(description="Convert real object photos into a Baloo Build-ready .glb.")
    p.add_argument("--engine", choices=["realityscan", "meshroom", "normalize-only"], required=True)
    p.add_argument("--photos", help="Folder of 30-60+ overlapping photos (for realityscan / meshroom)")
    p.add_argument("--in", dest="inp", help="Input .glb/.obj/.fbx (for normalize-only)")
    p.add_argument("--out", required=True, help="Final Baloo Build-ready .glb path")
    p.add_argument("--max-tris", type=int, default=60000, help="Triangle ceiling (default: 60000)")
    p.add_argument("--max-tex-size", type=int, default=2048, help="Max texture dimension in px (0 = keep original; default: 2048)")
    p.add_argument("--double-sided", action="store_true", help="Keep materials double-sided")
    p.add_argument("--scale", type=float, default=1.0, help="Uniform metric scale multiplier")
    args = p.parse_args()

    final_glb = Path(args.out).resolve()
    final_glb.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        if args.engine == "normalize-only":
            if not args.inp:
                p.error("--in is required for --engine normalize-only")
            raw_model = Path(args.inp).resolve()
        elif args.engine == "realityscan":
            if not args.photos:
                p.error("--photos is required for --engine realityscan")
            raw_model = tmp_dir / "raw_realityscan.glb"
            run_realityscan(Path(args.photos).resolve(), raw_model, args.max_tris)
        else:
            if not args.photos:
                p.error("--photos is required for --engine meshroom")
            raw_model = run_meshroom(Path(args.photos).resolve(), tmp_dir)

        run_blender_normalise(raw_model, final_glb, args.max_tris, args.scale, args.max_tex_size, args.double_sided)
        print(f"Ready for Baloo Build: {final_glb} ({final_glb.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
