# Sets

Place approved environment prefabs here. Scenes in `Assets/Scenes/` compose
these sets with characters and cameras.

Scenes required by the style kit: `workshop.unity`, `village_square.unity`,
`sleigh_ridge.unity` (see `unity/Assets/Scenes/README.md`).

Set prefabs:
- `village_square.prefab` — main set (used by `village_square.unity`), clay shader, baked lighting
- `sleigh.prefab` — prop (used by `sleigh_ridge.unity`)

Open item: `workshop.unity` has no set prefab listed yet. Add one here when the
workshop set is approved.

Rules:
- Lighting baked once; no dynamic real-time GI changes per shot
- Camera positions are shot-specific, not set-specific
- Clay materials come from `Assets/Styles/` (`Clay_*`), not per-set copies
