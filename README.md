# Cartoon Series Pipeline — Unity URP + Local Render

Deterministic, low-cost pipeline for producing a recurring cartoon series (Christmas claymation style, kids target) on Windows.

## Architecture (no generative video models in render loop)

```
pipeline/          # Python CLI: shot manifest, Unity orchestration, FFmpeg assembly
unity/             # Unity 6 URP project: locked style kit, characters, sets, scenes
templates/         # Example shot manifests
scripts/           # Windows batch helpers
hermes-config/     # Hermes config commands (config.txt) for Windows setup
hermes-skills/     # Hermes skills to install on Windows
```

## Why this avoids RNG

- Style kit (clay shader, characters, sets, lights, cameras) is built once and version-controlled.
- Each shot renders from committed project state — same result every time on the same machine.
- Python writes the shot manifest; Unity renders; FFmpeg assembles. No LLM inference per frame.

## Hardware target

- Windows laptop, RTX 3060 6GB, 32GB RAM
- Unity 6 + URP (Universal Render Pipeline)
- Real-time capture via Unity Recorder or custom capture script; no offline Blender render farm

## Status

See `OPUS_PLAN_STATUS.md` for what works, what is verified, and what still needs a human (Unity style lock).

## Handover — Windows setup (one-time)

1. Clone this repo on Windows:
   ```powershell
   git clone https://github.com/uerzer/cartoon-series-pipeline.git
   cd cartoon-series-pipeline
   ```
2. Run the setup script:
   ```powershell
   scripts\setup-windows.bat
   ```
3. Open Unity Hub → Add project → select `unity/` folder → install Unity 6 LTS if prompted.
4. Style lock: Build one claymation-style frame in Unity (character, clay shader, lights, camera). Save as Prefab + Scene. Commit to git.
5. Render an episode:
   ```powershell
   scripts\build.bat 1
   ```

## What the setup script does

- Checks Python, installs `pipeline/requirements.txt` (pyyaml)
- Checks ffmpeg and the Unity 6000.6.12f1 editor (prints install hints; installs nothing else)
- Prints Unity Hub steps and the optional Hermes commands (no sign-ins are run)

## Files

- `README.md` — this file
- `windows-setup.md` — detailed Windows install & setup guide
- `scripts/setup-windows.bat` — one-click Windows setup (recommended entry point)
- `scripts/build.bat` — one-command episode render
- `scripts/install-unity.bat` — prints Unity Hub install steps
- `pipeline/shot_manifest.py` — CLI to generate structured shot data from an approved episode outline
- `pipeline/unity_mcp.py` — Drives Unity via `unity mcp` CLI / MCP to stage shots and record
- `pipeline/assemble.py` — FFmpeg wrapper: image sequence + audio → MP4
- `pipeline/config.yaml` — Pipeline configuration (resolution, fps, repo-relative paths)
- `pipeline/validate_manifest.py` — enforces the episode directive (150-180 s, 24-36 shots, 3 acts, camera variety, no loops)
- `unity/Assets/Editor/CartoonPipeline/RenderShot.cs` — batch-mode renderer (`-executeMethod CartoonPipeline.RenderShot -shotJson <file>`) and `ValidateStyleKit`
- `templates/shot_manifest.json` — default episode (same as `episode_01_the_nice_list.json`: 30 shots, 156.5 s)
- `templates/smoke_test.json` — 2-shot smoke test (fails the validator on purpose)
- `hermes-config/config.txt` — Hermes config commands for Windows (gemini provider, edge TTS)
- `hermes-skills/skills.txt` — Hermes skills to install
- `unity/Assets/Styles/clay-shader.md` — locked clay material spec (build once, reuse)
