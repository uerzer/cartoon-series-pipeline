using System;
using UnityEditor;
using UnityEngine;

namespace CartoonPipeline
{
    /// <summary>
    /// Clay set pass (2026-12-12): handmade dressing applied at render time,
    /// deterministic (fixed seed), idempotent, scene files untouched.
    /// Village: facade trim/windows/wreaths/signs, irregular hand-pressed path,
    /// layered background depth (hills, pines, distant cottages, plate backdrop).
    /// Workshop: softer warm interior light + trim/garland.
    /// All new geometry uses ClayMaster-derived materials so the triplanar
    /// fingerprint/tool-mark shader reads on every surface.
    /// Background plate slot: drop an image-gen clay plate at
    /// Assets/Sets/Plates/village_plate.png and it is stitched in as backdrop.
    /// </summary>
    public static class SetPass
    {
        private static Material _master;
        private static System.Random _rng;

        public static void Apply(string scene)
        {
            var old = GameObject.Find("SetPass_Clay");
            if (old != null) UnityEngine.Object.DestroyImmediate(old);
            _master = AssetDatabase.LoadAssetAtPath<Material>("Assets/Styles/ClayMaster.mat");
            _rng = new System.Random(20261212);
            var root = new GameObject("SetPass_Clay").transform;
            RenderSettings.fog = false; // at Apply start
            // Batch renders crush to black/blue through the clay post volumes;
            // own exposure here instead (verified 2026-12-12).
            foreach (var vol in UnityEngine.Object.FindObjectsByType<UnityEngine.Rendering.Volume>(FindObjectsSortMode.None))
            // authored scene lights stay on
            foreach (var cam in UnityEngine.Object.FindObjectsByType<Camera>(FindObjectsSortMode.None))
            {
                var data = cam.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>();
                if (data != null) data.renderPostProcessing = false;
            }
            foreach (var l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
            // authored scene lights stay on
            Lights(root, scene == "workshop_interior");
            if (scene == "village_square") { Village(root); PlaceProp("snowman_clay", new Vector3(-3.4f,0f,1.6f), 18f, 1f); PlaceProp("gingerbread_clay", new Vector3(3.2f,0f,1.9f), 166f, 1f); PlaceProp("toy_train_clay", new Vector3(0.4f,0f,3.4f), 90f, 0.85f); }
            else if (scene == "workshop_interior") { Workshop(root); PlaceProp("toy_train_clay", new Vector3(-1.8f,0.02f,-0.6f), 24f, 0.7f); PlaceProp("gingerbread_clay", new Vector3(1.9f,0f,-0.4f), 162f, 0.9f); }
            Debug.Log("[SetPass] applied to " + scene);
        }

        private static void PlaceProp(string asset, Vector3 pos, float rotY, float scale)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Props/" + asset + ".fbx");
            if (prefab == null) { Debug.LogWarning("[SetPass] prop missing " + asset); return; }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.name = asset + "_prop";
            go.transform.position = pos;
            go.transform.rotation = Quaternion.Euler(0, rotY, 0);
            go.transform.localScale = Vector3.one * scale;
            // Remap imported Lit materials to matte clay by canonical name
            var colors = new System.Collections.Generic.Dictionary<string, Color> {
                {"Kaolin", new Color(0.94f,0.91f,0.87f)}, {"BerryGlaze", new Color(0.72f,0.12f,0.16f)},
                {"Ironstone", new Color(0.16f,0.15f,0.17f)}, {"Ochre", new Color(0.84f,0.60f,0.23f)},
                {"Umber", new Color(0.29f,0.19f,0.14f)}, {"Earthenware", new Color(0.56f,0.33f,0.20f)},
                {"Moss", new Color(0.25f,0.43f,0.29f)}, {"EyeBead", new Color(0.08f,0.08f,0.09f)},
                {"Terracotta", new Color(0.72f,0.26f,0.18f)}, {"Bisque", new Color(0.91f,0.71f,0.59f)},
            };
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    foreach (var kv in colors)
                        if (mats[i].name.Contains(kv.Key)) { mats[i] = Clay(kv.Value, 1.25f); break; }
                }
                r.sharedMaterials = mats;
            }
        }

        private static Material Clay(Color c, float bump = 1.15f, float emission = 0f)
        {
            var m = _master != null ? new Material(_master) : new Material(Shader.Find("Universal Render Pipeline/Lit"));
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", c);
            if (m.HasProperty("_Color")) m.SetColor("_Color", c);
            if (m.HasProperty("_BumpScale")) m.SetFloat("_BumpScale", bump);
            if (m.HasProperty("_TriplanarScale")) m.SetFloat("_TriplanarScale", 3.0f);
            if (m.HasProperty("_EmissionColor")) { m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", c * 0.06f); }
            if (emission > 0f && m.HasProperty("_EmissionColor"))
            {
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", c * emission);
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
            return go;
        }

        private static float J(float amt) => (float)(_rng.NextDouble() * 2 - 1) * amt;

        private static void Lights(Transform root, bool interior)
        {
            // Batch-mode URP renders near-black without explicit lights (verified
            // 2026-12-12: unlit blue/red silhouettes). Own the lighting here.
            var keyGo = new GameObject("SetPass_KeyLight");
            keyGo.transform.SetParent(root, false);
            keyGo.transform.rotation = Quaternion.Euler(interior ? 42f : 48f, interior ? -28f : -32f, 0f);
            var key = keyGo.AddComponent<Light>();
            key.type = LightType.Directional;
            key.color = interior ? new Color(1f, 0.82f, 0.60f) : new Color(0.85f, 0.90f, 1f);
            key.intensity = interior ? 0.85f : 0.8f;
            key.shadows = LightShadows.None; // batch shadowmap zeroes main light (verified)
            var fillGo = new GameObject("SetPass_FillLight");
            fillGo.transform.SetParent(root, false);
            fillGo.transform.position = new Vector3(0f, 4.5f, 7f);
            var fill = fillGo.AddComponent<Light>();
            fill.type = LightType.Point;
            fill.color = new Color(1f, 0.78f, 0.52f);
            fill.intensity = interior ? 3.5f : 4f;
            fill.range = 22f;
            fill.shadows = LightShadows.None;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = interior
                ? new Color(0.42f, 0.33f, 0.24f)
                : new Color(0.30f, 0.36f, 0.52f);
        }

        private static void Village(Transform root)
        {
            var cream = Clay(new Color(0.96f, 0.90f, 0.78f));
            var wood = Clay(new Color(0.42f, 0.26f, 0.15f));
            var pine = Clay(new Color(0.13f, 0.38f, 0.24f));
            var berry = Clay(new Color(0.78f, 0.16f, 0.18f));
            var gold = Clay(new Color(0.95f, 0.72f, 0.25f), 0.8f, 0.35f);
            var warmPane = Clay(new Color(1.0f, 0.72f, 0.32f), 0.5f, 1.6f);
            var snow = Clay(new Color(0.94f, 0.96f, 1.0f), 1.3f);
            var stone = Clay(new Color(0.45f, 0.47f, 0.52f), 1.4f);
            var stone2 = Clay(new Color(0.58f, 0.55f, 0.50f), 1.4f);

            // --- Facade trim on cottages ---
            foreach (var cottageName in new[] { "CottageBakery", "CottageInn", "CottageToyshop" })
            {
                var cottage = GameObject.Find(cottageName);
                if (cottage == null) continue;
                var rends = cottage.GetComponentsInChildren<Renderer>();
                if (rends.Length == 0) continue;
                var b = rends[0].bounds;
                foreach (var r in rends) b.Encapsulate(r.bounds);
                float frontZ = b.max.z + 0.03f;
                float w = b.size.x, h = b.size.y;
                var g = new GameObject(cottageName + "_Trim").transform;
                g.SetParent(root, false);
                // corner posts (hand-rolled clay logs)
                foreach (float sx in new[] { -1f, 1f })
                    Prim(g, PrimitiveType.Cylinder, "CornerPost",
                        new Vector3(b.center.x + sx * (w / 2 - 0.06f), b.min.y + h * 0.32f, frontZ),
                        new Vector3(0.13f, h * 0.32f, 0.13f), wood, new Vector3(J(1.5f), 0, J(1.5f)));
                // eave beam + snow blobs
                Prim(g, PrimitiveType.Cylinder, "EaveBeam",
                    new Vector3(b.center.x, b.min.y + h * 0.62f, frontZ),
                    new Vector3(0.11f, w / 2, 0.11f), wood, new Vector3(0, 0, 90 + J(1f)));
                for (int i = 0; i < 7; i++)
                    Prim(g, PrimitiveType.Sphere, "EaveSnow",
                        new Vector3(b.center.x - w / 2 + w * i / 6f + J(0.08f), b.min.y + h * 0.65f + J(0.03f), frontZ),
                        new Vector3(0.34f + J(0.08f), 0.13f, 0.2f), snow);
                // two warm windows with frames + muntins + sill snow
                foreach (float sx in new[] { -0.27f, 0.27f })
                {
                    float wx = b.center.x + sx * w, wy = b.min.y + h * 0.38f;
                    Prim(g, PrimitiveType.Cube, "WinFrame", new Vector3(wx, wy, frontZ),
                        new Vector3(0.62f, 0.74f, 0.07f), cream, new Vector3(0, 0, J(1.2f)));
                    Prim(g, PrimitiveType.Cube, "WinPane", new Vector3(wx, wy, frontZ + 0.025f),
                        new Vector3(0.5f, 0.62f, 0.05f), warmPane);
                    Prim(g, PrimitiveType.Cube, "MuntinV", new Vector3(wx, wy, frontZ + 0.055f),
                        new Vector3(0.05f, 0.62f, 0.03f), cream);
                    Prim(g, PrimitiveType.Cube, "MuntinH", new Vector3(wx, wy, frontZ + 0.055f),
                        new Vector3(0.5f, 0.05f, 0.03f), cream);
                    Prim(g, PrimitiveType.Sphere, "SillSnow", new Vector3(wx + J(0.05f), wy - 0.42f, frontZ + 0.04f),
                        new Vector3(0.66f, 0.12f, 0.2f), snow);
                }
                // door frame + wreath (ring of clay blobs + berries)
                float dx = b.center.x, dy = b.min.y + h * 0.24f;
                Prim(g, PrimitiveType.Cube, "DoorFrame", new Vector3(dx, dy, frontZ - 0.01f),
                    new Vector3(0.78f, h * 0.48f, 0.06f), wood);
                Prim(g, PrimitiveType.Cube, "Door", new Vector3(dx, dy, frontZ + 0.02f),
                    new Vector3(0.64f, h * 0.44f, 0.05f), berry, new Vector3(0, 0, J(0.8f)));
                for (int i = 0; i < 10; i++)
                {
                    float a = i / 10f * Mathf.PI * 2;
                    Prim(g, PrimitiveType.Sphere, "Wreath",
                        new Vector3(dx + Mathf.Cos(a) * 0.2f, dy + h * 0.13f + Mathf.Sin(a) * 0.2f, frontZ + 0.09f),
                        Vector3.one * (0.13f + J(0.02f)), i % 3 == 0 ? berry : pine);
                }
                Prim(g, PrimitiveType.Sphere, "DoorKnob", new Vector3(dx + 0.22f, dy, frontZ + 0.08f),
                    Vector3.one * 0.09f, gold);
                // hanging sign plaque
                Prim(g, PrimitiveType.Cube, "Sign", new Vector3(b.center.x + w * 0.38f, b.min.y + h * 0.55f, frontZ + 0.12f),
                    new Vector3(0.55f, 0.34f, 0.06f), cream, new Vector3(J(2f), J(4f), J(3f)));
                Prim(g, PrimitiveType.Sphere, "SignDot", new Vector3(b.center.x + w * 0.38f, b.min.y + h * 0.55f, frontZ + 0.17f),
                    new Vector3(0.3f, 0.18f, 0.05f), berry);
            }

            // --- Irregular hand-pressed path over the regular cobble discs ---
            var path = new GameObject("IrregularPath").transform;
            path.SetParent(root, false);
            for (int i = -16; i <= 16; i++)
            {
                foreach (float rowZ in new[] { 1.15f, 2.05f })
                {
                    float x = i * 0.62f + J(0.16f);
                    float z = rowZ + J(0.22f) + Mathf.Sin(i * 0.55f) * 0.18f;
                    Prim(path, PrimitiveType.Sphere, "PathStone",
                        new Vector3(x, 0.015f, z),
                        new Vector3(0.52f + J(0.16f), 0.07f + J(0.02f), 0.42f + J(0.13f)),
                        _rng.Next(2) == 0 ? stone : stone2,
                        new Vector3(J(3f), J(28f), J(3f)));
                }
            }
            // snow drifts softening path edges
            for (int i = 0; i < 26; i++)
                Prim(path, PrimitiveType.Sphere, "Drift",
                    new Vector3(-10f + i * 0.8f + J(0.3f), 0.02f, (_rng.Next(2) == 0 ? 0.45f : 2.75f) + J(0.25f)),
                    new Vector3(0.7f + J(0.25f), 0.16f + J(0.05f), 0.45f), snow);

            // --- Background depth: plate backdrop, hills, pines, distant cottages ---
            var bg = new GameObject("BackgroundDepth").transform;
            bg.SetParent(root, false);
            var plateTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Sets/Plates/village_plate.png");
            var plateMat = Clay(new Color(0.10f, 0.16f, 0.34f), 0.6f);
            if (plateTex != null && plateMat.HasProperty("_BaseMap")) plateMat.SetTexture("_BaseMap", plateTex);
            Prim(bg, PrimitiveType.Cube, "ClayPlateBackdrop", new Vector3(0, 6.5f, -17f),
                new Vector3(46f, 15f, 0.3f), plateMat);
            var hillMat = Clay(new Color(0.55f, 0.68f, 0.88f), 1.2f);
            var hillMat2 = Clay(new Color(0.72f, 0.82f, 0.96f), 1.2f);
            Prim(bg, PrimitiveType.Sphere, "HillFarL", new Vector3(-11f, -1.2f, -13.5f), new Vector3(15f, 5.5f, 4f), hillMat);
            Prim(bg, PrimitiveType.Sphere, "HillFarR", new Vector3(11f, -1.0f, -13f), new Vector3(16f, 6f, 4f), hillMat);
            Prim(bg, PrimitiveType.Sphere, "HillMid", new Vector3(0f, -1.6f, -11f), new Vector3(18f, 4.6f, 3.5f), hillMat2);
            for (int i = 0; i < 22; i++)
            {
                float x = -15f + i * 1.45f + J(0.5f);
                float z = -9.5f - (_rng.Next(3)) * 1.3f + J(0.4f);
                float s = 0.8f + (float)_rng.NextDouble() * 0.9f;
                Prim(bg, PrimitiveType.Cylinder, "PineTrunk", new Vector3(x, 0.35f * s, z),
                    new Vector3(0.16f * s, 0.35f * s, 0.16f * s), wood);
                for (int tier = 0; tier < 3; tier++)
                    Prim(bg, PrimitiveType.Sphere, "PineTier",
                        new Vector3(x + J(0.05f), (0.85f + tier * 0.55f) * s, z),
                        new Vector3((1.15f - tier * 0.3f) * s, 0.62f * s, (1.15f - tier * 0.3f) * s),
                        tier == 2 ? snow : pine);
            }
            foreach (float cx in new[] { -8.5f, 8.8f })
            {
                Prim(bg, PrimitiveType.Cube, "FarCottage", new Vector3(cx, 0.9f, -10.5f),
                    new Vector3(2.2f, 1.8f, 1.6f), Clay(new Color(0.62f, 0.48f, 0.38f)));
                Prim(bg, PrimitiveType.Cube, "FarRoof", new Vector3(cx, 2.05f, -10.5f),
                    new Vector3(2.5f, 0.9f, 1.9f), snow, new Vector3(0, 0, 45f));
                Prim(bg, PrimitiveType.Cube, "FarWindow", new Vector3(cx, 1.0f, -9.65f),
                    new Vector3(0.4f, 0.5f, 0.06f), warmPane);
            }
            // clay stars stitched on the plate
            var starMat = Clay(new Color(1f, 0.9f, 0.55f), 0.4f, 1.2f);
            for (int i = 0; i < 40; i++)
                Prim(bg, PrimitiveType.Sphere, "PlateStar",
                    new Vector3(J(19f), 5.5f + (float)_rng.NextDouble() * 6.5f, -16.7f),
                    Vector3.one * (0.09f + (float)_rng.NextDouble() * 0.1f), starMat);
            RenderSettings.fog = false; // clay shader does own distance fog; scene fog crushes batch
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = new Color(0.13f, 0.20f, 0.38f);
            RenderSettings.fogStartDistance = 14f;
            RenderSettings.fogEndDistance = 34f;
        }

        private static void Workshop(Transform root)
        {
            // Softer interior: tame the harsh red fire light, add cream fill.
            var fire = GameObject.Find("FireLight")?.GetComponent<Light>();
            if (fire != null)
            {
                fire.intensity = Mathf.Min(fire.intensity, 1.1f);
                fire.color = new Color(1f, 0.62f, 0.34f);
                fire.range = Mathf.Max(fire.range, 9f);
            }
            var fillGo = new GameObject("SetPass_SoftFill");
            fillGo.transform.SetParent(root, false);
            fillGo.transform.position = new Vector3(0f, 3.4f, 2.6f);
            var fill = fillGo.AddComponent<Light>();
            fill.type = LightType.Point;
            fill.color = new Color(1f, 0.86f, 0.66f);
            fill.intensity = 0.85f;
            fill.range = 12f;
            fill.shadows = LightShadows.None;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.34f, 0.27f, 0.20f);

            var cream = Clay(new Color(0.96f, 0.90f, 0.78f));
            var pine = Clay(new Color(0.13f, 0.38f, 0.24f));
            var berry = Clay(new Color(0.78f, 0.16f, 0.18f));
            var gold = Clay(new Color(0.95f, 0.72f, 0.25f), 0.8f, 0.4f);
            // garland swag across the back wall (clay blobs + berries + stars)
            var back = GameObject.Find("BackWall");
            float z = back != null ? back.transform.position.z + 0.35f : -2.5f;
            for (int i = 0; i <= 28; i++)
            {
                float x = -4.2f + i * 0.3f;
                float y = 3.55f - Mathf.Sin(i / 28f * Mathf.PI) * 0.55f + J(0.03f);
                Prim(root, PrimitiveType.Sphere, "Garland", new Vector3(x, y, z),
                    Vector3.one * (0.17f + J(0.03f)), i % 4 == 0 ? berry : (i % 4 == 2 ? gold : pine));
            }
            // wainscot trim line + picture plaques
            Prim(root, PrimitiveType.Cylinder, "TrimLine", new Vector3(0, 1.32f, z),
                new Vector3(0.07f, 4.4f, 0.07f), cream, new Vector3(0, 0, 90f));
            foreach (float px in new[] { -3.1f, 3.1f })
            {
                Prim(root, PrimitiveType.Cube, "Plaque", new Vector3(px, 2.45f, z),
                    new Vector3(0.95f, 0.75f, 0.07f), cream, new Vector3(0, 0, J(2f)));
                Prim(root, PrimitiveType.Sphere, "PlaqueArt", new Vector3(px, 2.45f, z + 0.06f),
                    new Vector3(0.62f, 0.46f, 0.06f), px < 0 ? berry : pine);
            }
        }
    }
}
