#!/usr/bin/env python3
"""Build a render manifest (builds/eNN/manifest.json) from a shot template.

Template format (JSON):
  {
    "title": "optional",
    "shots": [
      {"act": 1, "scene": "workshop", "characters": ["santa_clay"],
       "camera": "establish_wide", "frame_count": 144, "action": "...",
       "dialogue": "...", "audio_cue": "..."},
      ...
    ]
  }

Frame ranges are inclusive. Without explicit start_frame/end_frame, each shot
starts where the previous one ended + 1 and spans frame_count frames.
If a template gives start_frame/end_frame explicitly they are used as-is.

All values are deterministic. There is no timestamp unless --stamp is given.
Output paths are repo-root-relative in the manifest.
"""

import argparse
import json
import sys
from pathlib import Path

from common import load_config, resolve_repo_path, display_path
from validate_manifest import validate, summary


def build_manifest(episode: int, template: dict, cfg: dict, builds_dir: Path, stamp: str | None = None) -> dict:
    project = cfg.get("project", {})
    resolution = project.get("resolution", {})
    manifest = {
        "episode": episode,
        "title": template.get("title", ""),
        "fps": int(project.get("target_fps", 12)),
        "render_fps": int(project.get("render_fps", 24)),
        "resolution": [int(resolution.get("width", 1920)), int(resolution.get("height", 1080))],
        "style_kit": project.get("style_kit", "claymation_v1"),
        "shots": [],
    }
    if stamp:
        manifest["created_at"] = stamp

    episode_dir = builds_dir / f"e{episode:02d}"
    cursor = 0
    for i, s in enumerate(template.get("shots", []), start=1):
        shot_id = f"e{episode:02d}_s{i:02d}"
        start = int(s.get("start_frame", cursor))
        if "end_frame" in s:
            end = int(s["end_frame"])
            if "frame_count" in s and int(s["frame_count"]) != end - start + 1:
                sys.exit(f"{shot_id}: frame_count {s['frame_count']} disagrees with start/end {start}-{end}")
        elif "frame_count" in s:
            end = start + int(s["frame_count"]) - 1
        else:
            sys.exit(f"{shot_id}: needs frame_count or end_frame")

        shot = {
            "shot_id": shot_id,
            "act": int(s.get("act", 0)),
            "scene": s.get("scene", ""),
            "characters": list(s.get("characters", [])),
            "camera": s.get("camera", ""),
            "start_frame": start,
            "end_frame": end,
            "frame_count": end - start + 1,
            "action": s.get("action", ""),
            "dialogue": s.get("dialogue", ""),
            "audio_cue": s.get("audio_cue", ""),
            "output_dir": display_path(episode_dir / "shots" / f"s{i:02d}"),
        }
        manifest["shots"].append(shot)
        cursor = end + 1

    return manifest


def main(argv=None) -> int:
    cfg = load_config()
    default_builds = resolve_repo_path(cfg.get("paths", {}).get("builds_dir", "builds"))

    ap = argparse.ArgumentParser(description="Build shot manifest for the Unity cartoon pipeline")
    ap.add_argument("--episode", type=int, required=True, help="Episode number, e.g. 1 for e01")
    ap.add_argument("--shots", type=Path, required=True, help="Shot template JSON (see templates/)")
    ap.add_argument("--output", type=Path, default=None,
                    help="Manifest path (default: <builds_dir>/eNN/manifest.json)")
    ap.add_argument("--builds-dir", type=Path, default=None,
                    help="Builds root (default: paths.builds_dir from config.yaml)")
    ap.add_argument("--stamp", default=None,
                    help="Optional created_at value to embed (e.g. 2026-12-18T00:00:00Z). Omitted by default.")
    ap.add_argument("--strict", action="store_true",
                    help="Exit non-zero if the directive validation fails (default: warn only)")
    args = ap.parse_args(argv)

    builds_dir = resolve_repo_path(args.builds_dir) if args.builds_dir else default_builds
    output = resolve_repo_path(args.output) if args.output else builds_dir / f"e{args.episode:02d}" / "manifest.json"
    template = json.loads(resolve_repo_path(args.shots).read_text(encoding="utf-8"))

    manifest = build_manifest(args.episode, template, cfg, builds_dir, args.stamp)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Manifest written: {output}")
    print(f"  {summary(manifest)}")

    fails = validate(manifest)
    if fails:
        label = "ERROR" if args.strict else "WARNING"
        print(f"{label}: manifest fails directive validation ({len(fails)} problem(s)):")
        for f in fails:
            print(f"  - {f}")
        if args.strict:
            return 1
    else:
        print("Directive validation: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
