# Vision — Handmade Clay Series in a Game Engine (Jonh, 2026-12-12)

## The idea
Gemini-style handmade clay backgrounds, stitched at high quality — but built as a
real-time game-engine scene, not hours of offline rendering. Build the scene like
Blender, record instantly. Image generation + modelling + shaders, rigged
characters, fast pass. Almost building a game — because the same assets, rigs and
world become the IP's game later.

## How the pieces fit
1. **Clay background plates (image gen):** generate handmade clay backdrop plates
   (village sky/hills, workshop wall) and stitch them into the scene as textured
   backdrop geometry. Slot: `unity/Assets/Sets/Plates/village_plate.png`
   (SetPass stitches it in automatically when present; procedural clay plate +
   stitched stars until then). Plates give the painterly handmade depth that
   primitives can't; 3D set sits in front for parallax.
2. **Modelling (Blender factory):** hero assets sculpted once in Blender
   (Santa/elf/reindeer/sleigh), exported FBX → Unity prefabs. Set dressing is
   procedural clay geometry in-engine (SetPass) so iteration is instant.
3. **Shaders:** `ClayStopMotion.shader` — triplanar earthenware grain +
   fingerprint/tool-mark normal, cavity, subsurface wrap, 12fps boil. Every
   surface, including procedural dressing, uses ClayMaster-derived materials so
   fingerprints read everywhere. This is the handmade signature.
4. **Rigging:** characters are rig-ready prefabs with named sockets
   (HeroGiftSlot, SantaSeatSlot); animation is directed in code per shot
   (stop-motion stepped). Keep rigs game-clean: named bones/sockets, no
   render-only hacks, so they drop into a playable build.
5. **Fast pass / instant recording:** Unity URP batch render, manifest-driven
   shots, 12fps cadence. A shot renders in seconds-to-minutes, an episode the
   same day. No Blender EEVEE hours.
6. **IP-game-ready structure:** sets are prefabs, characters are prefabs, props
   have sockets, dressing is deterministic code. The series world = the game's
   world. Nothing render-only that would need rebuilding for interactive.

## Quality bar
- Clunky is fine — preschool audience, Roblox-proven: readable shapes, colours,
  story arc beat polish. But handmade must read: fingerprints, irregular
  hand-pressed forms, warm light, layered depth. Flat CG primitives = fail.
- Every shot: foreground / midground characters / background plate depth.

## Pipeline
script → shot manifest → Unity batch (SetPass dressing + rigs + clay shader) →
frames → FFmpeg assembly + Suno song / TTS → episode. Test the series, if it
picks up, scale episodes; the world then becomes the game.
