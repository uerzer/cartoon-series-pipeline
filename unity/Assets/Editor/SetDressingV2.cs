using System;
using UnityEditor;
using UnityEngine;

namespace CartoonPipeline
{
    /// <summary>
    /// Set dressing v2 (2026-12-13): foreground/midground depth layer that
    /// SetPass does not cover. SetPass owns facades, path and background
    /// (hills/pines/plate); this adds the near-camera framing and lived-in
    /// detail that stops sets reading as flat houses on empty snow:
    ///   village  - foreground pine boughs + snow mounds framing the shot,
    ///              lampposts with warm glow pools on the snow, sagging
    ///              string lights, eave icicles, chimney clay-smoke puffs,
    ///              footprints along the path, picket fences, gift props,
    ///              ground mounds breaking the flat snow plane.
    ///   workshop - string-light swag, stockings, shelf jars, rug, gifts.
    /// Deterministic (fixed seed), idempotent, scene files untouched.
    /// CALL ORDER: run AFTER SetPass.Apply(scene) - SetPass disables scene
    /// lights and owns exposure; this layer adds only emissive clay + two
    /// low point lights and never touches exposure, fog or volumes.
    /// All geometry clones ClayMaster so the SSS-wrap/fingerprint shader and
    /// its soft oily sheen (_SheenAmount) read on every surface. Never set
    /// smoothness/matte overrides here: real plasticine reflects (Jonh,
    /// 2026-12-12). Batch entry: -executeMethod
    /// CartoonPipeline.SetDressingV2.ApplyVillageBatch (scene already open).
    /// </summary>
    public static class SetDressingV2
    {
        private static Material _master;
        private static System.Random _rng;
        private static int _count;

        [MenuItem("Cartoon/Set Dressing V2/Village")]
        public static void ApplyVillageMenu() => Apply("village_square");
        [MenuItem("Cartoon/Set Dressing V2/Workshop")]
        public static void ApplyWorkshopMenu() => Apply("workshop_interior");
        [MenuItem("Cartoon/Set Dressing V2/Remove")]
        public static void Remove()
        {
            var old = GameObject.Find("SetDressingV2_Clay");
            if (old != null) UnityEngine.Object.DestroyImmediate(old);
        }
        public static void ApplyVillageBatch() => Apply("village_square");
        public static void ApplyWorkshopBatch() => Apply("workshop_interior");

        public static void Apply(string scene)
        {
            Remove();
            _master = AssetDatabase.LoadAssetAtPath<Material>("Assets/Styles/ClayMaster.mat");
            _rng = new System.Random(20261213);
            _count = 0;
            var root = new GameObject("SetDressingV2_Clay").transform;
            if (scene == "village_square") Village(root);
            else if (scene == "workshop_interior") Workshop(root);
            else Debug.LogWarning("[SetDressingV2] unknown scene: " + scene);
            Debug.Log("[SetDressingV2] applied to " + scene + " (" + _count + " clay pieces)");
        }

        private static Material Clay(Color c, float bump = 1.15f, float emission = 0f, float sheen = 0.35f)
        {
            var m = _master != null ? new Material(_master) : new Material(Shader.Find("Universal Render Pipeline/Lit"));
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", c);
            if (m.HasProperty("_Color")) m.SetColor("_Color", c);
            if (m.HasProperty("_BumpScale")) m.SetFloat("_BumpScale", bump);
            if (m.HasProperty("_TriplanarScale")) m.SetFloat("_TriplanarScale", 3.0f);
            // Preserve/restore the soft clay sheen; do NOT matte it out.
            if (m.HasProperty("_SheenAmount")) m.SetFloat("_SheenAmount", sheen);
            if (m.HasProperty("_EmissionColor"))
            {
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", c * Math.Max(emission, 0.38f));
            }
            return m;
        }

        private static GameObject Prim(Transform parent, PrimitiveType type, string name,
            Vector3 pos, Vector3 scale, Material mat, Vector3 euler = default)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            var col = go.GetComponent<Collider>();
            if (col != null) UnityEngine.Object.DestroyImmediate(col);
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            go.transform.localScale = scale;
            go.transform.rotation = Quaternion.Euler(euler);
            go.GetComponent<Renderer>().sharedMaterial = mat;
            _count++;
            return go;
        }

