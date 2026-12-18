#!/usr/bin/env python3
"""
Automated Sharp Frame Extractor for Photogrammetry (Video-to-3D Pipeline).

Extracts candidate frames from a video using FFmpeg, scores each frame for
sharpness via Laplacian variance (rejecting motion-blurred frames), and selects
evenly spaced crisp JPEG frames for apples-to-apples photogrammetry runs.

Usage:
    python extract_sharp_frames.py --input 20261217_224306.mp4 \
        --output runs/cup_01/frames_sharp --target 75 --candidate-fps 6
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import laplace


def probe_video(video_path: Path) -> dict:
    """Inspect video metadata using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    vstream = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "video"),
        None,
    )
    if vstream is None:
        raise RuntimeError(f"No video stream found in {video_path}")

    duration = float(vstream.get("duration") or data["format"].get("duration") or 0.0)
    r_fps_parts = vstream.get("r_frame_rate", "0/1").split("/")
    fps = float(r_fps_parts[0]) / float(r_fps_parts[1]) if len(r_fps_parts) == 2 and float(r_fps_parts[1]) != 0 else 0.0

    return {
        "path": str(video_path.resolve()),
        "width": int(vstream["width"]),
        "height": int(vstream["height"]),
        "codec": vstream.get("codec_name"),
        "fps": round(fps, 3),
        "duration_s": round(duration, 3),
        "nb_frames": int(vstream.get("nb_frames") or 0),
        "size_bytes": int(data["format"].get("size") or video_path.stat().st_size),
    }


def compute_sharpness(image_path: Path) -> tuple[float, float]:
    """
    Compute full-frame and centre-crop Laplacian variance as sharpness metrics.
    Higher values indicate sharper edges / less motion blur.
    """
    with Image.open(image_path) as img:
        gray = np.asarray(img.convert("L"), dtype=np.float32)

    full_lap = laplace(gray)
    full_var = float(np.var(full_lap))

    # Central 60% crop emphasises the subject in the middle of the frame
    h, w = gray.shape
    y0, y1 = int(h * 0.2), int(h * 0.8)
    x0, x1 = int(w * 0.2), int(w * 0.8)
    centre_var = float(np.var(full_lap[y0:y1, x0:x1]))

    return full_var, centre_var


