#!/usr/bin/env python3
"""Generate the e06 v2 long-form episode manifest (PIPELINE_SPEC.md Stage 5).

Episode 6 — "The Last Sleigh Run": 3 acts / 30 shots / 3612 frames @ 24fps (150.5s).
Deterministic: no randomness, no LLM inference. Consumes the DirectShot choreography
action library implemented in unity/Assets/Editor/CartoonPipeline.cs.
"""

import json
from pathlib import Path

EPISODE = 6
TITLE = "The Last Sleigh Run"
FPS = 12
RENDER_FPS = 24
RESOLUTION = [1920, 1080]
STYLE_KIT = "pottery_clay_v2"
CHARS = ["santa_clay", "elf_clay", "reindeer_clay"]

# (act, scene, camera_preset, action, frames, dialogue, audio_cue, beats)
# Camera presets follow the Stage 5 grammar; scene camera names ("wide_cam") lock
# to the deterministic scene camera, grammar presets ride the choreographed dolly.
SHOT_TABLE = [
    # ---- Act 1: The Last Parcel (workshop_interior) ----
    (1, "workshop_interior", "establish_wide", "workshop_discovery", 156,
     "Kiln's cooling, little one. One parcel left before the run.",
     "workshop_hearth_bells.wav",
     [{"actor": "elf_clay", "action": "inspect_and_pickup", "target_prop": "BenchGift", "socket": "GiftCarrySocket", "u_range": [0.0, 0.68]},
      {"actor": "elf_clay", "action": "scurry_carry", "u_range": [0.68, 1.0]},
      {"actor": "santa_clay", "action": "warm_supervise"}]),
    (1, "workshop_interior", "medium_two_shot", "workshop_prep", 120,
     "Careful with the glaze — it's still singing warm.",
     "glaze_hum.wav",
     [{"actor": "elf_clay", "action": "inspect_and_pickup", "target_prop": "BenchGift", "socket": "GiftCarrySocket", "u_range": [0.0, 0.68]},
      {"actor": "elf_clay", "action": "scurry_carry", "u_range": [0.68, 1.0]},
      {"actor": "santa_clay", "action": "warm_supervise"}]),
    (1, "workshop_interior", "close_reaction", "workshop_discovery", 96,
     "It's lighter than it looks. That's how you know it's full.",
     "parcel_tap.wav",
     [{"actor": "elf_clay", "action": "head_turn_look_at", "target": "santa_clay:HeadPivot"},
      {"actor": "santa_clay", "action": "belly_chuckle"}]),
    (1, "workshop_interior", "establish_wide", "workshop_prep", 120,
     "Bells polished? Runners waxed? Reindeer fed?",
     "checklist_clay.wav",
     [{"actor": "santa_clay", "action": "warm_supervise"},
      {"actor": "elf_clay", "action": "scurry_hop", "u_range": [0.2, 0.9]},
      {"actor": "reindeer_clay", "action": "idle_breathe"}]),
    (1, "workshop_interior", "close_reaction", "workshop_discovery", 96,
     "Runners waxed! Hooves buffed! Nerves... mostly steady!",
     "hoof_shuffle.wav",
     [{"actor": "elf_clay", "action": "belly_chuckle"},
      {"actor": "reindeer_clay", "action": "head_turn_look_at", "target": "elf_clay:HeadPivot"}]),
    (1, "workshop_interior", "medium_two_shot", "workshop_prep", 108,
     "Every gift lands in the right hands. Even the heavy ones.",
     "hearth_crackle.wav",
     [{"actor": "santa_clay", "action": "warm_supervise"},
      {"actor": "elf_clay", "action": "head_turn_look_at", "target": "santa_clay:HeadPivot"}]),
    (1, "workshop_interior", "close_reaction", "workshop_discovery", 96,
     "Then let's not keep the village waiting.",
     "belt_buckle_chime.wav",
     [{"actor": "elf_clay", "action": "head_turn_look_at", "target": "sleigh:HitchSocket"},
      {"actor": "santa_clay", "action": "belly_chuckle"}]),
    (1, "workshop_interior", "medium_two_shot", "idle_breathe", 108,
     "Twenty-eight years of runs. This clay never gets old.",
     "quiet_hearth.wav",
     [{"actor": "santa_clay", "action": "idle_breathe"},
      {"actor": "elf_clay", "action": "head_turn_look_at", "target": "santa_clay:HeadPivot"},
      {"actor": "reindeer_clay", "action": "idle_breathe"}]),
    (1, "workshop_interior", "establish_wide", "workshop_prep", 120,
     "To the square! The sleigh's been dressed since dawn.",
     "door_creak_bells.wav",
     [{"actor": "santa_clay", "action": "walk_waddle", "u_range": [0.0, 0.7]},
      {"actor": "elf_clay", "action": "scurry_hop", "u_range": [0.0, 0.9]},
      {"actor": "reindeer_clay", "action": "quadruped_walk"}]),
    (1, "workshop_interior", "close_reaction", "workshop_discovery", 96,
     "Don't drop it before the snow does!",
     "parcel_bounce.wav",
     [{"actor": "elf_clay", "action": "scurry_carry", "u_range": [0.0, 1.0]},
      {"actor": "santa_clay", "action": "belly_chuckle"}]),
    # ---- Act 2: Village Farewell (village_square) ----
    (2, "village_square", "establish_wide", "wave_greeting", 156,
     "There it is — the pottery sleigh, all dressed in glaze!",
     "village_gasp.wav",
     [{"actor": "elf_clay", "action": "scurry_hop", "u_range": [0.0, 0.44]},
      {"actor": "santa_clay", "action": "wave_greeting", "u_range": [0.34, 1.0]},
      {"actor": "reindeer_clay", "action": "idle_breathe"}]),
    (2, "village_square", "medium_two_shot", "wave_greeting", 120,
     "Merry eve, everyone! The kiln's finest is aboard!",
     "crowd_warm.wav",
     [{"actor": "santa_clay", "action": "wave_greeting", "u_range": [0.34, 1.0]},
      {"actor": "elf_clay", "action": "scurry_carry", "u_range": [0.0, 0.5]}]),
    (2, "village_square", "close_reaction", "wave_greeting", 96,
     "One hero gift, packed with the whole village's wishes.",
     "ribbon_hum.wav",
     [{"actor": "elf_clay", "action": "head_turn_look_at", "target": "sleigh:HeroGiftSocket"},
      {"actor": "santa_clay", "action": "belly_chuckle"}]),
    (2, "village_square", "wide_cam", "tree_lighting", 132,
     "Light her up — the tree remembers every year!",
     "tree_switch.wav",
     [{"actor": "santa_clay", "action": "cheer_jump", "u_range": [0.35, 1.0]},
      {"actor": "elf_clay", "action": "cheer_jump", "u_range": [0.35, 1.0]},
      {"actor": "reindeer_clay", "action": "antler_nod_and_nose_glow", "u_range": [0.35, 1.0]}]),
    (2, "village_square", "medium_two_shot", "tree_lighting", 108,
     "It glows like a fresh dip of berry glaze!",
     "tree_hum.wav",
     [{"actor": "elf_clay", "action": "cheer_jump", "u_range": [0.35, 1.0]},
      {"actor": "santa_clay", "action": "head_turn_look_at", "target": "HeroChristmasTree"}]),
    (2, "village_square", "close_reaction", "tree_lighting", 96,
     "Even the old reindeer's nose is jealous.",
     "nose_pulse.wav",
     [{"actor": "reindeer_clay", "action": "antler_nod_and_nose_glow", "u_range": [0.35, 1.0]},
      {"actor": "elf_clay", "action": "belly_chuckle"}]),
    (2, "village_square", "medium_two_shot", "reindeer_warmup", 132,
     "Stretch those clay legs. Long flight to the far coast.",
     "hoof_prance.wav",
     [{"actor": "reindeer_clay", "action": "quadruped_prance_rear"},
      {"actor": "elf_clay", "action": "cheer_jump"}]),
    (2, "village_square", "close_reaction", "reindeer_warmup", 96,
     "Steady, big fellow. Your antlers are carved for this.",
     "antler_tap.wav",
     [{"actor": "reindeer_clay", "action": "quadruped_prance_rear"},
      {"actor": "santa_clay", "action": "head_turn_look_at", "target": "reindeer_clay:HeadPivot"}]),
    (2, "village_square", "establish_wide", "gift_handoff", 168,
     "Hero gift going aboard — clear the cargo deck!",
     "cargo_call.wav",
     [{"actor": "elf_clay", "action": "handoff_arc", "socket": "sleigh:HeroGiftSocket", "u_range": [0.42, 0.74]},
      {"actor": "santa_clay", "action": "head_turn_look_at", "target": "sleigh:HeroGiftSocket"},
      {"actor": "reindeer_clay", "action": "idle_breathe"}]),
    (2, "village_square", "medium_two_shot", "gift_handoff", 132,
     "A perfect arc. The sleigh didn't even bob... much.",
     "sleigh_spring.wav",
     [{"actor": "elf_clay", "action": "handoff_arc", "socket": "sleigh:HeroGiftSocket", "u_range": [0.42, 0.74]},
      {"actor": "santa_clay", "action": "belly_chuckle", "u_range": [0.74, 1.0]}]),
    (2, "village_square", "close_reaction", "gift_handoff", 108,
     "Wish it luck, little apprentice. It carries all of them.",
     "wish_whisper.wav",
     [{"actor": "elf_clay", "action": "cheer_jump", "u_range": [0.7, 1.0]},
      {"actor": "santa_clay", "action": "head_turn_look_at", "target": "sleigh:HeroGiftSocket"}]),
    (2, "village_square", "wide_cam", "antler_nod_and_nose_glow", 108,
     "The nose lights when the heart does. Watch.",
     "nose_ignite.wav",
     [{"actor": "reindeer_clay", "action": "antler_nod_and_nose_glow", "u_range": [0.2, 1.0]},
      {"actor": "elf_clay", "action": "head_turn_look_at", "target": "reindeer_clay:NoseSocket"}]),
    # ---- Act 3: The Flight (village_square) ----
    (3, "village_square", "low_angle_hero_launch", "sleigh_board_and_rev", 156,
     "Up and in! Belt the gift, mind the swan-neck!",
     "sleigh_mount.wav",
     [{"actor": "santa_clay", "action": "board_seat", "socket": "sleigh:SeatSocket", "u_range": [0.0, 0.34]},
      {"actor": "elf_clay", "action": "wave_greeting", "u_range": [0.4, 1.0]},
      {"actor": "reindeer_clay", "action": "antler_nod_and_nose_glow", "u_range": [0.48, 0.86]}]),
    (3, "village_square", "medium_two_shot", "sleigh_board_and_rev", 120,
     "Runners humming. Reins warm. We are ready.",
     "runner_rev.wav",
     [{"actor": "santa_clay", "action": "board_seat", "socket": "sleigh:SeatSocket", "u_range": [0.0, 0.34]},
      {"actor": "reindeer_clay", "action": "quadruped_prance_rear", "u_range": [0.48, 0.86]}]),
    (3, "village_square", "close_reaction", "sleigh_board_and_rev", 96,
     "Hold the bells tight, little one. I'll wave twice!",
     "bell_grip.wav",
     [{"actor": "santa_clay", "action": "board_seat", "socket": "sleigh:SeatSocket", "u_range": [0.0, 0.34]},
      {"actor": "elf_clay", "action": "wave_greeting", "u_range": [0.4, 1.0]}]),
    (3, "village_square", "medium_two_shot", "sleigh_board_and_rev", 108,
     "On my nod, big fellow. Steady... steady...",
     "harness_creak.wav",
     [{"actor": "reindeer_clay", "action": "antler_nod_and_nose_glow", "u_range": [0.48, 0.86]},
      {"actor": "santa_clay", "action": "head_turn_look_at", "target": "reindeer_clay:HeadPivot"}]),
    (3, "village_square", "wide_cam", "sleigh_departure", 168,
     "Fly the glaze road, old friend. We'll keep the kiln lit!",
     "sleigh_bells_takeoff.wav",
     [{"actor": "sleigh", "action": "sleigh_taxi_and_climb", "u_range": [0.0, 1.0]},
      {"actor": "reindeer_clay", "action": "quadruped_walk", "u_range": [0.26, 1.0]},
      {"actor": "elf_clay", "action": "wave_greeting", "u_range": [0.0, 1.0]}]),
    (3, "village_square", "tracking_flyby", "sleigh_departure", 156,
     "Merry Christmas, square! Merry Christmas, everyone!",
     "crowd_cheer_fade.wav",
     [{"actor": "sleigh", "action": "sleigh_taxi_and_climb", "u_range": [0.0, 1.0]},
      {"actor": "reindeer_clay", "action": "quadruped_walk", "u_range": [0.26, 1.0]}]),
    (3, "village_square", "close_reaction", "sleigh_departure", 96,
     "Twice! He waved twice! That's a promise!",
     "bell_echo.wav",
     [{"actor": "elf_clay", "action": "cheer_jump", "u_range": [0.0, 1.0]},
      {"actor": "santa_clay", "action": "wave_greeting", "u_range": [0.0, 1.0]}]),
    (3, "village_square", "establish_wide", "sleigh_departure", 144,
     "And the little pottery sleigh climbed into the stars.",
     "night_wind_bells.wav",
     [{"actor": "sleigh", "action": "sleigh_taxi_and_climb", "u_range": [0.0, 1.0]},
      {"actor": "reindeer_clay", "action": "quadruped_walk", "u_range": [0.26, 1.0]},
      {"actor": "elf_clay", "action": "wave_greeting", "u_range": [0.0, 1.0]}]),
]


