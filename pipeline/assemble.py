#!/usr/bin/env python3
"""Assemble rendered image sequences + audio into final MP4 via FFmpeg."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from soundtrack import generate_episode_soundtrack


def assemble_sequence(input_dir: Path, output: Path, fps: int = 24, audio: Path | None = None):
    input_dir = Path(input_dir)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    start_num = 0 if (input_dir / "frame_0000.png").exists() else 1

    # FFmpeg: image sequence + optional audio -> MP4
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate", str(fps),
        "-start_number", str(start_num),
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


def assemble_manifest(manifest_path: Path, output: Path, audio: Path | None = None):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    fps = manifest.get("render_fps", 24)
    shots = manifest.get("shots", [])
    if not shots:
        print("[ERROR] No shots in manifest.", file=sys.stderr)
        sys.exit(1)

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    if audio is None or not Path(audio).exists():
        audio = generate_episode_soundtrack(manifest_path, output.parent / "soundtrack.wav")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        concat_lines = []
        for shot in shots:
            shot_dir = Path(shot["output_dir"])
            if not any(shot_dir.glob("frame_*.png")):
                print(f"[ERROR] No frames found in {shot_dir}", file=sys.stderr)
                sys.exit(1)
            shot_mp4 = tmp / f"{shot['shot_id']}.mp4"
            assemble_sequence(shot_dir, shot_mp4, fps=fps)
            safe_path = shot_mp4.resolve().as_posix().replace("'", "'\\''")
            concat_lines.append(f"file '{safe_path}'")

        concat_file = tmp / "concat.txt"
        concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

        cmd = [
            "ffmpeg",
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-i", str(audio),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            "-shortest",
            "-movflags", "+faststart",
            str(output),
        ]
        print(f"Concatenating {len(shots)} shots -> {output}")
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print("FFmpeg concat stderr:", res.stderr[-2000:])
            sys.exit(res.returncode)
    print(f"Episode assembled: {output}")


def main():
    ap = argparse.ArgumentParser(description="Assemble frames + audio into MP4")
    ap.add_argument("--input", type=Path, default=None, help="Directory of frame_%%04d.png")
    ap.add_argument("--manifest", type=Path, default=None, help="Shot manifest JSON to assemble all shots")
    ap.add_argument("--output", type=Path, required=True, help="Output MP4 path")
    ap.add_argument("--fps", type=int, default=24, help="Output framerate")
    ap.add_argument("--audio", type=Path, default=None, help="Optional audio WAV/MP3")
    args = ap.parse_args()

    if args.manifest:
        assemble_manifest(args.manifest, args.output, args.audio)
    elif args.input:
        assemble_sequence(args.input, args.output, args.fps, args.audio)
    else:
        ap.error("Either --input or --manifest is required.")


if __name__ == "__main__":
    main()
