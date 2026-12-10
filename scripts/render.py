#!/usr/bin/env python3
"""CY Motion deterministic frame-by-frame renderer (Headless Chrome/Edge -> FFmpeg MP4)."""
from __future__ import annotations

import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BROWSER_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
    shutil.which("msedge") or "",
]


def find_browser(explicit: str | None) -> str:
    if explicit and Path(explicit).exists():
        return explicit
    for cand in BROWSER_CANDIDATES:
        if cand and Path(cand).exists():
            return cand
    raise SystemExit(
        "Error: No Chrome/Edge/Chromium binary found. Pass --browser /path/to/chrome."
    )


def render_frame(args: tuple[str, str, int, int, int, float, Path]) -> None:
    browser, url, w, h, idx, t, out_dir = args
    frame_path = out_dir / f"f{idx:05d}.png"
    sep = "&" if "?" in url else "?"
    target = f"{url}{sep}t={t:.6f}&frame={idx}"
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--run-all-compositor-stages-before-draw",
        f"--window-size={w},{h}",
        f"--screenshot={frame_path}",
        target,
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)


def main() -> None:
    p = argparse.ArgumentParser(description="Render deterministic HTML animation to MP4 via FFmpeg.")
    p.add_argument("entry", help="Path to index.html or http(s):// URL")
    p.add_argument("--width", type=int, default=1920, help="Video width (default: 1920)")
    p.add_argument("--height", type=int, default=1080, help="Video height (default: 1080)")
    p.add_argument("--fps", type=int, default=60, help="Frames per second (default: 60)")
    p.add_argument("--duration", type=float, required=True, help="Duration in seconds")
    p.add_argument("--output", "-o", type=Path, default=Path("out.mp4"), help="Output MP4 path")
    p.add_argument("--crf", type=int, default=18, help="H.264 CRF quality (default: 18)")
    p.add_argument("--workers", type=int, default=min(6, os.cpu_count() or 4), help="Parallel Chrome workers")
    p.add_argument("--browser", help="Explicit path to Chrome/Edge executable")
    args = p.parse_args()

    if not shutil.which("ffmpeg"):
        raise SystemExit("Error: ffmpeg not found in PATH.")

    browser = find_browser(args.browser)
    url = args.entry if args.entry.startswith(("http://", "https://", "file://")) else Path(args.entry).resolve().as_uri()
    total_frames = max(1, int(round(args.duration * args.fps)))

    print(f"[CY Motion] Rendering {total_frames} frames ({args.width}x{args.height} @ {args.fps}fps)...")
    with tempfile.TemporaryDirectory(prefix="cy-motion-") as tmp:
        tmp_dir = Path(tmp)
        jobs = [
            (browser, url, args.width, args.height, i, i / args.fps, tmp_dir)
            for i in range(total_frames)
        ]
        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            for _ in pool.map(render_frame, jobs):
                done += 1
                if done % max(1, total_frames // 10) == 0 or done == total_frames:
                    print(f"  frames: {done}/{total_frames}", flush=True)

        args.output.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(args.fps),
            "-i",
            str(tmp_dir / "f%05d.png"),
            "-c:v",
            "libx264",
            "-crf",
            str(args.crf),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(args.output),
        ]
        print(f"[CY Motion] Encoding MP4 -> {args.output} ...")
        subprocess.run(ffmpeg_cmd, check=True)
        print(f"[CY Motion] Done: {args.output.resolve()}")


if __name__ == "__main__":
    main()
