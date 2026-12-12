# Reusable 5-Stage Pottery Claymation Production Pipeline Specification

**Status:** Canonical Architecture Specification (v2.0 — Blender 5.1 + Unity 6 URP)
**Project Root:** `C:/Users/Admin/Documents/Dev/cartoon-series-pipeline`

---

## Overview

This specification defines the end-to-end, deterministic **5-stage claymation production pipeline** used to author handcrafted pottery/clay characters, vehicles, props, stages, and multi-shot 2–3 minute animated episodes. Every stage produces strict machine-verifiable artifacts with locked naming, scale, axis, bone, socket, and material contracts so assets move cleanly from concept sheets through Blender 5.1 procedural/sculpted factories into Unity 6 URP batch rendering without manual fixups.

```
[Stage 1: Concept & Reference Sheets]
        │  proportions, clay mass ratios, turnaround silhouettes, palette map
        ▼
[Stage 2: Pottery Clay Shader & Style Kit]
        │  11 canonical Clay_* material slots, triplanar micro-relief, 12fps-on-24fps look
        ▼
[Stage 3: Blender 5.1 Sculpt/Rig Asset Factory]
        │  metaball/voxel-remeshed clay volumes, thumbprint displacement, UVs, skinned rigs, sockets -> .fbx + preview .png
        ▼
[Stage 4: Unity Prefab & Stage Assembly]
        │  deterministic FBX import, Clay_* material binding, socket FX/props, non-clipping stage layout
        ▼
[Stage 5: Data-Driven 2–3 Minute Multi-Shot Director]
           JSON episode manifest (24–36 shots, 120–180s), procedural + clip choreography, URP batch render -> FFmpeg MP4
```

---

## Global Scale, Unit & Coordinate Axis Conventions

All stages enforce a zero-ambiguity metric and handedness bridge between Blender 5.1 and Unity 6:

| Property | Blender 5.1 Authoring Space | FBX Export Settings (`export_scene.fbx`) | Unity 6 Runtime Space |
| :--- | :--- | :--- | :--- |
| **Unit Scale** | `1.0 Blender meter` (`METRIC`, `scale_length = 1.0`) | `apply_unit_scale=True`, `global_scale=1.0`, `apply_scale_options='FBX_SCALE_ALL'` | `1.0 Unity meter` (`Transform.localScale == (1, 1, 1)`) |
| **Up Axis** | `+Z` (`(0, 0, +1)`) | `axis_up='Y'` | `+Y` (`(0, +1, 0)`) |
| **Forward Axis** | `-Y` (`(0, -1, 0)` — standard Blender Front View) | `axis_forward='Z'` | `+Z` (`(0, 0, +1)` — `Transform.forward`) |
| **Character Left (`.L`)** | `+X` (`(+1, 0, 0)`) | Converted via right-to-left handedness | `-X` (`(-1, 0, 0)`) |
| **Character Right (`.R`)** | `-X` (`(-1, 0, 0)`) | Converted via right-to-left handedness | `+X` (`(+1, 0, 0)`) |
| **Ground Plane** | `Z = 0.000 m` (soles/hooves/runners flush on XY plane) | Root origin `(0, 0, 0)` | `Y = 0.000 m` (flush on XZ ground plane) |
| **Leaf Bones** | Disabled | `add_leaf_bones=False`, `primary_bone_axis='Y'`, `secondary_bone_axis='X'` | Clean bone tree without `_end` clutter |

### Rest-Pose Bone Axis Invariant
All primary animation pivot bones are authored with vertical `+Z` rest vectors (`roll = 0.0`) in Blender so that every bone imports into Unity with **identity `localRotation` (`localEulerAngles == Vector3.zero`)** in bind pose. This guarantees seamless interoperability between:
1. Direct procedural Euler choreography (e.g., `CartoonPipeline.cs` setting `localEulerAngles = Vector3.zero` on reset, `-72°` X for seated legs, `±138°` Z for wave/cheer arcs), and
2. Keyframed `AnimationClip` / Timeline / Animator playback.

