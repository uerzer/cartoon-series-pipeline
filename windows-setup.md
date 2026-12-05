# Windows Setup — Cartoon Series Pipeline

## Prerequisites

- Windows 10/11
- NVIDIA RTX 3060 6GB (or better)
- 16GB+ RAM recommended (32GB ideal)
- Python 3.10+

## Install Unity

1. Download Unity Hub from https://unity.com/download
2. Install Unity Hub
3. In Unity Hub, add Unity 6 LTS (or latest stable 6.x)
4. Add modules: Windows Build Support, Documentation

## Install Python dependencies

```powershell
pip install pyyaml requests
```

## Open the project

1. Open Unity Hub
2. Add project → select the `unity/` folder in this repo
3. Open the project

## Style lock (do once per series)

1. In Unity, create one claymation-style frame: character model, clay shader material, lighting rig, camera
2. Tweak until it matches the brand identity (Christmas cartoon, kids aesthetic)
3. Save as a Prefab and Scene asset; commit to version control
4. Every subsequent shot reuses these exact assets

## Render a shot

```powershell
# Generate shot manifest
python pipeline/shot_manifest.py --episode 1 --shots templates/shot_manifest.json

# Drive Unity to render frames (via unity mcp / batch mode)
python pipeline/unity_mcp.py --manifest builds/episode_1/manifest.json

# Assemble frames + audio into MP4
python pipeline/assemble.py --input builds/episode_1/frames --output builds/episode_1/episode_01.mp4
```

## Notes

- Render on one designated machine to reduce platform variation
- Pin Unity version and packages in `unity/Packages/manifest.json`
- Use fixed seeds for any procedural elements; avoid unseeded physics/randomness in shots
