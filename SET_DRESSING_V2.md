# Set dressing v2 — foreground/midground depth (2026-12-13)

`unity/Assets/Editor/SetDressingV2.cs` — additive layer on top of `SetPass`
(which owns facades, path, background hills/pines/plate, exposure and fog).
Targets the known weak link: flat houses on empty snow, no near-camera depth.

Village: foreground pine boughs + snow mounds framing the shot edges,
lampposts with warm glow pools on the snow, sagging string lights between
lampposts and across each cottage facade, eave icicles, chimney clay-smoke
puffs, window/door glow pools, footprints along the path, snow-capped
picket fences, gift/sack props, ground mounds breaking the flat snow plane.
Workshop: string-light swag, stockings, shelf jars, layered rug, gift stack.

Invariants: deterministic (seed 20261213), idempotent (own root
`SetDressingV2_Clay`, scene files untouched), all geometry clones
`ClayMaster` so SSS-wrap/fingerprint + soft oily sheen read everywhere —
never matted out. Does not touch exposure, fog, volumes or scene lights.

## Apply
Order matters: **SetPass first, then SetDressingV2** (SetPass disables
scene lights; this layer adds two low lamppost point lights + emissive clay).

- Editor: open `village_square` / `workshop_interior`, run SetPass, then
  menu `Cartoon > Set Dressing V2 > Village|Workshop`. `Remove` undoes it.
- Batch (scene already open): `-executeMethod
  CartoonPipeline.SetDressingV2.ApplyVillageBatch` (or `ApplyWorkshopBatch`).
- Render one still and eyeball: foreground boughs must frame, not cover,
  centre action; if a shot camera is tighter/wider than the village master,
  nudge the `ForegroundFrame` z/x in `Village()` — everything else is
  anchored to cottage bounds / path coordinates from SetPass.

## QA
`python3 pipeline/test_set_dressing_v2.py` — static guards (sheen,
determinism, idempotence, no exposure/fog/light interference, foreground
edge clearance, string-light math, piece budget). 20/20 pass 2026-12-13.
Not yet render-verified in Unity — first still is the gate.