### Canonical Asset Dimensions
| Asset ID | Export File | Target Height (`Y` in Unity / `Z` in Blender) | Footprint & Silhouette Proportion Rule |
| :--- | :--- | :--- | :--- |
| **Santa (Pottery Elder)** | `santa_clay.fbx` | **`1.85 m`** | Heavy pear-shaped bell silhouette (`~0.98 m` wide across coat belly), low center of gravity, curved cap peaking at `1.85 m`. |
| **Elf (Pottery Apprentice)** | `elf_clay.fbx` | **`1.10 m`** | Top-heavy apprentice silhouette (`~36%` head-to-body ratio), wide pinched clay ears, drooping cap peaking at `1.10 m`. |
| **Reindeer (Folk-Art Pottery)** | `reindeer_clay.fbx` | **`1.65 m`** | Sturdy barrel chest, proud thick neck, flattened clay-slab branching antlers peaking at `1.65 m`, `~1.48 m` nose-to-tail length. |
| **Pottery & Wood Sleigh** | `sleigh_pottery.fbx` | **`~1.12 m`** (`~2.36 m` L × `~1.38 m` W) | Swept swan-neck front hood, curved runners with spiral scrolls, recessed cabin floor (`<= 0.31 m`) & bench (`~0.48 m`) with elevated non-clipping sockets. |

---

## Stage 1: Concept & Turnaround Reference Sheets

Before modeling any character, prop, or environment set, Stage 1 defines a structured visual and dimensional brief under `design/`:

1. **Silhouette & Mass Ratios**:
   - Every character uses unmistakable stop-motion clay proportions (pear-heavy Elder, top-heavy Apprentice, slab-antlered Folk-Art Quadruped) readable even as a pure black silhouette.
   - Minimum wall/appendage thickness is **18 mm** (`0.018 m` at 1:1 scale) so thin parts (ears, antlers, hat brims, sleigh panels) read as hand-pressed pottery slabs rather than paper-thin CGI polygons.
2. **Tactile Clay Grammar**:
   - Zero razor-sharp booleans or raw intersecting primitives.
   - Forms meet with soft rolled clay fillets, pinched ridges, carved pottery-tool flutes (beards, wood grain), and subtle asymmetric thumbprint dimples.
3. **Deliverables**:
   - Dimensional spec table (height, joint pivot elevations, socket offsets, material slot breakdown).
   - Orthographic / 3/4 clay turnaround sheets (`design/renders/<asset>_preview.png`) rendered under neutral 3-point clay studio lighting for visual sign-off.

---

## Stage 2: Pottery Clay Shader & Style Kit

All assets draw exclusively from a locked **11-material Pottery Clay Palette**. Blender preview shaders and Unity 6 URP shaders (`unity/Assets/Styles/Materials/<MaterialName>.mat`) share identical material slot names so FBX imports bind deterministically with zero unassigned pink materials.

### Canonical Material Slot Contract

| Material Slot Name | Clay Body Type | Base Albedo (sRGB Hex / Linear Approx) | Roughness | Subsurface / Glaze Behavior | Primary Asset Usage |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `Clay_Terracotta` | Kiln-fired red terracotta | `#B8432E` | `0.78` | Matte unglazed earthenware, warm SSS | Santa coat & cap, sleigh outer pottery hull, reindeer collar, elf mittens |
| `Clay_Kaolin` | Soft white kaolin slip | `#EFE9DF` | `0.82` | Chalky matte porcelain slip, soft SSS | Santa carved beard, mustache, brows, coat fur trim, cuffs & hat pom |
| `Clay_Ironstone` | Dark charcoal ironstone | `#2B2A2D` | `0.68` | Dense fired stoneware, subtle satin sheen | Santa & elf boots, Santa belt, sleigh curved runners & wrought struts |
| `Clay_Bisque` | Warm unglazed bisque skin | `#E8B496` | `0.74` | Soft warm skin clay subsurface scatter | Santa & elf faces, cheeks, bulbous elder nose, pinched elf ears |
| `Clay_Moss` | Sage/forest moss clay | `#3F6E4A` | `0.79` | Matte organic earth pigment clay | Elf apprentice tunic, drooping cap, sleigh quilted seat cushion |
| `Clay_Ochre` | Golden mustard ochre slip | `#D69A3A` | `0.58` | Burnished satin slip clay | Belt buckles, reindeer harness bells, sleigh rim piping & scroll medallions, elf cap bell |
| `Clay_Earthenware` | Warm chestnut earthenware | `#8E5434` | `0.77` | Hand-smoothed terracotta-brown body | Reindeer torso, neck, head, ears, upper/lower legs |
| `Clay_Umber` | Deep roasted raw umber | `#4A3123` | `0.75` | Carved dark wood-clay stoneware | Reindeer hooves, sleigh interior planks & recessed bench frame, elf belt & brows, Santa mittens |
| `Clay_Sandstone` | Buff oatmeal sandstone | `#D8C3A5` | `0.80` | Coarse grogged pottery slab clay | Reindeer slab antlers, chest bib & tail tuft, elf scalloped collar & cuffs |
| `Clay_BerryGlaze` | Kiln-glazed crimson ceramic | `#C92434` | `0.22` | High-gloss ceramic clearcoat (`Coat 0.85`) | Reindeer glowing ceramic bead nose, festive sleigh & tunic accents |
| `Clay_EyeBead` | Obsidian glazed ceramic bead | `#161518` | `0.12` | Wet-gloss fired glass/ceramic (`Coat 1.0`) | Pressed-in ceramic bead eyes across all characters |