def extract_sharp_frames(
    video_path: Path,
    output_dir: Path,
    target_frames: int = 75,
    candidate_fps: float = 6.0,
    min_sharpness_ratio: float = 0.35,
    jpeg_qscale: int = 2,
    keep_candidates: bool = False,
) -> dict:
    """Extract evenly spaced sharp JPEG frames from video_path into output_dir."""
    t_start = time.perf_counter()

    if not video_path.is_file():
        raise FileNotFoundError(f"Input video not found: {video_path}")

    meta = probe_video(video_path)
    duration = meta["duration_s"]
    if duration <= 0:
        raise RuntimeError(f"Invalid video duration: {duration}")

    # Ensure enough candidates per bin (at least 3 candidates per target bin)
    effective_fps = max(candidate_fps, (target_frames * 3.0) / duration)
    effective_fps = min(effective_fps, meta["fps"] or 60.0)

    output_dir.mkdir(parents=True, exist_ok=True)
    # Clean any existing frame_*.jpg in output_dir so reruns stay tidy
    for old in output_dir.glob("frame_*.jpg"):
        old.unlink()

    temp_root = Path(tempfile.mkdtemp(prefix="sharp_frames_"))
    try:
        t_ffmpeg_start = time.perf_counter()
        cand_pattern = str(temp_root / "cand_%06d.jpg")
        ffmpeg_cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(video_path),
            "-vf",
            f"fps={effective_fps:.4f}",
            "-qscale:v",
            str(jpeg_qscale),
            cand_pattern,
        ]
        subprocess.run(ffmpeg_cmd, check=True)
        t_ffmpeg = time.perf_counter() - t_ffmpeg_start

        candidates = sorted(temp_root.glob("cand_*.jpg"))
        if not candidates:
            raise RuntimeError("FFmpeg extracted 0 candidate frames.")

        t_score_start = time.perf_counter()
        scored = []
        for idx, path in enumerate(candidates):
            full_var, centre_var = compute_sharpness(path)
            # Combined score slightly weights the central subject while respecting background features for SfM
            combined = 0.5 * full_var + 0.5 * centre_var
            ts = idx / effective_fps
            scored.append(
                {
                    "candidate_index": idx,
                    "timestamp_s": round(ts, 3),
                    "path": path,
                    "laplacian_full": round(full_var, 2),
                    "laplacian_centre": round(centre_var, 2),
                    "score": round(combined, 2),
                }
            )
        t_score = time.perf_counter() - t_score_start

        # Bin candidates evenly across the timeline and pick the sharpest frame per bin
        n_cand = len(scored)
        num_bins = min(target_frames, n_cand)
        bin_winners = []
        for b in range(num_bins):
            start_i = int(math.floor(b * n_cand / num_bins))
            end_i = int(math.floor((b + 1) * n_cand / num_bins))
            if end_i <= start_i:
                end_i = start_i + 1
            bin_slice = scored[start_i:end_i]
            best = max(bin_slice, key=lambda x: x["score"])
            bin_winners.append(best)

        # Reject severe motion-blur outliers relative to median bin winner sharpness
        median_score = float(np.median([x["score"] for x in bin_winners]))
        threshold = median_score * min_sharpness_ratio

        selected = []
        rejected = []
        for item in bin_winners:
            if item["score"] >= threshold:
                selected.append(item)
            else:
                rejected.append(item)

        # Copy selected frames without re-encoding
        saved_records = []
        for out_idx, item in enumerate(selected, start=1):
            dst_name = f"frame_{out_idx:04d}.jpg"
            dst_path = output_dir / dst_name
            shutil.copy2(item["path"], dst_path)
            saved_records.append(
                {
                    "file": dst_name,
                    "timestamp_s": item["timestamp_s"],
                    "laplacian_full": item["laplacian_full"],
                    "laplacian_centre": item["laplacian_centre"],
                    "score": item["score"],
                }
            )

        t_total = time.perf_counter() - t_start
        scores_sel = [r["score"] for r in saved_records]

        report = {
            "video": meta,
            "parameters": {
                "target_frames": target_frames,
                "requested_candidate_fps": candidate_fps,
                "effective_candidate_fps": round(effective_fps, 4),
                "min_sharpness_ratio": min_sharpness_ratio,
                "jpeg_qscale": jpeg_qscale,
            },
            "summary": {
                "candidates_extracted": n_cand,
                "bins_evaluated": num_bins,
                "frames_selected": len(saved_records),
                "frames_rejected_blur": len(rejected),
                "median_winner_score": round(median_score, 2),
                "rejection_threshold": round(threshold, 2),
                "selected_score_min": round(min(scores_sel), 2) if scores_sel else 0.0,
                "selected_score_median": round(float(np.median(scores_sel)), 2) if scores_sel else 0.0,
                "selected_score_max": round(max(scores_sel), 2) if scores_sel else 0.0,
                "output_dir": str(output_dir.resolve()),
            },
            "timings_s": {
                "ffmpeg_extract": round(t_ffmpeg, 2),
                "sharpness_scoring": round(t_score, 2),
                "total": round(t_total, 2),
            },
            "frames": saved_records,
        }

        report_path = output_dir.parent / "extraction_report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report
    finally:
        if not keep_candidates:
            shutil.rmtree(temp_root, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract evenly spaced sharp JPEG frames from video.")
    parser.add_argument("--input", "-i", type=Path, required=True, help="Input video file path")
    parser.add_argument("--output", "-o", type=Path, required=True, help="Output directory for sharp frames")
    parser.add_argument("--target", "-n", type=int, default=75, help="Target number of sharp frames (default: 75)")
    parser.add_argument("--candidate-fps", type=float, default=6.0, help="Candidate extraction FPS (default: 6.0)")
    parser.add_argument(
        "--min-sharpness-ratio",
        type=float,
        default=0.35,
        help="Reject bin winners below this fraction of median sharpness (default: 0.35)",
    )
    parser.add_argument("--qscale", type=int, default=2, help="FFmpeg JPEG quality scale 2-31 (default: 2, highest)")
    args = parser.parse_args()

    report = extract_sharp_frames(
        video_path=args.input,
        output_dir=args.output,
        target_frames=args.target,
        candidate_fps=args.candidate_fps,
        min_sharpness_ratio=args.min_sharpness_ratio,
        jpeg_qscale=args.qscale,
    )

    s = report["summary"]
    t = report["timings_s"]
    print(f"Video: {report['video']['width']}x{report['video']['height']} @ {report['video']['fps']} fps ({report['video']['duration_s']} s)")
    print(f"Candidates extracted: {s['candidates_extracted']} | Selected: {s['frames_selected']} | Blur-rejected: {s['frames_rejected_blur']}")
    print(f"Sharpness score (min / median / max): {s['selected_score_min']} / {s['selected_score_median']} / {s['selected_score_max']}")
    print(f"Timings: ffmpeg={t['ffmpeg_extract']}s, scoring={t['sharpness_scoring']}s, total={t['total']}s")
    print(f"Output: {s['output_dir']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
