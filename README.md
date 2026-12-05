# Cartoon Series Pipeline — Unity URP + Local Render

Deterministic, low-cost pipeline for producing a recurring cartoon series (Christmas claymation style, kids target) on Windows.

## Architecture (no generative video models in render loop)

```
pipeline/          # Python CLI: shot manifest, Unity orchestration, FFmpeg assembly
unity/             # Unity 6 URP project: locked style kit, characters, sets, scenes
templates/         # Example shot manifests
scripts/           # Windows batch helpers
```

## Why this avoids RNG

- Style kit (clay shader, characters, sets, lights, cameras) is built once and version-controlled.
- Each shot renders from committed project state — same result every time on the same machine.
- Python writes the shot manifest; Unity renders; FFmpeg assembles. No LLM inference per frame.

## Hardware target

- Windows laptop, RTX 3060 6GB, 32GB RAM
- Unity 6 + URP (Universal Render Pipeline)
- Real-time capture via Unity Recorder or custom capture script; no offline Blender render farm

## Quick start (Windows)

1. Install Unity Hub: `winget install Unity.UnityHub` or download from unity.com
2. Install Unity 6 LTS via Unity Hub
3. Clone this repo
4. Open `unity/` in Unity Hub
5. Build/approve one claymation style frame (style lock)
6. Run: `python pipeline/shot_manifest.py --episode 1 --shots templates/shot_manifest.json`
7. Run: `python pipeline/unity_mcp.py --manifest builds/episode_1/manifest.json`
8. Run: `python pipeline/assemble.py --input builds/episode_1/frames --output builds/episode_1/episode_01.mp4`

## Files

- `pipeline/shot_manifest.py` — CLI to generate structured shot data from an approved episode outline
- `pipeline/unity_mcp.py` — Drives Unity via `unity mcp` CLI / MCP to stage shots and record
- `pipeline/assemble.py` — FFmpeg wrapper: image sequence + audio → MP4
- `pipeline/config.yaml` — Pipeline configuration (resolution, fps, output paths)
- `templates/shot_manifest.json` — Example shot manifest
- `windows-setup.md` — Full Windows install & setup guide