### Style Kit Rendering Rules
- **Micro-Relief**: Triplanar fingerprint whorls + broad hand-molded normal undulation (`Clay_*` matte slots) contrasted against smooth kiln-glazed clearcoat (`Clay_BerryGlaze`, `Clay_EyeBead`).
- **Stop-Motion Frame Cadence**: Rendered at `24 fps` container rate with `12 fps` stepped animation holds (`step_ratio = 2`, animation evaluated on twos) while camera pans optionally interpolate or step per shot style.

---

## Stage 3: Blender 5.1 Sculpt/Rig Asset Factory

Implemented in `blender_factory/build_pottery_characters.py` and executed headlessly via Blender 5.1 (`blender.exe -b -P blender_factory/build_pottery_characters.py`).

### Mandatory Sculpted Geometry Pipeline
1. **Organic Clay Volume Synthesis (Zero Raw Primitives)**:
   - Major anatomical and structural clay masses are constructed from multi-element **Metaball fields** (`BALL`, `CAPSULE`, `ELLIPSOID`, including `use_negative=True` subtractive clay hollows for eye sockets, pinched ear conchas, coat collar wells, and the sleigh's recessed cabin & cargo bay) and lofted organic clay profiles.
   - Converted meshes are unified via **Voxel Remesh** (`REMESH` modifier, `mode='VOXEL'`, `voxel_size = 0.010 m – 0.015 m`) + surface relaxation (`SMOOTH` modifier) so joints, limbs, snouts, antler branches, and hull walls fuse with continuous hand-pressed fillets.
2. **Multi-Frequency 3D Clay Displacement & Thumbprint Indentations**:
   - **Low-frequency hand-forming**: Broad 3D turbulence (`scale ~3.5 Hz`, amplitude `3–6 mm`) breaks digital symmetry so every silhouette feels hand-thrown.
   - **Mid-frequency potter's undulations & tool grooves**: Soft finger-smoothing waves (`scale ~11 Hz`, amplitude `1.2–2.5 mm`), plus directional carved flutes on Santa's beard and wood-clay grain grooves on the sleigh's `Clay_Umber` planks.
   - **Localized Thumbprint Dimples**: Explicit Gaussian inward depressions (`2.0–4.5 mm` deep, `22–45 mm` radius) stamped across clay surfaces (coat belly, hat folds, cheeks, tunic, reindeer flanks, slab antlers, sleigh side panels). Glazed ceramic beads (`Clay_EyeBead`, `Clay_BerryGlaze`) remain smooth kiln-fired surfaces.
3. **Clean Automatic UV Unwrapping**:
   - Every sculpted asset receives a non-overlapping **Smart UV Project** (`angle_limit = 66°`, `island_margin = 0.02`) stored in `UVMap` for texture/normal baking and shader detail mapping.
4. **Multi-Material Slot Assignment**:
   - Distinct clay pieces carry exact `Clay_*` material assignments on a single unified `SkinnedMeshRenderer`-ready mesh per character (and single unified hull mesh on `sleigh_pottery.fbx`), stripping any unused material slots.
5. **Skinned Armature & Vertex Weighting**:
   - Smooth geodesic/capsule bone envelope weights with soft joint falloff zones (`max 4 bone influences per vertex`, normalized to `1.0`), tested in headless pose-deformation sanity checks prior to export.

---

## Canonical Bone Hierarchy & Socket Anchor Contract

### 1. Humanoid Armature (`santa_clay.fbx`, `elf_clay.fbx`)

Top-level Armature object: `Armature`. Mesh object: `<asset>_mesh` (with Armature modifier).

```text
Armature
└── Root                          # (0, 0, 0) ground origin
    ├── BodyPivot                 # Pelvis / waist CoM pivot (CartoonPipeline: root/Armature/.../BodyPivot)
    │   ├── Spine                 # Mid-torso / belly deform sub-bone
    │   │   └── Chest             # Upper torso / shoulder-girdle deform sub-bone
    │   ├── HeadPivot             # Neck base pivot (direct child of BodyPivot)
    │   │   ├── HatPivot          # Cap base deform bone
    │   │   │   └── HatTip        # Drooping cap tail / pom deform bone
    │   │   ├── BeardPivot        # [santa_clay only] Carved clay beard secondary motion
    │   │   ├── EarLPivot         # [elf_clay only] Left pinched clay ear
    │   │   ├── EarRPivot         # [elf_clay only] Right pinched clay ear
    │   │   └── [Empty] HeadTopSocket
    │   ├── ArmLPivot             # Left shoulder pivot (direct child of BodyPivot)
    │   │   └── ForearmL          # Left elbow pivot
    │   │       └── HandL         # Left clay mitten + [Empty] HandLSocket
    │   ├── ArmRPivot             # Right shoulder pivot (direct child of BodyPivot)
    │   │   └── ForearmR          # Right elbow pivot
    │   │       └── HandR         # Right clay mitten + [Empty] HandRSocket
    │   ├── [Empty] GiftCarrySocket   # Canonical two-handed chest-front prop carry anchor
    │   └── [Empty] GiftHold          # Co-located legacy alias for CartoonPipeline.cs
    ├── LegLPivot                 # Left hip pivot (sibling of BodyPivot under Root)
    │   └── ShinL                 # Left knee pivot
    │       └── FootL             # Left clay boot
    └── LegRPivot                 # Right hip pivot (sibling of BodyPivot under Root)
        └── ShinR                 # Right knee pivot
            └── FootR             # Right clay boot
```

### 2. Quadruped Armature (`reindeer_clay.fbx`)

```text
Armature
└── Root                          # (0, 0, 0) ground origin
    ├── BodyPivot                 # Barrel torso CoM pivot
    │   ├── ChestDeform           # Front chest & collar bells deform sub-bone
    │   ├── RumpDeform            # Rear haunches deform sub-bone
    │   ├── HeadPivot             # Neck-base / head pivot (direct child of BodyPivot)
    │   │   ├── JawPivot          # Muzzle / lower jaw sub-bone
    │   │   ├── AntlerLPivot      # Left clay-slab branching antler
    │   │   ├── AntlerRPivot      # Right clay-slab branching antler
    │   │   ├── EarLPivot         # Left pinched folk-art ear
    │   │   ├── EarRPivot         # Right pinched folk-art ear
    │   │   └── [Empty] NoseSocket    # Tip of Clay_BerryGlaze nose bead (anchor for NoseLight)
    │   ├── TailPivot             # Upturned clay tail tuft pivot
    │   ├── [Empty] HarnessHitchSocket # Front chest collar tow-rein anchor
    │   └── [Empty] BackMountSocket    # Dorsal back prop/rider anchor
    ├── LegFLPivot                # Front-left upper leg pivot
    │   └── KneeFL ──► HoofFL
    ├── LegFRPivot                # Front-right upper leg pivot
    │   └── KneeFR ──► HoofFR
    ├── LegBLPivot                # Back-left upper leg pivot
    │   └── HockBL ──► HoofBL
    └── LegBRPivot                # Back-right upper leg pivot
        └── HockBR ──► HoofBR
```

### 3. Pottery Sleigh Hierarchy & Non-Clipping Socket Contract (`sleigh_pottery.fbx`)

```text
SleighBody                        # Unified sculpted pottery-and-wood sleigh mesh (origin at ground Z=0)
├── [Empty] SeatSocket            # Primary seated character anchor (strictly ABOVE recessed bench & cabin floor)
├── [Empty] SantaSeatSlot         # Co-located alias for CartoonPipeline.cs compatibility
├── [Empty] HeroGiftSocket        # Primary rear cargo bay hero gift anchor (strictly ABOVE cargo deck floor)
├── [Empty] HeroGiftSlot          # Co-located alias for CartoonPipeline.cs compatibility
└── [Empty] HitchSocket           # Front nose crossbar tow-hitch anchor
```

#### Non-Clipping Elevation Invariants (`sleigh_pottery.fbx`)
- **Runner Contact Plane**: `0.000 m` (wrought `Clay_Ironstone` runners rest flush on ground).
- **Hull Underside Clearance**: `>= 0.200 m` above ground (supported by sculpted vertical/angled struts).
- **Recessed Footwell Floor Top Surface**: `<= 0.310 m` across the forward cabin legroom zone (`Unity Z = +0.04 m .. +0.70 m`).
- **Recessed Bench Cushion Top Surface**: `~0.470–0.490 m` across the mid-rear seating zone (`Unity Z = -0.34 m .. -0.02 m`).
- **`SeatSocket` / `SantaSeatSlot` Elevation**: Positioned cleanly **above** the measured bench surface (`>= bench_top_z + 0.035 m`, target `~0.52 m`) with open forward legroom so a seated character (`LegLPivot`/`LegRPivot` pitched `-72°` forward) never penetrates the bench cushion, footwell planks, side walls, or swan-neck hood.
- **`HeroGiftSocket` / `HeroGiftSlot` Elevation**: Positioned cleanly **above** the rear cargo deck surface (`>= cargo_top_z + 0.160 m`, target `~0.72 m`) so a `0.32 m` hero gift box rests completely clear of the cargo deck floor and rear hull walls.

---

## Stage 4: Unity Prefab & Stage Assembly

Once Blender exports `.fbx` files into `blender_factory/exports/` and shaders in `unity/Assets/Styles/` are ready, the Unity Editor assembly step imports and binds prefabs deterministically:

1. **FBX Staging -> Unity Assets**:
   - Character FBXs copy to `unity/Assets/Characters/Models/<name>.fbx` -> wrapped into `unity/Assets/Characters/<name>.prefab`.
   - Vehicle/Prop FBXs copy to `unity/Assets/Sets/Models/sleigh_pottery.fbx` -> wrapped into `unity/Assets/Sets/sleigh.prefab`.
2. **ModelImporter Settings**:
   - `globalScale = 1.0`, `useFileScale = true`, `bakeAxisConversion = false` (already axis-converted to `+Y` up / `+Z` forward on FBX export).
   - `materialImportMode = ImportViaMaterialDescription`, remapping every `Clay_*` slot by exact name to `Assets/Styles/Materials/Clay_*.mat`.
   - `animationType = Generic` (`Root` motion node = `Armature/Root`) so both `SkinnedMeshRenderer` bone transforms (`BodyPivot`, `HeadPivot`, `ArmLPivot`, etc.) and Animator/Timeline tracks operate on the exact same hierarchy.
3. **Socket Prop & Light Wiring**:
   - `elf_clay.prefab` & `santa_clay.prefab`: Instantiate inactive `HeldHeroGift` child under `GiftCarrySocket` / `GiftHold`.
   - `reindeer_clay.prefab`: Attach warm-red URP Point Light `NoseLight` (`color = #FF3B30`, `range = 2.4 m`, default `intensity = 2.8`) directly to `NoseSocket`.
   - `sleigh.prefab`: Expose `SleighBody/SeatSocket` (`SantaSeatSlot`) and `SleighBody/HeroGiftSocket` (`HeroGiftSlot`) for zero-clip character boarding and cargo placement.
4. **Rig Binding Helper (`CharRig.Bind`)**:
   - Recursive/path-tolerant bone lookup (`FindDeepChild(root, "BodyPivot")`, `FindDeepChild(body, "HeadPivot")`, `FindDeepChild(body, "GiftCarrySocket") ?? FindDeepChild(body, "GiftHold")`) binds both legacy flat hierarchies and skinned `Armature/Root/...` FBX hierarchies seamlessly.

---

## Stage 5: Data-Driven 2–3 Minute Multi-Shot Director

Stage 5 scales deterministic rendering from short tests to full **2–3 minute (`120 s – 180 s`, `2,880 – 4,320 frames` @ 24fps)** multi-scene claymation episodes.

### Episode Manifest Architecture (`builds/e<NN>/manifest.json`)
An episode is decomposed into **3 Acts / 24–36 Shots** (`3.5 s – 7.5 s` per shot), driven entirely by JSON without hardcoded single-shot scene state:

```json
{
  "episode": 1,
  "title": "The Last Pottery Gift",
  "fps": 12,
  "render_fps": 24,
  "resolution": [1920, 1080],
  "style_kit": "pottery_clay_v2",
  "shots": [
    {
      "shot_id": "e01_s01",
      "act": 1,
      "scene": "workshop_interior",
      "characters": ["santa_clay", "elf_clay", "reindeer_clay"],
      "camera": { "preset": "dolly_establish", "from": [-0.4, 1.55, -3.2], "to": [0.05, 1.48, -2.9], "look_target": "elf_clay:HeadPivot", "fov": 38 },
      "start_frame": 0,
      "end_frame": 144,
      "beats": [
        { "actor": "elf_clay", "action": "inspect_and_pickup", "target_prop": "BenchGift", "socket": "GiftCarrySocket", "u_range": [0.0, 0.68] },
        { "actor": "elf_clay", "action": "scurry_carry", "from": [-0.45, 0.0, 0.25], "to": [1.85, 0.0, -0.15], "u_range": [0.68, 1.0] },
        { "actor": "santa_clay", "action": "warm_supervise", "at": [0.45, 0.0, 0.72], "yaw": 212 }
      ],
      "dialogue": "One last parcel fresh from the kiln!",
      "audio_cue": "workshop_hearth_bells.wav",
      "output_dir": "builds/e01/shots/s01"
    }
  ]
}
```

### Reusable Choreography Action Library
- **Locomotion**: `idle_breathe`, `walk_waddle` (Elder heavy weight shift), `scurry_hop` (Apprentice lively bounce + squash/stretch), `quadruped_walk`, `quadruped_prance_rear`, `sleigh_taxi_and_climb`.
- **Socket Interactions**: `pickup_to_socket` (interpolates prop into `GiftCarrySocket`), `handoff_arc` (parabolic transfer from `elf_clay:GiftCarrySocket` -> `sleigh_pottery:HeroGiftSocket` with sleigh suspension dip), `board_seat` (parabolic hop onto `sleigh_pottery:SeatSocket` transitioning legs to `-72°` seated pose).
- **Expressive Acting**: `wave_greeting`, `belly_chuckle`, `cheer_jump`, `head_turn_look_at`, `antler_nod_and_nose_glow`.
- **Camera Grammar**: `establish_wide`, `medium_two_shot`, `close_reaction` (35–50mm portrait framing), `low_angle_hero_launch`, `tracking_flyby`.

### Batch Execution & Assembly
1. `python pipeline/shot_manifest.py` validates shot continuity, frame ranges (`2,880–4,320` frames), character/set references, and socket contracts.
2. `python pipeline/unity_mcp.py` invokes Unity 6 headless (`-batchmode -projectPath unity -executeMethod CartoonPipeline.CartoonPipeline.RenderShot`) per shot, caching stepped 12fps frames (`frame_0000.png` .. `frame_NNNN.png`) at 1920×1080 sRGB.
3. `python pipeline/soundtrack.py` & `python pipeline/assemble.py` stitch all shot image sequences and sync foley/music/dialogue stems via FFmpeg (`libx264 -crf 17 -pix_fmt yuv420p`) into `builds/e<NN>/episode_<NN>.mp4`.
