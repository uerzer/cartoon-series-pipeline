# Cartoon Series Pipeline — Continuity Summary (2026-12-14)

## 1. Repository & Runtime Environment
- **Repository:** `https://github.com/uerzer/cartoon-series-pipeline` (branch `main`)
- **Local Path:** `C:/Users/Admin/Documents/Dev/cartoon-series-pipeline`
- **Unity Editor:** `6000.6.12f1` (`C:/Users/Admin/AppData/Local/Unity/bin/unity.exe`), URP, Linear color space, FXAA
- **FFmpeg / FFprobe:** `9.0.1` (`C:/Users/Admin/AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/`)
- **Python:** `3.14.9`
- **Blender:** Not on `PATH` (needs explicit path or install check before running `blender_factory/` scripts)
- **Disk Space (`C:/`):** ~`8.73 GB` free of `510.83 GB` (`builds/e01`–`e05` consume ~`3.3 GB`)

## 2. Locked Production Stack
- **Asset Factory:** `blender_factory/` (`build_pottery_characters.py`, `build_christmas_props.py`) -> FBX -> Unity prefabs + `Clay_*` materials
- **Unity Render Engine:** `unity/Assets/Editor/CartoonPipeline.cs` (`RenderShot` / `RenderShotJson`)
  - `SetPass.Apply(shot.scene)` (facades, irregular path, background depth, exposure/fog)
  - `SetDressingV2.Apply(shot.scene)` (wired into `CartoonPipeline.RenderShotJson` in this pass: foreground pine boughs/snow mounds, lampposts + warm glow pools, sagging string lights, eave icicles, chimney smoke puffs, picket fences, workshop stockings/jars/rug/gifts)
- **Clay Shader:** `unity/Assets/Styles/ClayStopMotion.shader` (custom URP shader retained over third-party imports: wrap terminator + back-transmission SSS, triplanar fingerprint normal + grain/cavity, Oren-Nayar diffuse, boil, glaze, `_SheenAmount` `0.35` default, batch-safe fog)
- **Assembly & Audio:** `pipeline/shot_manifest.py`, `pipeline/generate_manifests.py`, `pipeline/generate_e06_manifest.py`, `pipeline/unity_mcp.py`, `pipeline/assemble.py` (`libx264`, `slow`, `crf 18`, `yuv420p`, `aac 192k 48kHz`), `pipeline/soundtrack.py` + Suno track `C:/Users/Admin/Downloads/6.7s Recording (Nov 30 @ 7_24 PM) - usesuno.com.mp3`

## 3. Current Verification State
- **SetDressingV2 Unity Batch Render:** Verified in Unity `6000.6.12f1` via `pipeline/unity_mcp.py --manifest builds/v2_proof_manifest.json` (`exit_code: 0`).
  - `proof/village_v2.png` (`1920x1080`, `mean_rgb=[200.9, 170.3, 155.8]`, `clipped=47.2%`)
  - `proof/workshop_v2.png` (`1920x1080`, `mean_rgb=[210.6, 143.0, 92.8]`, `clipped=54.3%`)
- **Existing Builds:** `builds/e01`–`builds/e05` (early 10–12.5s test episodes), `builds/e0E` (manifest), `builds/setpass`, `builds/fixed`, `builds/sheen`, `builds/v2_proof`

## 4. Production Mandates & Next Steps
1. **No 5–10s Loops:** Target deliverable is a full 2.5–3 min episode (`150–180s`, `24–36` shots, `3` acts, `target_fps: 12` stop-motion cadence / `render_fps: 24`).
2. **Exposure / Highlight Check:** Review `proof/village_v2.png` and `proof/workshop_v2.png` visually; dial back `SetPass` / `SetDressingV2` lamp intensity if ~47–54% highlight clipping is too hot.
3. **Long-Form Episode Render:** Generate and batch-render full Episode 6 (`pipeline/generate_e06_manifest.py`) across Act 1 (Workshop) -> Act 2 (Village Square) -> Act 3 (Sleigh Flight), spot-checking proof frames across all 3 acts before final FFmpeg assembly.
4. **Blender Asset Expansion & Disk Cleanup:** Locate/configure Blender binary for new clay props/sets and prune old `builds/e01`–`e05` PNG sequences if `C:/` free space tightens.
