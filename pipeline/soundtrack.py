#!/usr/bin/env python3
"""Deterministic 48kHz stereo claymation soundtrack & frame-locked foley generator."""

import json
import math
import random
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 48000

# MIDI note helper
def midi_freq(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def add_celesta_note(buf_l: list[float], buf_r: list[float], t0: float, dur: float, midi: int, amp: float = 0.16, pan: float = 0.0):
    n0 = max(0, int(t0 * SAMPLE_RATE))
    n1 = min(len(buf_l), int((t0 + dur) * SAMPLE_RATE))
    if n1 <= n0:
        return
    f = midi_freq(midi)
    gl = amp * math.sqrt(0.5 * (1.0 - pan))
    gr = amp * math.sqrt(0.5 * (1.0 + pan))
    w1 = 2.0 * math.pi * f / SAMPLE_RATE
    w2 = 2.0 * math.pi * (f * 2.0) / SAMPLE_RATE
    w3 = 2.0 * math.pi * (f * 5.02) / SAMPLE_RATE  # Music-box tine overtone
    inv_sr = 1.0 / SAMPLE_RATE
    for i in range(n1 - n0):
        dt = i * inv_sr
        att = min(1.0, i / (0.004 * SAMPLE_RATE))
        env = att * math.exp(-dt * 3.8)
        tine = math.exp(-dt * 18.0) * 0.28 * math.sin(w3 * i)
        sig = env * (0.72 * math.sin(w1 * i) + 0.22 * math.sin(w2 * i)) + att * tine
        idx = n0 + i
        buf_l[idx] += sig * gl
        buf_r[idx] += sig * gr


def add_pizz_bass(buf_l: list[float], buf_r: list[float], t0: float, dur: float, midi: int, amp: float = 0.20):
    n0 = max(0, int(t0 * SAMPLE_RATE))
    n1 = min(len(buf_l), int((t0 + dur) * SAMPLE_RATE))
    if n1 <= n0:
        return
    f = midi_freq(midi)
    w1 = 2.0 * math.pi * f / SAMPLE_RATE
    w2 = 2.0 * math.pi * (f * 2.0) / SAMPLE_RATE
    inv_sr = 1.0 / SAMPLE_RATE
    for i in range(n1 - n0):
        dt = i * inv_sr
        att = min(1.0, i / (0.006 * SAMPLE_RATE))
        env = att * math.exp(-dt * 5.2)
        sig = amp * env * (0.82 * math.sin(w1 * i) + 0.25 * math.sin(w2 * i) * math.exp(-dt * 9.0))
        idx = n0 + i
        buf_l[idx] += sig
        buf_r[idx] += sig


def add_warm_pad(buf_l: list[float], buf_r: list[float], t0: float, dur: float, notes: list[int], amp: float = 0.055):
    n0 = max(0, int(t0 * SAMPLE_RATE))
    n1 = min(len(buf_l), int((t0 + dur) * SAMPLE_RATE))
    if n1 <= n0:
        return
    omegas = [2.0 * math.pi * midi_freq(m) / SAMPLE_RATE for m in notes]
    inv_sr = 1.0 / SAMPLE_RATE
    for i in range(n1 - n0):
        dt = i * inv_sr
        fade_in = min(1.0, dt / 0.18)
        fade_out = min(1.0, max(0.0, (dur - dt) / 0.25))
        env = amp * fade_in * fade_out
        s_l = 0.0
        s_r = 0.0
        for k, w in enumerate(omegas):
            v = math.sin(w * i + k * 0.4)
            if k % 2 == 0:
                s_l += v
                s_r += 0.85 * v
            else:
                s_l += 0.85 * v
                s_r += v
        idx = n0 + i
        buf_l[idx] += env * s_l
        buf_r[idx] += env * s_r


def add_sleigh_bell(buf_l: list[float], buf_r: list[float], t0: float, amp: float = 0.085, pan: float = 0.15):
    dur = 0.22
    n0 = max(0, int(t0 * SAMPLE_RATE))
    n1 = min(len(buf_l), int((t0 + dur) * SAMPLE_RATE))
    if n1 <= n0:
        return
    freqs = [2637.0, 3322.0, 4186.0, 5480.0]
    omegas = [2.0 * math.pi * f / SAMPLE_RATE for f in freqs]
    gl = amp * math.sqrt(0.5 * (1.0 - pan))
    gr = amp * math.sqrt(0.5 * (1.0 + pan))
    rng = random.Random(int(t0 * 1000) + 17)
    inv_sr = 1.0 / SAMPLE_RATE
    for i in range(n1 - n0):
        dt = i * inv_sr
        env = min(1.0, i / 80.0) * math.exp(-dt * 19.0)
        ring = sum(math.sin(w * i) for w in omegas) * 0.25
        shimmer = (rng.random() * 2.0 - 1.0) * 0.18 * math.exp(-dt * 35.0)
        sig = env * (ring + shimmer)
        idx = n0 + i
        buf_l[idx] += sig * gl
        buf_r[idx] += sig * gr


def add_wood_tap(buf_l: list[float], buf_r: list[float], t0: float, pitch_hz: float = 420.0, amp: float = 0.13, pan: float = -0.2):
    dur = 0.09
    n0 = max(0, int(t0 * SAMPLE_RATE))
    n1 = min(len(buf_l), int((t0 + dur) * SAMPLE_RATE))
    gl = amp * math.sqrt(0.5 * (1.0 - pan))
    gr = amp * math.sqrt(0.5 * (1.0 + pan))
    w = 2.0 * math.pi * pitch_hz / SAMPLE_RATE
    inv_sr = 1.0 / SAMPLE_RATE
    for i in range(n1 - n0):
        dt = i * inv_sr
        env = math.exp(-dt * 48.0)
        sig = env * (math.sin(w * i) + 0.4 * math.sin(w * 1.7 * i))
        idx = n0 + i
        buf_l[idx] += sig * gl
        buf_r[idx] += sig * gr


def add_snow_crunch(buf_l: list[float], buf_r: list[float], t0: float, amp: float = 0.09, pan: float = -0.25):
    dur = 0.11
    n0 = max(0, int(t0 * SAMPLE_RATE))
    n1 = min(len(buf_l), int((t0 + dur) * SAMPLE_RATE))
    rng = random.Random(int(t0 * 10000) + 91)
    gl = amp * math.sqrt(0.5 * (1.0 - pan))
    gr = amp * math.sqrt(0.5 * (1.0 + pan))
    prev = 0.0
    inv_sr = 1.0 / SAMPLE_RATE
    for i in range(n1 - n0):
        dt = i * inv_sr
        env = math.sin(min(1.0, dt / dur) * math.pi) * math.exp(-dt * 16.0)
        white = rng.random() * 2.0 - 1.0
        # Crisp high-mid snow grain
        grain = white - 0.55 * prev
        prev = white
        idx = n0 + i
        buf_l[idx] += env * grain * gl
        buf_r[idx] += env * grain * gr


def add_magic_shimmer(buf_l: list[float], buf_r: list[float], t0: float, dur: float, base_midi: int = 72, amp: float = 0.11):
    arp = [0, 4, 7, 11, 12, 16, 19, 24]
    step = dur / max(1, len(arp))
    for k, semi in enumerate(arp):
        pan = -0.4 + (k / max(1, len(arp) - 1)) * 0.8
        add_celesta_note(buf_l, buf_r, t0 + k * step * 0.72, 0.65, base_midi + semi, amp=amp, pan=pan)


def add_wind_whoosh(buf_l: list[float], buf_r: list[float], t0: float, dur: float, amp: float = 0.065):
    n0 = max(0, int(t0 * SAMPLE_RATE))
    n1 = min(len(buf_l), int((t0 + dur) * SAMPLE_RATE))
    rng = random.Random(777)
    lp_l = 0.0
    lp_r = 0.0
    inv_sr = 1.0 / SAMPLE_RATE
    for i in range(n1 - n0):
        dt = i * inv_sr
        u = dt / max(0.01, dur)
        env = amp * math.sin(u * math.pi)
        alpha = 0.03 + 0.06 * math.sin(u * math.pi)
        lp_l += alpha * ((rng.random() * 2.0 - 1.0) - lp_l)
        lp_r += alpha * ((rng.random() * 2.0 - 1.0) - lp_r)
        idx = n0 + i
        buf_l[idx] += env * lp_l
        buf_r[idx] += env * lp_r


MELODIES = {
    1: [  # Jingle Bells / Festive Launch in C major
        (76, 1.0), (76, 1.0), (76, 2.0),
        (76, 1.0), (76, 1.0), (76, 2.0),
        (76, 1.0), (79, 1.0), (72, 1.5), (74, 0.5), (76, 3.0),
        (77, 1.0), (77, 1.0), (77, 1.5), (77, 0.5),
        (77, 1.0), (76, 1.0), (76, 1.0), (76, 0.5), (76, 0.5),
        (79, 1.0), (79, 1.0), (77, 1.0), (74, 1.0), (72, 3.5),
    ],
    2: [  # Deck the Halls in F major
        (77, 1.5), (75, 0.5), (74, 1.0), (72, 1.0),
        (70, 1.0), (72, 1.0), (74, 1.0), (70, 1.0),
        (72, 0.5), (74, 0.5), (75, 0.5), (72, 0.5), (74, 1.5), (72, 0.5),
        (70, 1.0), (69, 1.0), (70, 2.5),
    ],
    3: [  # Up on the Housetop in G major
        (79, 1.0), (79, 0.5), (81, 0.5), (79, 1.0), (76, 1.0),
        (74, 1.0), (76, 1.0), (79, 2.0),
        (81, 1.0), (81, 1.0), (79, 1.0), (76, 1.0),
        (74, 1.0), (79, 1.0), (79, 2.5),
    ],
    4: [  # O Christmas Tree in F major
        (72, 1.0), (77, 1.5), (77, 0.5), (77, 2.0),
        (79, 1.0), (81, 1.5), (81, 0.5), (81, 2.0),
        (81, 1.0), (79, 0.5), (81, 0.5), (82, 1.5), (76, 1.5),
        (79, 1.5), (77, 3.0),
    ],
    5: [  # Joy to the World in C major
        (84, 2.0), (83, 1.5), (81, 0.5), (79, 3.0), (77, 1.0),
        (76, 2.0), (74, 2.0), (72, 3.0),
        (79, 1.0), (81, 2.5), (81, 0.5), (83, 2.5), (83, 0.5), (84, 3.5),
    ],
}


def generate_episode_soundtrack(manifest_path: Path, output_wav: Path) -> Path:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    fps = float(manifest.get("render_fps", 24))
    ep = int(manifest.get("episode", 1))
    shots = manifest.get("shots", [])

    total_frames = sum(max(1, int(s["end_frame"]) - int(s["start_frame"]) + 1) for s in shots)
    total_dur = total_frames / fps
    total_samples = int(math.ceil(total_dur * SAMPLE_RATE))

    buf_l = [0.0] * total_samples
    buf_r = [0.0] * total_samples

    # 1. Continuous stop-motion celesta melody + pizzicato bass + sleigh bell pulse
    melody = MELODIES.get(((ep - 1) % 5) + 1, MELODIES[1])
    beat_s = 0.34 if ep in (1, 3) else 0.38
    cursor = 0.08
    note_idx = 0
    while cursor < total_dur - 0.35:
        midi_note, beats = melody[note_idx % len(melody)]
        dur_s = beats * beat_s
        pan = math.sin(note_idx * 0.7) * 0.25
        add_celesta_note(buf_l, buf_r, cursor, dur_s * 1.35, midi_note, amp=0.145, pan=pan)
        # Bass follows the melody pitch class two octaves below — always consonant, never dissonant.
        bass_note = midi_note - 24
        add_pizz_bass(buf_l, buf_r, cursor, beat_s * 1.8, bass_note, amp=0.12)
        if note_idx % 2 == 1:
            add_sleigh_bell(buf_l, buf_r, cursor, amp=0.055, pan=-pan)
        cursor += dur_s
        note_idx += 1

    # Final warm resolving music-box tonic chord at end of episode
    end_chord_t = max(0.0, total_dur - 1.35)
    tonic = 60 if ep in (1, 5) else 65
    add_warm_pad(buf_l, buf_r, end_chord_t, 1.30, [tonic, tonic + 4, tonic + 7, tonic + 12], amp=0.065)
    add_celesta_note(buf_l, buf_r, end_chord_t, 1.25, tonic + 12, amp=0.15, pan=-0.15)
    add_celesta_note(buf_l, buf_r, end_chord_t + 0.05, 1.20, tonic + 16, amp=0.14, pan=0.15)
    add_celesta_note(buf_l, buf_r, end_chord_t + 0.10, 1.15, tonic + 19, amp=0.15, pan=0.0)

    # 2. Frame-accurate action foley locked to each shot's exact timeline window
    shot_t0 = 0.0
    for shot in shots:
        n_frames = max(1, int(shot["end_frame"]) - int(shot["start_frame"]) + 1)
        shot_dur = n_frames / fps
        action = shot.get("action", "idle")

        if action in ("workshop_discovery", "workshop_prep"):
            # Ribbon hammer taps (u < 0.50)
            for k in range(5):
                add_wood_tap(buf_l, buf_r, shot_t0 + 0.25 + k * 0.34, pitch_hz=480.0 + (k % 2) * 55.0, amp=0.11, pan=-0.25)
            # Outdoor sleigh-bell alert at u = 0.50
            add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * 0.50, amp=0.13, pan=0.45)
            add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * 0.54, amp=0.12, pan=0.45)
            # Gift snatch chime at u = 0.58
            add_celesta_note(buf_l, buf_r, shot_t0 + shot_dur * 0.58, 0.45, 84, amp=0.16, pan=-0.1)
            # Sprinting footsteps across wooden floorboards (u = 0.68..0.98)
            for k in range(6):
                u_step = 0.69 + k * 0.05
                add_wood_tap(buf_l, buf_r, shot_t0 + shot_dur * u_step, pitch_hz=310.0 + (k % 2) * 40.0, amp=0.10, pan=-0.1 + k * 0.08)

        elif action == "wave_greeting":
            # Elf sprinting in snow (u = 0.0..0.44)
            for k in range(7):
                u_step = 0.04 + k * 0.058
                add_snow_crunch(buf_l, buf_r, shot_t0 + shot_dur * u_step, amp=0.095, pan=-0.45 + k * 0.05)
            # Skid & hop at u = 0.44
            add_snow_crunch(buf_l, buf_r, shot_t0 + shot_dur * 0.45, amp=0.13, pan=-0.15)
            # Santa warm greeting bells (u = 0.36+)
            for k in range(4):
                add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * (0.38 + k * 0.13), amp=0.09, pan=0.15)

        elif action == "gift_handoff":
            # Rising golden gift arc shimmer (u = 0.42..0.74)
            add_magic_shimmer(buf_l, buf_r, shot_t0 + shot_dur * 0.42, shot_dur * 0.30, base_midi=72, amp=0.115)
            # Sleigh landing thud + runner bounce at u = 0.74
            add_wood_tap(buf_l, buf_r, shot_t0 + shot_dur * 0.74, pitch_hz=195.0, amp=0.16, pan=0.10)
            # Christmas Tree golden bloom chord at u = 0.75
            add_magic_shimmer(buf_l, buf_r, shot_t0 + shot_dur * 0.75, shot_dur * 0.22, base_midi=79, amp=0.13)

        elif action == "sleigh_board_and_rev":
            # Santa hop + sleigh runner dip at u = 0.34
            add_wind_whoosh(buf_l, buf_r, shot_t0 + shot_dur * 0.10, shot_dur * 0.24, amp=0.06)
            add_wood_tap(buf_l, buf_r, shot_t0 + shot_dur * 0.34, pitch_hz=175.0, amp=0.17, pan=0.05)
            add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * 0.36, amp=0.12, pan=0.10)
            # Rudolph rearing pawing & red nose flare at u = 0.48..0.86
            add_magic_shimmer(buf_l, buf_r, shot_t0 + shot_dur * 0.50, shot_dur * 0.34, base_midi=76, amp=0.125)
            for k in range(4):
                add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * (0.52 + k * 0.09), amp=0.11, pan=0.30)

        elif action == "sleigh_departure":
            # Cobblestone gallop hooves (u = 0.0..0.28)
            for k in range(5):
                add_wood_tap(buf_l, buf_r, shot_t0 + shot_dur * (0.03 + k * 0.05), pitch_hz=360.0 + (k % 2) * 70.0, amp=0.11, pan=0.15 + k * 0.04)
            # Takeoff wind whoosh + cascading sleigh bells into starry sky (u = 0.26..0.95)
            add_wind_whoosh(buf_l, buf_r, shot_t0 + shot_dur * 0.24, shot_dur * 0.68, amp=0.085)
            for k in range(9):
                add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * (0.26 + k * 0.075), amp=0.105 - k * 0.005, pan=0.10 + k * 0.04)
            add_magic_shimmer(buf_l, buf_r, shot_t0 + shot_dur * 0.65, shot_dur * 0.28, base_midi=84, amp=0.11)

        elif action == "tree_lighting":
            add_magic_shimmer(buf_l, buf_r, shot_t0 + shot_dur * 0.35, shot_dur * 0.35, base_midi=77, amp=0.14)
            for k in range(4):
                add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * (0.40 + k * 0.12), amp=0.10, pan=0.0)

        elif action == "reindeer_warmup":
            for k in range(6):
                add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * (0.08 + k * 0.14), amp=0.10, pan=0.25)
            add_magic_shimmer(buf_l, buf_r, shot_t0 + shot_dur * 0.55, shot_dur * 0.35, base_midi=79, amp=0.11)

        else:
            for k in range(4):
                add_sleigh_bell(buf_l, buf_r, shot_t0 + shot_dur * (0.15 + k * 0.20), amp=0.085, pan=0.0)

        shot_t0 += shot_dur

    # 3. Master envelope (20ms fade-in, 240ms fade-out) & -3.0 dBFS headroom normalization
    fade_in_n = min(total_samples, int(0.020 * SAMPLE_RATE))
    fade_out_n = min(total_samples, int(0.240 * SAMPLE_RATE))
    for i in range(fade_in_n):
        g = i / float(max(1, fade_in_n))
        buf_l[i] *= g
        buf_r[i] *= g
    for i in range(fade_out_n):
        g = i / float(max(1, fade_out_n))
        idx = total_samples - 1 - i
        buf_l[idx] *= g
        buf_r[idx] *= g

    peak = max(1e-6, max(max(abs(x) for x in buf_l), max(abs(x) for x in buf_r)))
    target_peak = 0.707  # -3.0 dBFS clean headroom
    gain = target_peak / peak

    output_wav = Path(output_wav)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    pcm = bytearray(total_samples * 4)
    pack_into = struct.pack_into
    for i in range(total_samples):
        sl = max(-32767, min(32767, int(buf_l[i] * gain * 32767.0)))
        sr = max(-32767, min(32767, int(buf_r[i] * gain * 32767.0)))
        pack_into("<hh", pcm, i * 4, sl, sr)

    with wave.open(str(output_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm)

    print(f"Soundtrack generated: {output_wav} ({total_dur:.2f}s, 48kHz stereo, peak -3.0 dBFS)")
    return output_wav
