# Unity clay material research (2026-12-12)

Question: can we just import a free Unity material/shader and get clay SSS + fingerprint + sheen for free (URP, Unity 6)?

## Answer: no — nothing free beats our custom shader
URP has no built-in SSS shading model (HDRP does, diffusion profiles); in URP SSS is always an approximation you build (wrap/transmission term). So "import material, get clay free" doesn't exist as a shader; what exists free is textures.

| Option | Price | SSS | Fingerprint | Sheen | Verdict |
|---|---|---|---|---|---|
| EmaceArt Free Plasticine PBR (itch.io) | Free | No (textures only: BaseColor/Normal/Roughness/Height 8K, 7 URP Lit materials) | Yes, in maps | Only via roughness map | Good texture reference; 8K heavy, licence: use in projects, don't redistribute standalone — so cannot commit maps to repo. No SSS/sheen gain over custom. |
| EmaceArt 12 Toon Plasticine | $9 | No | Yes, finger smudges | Roughness only | Same, more colours. Only buy if we want texture variety. |
| Pre-Integrated SSS Skin Shader URP (Asset Store) | $4.99 | Yes, skin LUT | No | No | Skin, not clay; 2022.3 target, Unity 6 unverified. |
| Lux URP Essentials (Asset Store) | $12.50 | Transmission + wrapped diffuse, fuzz/cloth | No | Fuzz ≈ sheen | Closest paid all-rounder, but old URP lineage, no fingerprint/boil/triplanar; would replace, not improve, our shader. |
| Jonas Johansson clay material | Free writeup | No | Substance fingerprints, oily light catch, UV boil | Via smoothness map | Validates our approach: fingerprint + oil sheen + boil is the clay tell. Built-in pipeline surface shader, not importable URP. |
| John Austin fast SSS URP / separable SSS Unity 6 | Free code | Wrap / screen-space blur | No | No | Techniques already in our shader (wrap+back-transmission); screen-space SSS is overkill/risky in batch. |
| **Our ClayStopMotion.shader** | Ours | Wrap terminator + back-transmission, tinted | Triplanar fingerprint normal + grain/cavity | **Added 2026-12-12** | Oren-Nayar diffuse, boil, glaze option, batch-safe fog. Keep. |

## Change made
Added soft oily sheen to ClayStopMotion: `_SheenAmount` (default 0.35), `_SheenColor` warm; fresnel^3 × wrapped light × cavity modulation — fingerprints catch light at grazing angles, no hard CG reflection. Matte-everything was an overcorrection; real plasticine has this sheen.

## Sources
- https://emaceart.itch.io/free-plasticine-pbr-material-substance-texture
- https://emaceart.itch.io/11-toon-plasticine-pbr-material-substance-texture
- https://assetstore.unity.com/packages/vfx/shaders/pre-integrated-subsurface-scattering-sss-skin-shader-urp-296186
- https://assetstore.unity.com/packages/package/150355
- https://www.jonasjohansson.dev/blog/clay-material-in-unity/
- https://johnaustin.io/articles/2020/fast-subsurface-scattering-for-the-unity-urp
