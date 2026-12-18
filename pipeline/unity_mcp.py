#!/usr/bin/env python3
"""Render shots from a manifest by launching Unity in batch mode.

For every shot (in manifest order, or only --shot ID):
  1. writes <output_dir>/shot.json with an absolute output_dir
  2. runs:
       <Unity.exe> -batchmode -quit -projectPath <unity dir>
           -executeMethod CartoonPipeline.RenderShot
           -shotJson <abs shot.json> -logFile <abs shot dir>/unity.log
  3. checks that frame_0001.png .. frame_NNNN.png exist in output_dir

Unity writes frames itself (1-based, per shot). Batch mode does not always
report failures through the exit code, so the frame count check is the real
success test.

Editor resolution order: --unity-editor > UNITY_EDITOR env > config unity.editor_path
> newest C:/Program Files/Unity/Hub/Editor/*/Editor/Unity.exe.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from common import REPO_ROOT, load_config, resolve_repo_path

UNITY_HUB_EDITOR_DIR = Path("C:/Program Files/Unity/Hub/Editor")
UNITY_METHOD = "CartoonPipeline.RenderShot"
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)([a-z]+)(\d+)$")  # e.g. 6000.6.12f1


def version_key(dirname: str) -> tuple:
    """Numeric sort key so 6000.6.12f1 > 6000.6.9f1 (string sort gets this wrong)."""
    m = VERSION_RE.match(dirname)
    if not m:
        return (-1, -1, -1, "", -1)
    major, minor, patch, kind, build = m.groups()
    return (int(major), int(minor), int(patch), kind, int(build))


def detect_editor() -> Path:
    candidates = [p for p in UNITY_HUB_EDITOR_DIR.glob("*/Editor/Unity.exe") if VERSION_RE.match(p.parent.parent.name)]
    if not candidates:
        sys.exit(
            f"No Unity editor found under {UNITY_HUB_EDITOR_DIR}. "
            "Pass --unity-editor, set UNITY_EDITOR, or set unity.editor_path in pipeline/config.yaml."
        )
    return max(candidates, key=lambda p: version_key(p.parent.parent.name))


def resolve_editor(cli_value: str | None, cfg: dict) -> tuple[Path, str]:
    if cli_value:
        return Path(cli_value), "--unity-editor"
    env_value = os.environ.get("UNITY_EDITOR")
    if env_value:
        return Path(env_value), "UNITY_EDITOR env"
    cfg_value = (cfg.get("unity", {}) or {}).get("editor_path")
    if cfg_value:
        return Path(cfg_value), "config.yaml unity.editor_path"
    return detect_editor(), "auto-detected (newest Hub install)"


def shot_payload(shot: dict, manifest: dict, shot_dir: Path) -> dict:
    return {
        "shot_id": shot["shot_id"],
        "act": shot.get("act"),
        "scene": shot["scene"],
        "characters": shot["characters"],
        "camera": shot["camera"],
        "start_frame": shot["start_frame"],
        "end_frame": shot["end_frame"],
        "frame_count": shot["frame_count"],
        "action": shot["action"],
        "dialogue": shot.get("dialogue", ""),
        "audio_cue": shot.get("audio_cue", ""),
        "output_dir": str(shot_dir),
        "fps": manifest["render_fps"],
        "resolution": manifest["resolution"],
    }


def count_frames(shot_dir: Path) -> int:
    return len(list(shot_dir.glob("frame_[0-9][0-9][0-9][0-9].png")))


def preflight(shots, project: Path) -> list:
    """Return style-kit assets the shots need that are missing on disk."""
    missing = []
    for shot in shots:
        need = [project / "Assets" / "Scenes" / f"{shot['scene']}.unity"]
        need += [project / "Assets" / "Characters" / f"{c}.prefab" for c in shot.get("characters", [])]
        for path in need:
            rel = path.relative_to(project).as_posix()
            if not path.is_file() and rel not in missing:
                missing.append(rel)
    return missing


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render shots via Unity batch mode")
    ap.add_argument("--manifest", type=Path, required=True, help="Path to builds/eNN/manifest.json")
    ap.add_argument("--shot", default=None, help="Render only this shot_id (e.g. e01_s03)")
    ap.add_argument("--unity-project", type=Path, default=REPO_ROOT / "unity",
                    help="Unity project folder (default: <repo>/unity)")
    ap.add_argument("--unity-editor", default=None, help="Path to Unity.exe (overrides everything else)")
    ap.add_argument("--dry-run", action="store_true",
                    help="Print the shot.json payloads and Unity commands without launching Unity or writing files")
    ap.add_argument("--skip-preflight", action="store_true",
                    help="Do not check that scenes/prefabs exist before launching Unity")
    args = ap.parse_args(argv)

    cfg = load_config()
    editor, editor_source = resolve_editor(args.unity_editor, cfg)
    if not args.dry_run and not editor.is_file():
        sys.exit(f"Unity editor not found: {editor} (source: {editor_source})")

    project = resolve_repo_path(args.unity_project)
    if not project.is_dir():
        sys.exit(f"Unity project folder not found: {project}")

    manifest_path = resolve_repo_path(args.manifest)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shots = manifest["shots"]
    if args.shot:
        shots = [s for s in shots if s["shot_id"] == args.shot]
        if not shots:
            ids = ", ".join(s["shot_id"] for s in manifest["shots"])
            sys.exit(f"Shot '{args.shot}' not in manifest. Available: {ids}")

    if not args.skip_preflight:
        missing = preflight(shots, project)
        if missing:
            print(f"Preflight FAILED: {len(missing)} style-kit asset(s) missing under {project}:")
            for m in missing:
                print(f"  - {m}")
            print("Build the style kit first (see OPUS_PLAN_STATUS.md), or pass --skip-preflight.")
            return 1
        print("Preflight: all scenes and prefabs present.")

    print(f"Unity editor: {editor} ({editor_source})")
    print(f"Unity project: {project}")
    print(f"Method: {UNITY_METHOD}")
    print(f"Shots: {len(shots)}{' (dry run, nothing launched)' if args.dry_run else ''}")

    for shot in shots:
        shot_dir = resolve_repo_path(shot["output_dir"])
        shot_json = shot_dir / "shot.json"
        log_path = shot_dir / "unity.log"
        payload = shot_payload(shot, manifest, shot_dir)
        cmd = [
            str(editor), "-batchmode", "-quit",
            "-projectPath", str(project),
            "-executeMethod", UNITY_METHOD,
            "-shotJson", str(shot_json),
            "-logFile", str(log_path),
        ]
        print(f"\n[{shot['shot_id']}] {shot['action']} ({shot['frame_count']} frames) -> {shot_dir}")
        if args.dry_run:
            print(f"  shot.json: {json.dumps(payload)}")
            print(f"  command:   {subprocess.list2cmdline(cmd)}")
            continue

        shot_dir.mkdir(parents=True, exist_ok=True)
        shot_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print("  running Unity...")
        res = subprocess.run(cmd)
        produced = count_frames(shot_dir)
        if res.returncode != 0 or produced != shot["frame_count"]:
            sys.exit(
                f"[{shot['shot_id']}] render failed: exit code {res.returncode}, "
                f"{produced}/{shot['frame_count']} frames in {shot_dir}. See {log_path}"
            )
        print(f"  ok: {produced} frames")

    print("\nAll requested shots rendered." if not args.dry_run else "\nDry run complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
