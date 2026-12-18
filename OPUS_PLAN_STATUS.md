# OPUS_PLAN_STATUS — cartoon-series-pipeline

Updated 2026-12-18 · branch `worktree-opus-fix-20261218` · lead: Claude Opus 5.5 (2 subagents)

Rules for this run: no spending, no account or key changes, no posting, no Unity launches, no pushes to `main`.

## 0. BLOCKING: secret leak in a PUBLIC repo (you must act)

`github.com/uerzer/cartoon-series-pipeline` is **public**. Up to commit `56e1d7d`, `mac-context/README.md` contained:
- the Hermes peer key for `windows` (literal value), and
- Tailscale IPs for the Mac, Windows and Oracle VM. `mac-context/hermes/SHARED-NOTES.md` has more IPs.

This branch replaces those values with placeholders, but they are **still in git history**. I did not rewrite history or force-push.

You need to:
1. **Rotate the Hermes peer key** on the Windows api_server and on every peer that uses it. Keep the new value only in `~/.hermes/.env`.
2. Decide on history. Either make the repo private (fastest), or purge the history with `git filter-repo` plus a force-push and accept that the old values are already exposed.
3. Decide whether `mac-context/agent-memory/*` belongs in a public repo at all. It holds personal working context; no secret values were found in it.

## 1. Money first: where revenue actually comes from

- **This pipeline cannot ship a sellable 3-minute claymation episode before Christmas.** It has no sculpted or rigged characters, no sets, no Clay_* materials and no style-lock scene, and only a human in Unity can build those.
- **The realistic lever this week is the Nice List product** (`C:\Users\Admin\Documents\nicelist`, a personalised Santa film at €39.90). Its `BRIEF.md` states its blocker: there is no good hero visual or teaser yet. It also marks this pipeline as out of scope, so I did not touch it.
  - Its next steps need you: style stills, a hero teaser, licensed music, live keys and Stripe.
  - `marketing/batch-2026-12-16/` already holds 7 clips, but the brief calls them unusable (text on a gradient, placeholder music).
- **This pipeline is the post-Christmas series play.** It is now runnable end to end as soon as a style kit exists.

## 2. What was wrong → what was fixed

| # | Problem | Fix | Verified |
|---|---|---|---|
| 1 | `.gitignore` ignored `scripts/`, so `setup-windows.bat` and `build.bat` were never in the repo, although README and `windows-restore.bat` call them. It also ignored `Scenes/` and every `*.png`/`*.wav`. | Rewrote it: Unity ignores are anchored to `unity/`, `/builds/` is ignored, and assets, scenes and scripts are tracked. | `git check-ignore` on both the tracked and the ignored paths |
| 2 | `assemble.py` put the audio `-i` after the video encoder options, so ffmpeg failed whenever audio was given. | Inputs come first, then `-map`, then codec options. New `--manifest` mode concatenates every shot in order at `render_fps`. | ffprobe shows an h264 yuv420p video stream and an aac audio stream. Lengths are correct (2 s, 4 s). An empty shot folder fails with a clear error. |
| 3 | `unity_mcp.py` used a placeholder editor path. `-args` is not a Unity flag. `CartoonPipeline.RenderShot` did not exist. The project path depended on the current folder. | The editor is auto-detected (6000.6.12f1), with `--unity-editor`/`UNITY_EDITOR`/config overrides. The script now writes a `shot.json` per shot and passes `-shotJson`. New `--dry-run` and `--shot`. Frame counts are checked after each render. | dry-run prints the correct command with the detected editor |
| 4 | `unity/` was not a Unity project; it held only READMEs. | Added `Packages/manifest.json` (URP 17.6.0, Shader Graph, Timeline and UGUI at the editor's built-in versions; Recorder dropped because RenderShot doesn't need it) and `ProjectVersion.txt`. Added `Assets/Editor/CartoonPipeline/RenderShot.cs`: `RenderShot` gives deterministic frames from Camera.Render to PNG, with a seed per shot, and `ValidateStyleKit` checks the style kit. | Compiles with csc against stub APIs only. **Not yet compiled inside Unity.** |
| 5 | Episode-directive mismatch: the template had 2 shots and 10 s, against a directive of 150–180 s, 24–36 shots and 3 acts. Nothing enforced the directive. | New `validate_manifest.py` checks duration, shot count, acts, scenes, camera grammar, contiguous frames and repeated loops. New original episode `templates/episode_01_the_nice_list.json`: 30 shots, 156.5 s, 3 acts, 5 sets. | The full episode passes. The smoke template fails `--strict` (exit 1), as designed. |
| 6 | `shot_manifest.py` had a hard-coded fps and a non-deterministic `created_at`. Paths disagreed (`builds/episode_1` vs `builds/e01`). | fps is read from config. The timestamp is optional (`--stamp`). Paths are `builds/eNN/` and repo-relative everywhere. | re-run on a manifest |
| 7 | README and setup pointed to files that don't exist (`hermes-config/config.yaml`). The setup script would have run account sign-ins. | README and windows-setup were corrected. `setup-windows.bat` only checks and prints; it signs in to nothing. | read through |

## 3. Next steps (in order)

1. **You:** rotate the key and decide on the history (section 0).
2. **You, in Unity, about 1 day:** open `unity/` in Hub and let the packages resolve. Assign a URP pipeline asset in Graphics settings, or the project renders with Built-in.
3. **You:** build the style kit. That means the scenes `workshop`, `village_square` and `sleigh_ridge` (the episode also uses `snowy_lane` and `village_rooftops`), the prefabs `santa_clay`, `elf_clay`, `reindeer_clay` and `juniper_clay`, and the `Clay_*` materials. Commit them together with their `.meta` files.
4. Run `Unity.exe -batchmode -quit -projectPath unity -executeMethod CartoonPipeline.ValidateStyleKit`. Then render one shot with `python pipeline/unity_mcp.py --manifest builds/e01/manifest.json --shot e01_s01`, and check the frames before running all 30.
5. Run `scripts\build.bat 1` to produce `builds/e01/episode_01.mp4`. If `builds/e01/soundtrack.wav` exists, it is muxed in.
6. Open items: `ValidateStyleKit` checks only 3 scenes and 3 prefabs, fewer than the episode uses. Timeline time is shot-local. The episode is 156.5 s, against a ~165 s target.

## 4. Not done, on purpose

- No Unity launch, render, purchase, account or key change, or post.
- Not touched: `main`, git history, and the nicelist project.
- One subagent ran `pip install -r pipeline/requirements.txt` (pyyaml was already installed, so nothing changed).
