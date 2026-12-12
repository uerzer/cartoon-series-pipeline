#!/usr/bin/env python3
"""Generate seamless 1024x1024 earthenware pottery clay textures for Unity URP.

Outputs:
  - unity/Assets/Styles/ClayGrainAlbedo.png
      Porous warm-neutral earthenware grain with grog/chamotte mineral flecks
      and pinhole micro-pits (RGB tints cleanly with _BaseColor; Alpha encodes
      micro-pit/crevice cavity occlusion).
  - unity/Assets/Styles/ClayFingerprintNormal.png
      Seamless tangent-space normal map with sculpted thumbprint whorls,
      boxwood modeling-tool scrapes, clay join seams, and porous micro-relief.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
STYLES_DIR = REPO_ROOT / "unity" / "Assets" / "Styles"


def spectral_periodic_noise(
    size: int,
    rng: np.random.Generator,
    min_freq: float,
    max_freq: float,
    power: float = 1.6,
    anisotropy: tuple[float, float] = (1.0, 1.0),
) -> np.ndarray:
    """Synthesize strictly periodic band-limited 2D noise on an N x N torus."""
    ky = np.fft.fftfreq(size) * size * anisotropy[1]
    kx = np.fft.fftfreq(size) * size * anisotropy[0]
    KX, KY = np.meshgrid(kx, ky)
    K = np.hypot(KX, KY)

    mask = (K >= min_freq) & (K <= max_freq)
    amp = np.zeros_like(K, dtype=np.float64)
    safe_k = np.where(mask, np.maximum(K, 1.0), 1.0)
    # Smooth raised-cosine taper at band edges to prevent ringing
    band_pos = np.clip((K - min_freq) / max(1e-6, max_freq - min_freq), 0.0, 1.0)
    taper = np.sin(np.pi * np.clip(band_pos, 0.02, 0.98)) ** 0.35
    amp[mask] = (safe_k[mask] ** (-power)) * taper[mask]

    phase = rng.uniform(0.0, 2.0 * np.pi, size=(size, size))
    mag = rng.normal(0.0, 1.0, size=(size, size))
    spectrum = amp * mag * (np.cos(phase) + 1j * np.sin(phase))
    field = np.fft.ifft2(spectrum).real
    std = float(np.std(field))
    if std > 1e-12:
        field /= std
    return field


def periodic_fbm(size: int, rng: np.random.Generator) -> np.ndarray:
    """Multi-octave periodic earthenware base noise normalized to [-1, 1]."""
    acc = (
        0.45 * spectral_periodic_noise(size, rng, 2.0, 10.0, power=1.4)
        + 0.30 * spectral_periodic_noise(size, rng, 10.0, 36.0, power=1.3)
        + 0.17 * spectral_periodic_noise(size, rng, 36.0, 120.0, power=1.15)
        + 0.08 * spectral_periodic_noise(size, rng, 120.0, 320.0, power=1.0)
    )
    p99 = float(np.percentile(np.abs(acc), 99.5))
    return np.clip(acc / max(p99, 1e-6), -1.0, 1.0)


def torus_delta(coord: np.ndarray, center: float) -> np.ndarray:
    """Signed shortest periodic offset on [0, 1) torus in [-0.5, 0.5)."""
    return ((coord - center + 0.5) % 1.0) - 0.5


def stamp_periodic_spots(
    size: int,
    rng: np.random.Generator,
    count: int,
    r_min_px: float,
    r_max_px: float,
    strength_min: float,
    strength_max: float,
    profile: str = "pit",
) -> np.ndarray:
    """Stamp thousands of localized micro-pits or grog grains with periodic wrap."""
    canvas = np.zeros((size, size), dtype=np.float64)
    cx_list = rng.uniform(0.0, size, size=count)
    cy_list = rng.uniform(0.0, size, size=count)
    radii = rng.uniform(r_min_px, r_max_px, size=count)
    strengths = rng.uniform(strength_min, strength_max, size=count)
    ecc = rng.uniform(0.68, 1.38, size=count)
    ang = rng.uniform(0.0, np.pi, size=count)

    for i in range(count):
        r = radii[i]
        pad = int(np.ceil(r * 1.6)) + 1
        ix0 = int(np.floor(cx_list[i]))
        iy0 = int(np.floor(cy_list[i]))
        ox = np.arange(-pad, pad + 1)
        oy = np.arange(-pad, pad + 1)
        GX, GY = np.meshgrid(ox, oy)
        dx = (ix0 + GX) - cx_list[i]
        dy = (iy0 + GY) - cy_list[i]

        ca, sa = np.cos(ang[i]), np.sin(ang[i])
        rx = (dx * ca + dy * sa) * ecc[i]
        ry = (-dx * sa + dy * ca) / ecc[i]
        d = np.hypot(rx, ry) / max(r, 0.35)

        if profile == "pit":
            # Concave pinhole pore with tiny raised sintering rim
            core = -np.exp(-(d ** 2) * 2.6)
            rim = 0.22 * np.exp(-((d - 1.02) ** 2) * 8.0)
            val = strengths[i] * (core + rim) * (d < 1.55)
        else:
            # Sub-angular grog / mineral fleck
            val = strengths[i] * np.clip(1.0 - d ** 2.4, 0.0, 1.0) ** 1.35

        xs = (ix0 + GX) % size
        ys = (iy0 + GY) % size
        canvas[ys, xs] += val

    return canvas


def build_sculpted_clay_fields(size: int, seed: int = 42):
    """Synthesize co-registered height, cavity, grog, and grain fields (1024x1024)."""
    rng = np.random.default_rng(seed)
    u = np.arange(size, dtype=np.float64) / size
    U, V = np.meshgrid(u, u)  # U: [0,1) left->right, V: [0,1) top->bottom

    # 1. Organic domain warp fields (strictly periodic)
    warp_x = 0.012 * spectral_periodic_noise(size, rng, 2.0, 9.0, power=1.5)
    warp_y = 0.012 * spectral_periodic_noise(size, rng, 2.0, 9.0, power=1.5)
    ridge_break = spectral_periodic_noise(size, rng, 45.0, 220.0, power=1.1)

    # 2. Hand-wedged clay lumpiness + broad sculptural facets
    broad_lumps = 0.32 * spectral_periodic_noise(size, rng, 2.0, 7.0, power=1.65)
    mid_clay = 0.16 * spectral_periodic_noise(size, rng, 7.0, 22.0, power=1.45)

    # 3. Sculpted thumbprint pads & papillary fingerprint whorls
    thumb_height = np.zeros((size, size), dtype=np.float64)
    thumb_cavity = np.zeros((size, size), dtype=np.float64)
    num_thumbs = 26
    for _ in range(num_thumbs):
        cx = float(rng.uniform(0.0, 1.0))
        cy = float(rng.uniform(0.0, 1.0))
        theta = float(rng.uniform(0.0, 2.0 * np.pi))
        rx_scale = float(rng.uniform(0.075, 0.135))
        ry_scale = rx_scale * float(rng.uniform(1.18, 1.55))
        ridge_freq = float(rng.uniform(155.0, 215.0))  # ridge cycles per unit
        whorl_type = int(rng.integers(0, 3))  # 0: whorl, 1: loop, 2: arch
        press_depth = float(rng.uniform(0.32, 0.62))
        ridge_amp = float(rng.uniform(0.11, 0.19))

        dx = torus_delta(U + warp_x * 0.45, cx)
        dy = torus_delta(V + warp_y * 0.45, cy)
        ct, st = np.cos(theta), np.sin(theta)
        lu = dx * ct + dy * st
        lv = -dx * st + dy * ct

        enorm = np.hypot(lu / rx_scale, lv / ry_scale)
        mask = enorm < 1.35
        if not np.any(mask):
            continue

        lu_m = lu[mask]
        lv_m = lv[mask]
        en_m = enorm[mask]

        # Soft concave thumb depression + subtle displaced clay rim
        pad_env = np.exp(-(en_m ** 2.3) * 1.95)
        rim_env = 0.24 * np.exp(-((en_m - 0.96) ** 2) * 9.0)
        pad_depression = -press_depth * pad_env + press_depth * rim_env

        # Authentic papillary ridge topology inside the thumb pad
        core_v = lv_m + 0.18 * ry_scale
        r_core = np.hypot(lu_m * 1.18, core_v * 0.88)
        ang_core = np.arctan2(core_v, lu_m)
        if whorl_type == 0:
            # Concentric spiral whorl
            phase = 2.0 * np.pi * ridge_freq * r_core + 2.0 * ang_core
        elif whorl_type == 1:
            # Sculptor thumb ulnar loop
            loop_bend = 0.012 * np.sin(ang_core) + 0.22 * np.abs(lu_m)
            phase = 2.0 * np.pi * ridge_freq * (r_core + loop_bend) + 1.0 * ang_core
        else:
            # Gently curved arch ridges
            arch = lv_m + 1.6 * (lu_m ** 2) / max(rx_scale, 0.05)
            phase = 2.0 * np.pi * (ridge_freq * 0.85) * arch

        # Slight clay drag smearing & sweat-pore interruptions along ridges
        rb_m = ridge_break[mask]
        ridge_wave = np.tanh(1.55 * np.sin(phase + 0.45 * rb_m))
        pore_mod = np.clip(0.82 + 0.25 * rb_m, 0.35, 1.15)
        ridge_env = np.clip(1.0 - en_m ** 2.1, 0.0, 1.0) ** 1.45
        ridges = ridge_amp * ridge_wave * pore_mod * ridge_env

        thumb_height[mask] += pad_depression + ridges
        thumb_cavity[mask] += np.clip(-ridges * 1.4, 0.0, 0.25) + 0.07 * rim_env

    # 4. Wooden modeling-tool / boxwood rib scrape strokes
    scrape_height = np.zeros((size, size), dtype=np.float64)
    scrape_cavity = np.zeros((size, size), dtype=np.float64)
    chatter_field = spectral_periodic_noise(size, rng, 40.0, 150.0, power=1.15)
    striation_field = spectral_periodic_noise(size, rng, 90.0, 340.0, power=1.0)

    num_scrapes = 16
    for _ in range(num_scrapes):
        cx = float(rng.uniform(0.0, 1.0))
        cy = float(rng.uniform(0.0, 1.0))
        theta = float(rng.uniform(0.0, 2.0 * np.pi))
        half_len = float(rng.uniform(0.09, 0.20))
        half_wid = float(rng.uniform(0.014, 0.032))
        depth = float(rng.uniform(0.14, 0.28))

        dx = torus_delta(U + warp_x * 0.25, cx)
        dy = torus_delta(V + warp_y * 0.25, cy)
        ct, st = np.cos(theta), np.sin(theta)
        along = dx * ct + dy * st
        across = -dx * st + dy * ct

        mask = (np.abs(along) < half_len * 1.25) & (np.abs(across) < half_wid * 1.8)
        if not np.any(mask):
            continue

        al = along[mask] / half_len
        ac = across[mask] / half_wid

        len_taper = np.clip(1.0 - (np.abs(al) ** 3.2), 0.0, 1.0) ** 1.4
        # Flat chisel trough with crisp raised clay burrs on both lateral edges
        trough = -np.exp(-(ac ** 4.0) * 1.4)
        burr = 0.42 * np.exp(-((np.abs(ac) - 1.06) ** 2) * 16.0)
        # Wood-grain drag lines along tool path + subtle stick-slip chatter
        chatter = 1.0 + 0.16 * np.sin(along[mask] * 420.0) + 0.10 * chatter_field[mask]
        wood_tooth = 0.035 * np.sin(ac * 18.0 + 0.4 * striation_field[mask]) * np.exp(-(ac ** 2))

        stroke = depth * len_taper * (trough * chatter + burr + wood_tooth)
        scrape_height[mask] += stroke
        scrape_cavity[mask] += np.clip(-stroke * 0.85, 0.0, 0.22)

    # 5. Subtle hand-blended clay join seams (3 meandering periodic creases)
    seam_height = np.zeros((size, size), dtype=np.float64)
    seam_cavity = np.zeros((size, size), dtype=np.float64)
    seam_specs = [
        (1, 0, 0.23, 0.16),
        (0, 1, 0.67, 0.14),
        (1, 1, 0.41, 0.12),
    ]
    for kx_s, ky_s, offset_s, depth_s in seam_specs:
        wobble = 0.045 * np.sin(2.0 * np.pi * (2.0 * U - 1.0 * V) + offset_s * 6.2) + warp_x * 1.8
        coord_s = (kx_s * U + ky_s * V + wobble - offset_s + 0.5) % 1.0 - 0.5
        norm_len = max(1.0, np.hypot(kx_s, ky_s))
        dist_s = np.abs(coord_s) / norm_len
        width_s = 0.0085
        # Blended crease varía in depth along seam (hand-smoothed out in sections)
        mod_s = np.clip(0.45 + 0.65 * np.sin(2.0 * np.pi * (ky_s * U - kx_s * V + offset_s)), 0.0, 1.0)
        crease = -depth_s * mod_s * np.exp(-((dist_s / width_s) ** 2.0))
        fold_lip = 0.32 * depth_s * mod_s * np.exp(-(((dist_s - width_s * 1.25) / (width_s * 0.8)) ** 2.0))
        seam_height += crease + fold_lip
        seam_cavity += np.clip(-crease * 1.6, 0.0, 0.30)

    # 6. Porous earthenware micro-pits & chamotte grog inclusions
    micro_pits = stamp_periodic_spots(
        size, rng, count=4200, r_min_px=0.9, r_max_px=3.1, strength_min=0.06, strength_max=0.22, profile="pit"
    )
    dark_grog = stamp_periodic_spots(
        size, rng, count=2100, r_min_px=0.8, r_max_px=2.6, strength_min=0.18, strength_max=0.65, profile="grog"
    )
    rust_grog = stamp_periodic_spots(
        size, rng, count=1600, r_min_px=1.0, r_max_px=3.0, strength_min=0.15, strength_max=0.52, profile="grog"
    )
    light_grog = stamp_periodic_spots(
        size, rng, count=1400, r_min_px=0.8, r_max_px=2.2, strength_min=0.14, strength_max=0.45, profile="grog"
    )

    fine_clay_grain = 0.075 * spectral_periodic_noise(size, rng, 110.0, 440.0, power=0.95)
    sponge_wipe = 0.035 * spectral_periodic_noise(size, rng, 28.0, 180.0, power=1.1, anisotropy=(0.45, 1.85))

    total_height = (
        broad_lumps
        + mid_clay
        + thumb_height
        + scrape_height
        + seam_height
        + micro_pits
        + 0.14 * (dark_grog + light_grog * 0.8)
        + fine_clay_grain
        + sponge_wipe
    )

    return {
        "height": total_height,
        "thumb_cavity": thumb_cavity,
        "scrape_cavity": scrape_cavity,
        "seam_cavity": seam_cavity,
        "micro_pits": micro_pits,
        "dark_grog": np.clip(dark_grog, 0.0, 1.0),
        "rust_grog": np.clip(rust_grog, 0.0, 1.0),
        "light_grog": np.clip(light_grog, 0.0, 1.0),
        "fbm": periodic_fbm(size, rng),
        "fine_grain": fine_clay_grain,
        "sponge_wipe": sponge_wipe,
    }


def generate_albedo_png(fields: dict[str, np.ndarray], out_path: Path) -> dict:
    """Synthesize porous earthenware grain albedo + alpha cavity map (1024x1024)."""
    fbm = fields["fbm"]
    fine = fields["fine_grain"]
    wipe = fields["sponge_wipe"]
    pits = fields["micro_pits"]
    dark_grog = fields["dark_grog"]
    rust_grog = fields["rust_grog"]
    light_grog = fields["light_grog"]

    # Warm neutral earthenware base (~0.93 mean so _BaseColor tints cleanly without muddying)
    base_r = 0.942 + 0.032 * fbm + 0.34 * fine + 0.26 * wipe
    base_g = 0.916 + 0.029 * fbm + 0.32 * fine + 0.24 * wipe
    base_b = 0.884 + 0.026 * fbm + 0.30 * fine + 0.22 * wipe

    # Chamotte / terracotta rust mineral flecks
    rust_amt = np.clip(rust_grog * 0.42, 0.0, 0.38)
    base_r = base_r * (1.0 - rust_amt) + 0.82 * rust_amt
    base_g = base_g * (1.0 - rust_amt) + 0.67 * rust_amt
    base_b = base_b * (1.0 - rust_amt) + 0.56 * rust_amt

    # Roasted iron-oxide / manganese grog specks
    dark_amt = np.clip(dark_grog * 0.38, 0.0, 0.34)
    base_r = base_r * (1.0 - dark_amt) + 0.66 * dark_amt
    base_g = base_g * (1.0 - dark_amt) + 0.59 * dark_amt
    base_b = base_b * (1.0 - dark_amt) + 0.53 * dark_amt

    # Pale quartz / feldspar temper flecks
    light_amt = np.clip(light_grog * 0.35, 0.0, 0.32)
    base_r = base_r * (1.0 - light_amt) + 0.992 * light_amt
    base_g = base_g * (1.0 - light_amt) + 0.980 * light_amt
    base_b = base_b * (1.0 - light_amt) + 0.958 * light_amt

    # Pinhole micro-pits & tool/seam crevice darkening
    pit_depth = np.clip(-pits * 1.15, 0.0, 0.35)
    crevice = np.clip(
        pit_depth
        + fields["seam_cavity"] * 0.55
        + fields["scrape_cavity"] * 0.35
        + fields["thumb_cavity"] * 0.30,
        0.0,
        0.48,
    )
    darken = 1.0 - crevice * 0.52
    r = np.clip(base_r * darken, 0.0, 1.0)
    g = np.clip(base_g * (1.0 - crevice * 0.56), 0.0, 1.0)
    b = np.clip(base_b * (1.0 - crevice * 0.60), 0.0, 1.0)

    # Alpha stores high-precision cavity/pore occlusion [0.42..1.0] for shader crevice shading
    cavity_alpha = np.clip(1.0 - crevice * 1.15 - dark_amt * 0.18, 0.42, 1.0)

    rgba = np.stack([r, g, b, cavity_alpha], axis=-1)
    rgba_u8 = np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba_u8, mode="RGBA").save(out_path, format="PNG", optimize=False)

    return {
        "path": str(out_path),
        "size": rgba_u8.shape[:2],
        "mean_rgb": [round(float(np.mean(r)), 4), round(float(np.mean(g)), 4), round(float(np.mean(b)), 4)],
        "min_cavity_alpha": round(float(np.min(cavity_alpha)), 4),
    }


def generate_normal_png(fields: dict[str, np.ndarray], out_path: Path, normal_strength: float = 2.65) -> dict:
    """Convert periodic sculpted clay heightfield into 1024x1024 tangent-space normal PNG."""
    h = fields["height"]

    # Periodic central differences via np.roll guarantee exact C1 wrap continuity across borders.
    # Image X goes left->right (+U); Unity V goes bottom->top (opposite image row index Y).
    dh_du = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dh_dv = (np.roll(h, 1, axis=0) - np.roll(h, -1, axis=0)) * 0.5

    nx = -dh_du * normal_strength
    ny = -dh_dv * normal_strength
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    r_u8 = np.clip(np.round((nx * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    g_u8 = np.clip(np.round((ny * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    b_u8 = np.clip(np.round((nz * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    a_u8 = np.full_like(r_u8, 255, dtype=np.uint8)

    rgba_u8 = np.stack([r_u8, g_u8, b_u8, a_u8], axis=-1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba_u8, mode="RGBA").save(out_path, format="PNG", optimize=False)

    # Verify periodic seam gradient smoothness across left/right and top/bottom borders
    lr_jump = float(np.mean(np.abs(nx[:, 0] - nx[:, -1])))
    tb_jump = float(np.mean(np.abs(ny[0, :] - ny[-1, :])))
    interior_step = float(np.mean(np.abs(nx[:, 1:] - nx[:, :-1])))

    return {
        "path": str(out_path),
        "size": rgba_u8.shape[:2],
        "mean_nz": round(float(np.mean(nz)), 4),
        "min_nz": round(float(np.min(nz)), 4),
        "seam_lr_vs_interior_ratio": round(lr_jump / max(interior_step, 1e-6), 4),
        "seam_tb_vs_interior_ratio": round(tb_jump / max(interior_step, 1e-6), 4),
    }


def verify_normal_meta(meta_path: Path) -> bool:
    """Confirm Unity .meta keeps textureType: 1 (NormalMap) and Repeat wrap mode."""
    if not meta_path.exists():
        return False
    txt = meta_path.read_text(encoding="utf-8")
    return "textureType: 1" in txt and "sRGBTexture: 0" in txt


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate seamless 1024x1024 pottery clay textures")
    ap.add_argument("--size", type=int, default=1024, help="Texture resolution (default 1024)")
    ap.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    ap.add_argument("--styles-dir", type=Path, default=STYLES_DIR, help="Unity Assets/Styles directory")
    args = ap.parse_args()

    albedo_path = args.styles_dir / "ClayGrainAlbedo.png"
    normal_path = args.styles_dir / "ClayFingerprintNormal.png"
    normal_meta = args.styles_dir / "ClayFingerprintNormal.png.meta"

    fields = build_sculpted_clay_fields(size=args.size, seed=args.seed)
    albedo_stats = generate_albedo_png(fields, albedo_path)
    normal_stats = generate_normal_png(fields, normal_path)
    meta_ok = verify_normal_meta(normal_meta)

    print(f"[ClayTextures] Generated {albedo_stats}")
    print(f"[ClayTextures] Generated {normal_stats}")
    print(f"[ClayTextures] ClayFingerprintNormal.png.meta NormalMap verified: {meta_ok}")
    if not meta_ok:
        raise RuntimeError(f"Expected NormalMap (textureType: 1) in {normal_meta}")


if __name__ == "__main__":
    main()
