#!/usr/bin/env python3
"""Drive Unity via batch mode / MCP to stage shots and record frames.

Reads pipeline/config.yaml, auto-detects installed Unity 6 Editor under
Unity Hub if needed, and invokes CartoonPipeline.CartoonPipeline.RenderShot.
Supports --mock-render for end-to-end pipeline verification without Unity.
"""

import argparse
import glob
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parent / "config.yaml"


def has_live_unity_cli(project: str) -> bool:
    """Return True if Unity CLI (`unity`) reports a ready live Editor for `project`."""
    unity_cli = shutil.which("unity")
    if not unity_cli:
        return False
    try:
        res = subprocess.run(
            [unity_cli, "status", "--project-path", project, "--format", "json"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if res.returncode != 0:
            return False
        payload = json.loads(res.stdout)
        instances = payload.get("data", {}).get("instances", [])
        return any(inst.get("state") == "ready" for inst in instances)
    except Exception:
        return False


def run_unity_live_cli(project: str, args_json: dict):
    """Render shot directly inside the live open Unity Editor via `unity command script run`."""
    unity_cli = shutil.which("unity")
    assert unity_cli is not None
    temp_dir = Path(project) / "Temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    args_file = temp_dir / "current_shot_args.json"
    args_file.write_text(json.dumps(args_json), encoding="utf-8")

    cmd = [
        unity_cli,
        "command",
        "script",
        "run",
        "--file",
        "AgentScripts/InvokeRenderShot.cs",
        "--entry",
        "InvokeRenderShot.Run",
        "--timeout",
        "300",
        "--project-path",
        project,
        "--format",
        "json",
    ]
    max_retries = 3
    res = None
    for attempt in range(1, max_retries + 1):
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=320)
        if res.returncode == 0:
            try:
                out = json.loads(res.stdout)
                print(out.get("result", res.stdout.strip()))
            except Exception:
                print(res.stdout.strip())
            return
        print(f"[Unity CLI] Attempt {attempt}/{max_retries} failed (code {res.returncode}). Retrying in 3s...", file=sys.stderr)
        if attempt < max_retries:
            time.sleep(3)
    if res is not None:
        print("Unity CLI stdout:", res.stdout[-2000:], file=sys.stderr)
        print("Unity CLI stderr:", res.stderr[-2000:], file=sys.stderr)
        sys.exit(res.returncode)


def load_config(config_path: Path = DEFAULT_CONFIG) -> dict:
    if config_path.exists():
        return yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    return {}


def find_unity_editor(cfg: dict) -> str | None:
    configured = cfg.get("unity", {}).get("editor_path", "")
    if configured and "6000.x.x" not in configured and Path(configured).exists():
        return configured

    candidates = sorted(
        glob.glob(r"C:\Program Files\Unity\Hub\Editor\*\Editor\Unity.exe"),
        reverse=True,
    )
    return candidates[0] if candidates else None


def run_unity_batch(unity_exe: str, project: str, method: str, args_json: dict):
    """Launch Unity in batch mode and execute an editor method."""
    cmd = [
        unity_exe,
        "-quit",
        "-batchmode",
        "-projectPath", project,
        "-executeMethod", method,
        "-args", json.dumps(args_json),
    ]
    print(f"Running Unity batch: {method}")
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        print("Unity stderr:", res.stderr[-2000:], file=sys.stderr)
        sys.exit(res.returncode)
    if res.stdout:
        print("Unity stdout:", res.stdout[-1000:])


def mock_render_shot(shot: dict, resolution: list[int], fps: int):
    """Generate deterministic placeholder PNG frames via FFmpeg for pipeline verification."""
    out_dir = Path(shot["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    num_frames = max(1, int(shot["end_frame"]) - int(shot["start_frame"]) + 1)
    w, h = resolution
    duration = num_frames / float(fps)

    palette = ["#c94a38", "#2d6a4f", "#3a5a8c", "#8d5b4c"]
    idx = sum(ord(c) for c in shot["shot_id"]) % len(palette)
    color = palette[idx]

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "lavfi",
        "-i", f"color=c={color}:s={w}x{h}:r={fps}:d={duration:.4f}",
        "-frames:v", str(num_frames),
        "-start_number", "0",
        str(out_dir / "frame_%04d.png"),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("Mock render FFmpeg stderr:", res.stderr[-2000:])
        sys.exit(res.returncode)
    print(f"[MOCK] Rendered {num_frames} frames -> {out_dir}")


def render_shots(manifest_path: Path, unity_project: Path, mock_render: bool = False):
    cfg = load_config()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    resolution = manifest.get("resolution", [1920, 1080])
    target_fps = manifest.get("fps", 12)
    render_fps = manifest.get("render_fps", 24)

    project_str = str(unity_project.resolve())
    use_live_cli = False
    unity_exe = None
    if not mock_render:
        use_live_cli = has_live_unity_cli(project_str)
        if use_live_cli:
            print(f"[Unity CLI] Connected to live Unity Editor for {project_str}")
        else:
            unity_exe = find_unity_editor(cfg)
            if not unity_exe:
                print(
                    "[ERROR] Unity.exe not found under C:\\Program Files\\Unity\\Hub\\Editor\\*\\Editor\\Unity.exe.\n"
                    "Install Unity 6 LTS via Unity Hub, update pipeline/config.yaml, or pass --mock-render to test the pipeline.",
                    file=sys.stderr,
                )
                sys.exit(1)

    for shot in manifest["shots"]:
        print(f"Rendering {shot['shot_id']} — {shot['action']}")
        if mock_render:
            mock_render_shot(shot, resolution, render_fps)
        else:
            payload = {
                "shot_id": shot["shot_id"],
                "scene": shot["scene"],
                "characters": shot["characters"],
                "camera": shot["camera"],
                "start_frame": shot["start_frame"],
                "end_frame": shot["end_frame"],
                "action": shot.get("action", "idle"),
                "output_dir": str(Path(shot["output_dir"]).resolve()),
                "width": resolution[0],
                "height": resolution[1],
                "target_fps": target_fps,
                "render_fps": render_fps,
            }
            if use_live_cli:
                run_unity_live_cli(project_str, payload)
            else:
                assert unity_exe is not None
                run_unity_batch(
                    unity_exe,
                    project_str,
                    "CartoonPipeline.CartoonPipeline.RenderShot",
                    payload,
                )


def main():
    ap = argparse.ArgumentParser(description="Render shots via Unity batch mode")
    ap.add_argument("--manifest", type=Path, required=True, help="Path to shot manifest JSON")
    ap.add_argument("--unity-project", type=Path, default=Path("unity"), help="Unity project path")
    ap.add_argument("--mock-render", action="store_true", help="Generate deterministic FFmpeg placeholder frames instead of launching Unity")
    args = ap.parse_args()

    render_shots(args.manifest, args.unity_project, mock_render=args.mock_render)
    print("All shots rendered.")


if __name__ == "__main__":
    main()
