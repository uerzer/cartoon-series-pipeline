#!/usr/bin/env python3
"""Generate a structured shot manifest for a cartoon series episode.

Reads an approved episode outline and emits JSON that drives Unity rendering.
All values are deterministic — no LLM inference here.
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path


def build_manifest(episode: int, shots_json: Path, output: Path) -> dict:
    shots = json.loads(shots_json.read_text())
    manifest = {
        "episode": episode,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "fps": 12,
        "render_fps": 24,
        "resolution": [1920, 1080],
        "style_kit": "claymation_v1",
        "shots": [],
    }

    for i, s in enumerate(shots.get("shots", [])):
        shot = {
            "shot_id": f"e{episode:02d}_s{i+1:02d}",
            "scene": s.get("scene", "default_set"),
            "characters": s.get("characters", []),
            "camera": s.get("camera", "master_cam"),
            "start_frame": s.get("start_frame", 0),
            "end_frame": s.get("end_frame", 120),
            "action": s.get("action", "idle"),
            "dialogue": s.get("dialogue", ""),
            "audio_cue": s.get("audio_cue", ""),
            "output_dir": f"builds/e{episode:02d}/shots/{f's{i+1:02d}'}",
        }
        manifest["shots"].append(shot)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2))
    print(f"Manifest written: {output} ({len(manifest['shots'])} shots)")
    return manifest


def main():
    ap = argparse.ArgumentParser(description="Build shot manifest for Unity cartoon pipeline")
    ap.add_argument("--episode", type=int, required=True, help="Episode number")
    ap.add_argument("--shots", type=Path, required=True, help="Path to shot template JSON")
    ap.add_argument("--output", type=Path, default=None, help="Output manifest path")
    args = ap.parse_args()

    if args.output is None:
        args.output = Path(f"builds/e{args.episode:02d}/manifest.json")

    build_manifest(args.episode, args.shots, args.output)


if __name__ == "__main__":
    main()
