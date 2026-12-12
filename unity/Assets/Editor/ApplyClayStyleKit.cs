using System;
using System.Collections.Generic;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace CartoonPipeline
{
    /// <summary>
    /// Rebinds ClayMaster.mat and all Assets/Styles/Materials/Clay_*.mat materials to
    /// Universal Render Pipeline/Custom/ClayStopMotion with porous earthenware grain,
    /// sculpted thumbprint/tool normal maps, chalky Oren-Nayar roughness, and terracotta subsurface.
    /// Invocable via `unity command script run --file Assets/Editor/ApplyClayStyleKit.cs --entry CartoonPipeline.ApplyClayStyleKit.Run`
    /// or batchmode `-executeMethod CartoonPipeline.ApplyClayStyleKit.RunBatch`.
    /// </summary>
    public static class ApplyClayStyleKit
    {
        private const string ShaderPath = "Assets/Styles/ClayStopMotion.shader";
        private const string ShaderName = "Universal Render Pipeline/Custom/ClayStopMotion";
        private const string GrainPath = "Assets/Styles/ClayGrainAlbedo.png";
        private const string NormalPath = "Assets/Styles/ClayFingerprintNormal.png";
        private const string MasterMatPath = "Assets/Styles/ClayMaster.mat";
        private const string MatsFolder = "Assets/Styles/Materials";

        private readonly struct ClayPreset
        {
            public readonly string Name;
            public readonly Color BaseColor;
            public readonly Color SubsurfaceColor;
            public readonly float Roughness;
            public readonly float GlazeAmount;
            public readonly float BumpScale;
            public readonly float TriplanarScale;
            public readonly Color EmissionColor;

            public ClayPreset(
                string name,
                Color baseColor,
                Color subsurfaceColor,
                float roughness,
                float glazeAmount = 0.0f,
                float bumpScale = 0.85f,
                float triplanarScale = 2.2f,
                Color emissionColor = default)
            {
                Name = name;
                BaseColor = baseColor;
                SubsurfaceColor = subsurfaceColor;
                Roughness = roughness;
                GlazeAmount = glazeAmount;
                BumpScale = bumpScale;
                TriplanarScale = triplanarScale;
                EmissionColor = emissionColor;
            }
        }

        [MenuItem("CartoonPipeline/Apply Clay Style Kit")]
        public static void ApplyFromMenu()
        {
            Debug.Log(Run());
        }

        public static void RunBatch()
        {
            try
            {
                string report = Run();
                Debug.Log(report);
                if (Application.isBatchMode) EditorApplication.Exit(0);
            }
            catch (Exception ex)
            {
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }

        public static string Run()
        {
            // 1. Synchronously import upgraded shader and 1024x1024 clay textures
            AssetDatabase.ImportAsset(ShaderPath, ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            Texture2D grainTex = EnsureClayTexture(GrainPath, isNormalMap: false);
            Texture2D normalTex = EnsureClayTexture(NormalPath, isNormalMap: true);

            Shader clayShader = AssetDatabase.LoadAssetAtPath<Shader>(ShaderPath) ?? Shader.Find(ShaderName);
            if (clayShader == null)
            {
                throw new InvalidOperationException($"[ApplyClayStyleKit] Shader not found at '{ShaderPath}' ({ShaderName}).");
            }

            if (ShaderUtil.ShaderHasError(clayShader))
            {
                ShaderMessage[] msgs = ShaderUtil.GetShaderMessages(clayShader);
                var errSb = new StringBuilder();
                foreach (ShaderMessage msg in msgs)
                {
                    errSb.AppendLine($"{msg.severity} ({msg.platform}) line {msg.line}: {msg.message}");
                }
                throw new InvalidOperationException("[ApplyClayStyleKit] ClayStopMotion.shader has compile errors:\n" + errSb);
            }

            // 2. Ensure the 11 canonical v2 Pottery Clay Palette materials exist on disk
            int createdV2 = EnsureCanonicalV2Materials(clayShader);

            // 3. Define earthy earthenware pottery & terracotta material presets
            var presets = new Dictionary<string, ClayPreset>(StringComparer.OrdinalIgnoreCase)
            {
                ["ClayMaster"]    = new ClayPreset("ClayMaster",    new Color(0.80f, 0.49f, 0.35f, 1f), new Color(0.92f, 0.42f, 0.20f, 1f), 0.95f, 0.00f, 0.85f, 2.2f, Color.black),
                ["Clay_Red"]      = new ClayPreset("Clay_Red",      new Color(0.76f, 0.22f, 0.17f, 1f), new Color(0.92f, 0.34f, 0.18f, 1f), 0.95f, 0.00f, 0.88f, 2.2f, Color.black),
                ["Clay_Cream"]    = new ClayPreset("Clay_Cream",    new Color(0.93f, 0.89f, 0.81f, 1f), new Color(0.95f, 0.66f, 0.42f, 1f), 0.96f, 0.00f, 0.90f, 2.3f, Color.black),
                ["Clay_Skin"]     = new ClayPreset("Clay_Skin",     new Color(0.90f, 0.68f, 0.55f, 1f), new Color(0.95f, 0.44f, 0.24f, 1f), 0.94f, 0.00f, 0.78f, 2.4f, Color.black),
                ["Clay_Rosy"]     = new ClayPreset("Clay_Rosy",     new Color(0.84f, 0.36f, 0.32f, 1f), new Color(0.95f, 0.38f, 0.22f, 1f), 0.94f, 0.00f, 0.78f, 2.4f, Color.black),
                ["Clay_Green"]    = new ClayPreset("Clay_Green",    new Color(0.24f, 0.50f, 0.29f, 1f), new Color(0.58f, 0.52f, 0.22f, 1f), 0.95f, 0.00f, 0.86f, 2.2f, Color.black),
                ["Clay_Pine"]     = new ClayPreset("Clay_Pine",     new Color(0.15f, 0.34f, 0.21f, 1f), new Color(0.42f, 0.44f, 0.20f, 1f), 0.96f, 0.00f, 0.92f, 2.0f, Color.black),
                ["Clay_Brown"]    = new ClayPreset("Clay_Brown",    new Color(0.46f, 0.29f, 0.19f, 1f), new Color(0.78f, 0.38f, 0.18f, 1f), 0.95f, 0.00f, 0.88f, 2.2f, Color.black),
                ["Clay_Tan"]      = new ClayPreset("Clay_Tan",      new Color(0.73f, 0.56f, 0.39f, 1f), new Color(0.88f, 0.50f, 0.25f, 1f), 0.95f, 0.00f, 0.86f, 2.2f, Color.black),
                ["Clay_Charcoal"] = new ClayPreset("Clay_Charcoal", new Color(0.17f, 0.16f, 0.16f, 1f), new Color(0.45f, 0.28f, 0.20f, 1f), 0.94f, 0.00f, 0.82f, 2.3f, Color.black),
                ["Clay_EyeBead"]  = new ClayPreset("Clay_EyeBead",  new Color(0.08f, 0.075f, 0.085f, 1f), new Color(0.24f, 0.18f, 0.16f, 1f), 0.93f, 0.35f, 0.45f, 3.0f, Color.black),
                ["Clay_Brass"]    = new ClayPreset("Clay_Brass",    new Color(0.83f, 0.62f, 0.24f, 1f), new Color(0.92f, 0.54f, 0.18f, 1f), 0.93f, 0.08f, 0.75f, 2.4f, Color.black),
                ["Clay_Snow"]     = new ClayPreset("Clay_Snow",     new Color(0.90f, 0.92f, 0.95f, 1f), new Color(0.78f, 0.84f, 0.94f, 1f), 0.97f, 0.00f, 0.85f, 1.8f, Color.black),
                ["Clay_Slate"]    = new ClayPreset("Clay_Slate",    new Color(0.38f, 0.39f, 0.43f, 1f), new Color(0.55f, 0.46f, 0.40f, 1f), 0.96f, 0.00f, 0.92f, 1.9f, Color.black),
                ["Clay_Plaster"]  = new ClayPreset("Clay_Plaster",  new Color(0.86f, 0.76f, 0.63f, 1f), new Color(0.90f, 0.58f, 0.34f, 1f), 0.97f, 0.00f, 0.95f, 1.8f, Color.black),
                ["Clay_Brick"]    = new ClayPreset("Clay_Brick",    new Color(0.60f, 0.27f, 0.21f, 1f), new Color(0.85f, 0.35f, 0.18f, 1f), 0.96f, 0.00f, 0.95f, 1.9f, Color.black),
                ["Clay_Wood"]     = new ClayPreset("Clay_Wood",     new Color(0.36f, 0.22f, 0.14f, 1f), new Color(0.68f, 0.34f, 0.16f, 1f), 0.96f, 0.00f, 0.92f, 2.0f, Color.black),
                ["Clay_Cyan"]     = new ClayPreset("Clay_Cyan",     new Color(0.26f, 0.59f, 0.67f, 1f), new Color(0.46f, 0.64f, 0.58f, 1f), 0.94f, 0.00f, 0.84f, 2.2f, Color.black),
                ["Clay_Berry"]    = new ClayPreset("Clay_Berry",    new Color(0.68f, 0.22f, 0.39f, 1f), new Color(0.86f, 0.32f, 0.34f, 1f), 0.94f, 0.00f, 0.84f, 2.2f, Color.black),
                // ---- v2 Canonical Pottery Clay Palette (PIPELINE_SPEC.md Stage 2, 11 slots) ----
                ["Clay_Terracotta"]   = new ClayPreset("Clay_Terracotta",   new Color(0.722f, 0.263f, 0.180f, 1f), new Color(0.90f, 0.38f, 0.20f, 1f), 0.94f, 0.00f, 0.88f, 2.2f, Color.black),
                ["Clay_Kaolin"]       = new ClayPreset("Clay_Kaolin",       new Color(0.937f, 0.914f, 0.875f, 1f), new Color(0.95f, 0.74f, 0.52f, 1f), 0.96f, 0.00f, 0.90f, 2.3f, Color.black),
                ["Clay_Ironstone"]    = new ClayPreset("Clay_Ironstone",    new Color(0.169f, 0.165f, 0.176f, 1f), new Color(0.38f, 0.33f, 0.30f, 1f), 0.92f, 0.00f, 0.82f, 2.3f, Color.black),
                ["Clay_Bisque"]       = new ClayPreset("Clay_Bisque",       new Color(0.910f, 0.706f, 0.588f, 1f), new Color(0.95f, 0.50f, 0.28f, 1f), 0.95f, 0.00f, 0.78f, 2.4f, Color.black),
                ["Clay_Moss"]         = new ClayPreset("Clay_Moss",         new Color(0.247f, 0.431f, 0.290f, 1f), new Color(0.48f, 0.60f, 0.28f, 1f), 0.94f, 0.00f, 0.86f, 2.2f, Color.black),
                ["Clay_Ochre"]        = new ClayPreset("Clay_Ochre",        new Color(0.839f, 0.604f, 0.227f, 1f), new Color(0.92f, 0.64f, 0.22f, 1f), 0.88f, 0.08f, 0.75f, 2.4f, Color.black),
                ["Clay_Earthenware"]  = new ClayPreset("Clay_Earthenware",  new Color(0.557f, 0.329f, 0.204f, 1f), new Color(0.84f, 0.42f, 0.20f, 1f), 0.94f, 0.00f, 0.88f, 2.2f, Color.black),
                ["Clay_Umber"]        = new ClayPreset("Clay_Umber",        new Color(0.290f, 0.192f, 0.137f, 1f), new Color(0.58f, 0.34f, 0.20f, 1f), 0.95f, 0.00f, 0.90f, 2.2f, Color.black),
                ["Clay_Sandstone"]    = new ClayPreset("Clay_Sandstone",    new Color(0.847f, 0.765f, 0.647f, 1f), new Color(0.93f, 0.74f, 0.47f, 1f), 0.96f, 0.00f, 0.90f, 2.2f, Color.black),
                ["Clay_BerryGlaze"]   = new ClayPreset("Clay_BerryGlaze",   new Color(0.788f, 0.141f, 0.204f, 1f), new Color(0.95f, 0.30f, 0.22f, 1f), 0.90f, 0.85f, 0.45f, 3.0f, Color.black),
                ["Clay_EyeBead"]      = new ClayPreset("Clay_EyeBead",      new Color(0.086f, 0.082f, 0.094f, 1f), new Color(0.24f, 0.18f, 0.16f, 1f), 0.93f, 1.00f, 0.45f, 3.0f, Color.black),
                ["Clay_WarmGlow"] = new ClayPreset("Clay_WarmGlow", new Color(1.00f, 0.80f, 0.42f, 1f), new Color(1.00f, 0.60f, 0.25f, 1f), 0.94f, 0.00f, 0.65f, 2.2f, new Color(2.40f, 1.65f, 0.55f, 1f)),
                ["Clay_StarGlow"] = new ClayPreset("Clay_StarGlow", new Color(1.00f, 0.88f, 0.48f, 1f), new Color(1.00f, 0.72f, 0.30f, 1f), 0.93f, 0.00f, 0.65f, 2.4f, new Color(3.20f, 2.40f, 0.80f, 1f)),
                ["Clay_NoseGlow"] = new ClayPreset("Clay_NoseGlow", new Color(0.94f, 0.24f, 0.18f, 1f), new Color(1.00f, 0.36f, 0.20f, 1f), 0.93f, 0.35f, 0.55f, 2.8f, new Color(2.20f, 0.32f, 0.20f, 1f)),
            };

            var targetMatPaths = new List<string> { MasterMatPath };
            string[] guids = AssetDatabase.FindAssets("t:Material Clay_", new[] { MatsFolder });
            foreach (string g in guids)
            {
                string p = AssetDatabase.GUIDToAssetPath(g);
                if (!string.IsNullOrEmpty(p) && p.EndsWith(".mat", StringComparison.OrdinalIgnoreCase))
                {
                    targetMatPaths.Add(p);
                }
            }

            int updatedCount = 0;
            int emissiveCount = 0;
            int glazedCount = 0;

            foreach (string matPath in targetMatPaths)
            {
                Material mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
                if (mat == null) continue;

                Color fallbackColor = mat.HasProperty("_BaseColor") ? mat.GetColor("_BaseColor") : new Color(0.80f, 0.49f, 0.35f, 1f);
                Color fallbackEmission = mat.HasProperty("_EmissionColor") ? mat.GetColor("_EmissionColor") : Color.black;

                if (!presets.TryGetValue(mat.name, out ClayPreset preset))
                {
                    preset = new ClayPreset(
                        mat.name,
                        fallbackColor,
                        new Color(0.92f, 0.42f, 0.20f, 1f),
                        0.95f,
                        0.0f,
                        0.85f,
                        2.2f,
                        fallbackEmission);
                }

                mat.shader = clayShader;
                mat.shaderKeywords = Array.Empty<string>();
                mat.enableInstancing = true;

                mat.SetTexture("_BaseMap", grainTex);
                mat.SetTextureScale("_BaseMap", Vector2.one);
                mat.SetTextureOffset("_BaseMap", Vector2.zero);

                mat.SetTexture("_BumpMap", normalTex);
                mat.SetTextureScale("_BumpMap", Vector2.one);
                mat.SetTextureOffset("_BumpMap", Vector2.zero);

                mat.SetColor("_BaseColor", preset.BaseColor);
                mat.SetColor("_SubsurfaceColor", preset.SubsurfaceColor);
                mat.SetFloat("_SubsurfaceWrap", 0.36f);
                mat.SetFloat("_SubsurfaceIntensity", 0.48f);

                mat.SetFloat("_BumpScale", preset.BumpScale);
                mat.SetFloat("_TriplanarScale", preset.TriplanarScale);
                mat.SetFloat("_TriplanarSharpness", 4.0f);

                mat.SetFloat("_Roughness", preset.Roughness);
                mat.SetFloat("_CavityStrength", 0.38f);
                mat.SetFloat("_GlazeAmount", preset.GlazeAmount);
                mat.SetFloat("_GlazeRoughness", 0.22f);

                mat.SetFloat("_BoilIntensity", 0.0055f);
                mat.SetFloat("_BoilFrequency", 7.5f);
                mat.SetFloat("_StopMotionFPS", 12.0f);

                mat.SetColor("_EmissionColor", preset.EmissionColor);
                if (preset.EmissionColor.maxColorComponent > 0.01f) emissiveCount++;
                if (preset.GlazeAmount >= 0.30f) glazedCount++;

                EditorUtility.SetDirty(mat);
                updatedCount++;
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            string shaderGuid = AssetDatabase.AssetPathToGUID(ShaderPath);
            var normalImporter = AssetImporter.GetAtPath(NormalPath) as TextureImporter;
            string normalType = normalImporter != null ? normalImporter.textureType.ToString() : "Unknown";

            return $"[ApplyClayStyleKit] Success: created {createdV2} missing canonical v2 materials; rebound {updatedCount} materials (including ClayMaster + {updatedCount - 1} palette materials; {glazedCount} satin-glazed @ 0.35+, {emissiveCount} HDR-emissive) to '{ShaderName}' (GUID {shaderGuid}). Grain={grainTex.width}x{grainTex.height}, Normal={normalTex.width}x{normalTex.height} (Importer={normalType}), ShaderErrors={ShaderUtil.ShaderHasError(clayShader)}.";
        }

        /// <summary>Canonical 11-slot Pottery Clay Palette v2 (PIPELINE_SPEC.md Stage 2).</summary>
        internal static readonly string[] CanonicalV2Materials =
        {
            "Clay_Terracotta", "Clay_Kaolin", "Clay_Ironstone", "Clay_Bisque", "Clay_Moss",
            "Clay_Ochre", "Clay_Earthenware", "Clay_Umber", "Clay_Sandstone", "Clay_BerryGlaze", "Clay_EyeBead",
        };

        /// <summary>
        /// Creates any missing canonical v2 Clay_* materials (bound to ClayStopMotion.shader)
        /// so FBX imports with Clay_* slots resolve to real assets instead of pink/unassigned.
        /// </summary>
        private static int EnsureCanonicalV2Materials(Shader clayShader)
        {
            if (clayShader == null) throw new ArgumentNullException(nameof(clayShader));
            int created = 0;
            foreach (string name in CanonicalV2Materials)
            {
                string path = $"{MatsFolder}/{name}.mat";
                if (AssetDatabase.LoadAssetAtPath<Material>(path) != null) continue;
                Material m = new Material(clayShader);
                m.name = name;
                AssetDatabase.CreateAsset(m, path);
                created++;
            }
            if (created > 0)
            {
                AssetDatabase.SaveAssets();
                AssetDatabase.Refresh();
            }
            return created;
        }

        private static Texture2D EnsureClayTexture(string assetPath, bool isNormalMap)
        {
            AssetDatabase.ImportAsset(assetPath, ImportAssetOptions.ForceSynchronousImport);
            var ti = AssetImporter.GetAtPath(assetPath) as TextureImporter;
            if (ti == null)
            {
                throw new InvalidOperationException($"[ApplyClayStyleKit] Missing TextureImporter at '{assetPath}'.");
            }

            bool dirty = false;
            TextureImporterType desiredType = isNormalMap ? TextureImporterType.NormalMap : TextureImporterType.Default;
            if (ti.textureType != desiredType) { ti.textureType = desiredType; dirty = true; }

            bool desiredSRGB = !isNormalMap;
            if (ti.sRGBTexture != desiredSRGB) { ti.sRGBTexture = desiredSRGB; dirty = true; }
            if (ti.wrapMode != TextureWrapMode.Repeat) { ti.wrapMode = TextureWrapMode.Repeat; dirty = true; }
            if (ti.filterMode != FilterMode.Trilinear) { ti.filterMode = FilterMode.Trilinear; dirty = true; }
            if (ti.anisoLevel != 4) { ti.anisoLevel = 4; dirty = true; }
            if (ti.maxTextureSize < 2048) { ti.maxTextureSize = 2048; dirty = true; }
            if (ti.textureCompression != TextureImporterCompression.CompressedHQ)
            {
                ti.textureCompression = TextureImporterCompression.CompressedHQ;
                dirty = true;
            }

            if (dirty)
            {
                ti.SaveAndReimport();
            }

            Texture2D tex = AssetDatabase.LoadAssetAtPath<Texture2D>(assetPath);
            if (tex == null)
            {
                throw new InvalidOperationException($"[ApplyClayStyleKit] Failed to load Texture2D at '{assetPath}'.");
            }
            return tex;
        }
    }
}