        private static float J(float amt) => (float)(_rng.NextDouble() * 2 - 1) * amt;

        // Sagging string of emissive clay bulbs between two anchor points.
        private static void StringLights(Transform root, Vector3 a, Vector3 b, float sag, Material[] bulbs)
        {
            var wire = Clay(new Color(0.16f, 0.20f, 0.16f), 0.7f);
            int n = Math.Max(6, Mathf.RoundToInt(Vector3.Distance(a, b) / 0.42f));
            Vector3 prev = a;
            for (int i = 1; i <= n; i++)
            {
                float t = i / (float)n;
                Vector3 p = Vector3.Lerp(a, b, t);
                p.y -= Mathf.Sin(t * Mathf.PI) * sag;
                // wire segment (thin cylinder aimed at prev)
                Vector3 mid = (p + prev) * 0.5f;
                var seg = Prim(root, PrimitiveType.Cylinder, "StringWire", mid,
                    new Vector3(0.025f, Vector3.Distance(p, prev) * 0.5f, 0.025f), wire);
                seg.transform.rotation = Quaternion.FromToRotation(Vector3.up, (p - prev).normalized);
                if (i < n)
                    Prim(root, PrimitiveType.Sphere, "StringBulb",
                        p + new Vector3(0, -0.09f, 0), Vector3.one * 0.11f, bulbs[i % bulbs.Length]);
                prev = p;
            }
        }

