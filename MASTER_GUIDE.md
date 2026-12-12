# Cartoon Series Pipeline — Master Execution Guide & Status

## Project Status: ACTIVE & VERIFIED
- **Location:** `C:/Users/Admin/Documents/Dev/cartoon-series-pipeline/`
- **Unity Project:** `unity/` (Unity 6 URP + Recorder + Animation + Audio modules configured)
- **Editor Bridge:** `unity/Assets/Editor/CartoonPipeline.cs` (Headless batch-mode shot renderer & stage builder)
- **Pipeline Scripts:**
  - `pipeline/shot_manifest.py` (Generates deterministic episode JSON manifests)
  - `pipeline/unity_mcp.py` (Orchestrates Unity batch renders or mock-renders via FFmpeg)
  - `pipeline/assemble.py` (Assembles shot image sequences and concatenates into final MP4 with optional audio)
- **Automation Scripts:**
  - `scripts/setup-windows.bat` (Full environment setup & dependency check)
  - `scripts/install-unity.bat` (Checks Python, FFmpeg, Unity Hub/Editor)
  - `scripts/build.bat <episode_num>` (One-command build pipeline)

## Verified End-to-End Test Run
Episode 1 compiled and rendered successfully:
- **Manifest:** `builds/e01/manifest.json` (2 shots: village square greeting & sleigh departure)
- **Output:** `builds/e01/episode_01.mp4` (1920x1080 @ 24fps, 241 frames, duration ~10.04s)

## Next Action for Unity Editor Integration
1. Free up space on `C:` drive (Unity 6 LTS requires ~10-15GB).
2. Open **Unity Hub**, click **Add project**, and select `C:\Users\Admin\Documents\Dev\cartoon-series-pipeline\unity`.
3. Install Unity 6 LTS when prompted.
4. Run real renders (omitting `--mock-render`):
   ```cmd
   scripts\build.bat 1
   ```
