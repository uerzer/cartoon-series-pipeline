#!/usr/bin/env python3
"""Assemble rendered PNG sequences + optional audio into an MP4 via FFmpeg.

Modes (exactly one of --input / --manifest):
  --input DIR      one directory of frame_NNNN.png (frames numbered from 0001)
  --manifest FILE  every shot's output_dir from the manifest, concatenated in
                   manifest order; fps comes from the manifest's render_fps

FFmpeg argument order: all inputs first, then filter/map options, then codec
options, then the output path. Audio is padded with silence and cut with
-shortest, so the output duration always equals the video duration.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from common import load_config, resolve_repo_path


def _ffmpeg_settings() -> dict:
    cfg = load_config()
    ff = cfg.get("ffmpeg", {}) or {}
    audio = cfg.get("audio", {}) or {}
    return {
        "codec": ff.get("codec", "libx264"),
        "preset": ff.get("preset", "slow"),
        "crf": str(ff.get("crf", 18)),
        "pix_fmt": ff.get("pix_fmt", "yuv420p"),
        "audio_bitrate": audio.get("bitrate", "192k"),
    }


def _video_codec_opts(s: dict) -> list[str]:
    return [
        "-c:v", s["codec"], "-preset", s["preset"], "-crf", s["crf"],
        "-pix_fmt", s["pix_fmt"], "-movflags", "+faststart",
    ]


def _audio_codec_opts(s: dict) -> list[str]:
    # -shortest ends the output when the (silence-padded) video ends.
    return ["-c:a", "aac", "-b:a", s["audio_bitrate"], "-shortest"]


def _require_audio(audio: Path | None) -> Path | None:
    if audio is None:
        return None
    audio = Path(audio)
    if not audio.is_file():
        sys.exit(f"Audio file not found: {audio}")
    return audio


def build_input_cmd(input_dir: Path, output: Path, fps: int, audio: Path | None, s: dict) -> list[str]:
    frames = sorted(input_dir.glob("frame_*.png"))
    if not frames:
        sys.exit(f"No frame_*.png files in {input_dir}")
    if not (input_dir / "frame_0001.png").exists():
        sys.exit(f"{input_dir} has no frame_0001.png; frames must be numbered from 0001")

    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-start_number", "1",
           "-i", str(input_dir / "frame_%04d.png")]
    if audio:
        cmd += ["-i", str(audio), "-map", "0:v", "-map", "1:a", "-af", "apad"]
    cmd += _video_codec_opts(s)
    if audio:
        cmd += _audio_codec_opts(s)
    cmd += ["-r", str(fps), str(output)]
    return cmd


def check_shot_frames(shot: dict, shot_dir: Path) -> int:
    """Fail clearly unless the shot dir holds exactly frame_0001..frame_<frame_count>."""
    sid = shot["shot_id"]
    if not shot_dir.is_dir():
        sys.exit(f"[{sid}] output_dir does not exist: {shot_dir}")
    found = {p.name for p in shot_dir.glob("frame_*.png")}
    if not found:
        sys.exit(f"[{sid}] no frames in {shot_dir}. Render this shot first (unity_mcp.py --shot {sid}).")
    expected = {f"frame_{i:04d}.png" for i in range(1, int(shot["frame_count"]) + 1)}
    missing = sorted(expected - found)
    extra = sorted(found - expected)
    if missing or extra:
        sys.exit(
            f"[{sid}] frame mismatch in {shot_dir}: expected {len(expected)} frames, found {len(found)}. "
            f"missing e.g. {missing[:3]}, unexpected e.g. {extra[:3]}"
        )
    return len(expected)


def build_manifest_cmd(manifest_path: Path, output: Path, audio: Path | None, s: dict) -> tuple[list[str], int, int]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    fps = int(manifest["render_fps"])
    shots = manifest["shots"]
    if not shots:
        sys.exit("Manifest has no shots")

    inputs: list[str] = []
    labels: list[str] = []
    total = 0
    for idx, shot in enumerate(shots):
        shot_dir = resolve_repo_path(shot["output_dir"])
        total += check_shot_frames(shot, shot_dir)
        inputs += ["-framerate", str(fps), "-start_number", "1",
                   "-i", str(shot_dir / "frame_%04d.png")]
        labels.append(f"[{idx}:v]")

    n = len(shots)
    cmd = ["ffmpeg", "-y", *inputs]
    if audio:
        cmd += ["-i", str(audio)]
    cmd += ["-filter_complex", "".join(labels) + f"concat=n={n}:v=1:a=0[v]", "-map", "[v]"]
    if audio:
        cmd += ["-map", f"{n}:a", "-af", "apad"]
    cmd += _video_codec_opts(s)
    if audio:
        cmd += _audio_codec_opts(s)
    cmd += ["-r", str(fps), str(output)]
    return cmd, total, fps


def run_ffmpeg(cmd: list[str], dry_run: bool) -> None:
    print(subprocess.list2cmdline(cmd))
    if dry_run:
        return
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print("FFmpeg stderr (tail):")
        print(res.stderr[-3000:])
        sys.exit(res.returncode)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Assemble frames + audio into MP4")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", type=Path, help="Directory of frame_NNNN.png")
    mode.add_argument("--manifest", type=Path, help="Episode manifest; concatenates all shots in order")
    ap.add_argument("--output", type=Path, required=True, help="Output MP4 path")
    ap.add_argument("--fps", type=int, default=24, help="Frame rate for --input mode (ignored with --manifest)")
    ap.add_argument("--audio", type=Path, default=None, help="Optional audio file (WAV/MP3/AAC)")
    ap.add_argument("--dry-run", action="store_true", help="Print the ffmpeg command and exit")
    args = ap.parse_args(argv)

    settings = _ffmpeg_settings()
    audio = _require_audio(args.audio)
    output = resolve_repo_path(args.output)
    if not args.dry_run:
        output.parent.mkdir(parents=True, exist_ok=True)

    if args.input:
        input_dir = resolve_repo_path(args.input)
        cmd = build_input_cmd(input_dir, output, args.fps, audio, settings)
        print(f"Assembling {input_dir} -> {output}")
        run_ffmpeg(cmd, args.dry_run)
    else:
        manifest_path = resolve_repo_path(args.manifest)
        cmd, total, fps = build_manifest_cmd(manifest_path, output, audio, settings)
        print(f"Assembling {manifest_path} -> {output}: {total} frames at {fps} fps "
              f"(expected {total / fps:.2f} s)")
        run_ffmpeg(cmd, args.dry_run)

    print(("Dry run, nothing written" if args.dry_run else f"Done: {output}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