        private static void Village(Transform root)
        {
            var snow = Clay(new Color(0.94f, 0.96f, 1.0f), 1.3f, 0f, 0.45f);
            var snowShadow = Clay(new Color(0.72f, 0.80f, 0.96f), 1.3f, 0f, 0.4f);
            var pine = Clay(new Color(0.13f, 0.38f, 0.24f));
            var wood = Clay(new Color(0.42f, 0.26f, 0.15f));
            var iron = Clay(new Color(0.16f, 0.18f, 0.22f), 0.8f, 0f, 0.5f);
            var berry = Clay(new Color(0.78f, 0.16f, 0.18f));
            var gold = Clay(new Color(0.95f, 0.72f, 0.25f), 0.8f, 0.35f, 0.55f);
            var lampGlow = Clay(new Color(1.0f, 0.74f, 0.34f), 0.4f, 2.2f);
            var glowPool = Clay(new Color(1.0f, 0.70f, 0.30f), 0.5f, 0.55f, 0.5f);
            var ice = Clay(new Color(0.78f, 0.90f, 1.0f), 0.6f, 0.15f, 0.65f);
            var smoke = Clay(new Color(0.88f, 0.90f, 0.95f), 1.4f);
            var bulbs = new[]
            {
                Clay(new Color(1.0f, 0.72f, 0.30f), 0.4f, 1.8f),
                Clay(new Color(0.85f, 0.20f, 0.22f), 0.4f, 1.4f),
                Clay(new Color(0.25f, 0.75f, 0.45f), 0.4f, 1.4f),
                Clay(new Color(0.35f, 0.60f, 1.0f), 0.4f, 1.4f),
            };

            // --- Foreground framing (depth layer 1, near camera, edges only) ---
            var fg = new GameObject("ForegroundFrame").transform;
            fg.SetParent(root, false);
            foreach (float sx in new[] { -1f, 1f })
            {
                // pine bough clusters hanging into the top corners
                for (int i = 0; i < 9; i++)
                {
                    float x = sx * (5.6f + i * 0.42f) + J(0.18f);
                    float y = 4.9f - i * 0.16f + J(0.14f);
                    Prim(fg, PrimitiveType.Sphere, "FgBough", new Vector3(x, y, 6.2f + J(0.3f)),
                        new Vector3(1.15f + J(0.25f), 0.55f, 0.8f), i % 3 == 2 ? snow : pine,
                        new Vector3(J(8f), J(20f), sx * -18f + J(8f)));
                }
                // snow mounds + a foreground pine trunk base, bottom corners
                Prim(fg, PrimitiveType.Cylinder, "FgTrunk", new Vector3(sx * 7.4f, 1.4f, 6.4f),
                    new Vector3(0.55f, 1.6f, 0.55f), wood, new Vector3(0, 0, sx * 2f));
                for (int i = 0; i < 6; i++)
                    Prim(fg, PrimitiveType.Sphere, "FgMound",
                        new Vector3(sx * (4.6f + i * 0.75f) + J(0.25f), -0.12f, 5.6f + J(0.5f)),
                        new Vector3(1.3f + J(0.4f), 0.5f + J(0.12f), 1.0f), snow);
            }

            // --- Ground mounds breaking the flat snow plane (avoid path band) ---
            for (int i = 0; i < 34; i++)
            {
                float z = _rng.Next(2) == 0 ? -0.6f + (float)_rng.NextDouble() * 1.1f
                                            : 3.1f + (float)_rng.NextDouble() * 1.6f;
                Prim(root, PrimitiveType.Sphere, "GroundMound",
                    new Vector3(-10.5f + (float)_rng.NextDouble() * 21f, -0.10f, z),
                    new Vector3(0.9f + J(0.45f), 0.34f + J(0.1f), 0.7f + J(0.25f)),
                    _rng.Next(4) == 0 ? snowShadow : snow);
            }

            // --- Lampposts + glow pools + string lights between them ---
            var lampTops = new System.Collections.Generic.List<Vector3>();
            foreach (float lx in new[] { -5.6f, 5.6f })
            {
                var g = new GameObject("Lamppost").transform;
                g.SetParent(root, false);
                Prim(g, PrimitiveType.Cylinder, "LampPost", new Vector3(lx, 1.35f, 3.15f),
                    new Vector3(0.11f, 1.35f, 0.11f), iron, new Vector3(J(1f), 0, J(1f)));
                Prim(g, PrimitiveType.Sphere, "LampBase", new Vector3(lx, 0.10f, 3.15f),
                    new Vector3(0.42f, 0.2f, 0.42f), iron);
                Prim(g, PrimitiveType.Sphere, "LampGlobe", new Vector3(lx, 2.85f, 3.15f),
                    Vector3.one * 0.44f, lampGlow);
                Prim(g, PrimitiveType.Sphere, "LampCapSnow", new Vector3(lx, 3.10f, 3.15f),
                    new Vector3(0.5f, 0.18f, 0.5f), snow);
                // fake warm pool where the light lands on snow (batch-safe)
                Prim(g, PrimitiveType.Sphere, "LampGlowPool", new Vector3(lx, 0.015f, 3.15f),
                    new Vector3(2.3f, 0.05f, 2.3f), glowPool);
                var lightGo = new GameObject("SetDressing_LampLight");
                lightGo.transform.SetParent(g, false);
                lightGo.transform.position = new Vector3(lx, 2.85f, 3.3f);
                var pl = lightGo.AddComponent<Light>();
                pl.type = LightType.Point;
                pl.color = new Color(1f, 0.72f, 0.38f);
                pl.intensity = 6f;
                pl.range = 7f;
                pl.shadows = LightShadows.None;
                lampTops.Add(new Vector3(lx, 2.95f, 3.15f));
            }
            StringLights(root, lampTops[0], lampTops[1], 0.85f, bulbs);

            // --- Per-cottage: icicles, smoke, window glow pool, string swag ---
            foreach (var cottageName in new[] { "CottageBakery", "CottageInn", "CottageToyshop" })
            {
                var cottage = GameObject.Find(cottageName);
                if (cottage == null) continue;
                var rends = cottage.GetComponentsInChildren<Renderer>();
                if (rends.Length == 0) continue;
                var b = rends[0].bounds;
                foreach (var r in rends) b.Encapsulate(r.bounds);
                float frontZ = b.max.z + 0.06f;
                float w = b.size.x, h = b.size.y;
                // icicles under the eave (hand-rolled clay cones: stretched spheres)
                for (int i = 0; i < 12; i++)
                {
                    float len = 0.22f + (float)_rng.NextDouble() * 0.34f;
                    Prim(root, PrimitiveType.Sphere, "Icicle",
                        new Vector3(b.center.x - w / 2 + w * i / 11f + J(0.06f),
                                    b.min.y + h * 0.62f - len * 0.5f, frontZ),
                        new Vector3(0.07f, len, 0.07f), ice, new Vector3(J(3f), 0, J(3f)));
                }
                // chimney smoke: stepped clay puffs drifting sideways (boil-friendly)
                var chimney = GameObject.Find(cottageName + "Chimney") ?? GameObject.Find("Chimney");
                Vector3 smokeBase = chimney != null
                    ? chimney.transform.position + Vector3.up * 0.5f
                    : new Vector3(b.center.x + w * 0.28f, b.max.y + 0.15f, b.center.z);
                for (int i = 0; i < 6; i++)
                    Prim(root, PrimitiveType.Sphere, "SmokePuff",
                        smokeBase + new Vector3(i * 0.34f + J(0.08f), i * 0.38f, J(0.08f)),
                        Vector3.one * (0.34f + i * 0.13f), smoke);
                // warm pool spilling from the door/windows onto the snow
                Prim(root, PrimitiveType.Sphere, "WindowGlowPool",
                    new Vector3(b.center.x, 0.015f, frontZ + 0.85f),
                    new Vector3(w * 0.85f, 0.05f, 1.7f), glowPool);
                // string-light swag across the facade
                StringLights(root,
                    new Vector3(b.center.x - w * 0.46f, b.min.y + h * 0.60f, frontZ + 0.14f),
                    new Vector3(b.center.x + w * 0.46f, b.min.y + h * 0.60f, frontZ + 0.14f),
                    0.38f, bulbs);
            }

            // --- Footprints pressed along the path (alternating, clay ovals) ---
            for (int i = 0; i < 30; i++)
            {
                float x = -8.7f + i * 0.6f;
                float side = i % 2 == 0 ? -0.17f : 0.17f;
                Prim(root, PrimitiveType.Sphere, "Footprint",
                    new Vector3(x + J(0.05f), 0.012f, 1.6f + side + Mathf.Sin(i * 0.55f) * 0.18f),
                    new Vector3(0.30f, 0.035f, 0.17f), snowShadow,
                    new Vector3(0, 90f + J(14f), 0));
            }

            // --- Picket fences flanking the square, snow-capped ---
            foreach (float seg in new[] { -1f, 1f })
            {
                for (int i = 0; i < 9; i++)
                {
                    float x = seg * (6.6f + i * 0.38f);
                    float tilt = J(3.5f);
                    Prim(root, PrimitiveType.Cube, "Picket", new Vector3(x, 0.42f, 3.55f + J(0.04f)),
                        new Vector3(0.16f, 0.85f + J(0.07f), 0.06f), wood, new Vector3(0, J(4f), tilt));
                    Prim(root, PrimitiveType.Sphere, "PicketSnow", new Vector3(x, 0.88f, 3.55f),
                        new Vector3(0.2f, 0.1f, 0.12f), snow);
                }
                Prim(root, PrimitiveType.Cube, "FenceRail", new Vector3(seg * 8.1f, 0.55f, 3.50f),
                    new Vector3(3.2f, 0.11f, 0.05f), wood, new Vector3(0, 0, J(1f)));
            }

            // --- Gift / sack props near the path ends (story dressing) ---
            foreach (var spot in new[] { new Vector3(-4.4f, 0f, 2.9f), new Vector3(4.5f, 0f, 2.85f) })
            {
                Prim(root, PrimitiveType.Cube, "GiftBox", spot + new Vector3(0, 0.26f, 0),
                    new Vector3(0.55f, 0.52f, 0.55f), berry, new Vector3(0, J(24f), 0));
                Prim(root, PrimitiveType.Cube, "GiftRibbon", spot + new Vector3(0, 0.27f, 0),
                    new Vector3(0.58f, 0.54f, 0.14f), gold, new Vector3(0, J(24f), 0));
                Prim(root, PrimitiveType.Sphere, "ToySack", spot + new Vector3(0.55f, 0.30f, 0.1f),
                    new Vector3(0.62f, 0.68f, 0.62f), Clay(new Color(0.55f, 0.38f, 0.22f)));
                Prim(root, PrimitiveType.Sphere, "SackSnow", spot + new Vector3(0.55f, 0.66f, 0.1f),
                    new Vector3(0.44f, 0.16f, 0.44f), snow);
            }
        }

