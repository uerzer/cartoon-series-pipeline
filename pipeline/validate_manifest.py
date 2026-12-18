#!/usr/bin/env python3
"""Validate an episode manifest against the project directive.

Directive checked here:
  - render_fps 24; total duration 150-180 s (3600-4320 frames)
  - 24-36 shots; acts 1, 2 and 3 all present
  - at least 3 distinct scenes
  - camera variety: establish_wide, medium_two_shot, close_reaction and
    dolly_track must all appear; orbit is allowed; no other camera names
  - contiguous, non-overlapping inclusive frame ranges starting at frame 0
  - no two consecutive shots with the same scene + camera + action
  - no repeated (action, dialogue) pair anywhere in the episode

Usage: python pipeline/validate_manifest.py builds/e01/manifest.json
Exit code 0 when the manifest passes, 1 otherwise.
"""

import argparse
import json
import sys
from pathlib import Path

RENDER_FPS = 24
MIN_SECONDS, MAX_SECONDS = 150, 180
MIN_FRAMES, MAX_FRAMES = MIN_SECONDS * RENDER_FPS, MAX_SECONDS * RENDER_FPS  # 3600, 4320
MIN_SHOTS, MAX_SHOTS = 24, 36
REQUIRED_ACTS = {1, 2, 3}
MIN_SCENES = 3
REQUIRED_CAMERAS = {"establish_wide", "medium_two_shot", "close_reaction", "dolly_track"}
ALLOWED_CAMERAS = REQUIRED_CAMERAS | {"orbit"}
REQUIRED_KEYS = (
    "shot_id", "act", "scene", "characters", "camera", "start_frame",
    "end_frame", "frame_count", "action", "dialogue", "audio_cue",
)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate(manifest: dict) -> list[str]:
    """Return a list of human-readable failures (empty list means pass)."""
    fails: list[str] = []

    shots = manifest.get("shots")
    if not isinstance(shots, list) or not shots:
        return ["manifest has no 'shots' list"]

    if manifest.get("render_fps") != RENDER_FPS:
        fails.append(f"render_fps is {manifest.get('render_fps')!r}, directive requires {RENDER_FPS}")

    if not MIN_SHOTS <= len(shots) <= MAX_SHOTS:
        fails.append(f"shot count is {len(shots)}, directive requires {MIN_SHOTS}-{MAX_SHOTS}")

    total_frames = 0
    expected_start = 0
    seen_ids: set[str] = set()
    for idx, shot in enumerate(shots, start=1):
        label = str(shot.get("shot_id", f"shot #{idx}"))
        missing = [k for k in REQUIRED_KEYS if k not in shot]
        if missing:
            fails.append(f"{label}: missing keys {', '.join(missing)}")
            continue

        if label in seen_ids:
            fails.append(f"{label}: duplicate shot_id")
        seen_ids.add(label)

        start, end, count = shot["start_frame"], shot["end_frame"], shot["frame_count"]
        if not (_is_int(start) and _is_int(end) and _is_int(count)):
            fails.append(f"{label}: start_frame, end_frame and frame_count must be integers")
            continue

        if end < start:
            fails.append(f"{label}: end_frame {end} is before start_frame {start}")
        if count != end - start + 1:
            fails.append(f"{label}: frame_count {count} != end - start + 1 ({end - start + 1})")
        if start != expected_start:
            fails.append(
                f"{label}: frame range not contiguous, starts at {start} "
                f"but previous shot ends at {expected_start - 1} (expected start {expected_start})"
            )
        expected_start = end + 1
        total_frames += count

        if not shot.get("characters"):
            fails.append(f"{label}: no characters listed")
        if not str(shot.get("action", "")).strip():
            fails.append(f"{label}: empty action")

    seconds = total_frames / RENDER_FPS
    if not MIN_FRAMES <= total_frames <= MAX_FRAMES:
        fails.append(
            f"total duration is {total_frames} frames ({seconds:.1f} s), "
            f"directive requires {MIN_FRAMES}-{MAX_FRAMES} frames ({MIN_SECONDS}-{MAX_SECONDS} s)"
        )

    acts = {shot.get("act") for shot in shots}
    for act in sorted(REQUIRED_ACTS - acts):
        fails.append(f"act {act} is missing")

    scenes = {shot.get("scene") for shot in shots} - {None, ""}
    if len(scenes) < MIN_SCENES:
        fails.append(f"only {len(scenes)} distinct scene(s), directive requires at least {MIN_SCENES}")

    cameras = {shot.get("camera") for shot in shots}
    for cam in sorted(cameras - ALLOWED_CAMERAS, key=str):
        fails.append(f"unknown camera '{cam}' (allowed: {', '.join(sorted(ALLOWED_CAMERAS))})")
    for cam in sorted(REQUIRED_CAMERAS - cameras):
        fails.append(f"camera '{cam}' is never used")

    for prev, cur in zip(shots, shots[1:]):
        if all(k in prev and k in cur for k in ("scene", "camera", "action")):
            if (prev["scene"], prev["camera"], prev["action"]) == (cur["scene"], cur["camera"], cur["action"]):
                fails.append(
                    f"{cur.get('shot_id')} repeats {prev.get('shot_id')} "
                    f"(same scene, camera and action back to back)"
                )

    first_seen: dict[tuple, str] = {}
    for shot in shots:
        if "action" not in shot or "dialogue" not in shot:
            continue
        key = (shot["action"], shot["dialogue"])
        label = str(shot.get("shot_id"))
        if key in first_seen:
            fails.append(f"{label} repeats the action+dialogue of {first_seen[key]}")
        else:
            first_seen[key] = label

    return fails


def summary(manifest: dict) -> str:
    shots = manifest.get("shots", [])
    frames = sum(s.get("frame_count", 0) for s in shots if isinstance(s.get("frame_count"), int))
    scenes = sorted({s.get("scene") for s in shots if s.get("scene")})
    cameras = sorted({s.get("camera") for s in shots if s.get("camera")})
    acts = sorted({s.get("act") for s in shots if s.get("act") is not None}, key=str)
    return (
        f"{len(shots)} shots, {frames} frames, {frames / RENDER_FPS:.1f} s @ {manifest.get('render_fps')} fps; "
        f"acts {acts}; scenes {scenes}; cameras {cameras}"
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate an episode manifest against the directive")
    ap.add_argument("manifest", type=Path, help="Path to builds/eNN/manifest.json")
    args = ap.parse_args(argv)

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    fails = validate(manifest)
    if fails:
        print(f"FAIL {args.manifest}: {len(fails)} problem(s)")
        for f in fails:
            print(f"  - {f}")
        return 1
    print(f"PASS {args.manifest}: {summary(manifest)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