def main():
    shots = []
    start = 0
    for i, (act, scene, camera, action, frames, dialogue, audio, beats) in enumerate(SHOT_TABLE, 1):
        end = start + frames - 1
        shots.append({
            "shot_id": f"e{EPISODE:02d}_s{i:02d}",
            "act": act,
            "scene": scene,
            "characters": CHARS,
            "camera": camera,
            "start_frame": start,
            "end_frame": end,
            "action": action,
            "beats": beats,
            "dialogue": dialogue,
            "audio_cue": audio,
            "output_dir": f"builds/e{EPISODE:02d}/shots/s{i:02d}",
        })
        start = end + 1

    manifest = {
        "episode": EPISODE,
        "title": TITLE,
        "created_at": "2026-12-10T00:00:00Z",
        "fps": FPS,
        "render_fps": RENDER_FPS,
        "resolution": RESOLUTION,
        "style_kit": STYLE_KIT,
        "shots": shots,
    }

    total_frames = sum(s["end_frame"] - s["start_frame"] + 1 for s in shots)
    out = Path(f"builds/e{EPISODE:02d}/manifest.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Manifest written: {out}")
    print(f"shots={len(shots)} total_frames={total_frames} duration={total_frames / RENDER_FPS:.2f}s @ {RENDER_FPS}fps")
    assert 24 <= len(shots) <= 36, "shot count out of spec"
    assert 2880 <= total_frames <= 4320, "total frames out of spec"
    print("Generator self-check: OK")


if __name__ == "__main__":
    main()