        private static void Workshop(Transform root)
        {
            var cream = Clay(new Color(0.96f, 0.90f, 0.78f));
            var berry = Clay(new Color(0.78f, 0.16f, 0.18f));
            var pine = Clay(new Color(0.13f, 0.38f, 0.24f));
            var gold = Clay(new Color(0.95f, 0.72f, 0.25f), 0.8f, 0.35f, 0.55f);
            var bulbs = new[]
            {
                Clay(new Color(1.0f, 0.72f, 0.30f), 0.4f, 1.8f),
                Clay(new Color(0.85f, 0.20f, 0.22f), 0.4f, 1.4f),
                Clay(new Color(0.25f, 0.75f, 0.45f), 0.4f, 1.4f),
            };
            var back = GameObject.Find("BackWall");
            float z = back != null ? back.transform.position.z + 0.42f : -2.4f;

            // string lights above the garland line
            StringLights(root, new Vector3(-4.3f, 4.15f, z), new Vector3(4.3f, 4.15f, z), 0.5f, bulbs);

            // stockings under the trim line (leg + toe + cream cuff)
            var stockingMats = new[] { berry, pine, gold, berry, pine };
            for (int i = 0; i < 5; i++)
            {
                float x = -2.4f + i * 1.2f;
                var m = stockingMats[i];
                Prim(root, PrimitiveType.Cube, "StockingCuff", new Vector3(x, 1.24f, z),
                    new Vector3(0.34f, 0.16f, 0.1f), cream, new Vector3(0, 0, J(3f)));
                Prim(root, PrimitiveType.Cube, "StockingLeg", new Vector3(x, 0.92f, z),
                    new Vector3(0.3f, 0.52f, 0.09f), m, new Vector3(0, 0, J(3f)));
                Prim(root, PrimitiveType.Sphere, "StockingToe", new Vector3(x + 0.14f, 0.68f, z),
                    new Vector3(0.34f, 0.2f, 0.1f), m);
            }

            // shelf jars (candy/toy parts) flanking the plaques
            foreach (float sx in new[] { -3.9f, 3.9f })
            {
                Prim(root, PrimitiveType.Cube, "Shelf", new Vector3(sx, 1.95f, z + 0.1f),
                    new Vector3(1.1f, 0.09f, 0.34f), Clay(new Color(0.42f, 0.26f, 0.15f)));
                for (int i = 0; i < 3; i++)
                {
                    var jarMat = new[] { berry, gold, pine }[i];
                    Prim(root, PrimitiveType.Cylinder, "Jar",
                        new Vector3(sx - 0.34f + i * 0.34f, 2.22f, z + 0.1f),
                        new Vector3(0.24f, 0.24f, 0.24f), jarMat);
                    Prim(root, PrimitiveType.Sphere, "JarLid",
                        new Vector3(sx - 0.34f + i * 0.34f, 2.48f, z + 0.1f),
                        new Vector3(0.26f, 0.1f, 0.26f), cream);
                }
            }

            // layered clay rug + gift stack on the floor (foreground warmth)
            Prim(root, PrimitiveType.Sphere, "RugOuter", new Vector3(0, 0.015f, 0.9f),
                new Vector3(3.6f, 0.05f, 2.2f), berry);
            Prim(root, PrimitiveType.Sphere, "RugInner", new Vector3(0, 0.03f, 0.9f),
                new Vector3(2.7f, 0.05f, 1.6f), cream);
            Prim(root, PrimitiveType.Cube, "GiftBox", new Vector3(2.6f, 0.28f, 1.1f),
                new Vector3(0.6f, 0.56f, 0.6f), pine, new Vector3(0, 18f, 0));
            Prim(root, PrimitiveType.Cube, "GiftBoxTop", new Vector3(2.62f, 0.78f, 1.1f),
                new Vector3(0.44f, 0.42f, 0.44f), berry, new Vector3(0, -12f, 0));
            Prim(root, PrimitiveType.Cube, "GiftRibbon", new Vector3(2.62f, 0.79f, 1.1f),
                new Vector3(0.47f, 0.45f, 0.12f), gold, new Vector3(0, -12f, 0));
        }
    }
}
