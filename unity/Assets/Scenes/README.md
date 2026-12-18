# Scenes

Shot-level scenes. `RenderShot` opens `Assets/Scenes/<scene>.unity` by name
(the `scene` field in the shot manifest), so file names must match exactly.

Required for the style kit (checked by `CartoonPipeline.ValidateStyleKit`):

- `workshop.unity` — Santa's workshop interior
- `village_square.unity` — main set (see `unity/Assets/Sets/README.md`)
- `sleigh_ridge.unity` — sleigh flight ridge

Rules:
- Each scene references shared prefabs from `Assets/Characters` and `Assets/Sets`
  and the locked clay materials from `Assets/Styles` (`Clay_*`). No per-scene copies.
- Lighting baked once per scene; no real-time GI changes per shot.
- Named cameras (e.g. `master_cam`, `tracking_cam`) are looked up by GameObject
  name. Missing cameras fall back to `Camera.main` with a warning.
- Commit `.unity` files together with their `.meta` files.
