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


def validate_manifest(manifest_path: Path) -> list:
    """Validate an episode manifest against the Stage 5 contract
    (design/PIPELINE_SPEC.md): 24-36 shots, 2880-4320 frames @ 24fps,
    3.5-7.5s shots, frame continuity, known scenes/characters/actions,
    camera grammar, socket contracts and output_dir layout."""
    errors = []
    warnings = []
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as ex:
        return [f"manifest unreadable: {ex}"]

    valid_scenes = {"workshop_interior", "village_square"}
    valid_characters = {"santa_clay", "elf_clay", "reindeer_clay"}
    valid_actions = {
        # DirectShot choreography (unity/Assets/Editor/CartoonPipeline.cs)
        "workshop_discovery", "workshop_prep", "wave_greeting", "gift_handoff",
        "sleigh_board_and_rev", "sleigh_departure", "reindeer_warmup", "tree_lighting",
        # Reusable choreography action library (spec Stage 5 + shot beats)
        "idle_breathe", "walk_waddle", "scurry_hop", "quadruped_walk",
        "quadruped_prance_rear", "sleigh_taxi_and_climb", "pickup_to_socket",
        "handoff_arc", "board_seat", "belly_chuckle", "cheer_jump",
        "head_turn_look_at", "antler_nod_and_nose_glow", "inspect_and_pickup",
        "scurry_carry", "warm_supervise",
    }
    valid_cameras = {
        # Camera grammar presets (choreographed dolly via Camera.main)
        "establish_wide", "medium_two_shot", "close_reaction",
        "low_angle_hero_launch", "tracking_flyby",
        # Deterministic scene cameras present in both .unity scenes
        "master_cam", "closeup_cam", "wide_cam", "tracking_cam",
    }
    valid_sockets = {
        "GiftCarrySocket", "GiftHold", "HeroGiftSocket", "HeroGiftSlot",
        "SeatSocket", "SantaSeatSlot", "HitchSocket", "NoseSocket",
    }

    if manifest.get("style_kit") != "pottery_clay_v2":
        errors.append(f"style_kit={manifest.get('style_kit')!r} != 'pottery_clay_v2'")
    if manifest.get("fps") != 12 or manifest.get("render_fps") != 24:
        errors.append(f"fps/render_fps must be 12/24, got {manifest.get('fps')}/{manifest.get('render_fps')}")
    if manifest.get("resolution") != [1920, 1080]:
        errors.append(f"resolution must be [1920, 1080], got {manifest.get('resolution')}")
    if not isinstance(manifest.get("title"), str) or not manifest.get("title"):
        warnings.append("missing episode title")

    shots = manifest.get("shots", [])
    n = len(shots)
    if not (24 <= n <= 36):
        errors.append(f"shot count {n} outside 24-36")

    total = 0
    prev_end = -1
    episode = manifest.get("episode", 0)
    seen_ids = set()
    for idx, s in enumerate(shots, 1):
        sid = s.get("shot_id", f"<shot {idx}>")
        exp_sid = f"e{episode:02d}_s{idx:02d}"
        if sid != exp_sid:
            errors.append(f"{sid}: shot_id != expected '{exp_sid}'")
        if sid in seen_ids:
            errors.append(f"{sid}: duplicate shot_id")
        seen_ids.add(sid)

        sf, ef = s.get("start_frame"), s.get("end_frame")
        if not isinstance(sf, int) or not isinstance(ef, int) or ef < sf:
            errors.append(f"{sid}: bad frame range {sf}..{ef}")
            continue
        frames = ef - sf + 1
        total += frames
        if not (84 <= frames <= 180):
            errors.append(f"{sid}: {frames} frames outside 3.5-7.5s @24fps (84-180)")
        if sf != prev_end + 1:
            errors.append(f"{sid}: start_frame {sf} not continuous (previous end {prev_end})")
        prev_end = ef

        if s.get("act") not in (1, 2, 3):
            errors.append(f"{sid}: act {s.get('act')!r} outside 1-3")
        if s.get("scene") not in valid_scenes:
            errors.append(f"{sid}: unknown scene {s.get('scene')!r}")
        chars = s.get("characters", [])
        if not chars or not set(chars) <= valid_characters:
            errors.append(f"{sid}: characters {chars} not a subset of {sorted(valid_characters)}")
        if s.get("camera") not in valid_cameras:
            errors.append(f"{sid}: camera {s.get('camera')!r} not in grammar/scene set")
        if s.get("action") not in valid_actions:
            errors.append(f"{sid}: action {s.get('action')!r} not in choreography library")

        exp_out = f"builds/e{episode:02d}/shots/s{idx:02d}"
        if s.get("output_dir") != exp_out:
            errors.append(f"{sid}: output_dir {s.get('output_dir')!r} != {exp_out!r}")

        for b in s.get("beats", []):
            actor = b.get("actor")
            if actor not in set(chars) | {"sleigh"}:
                errors.append(f"{sid}: beat actor {actor!r} not in shot characters")
            if b.get("action") not in valid_actions:
                errors.append(f"{sid}: beat action {b.get('action')!r} not in choreography library")
            ur = b.get("u_range")
            if ur is not None and (len(ur) != 2 or not (0.0 <= ur[0] <= ur[1] <= 1.0)):
                errors.append(f"{sid}: beat u_range {ur!r} invalid")
            socket = b.get("socket")
            if socket is not None:
                base = socket.split(":", 1)[-1]
                if base not in valid_sockets:
                    errors.append(f"{sid}: beat socket {socket!r} violates socket contract")

    if not (2880 <= total <= 4320):
        errors.append(f"total frames {total} outside 2880-4320 @24fps (120-180s)")

    print(f"Validated {manifest_path}: {n} shots, {total} frames ({total / 24:.2f}s @ 24fps), "
          f"{len(errors)} errors, {len(warnings)} warnings")
    for e in errors:
        print(f"  ERROR: {e}")
    for w in warnings:
        print(f"  WARN: {w}")
    return errors


def main():
    ap = argparse.ArgumentParser(description="Build/validate shot manifest for Unity cartoon pipeline")
    ap.add_argument("--validate", type=Path, default=None, help="Validate an existing manifest against the Stage 5 contract")
    ap.add_argument("--episode", type=int, default=None, help="Episode number")
    ap.add_argument("--shots", type=Path, default=None, help="Path to shot template JSON")
    ap.add_argument("--output", type=Path, default=None, help="Output manifest path")
    args = ap.parse_args()

    if args.validate is not None:
        errors = validate_manifest(args.validate)
        sys.exit(1 if errors else 0)

    if args.episode is None or args.shots is None:
        ap.error("--episode and --shots are required (or pass --validate)")

    if args.output is None:
        args.output = Path(f"builds/e{args.episode:02d}/manifest.json")

    build_manifest(args.episode, args.shots, args.output)


if __name__ == "__main__":
    main()
