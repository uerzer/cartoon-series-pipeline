# Characters

Place approved claymation character prefabs here. `RenderShot` instantiates them
by file name (`Assets/Characters/<name>.prefab`) when a shot lists them in `characters`.

- `santa_clay.prefab` — hero character, clay shader material, rigged
- `elf_clay.prefab` — supporting character
- `reindeer_clay.prefab` — animal character

These three prefabs are required by `CartoonPipeline.ValidateStyleKit`.

Materials: each character uses one `Clay_*` material from `Assets/Styles/`
(for example `Clay_Santa`, `Clay_Elf`, `Clay_Reindeer`), built from the locked
clay shader in `Assets/Styles/clay-shader.md`.

Rules:
- One material per character, all using the locked clay shader
- No per-shot material edits
- Animation clips at 12 fps, stepped
- Each animation clip name matches the shot `action` field, so it can be driven
  by an Animator on the object of the same name
