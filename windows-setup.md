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
pip install -r pipeline/requirements.txt
```

Unity editor lookup for batch rendering: `--unity-editor` argument, then the
`UNITY_EDITOR` environment variable, then `unity.editor_path` in
`pipeline/config.yaml`, then the newest install under
`C:\Program Files\Unity\Hub\Editor`.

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

Run all commands from the repository root. Outputs go to `builds/eNN/`.

```powershell
# 1. Smoke test first (2 shots, 4 s). Expected to fail the episode validator.
python pipeline/shot_manifest.py --episode 2 --shots templates/smoke_test.json --builds-dir builds

# 2. Build the full episode manifest and validate it against the directive
python pipeline/shot_manifest.py --episode 1 --shots templates/episode_01_the_nice_list.json
python pipeline/validate_manifest.py builds/e01/manifest.json

# 3. Check the Unity commands without launching Unity
python pipeline/unity_mcp.py --manifest builds/e01/manifest.json --dry-run

# 4. Render (one shot first, then the full episode)
python pipeline/unity_mcp.py --manifest builds/e01/manifest.json --shot e01_s01
python pipeline/unity_mcp.py --manifest builds/e01/manifest.json

# 5. Assemble all shots in manifest order into one MP4 (add --audio if you have a mix)
python pipeline/assemble.py --manifest builds/e01/manifest.json --output builds/e01/episode_01.mp4 --audio path\to\episode_mix.wav

# Single shot folder, legacy mode
python pipeline/assemble.py --input builds/e01/shots/s01 --output builds/e01/s01_preview.mp4
```

`templates/shot_manifest.json` is the same content as the episode template.

## Notes

- Render on one designated machine to reduce platform variation
- Pin Unity version and packages in `unity/Packages/manifest.json`
- Use fixed seeds for any procedural elements; avoid unseeded physics/randomness in shots
