# FILM_SKILL_EVAL — make-the-film

Skill: **make-the-film** (James Dimachkie, Apache-2.0, 57-line SKILL.md + TOOLING.md).
Found: referenced in repo `hermes-skills/skills.txt` ("film methodology — briefs, workprint,
look-and-fix, delivery; install: hermes skill install make-the-film"), NOT installed on this
Windows machine (.hermes/skills = google-agents-cli only). Read online 2026-12-12.
Sources: https://www.aiuxplayground.com/skills/make-the-film ·
https://www.thereelstack.com/lab/make-the-film-agent-skill-short-films-in-code-synced-sound-no-video-model

## What the skill actually is
Not a tech stack. A working method for ONE short film from an open brief, agent decides
subject/look/sound/means. Five steps, each ends looking at something made:
0. Animate subject — things act/react/change each other; not a handsome object turning.
1. Find what happens — two sentences, causal order unshuffleable; first picture in minutes.
2. Proof your biggest doubt — smallest test for riskiest transition/contact.
3. Build to a workprint — whole film end-to-end with synced sound ASAP, any quality;
   shared code only out of two shots that already work; keep workprint as baseline.
4. Look, name, change — inspect first/last frame, both sides of every join, fastest
   motion, small readable things; name what viewer would miss; fix cause, re-look.
5. Deliver what you saw — verify master by measurement (decode/length/A-V sync/headroom)
   AND by eye on decoded frames; hand over editable sources; say what you couldn't check.
Tools note: means serve film; if tool/template/checker starts deciding, set it aside.
Evidence claim: 36,000-word predecessor lost to one-sentence prompt; starter code copied
itself into 10/10 films that saw it; Blender/framework films weaker than from-scratch code
(in their 19-run test, for 10-second code films).

## Why it burned Jonh
Skill optimises for a single bespoke film, agent inventing means each time. Applied to a
series it inverts: agent re-plans story/camera/tech stack per episode (token waste),
picks Blender because it can, render = hours for seconds, nothing reusable compounds.
Jonh's corrections were exactly right: deterministic pipeline first, Blender models first
(assets once), Unity fast pass, micromanage means so agent stops choosing them.

## Keep (guidelines worth extracting)
- Two-sentence causal arc per episode; unshuffleable moments. Preschool = one transition.
- Proof biggest doubt first: riskiest shot/contact/transition as smallest test before build.
- Workprint early, synced sound same clock, keep as baseline; judge later passes against it.
- Look-name-change QA: first/last frame, joins, fastest motion, readable small things;
  name viewer miss, fix cause not symptom. This is our render QA checklist, automatable.
- Deliver-what-you-saw verification: ffprobe decode/duration/sync/loudness + decoded-frame
  eye check; honest unheard-audio note. Bake into assemble.py as gates.
- Animate subject rule: characters act on each other; no turntable beauty shots.
- Shared code only from two working shots — don't pre-build framework; pipeline grows
  from proven episodes (but once proven, freeze it — see discard).
- Means-serve-film: if template/checker dictates story, set aside. (Inverse also true here.)

## Discard / invert for series pipeline
- Agent chooses tech stack per film → FIXED stack: Blender factory assets → FBX →
  Unity URP manifest render → FFmpeg. Agent fills manifest, never re-decides means.
- Write-your-own-renderer each time → renderer exists (CartoonPipeline.cs); reuse.
- No templates/palettes/tempos baked in → series NEEDS baked style kit: clay materials,
  12fps cadence, colour/shape language, camera grammar, episode template. Consistency
  is the product; novelty per episode is cost.
- Blender-as-renderer → Blender = modelling only. Render in Unity real-time.
- Open brief, agent invents subject → series bible + episode list; agent scripts within it.
- One film, stranger watches to end → catalogue: cost/episode and episodes/week are
  the metrics, plus retention. Token budget per episode is a design constraint.
- remote-render-farm fallback → unnecessary once Unity pass is seconds/minutes.

## Deterministic pipeline lessons (ours, validated by the burn)
1. Manifest is contract: script → shot manifest JSON → render → assemble. Same manifest,
   same film. LLM only at script/manifest layer, never per frame.
2. Assets once, episodes many: hero models/prefabs/materials amortise; sets are current
   weak link, fix in kit not per shot.
3. Workprint = mock/low-res full episode with sound before hero render; QA joins there.
4. QA gates in code: ffprobe checks + contact-sheet frames at joins/first/last.
5. Freeze means, vary story: new episode = new manifest + maybe one new prop.
6. Measure token+time cost per episode; if planning exceeds render, pipeline is wrong.

## Verdict
Keep skill as director's checklist (steps 0-5) inside episode workflow. Discard its
means-freedom for series work. It was right for proving a film can be made; wrong tool
for making fifty. Our pipeline is the skill with means frozen — which is the point.

## Engine choice: Unity vs Roblox vs Blender
- Blender: modelling/rigging factory only. Render hours/seconds = dead for series.
  Keep for hero assets, clay sculpt, FBX export. Never render episodes here.
- Unity URP: current pipeline, prefabs/materials/manifest batch render proven e01-e06,
  real-time pass, shaders/fingerprint clay, rigged assets drop into IP game later,
  full control, no platform gate. Cost: set quality is on us, build-once kit needed.
- Roblox Studio: fastest scene building (generative meshes, studs, instant play),
  proven in PACK THIEVES; but look reads Roblox, IP tied to platform, export/render
  control weak, preschool clay look fights platform aesthetic, assets not portable
  to own game. Good for prototyping/blocking, wrong master pipeline.
Verdict: Unity master, Blender factory, Roblox only if IP pivots to Roblox game.

## Roblox YouTube creators workflow (researched 2026-12-12)
Story first (hook/rule/escalation/twist/loop ending), animate rigs in Studio
Animation Editor (free) or Moon Animator 2 (paid plugin, multi-rig+props+camera
one timeline, cutscene-style), small set + lighting, scripted camera record,
voice/SFX/captions in CapCut/editor. Secret is reusable libraries: rigs, walk/
reaction clips, face decals, props, backdrops swapped per episode. From scratch
6-10h/short; library amortises to multiple shorts/week. Examples Gelo Stories
17M/12M views premise-led.
Vs Unity pipeline: Roblox faster to first video (assets/catalogue/free sets),
audience built-in, but look = Roblox, IP/platform lock, manual keyframing per
shot (not manifest-deterministic), preschool clay differentiation lost, export
is screen record. Unity slower kit build, then manifest episodes, own look/IP,
game-ready. Lesson to steal: reusable clip/pose library + premise-first titles +
loop ending, apply inside Unity manifest system.
