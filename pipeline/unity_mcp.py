#!/usr/bin/env python3
"""Drive Unity via MCP / CLI to stage shots and record frames.

Uses the Unity CLI `unity mcp` server (Unity 6 replacement for the deprecated
in-editor MCP server) to open the project, load a scene, place characters,
animate, and capture frames via Unity Recorder.
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


UNITY_EDITOR = r"C:\Program Files\Unity\Hub\Editor\6000.x.x\Editor\Unity.exe"  # update


def run_unity_batch(project: str, method: str, args_json: dict):
    """Launch Unity in batch mode and execute an editor method via MCP."""
    cmd = [
        UNITY_EDITOR,
        "-quit",
        "-batchmode",
        "-projectPath", project,
        "-executeMethod", method,
        "-args", json.dumps(args_json),
    ]
    print(f"Running Unity: {method}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("Unity stderr:", res.stderr[-2000:])
        sys.exit(res.returncode)
    print("Unity stdout:", res.stdout[-1000:])


def render_shot(manifest_path: Path, unity_project: str):
    manifest = json.loads(manifest_path.read_text())
    for shot in manifest["shots"]:
        print(f"Rendering {shot['shot_id']} — {shot['action']}")
        payload = {
            "shot_id": shot["shot_id"],
            "scene": shot["scene"],
            "characters": shot["characters"],
            "camera": shot["camera"],
            "start_frame": shot["start_frame"],
            "end_frame": shot["end_frame"],
            "output_dir": shot["output_dir"],
        }
        run_unity_batch(unity_project, "CartoonPipeline.RenderShot", payload)


def main():
    ap = argparse.ArgumentParser(description="Render shots via Unity MCP / batch mode")
    ap.add_argument("--manifest", type=Path, required=True, help="Path to shot manifest JSON")
    ap.add_argument("--unity-project", type=Path, default=Path("../unity"), help="Unity project path")
    args = ap.parse_args()

    render_shot(args.manifest, str(args.unity_project.resolve()))
    print("All shots rendered.")


if __name__ == "__main__":
    main()
