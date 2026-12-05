#!/usr/bin/env python3
"""Assemble rendered image sequences + audio into final MP4 via FFmpeg."""

import argparse
import subprocess
import sys
from pathlib import Path


def assemble(input_dir: Path, output: Path, fps: int = 24, audio: Path | None = None):
    input_dir = Path(input_dir)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    # FFmpeg: image sequence + optional audio -> MP4
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate", str(fps),
        "-i", str(input_dir / "frame_%04d.png"),
        "-c:v", "libx264",
        "-preset", "slow",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
    ]

    if audio and Path(audio).exists():
        cmd += ["-i", str(audio), "-c:a", "aac", "-b:a", "192k", "-shortest"]

    cmd.append(str(output))

    print(f"Assembling {input_dir} -> {output}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("FFmpeg stderr:", res.stderr[-2000:])
        sys.exit(res.returncode)
    print(f"Done: {output}")


def main():
    ap = argparse.ArgumentParser(description="Assemble frames + audio into MP4")
    ap.add_argument("--input", type=Path, required=True, help="Directory of frame_%04d.png")
    ap.add_argument("--output", type=Path, required=True, help="Output MP4 path")
    ap.add_argument("--fps", type=int, default=24, help="Output framerate")
    ap.add_argument("--audio", type=Path, default=None, help="Optional audio WAV/MP3")
    args = ap.parse_args()

    assemble(args.input, args.output, args.fps, args.audio)


if __name__ == "__main__":
    main()
