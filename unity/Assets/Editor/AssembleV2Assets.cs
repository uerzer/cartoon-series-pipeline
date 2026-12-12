using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace CartoonPipeline
{
    /// <summary>
    /// Stage 4 (PIPELINE_SPEC.md): deterministic FBX import + Clay_* material binding +
    /// socket FX wiring for the four v2 pottery assets, plus a hard bone/socket binding
    /// verification against the canonical contract.
    ///
    /// Live-CLI:  unity command script run --file Assets/Editor/AssembleV2Assets.cs --entry CartoonPipeline.AssembleV2Assets.Run
    /// Batchmode: Unity -batchmode -projectPath unity -executeMethod CartoonPipeline.AssembleV2Assets.RunBatch
    /// </summary>
    public static class AssembleV2Assets
    {
        private const string MatsFolder = "Assets/Styles/Materials";
        private const string GiftPrefabPath = "Assets/Sets/gift_hero.prefab";

        private class AssetSpec
        {
            public string FbxPath;
            public string PrefabPath;
            public string[] RequiredTransforms;
            public string[] IdentityPivots;
            public float TargetHeight;
            public float HeightTolerance;
            public bool WireHeldGift;
            public bool WireNoseLight;
        }

        private static readonly AssetSpec[] Specs =
        {
            new AssetSpec
            {
                FbxPath = "Assets/Characters/santa_clay.fbx",
                PrefabPath = "Assets/Characters/santa_clay.prefab",
                RequiredTransforms = new[] { "Armature", "Root", "BodyPivot", "HeadPivot", "HatPivot", "BeardPivot",
                    "ArmLPivot", "ArmRPivot", "LegLPivot", "LegRPivot", "GiftCarrySocket", "GiftHold" },
                IdentityPivots = new[] { "BodyPivot", "HeadPivot", "ArmLPivot", "ArmRPivot", "LegLPivot", "LegRPivot" },
                TargetHeight = 1.85f, HeightTolerance = 0.25f, WireHeldGift = true, WireNoseLight = false,
            },
            new AssetSpec
            {
                FbxPath = "Assets/Characters/elf_clay.fbx",
                PrefabPath = "Assets/Characters/elf_clay.prefab",
                RequiredTransforms = new[] { "Armature", "Root", "BodyPivot", "HeadPivot", "HatPivot",
                    "ArmLPivot", "ArmRPivot", "LegLPivot", "LegRPivot", "GiftCarrySocket", "GiftHold" },
                IdentityPivots = new[] { "BodyPivot", "HeadPivot", "ArmLPivot", "ArmRPivot", "LegLPivot", "LegRPivot" },
                TargetHeight = 1.10f, HeightTolerance = 0.25f, WireHeldGift = true, WireNoseLight = false,
            },
            new AssetSpec
            {
                FbxPath = "Assets/Characters/reindeer_clay.fbx",
                PrefabPath = "Assets/Characters/reindeer_clay.prefab",
                RequiredTransforms = new[] { "Armature", "Root", "BodyPivot", "HeadPivot", "TailPivot",
                    "LegFLPivot", "LegFRPivot", "LegBLPivot", "LegBRPivot", "NoseSocket", "HarnessHitchSocket", "BackMountSocket" },
                IdentityPivots = new[] { "BodyPivot", "HeadPivot", "TailPivot", "LegFLPivot", "LegFRPivot", "LegBLPivot", "LegBRPivot" },
                TargetHeight = 1.65f, HeightTolerance = 0.25f, WireHeldGift = false, WireNoseLight = true,
            },
            new AssetSpec
            {
                FbxPath = "Assets/Sets/sleigh_pottery.fbx",
                PrefabPath = "Assets/Sets/sleigh.prefab",
                // Unity imports the sleigh flat: sculpted hull mesh sits on the model root,
                // sockets as direct children. CartoonPipeline falls back to the root for the
                // SleighBody suspension pivot, so only sockets are contract-mandatory here.
                RequiredTransforms = new[] { "SeatSocket", "SantaSeatSlot", "HeroGiftSocket", "HeroGiftSlot", "HitchSocket" },
                IdentityPivots = Array.Empty<string>(),
                TargetHeight = 1.12f, HeightTolerance = 0.30f, WireHeldGift = false, WireNoseLight = false,
            },
        };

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
            var sb = new StringBuilder("[AssembleV2Assets] Stage 4 v2 assembly report:");
            var failures = new List<string>();

            foreach (AssetSpec spec in Specs)
            {
                if (!File.Exists(spec.FbxPath))
                {
                    failures.Add($"{spec.FbxPath}: FBX missing");
                    continue;
                }
                string sleighGuidBefore = spec.PrefabPath.EndsWith("sleigh.prefab", StringComparison.OrdinalIgnoreCase)
                    ? ReadMetaGuid(spec.PrefabPath) : null;

                ConfigureImporter(spec.FbxPath, sb);
                BuildPrefab(spec, sb, failures);
                VerifyPrefab(spec, sb, failures);

                if (sleighGuidBefore != null)
                {
                    string guidAfter = ReadMetaGuid(spec.PrefabPath);
                    if (guidAfter == sleighGuidBefore)
                        sb.AppendLine($"\nPASS sleigh.prefab GUID preserved ({guidAfter}) -> village_square.unity 'sleigh_prop' instance rebinds to v2 sleigh automatically");
                    else
                        failures.Add($"sleigh.prefab GUID changed {sleighGuidBefore} -> {guidAfter} (scene instance would detach!)");
                }
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            if (failures.Count > 0)
            {
                foreach (string f in failures) sb.AppendLine("FAIL " + f);
                throw new InvalidOperationException($"[AssembleV2Assets] {failures.Count} binding contract failure(s):\n" + string.Join("\n", failures));
            }
            sb.AppendLine("\n[AssembleV2Assets] ALL BINDING CONTRACT CHECKS PASSED (4/4 assets).");
            return sb.ToString();
        }

        private static void ConfigureImporter(string fbxPath, StringBuilder sb)
        {
            ModelImporter mi = AssetImporter.GetAtPath(fbxPath) as ModelImporter;
            if (mi == null) throw new InvalidOperationException($"[AssembleV2Assets] No ModelImporter for {fbxPath}");
            bool dirty = false;
            if (Mathf.Abs(mi.globalScale - 1f) > 1e-4f) { mi.globalScale = 1f; dirty = true; }
            if (!mi.useFileScale) { mi.useFileScale = true; dirty = true; }
            if (mi.bakeAxisConversion) { mi.bakeAxisConversion = false; dirty = true; }
            if (mi.materialImportMode != ModelImporterMaterialImportMode.ImportViaMaterialDescription)
            {
                mi.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
                dirty = true;
            }
            if (mi.animationType != ModelImporterAnimationType.Generic) { mi.animationType = ModelImporterAnimationType.Generic; dirty = true; }
            if (dirty) mi.SaveAndReimport();
            else AssetDatabase.ImportAsset(fbxPath, ImportAssetOptions.ForceSynchronousImport);
            sb.AppendLine($"\n-- {Path.GetFileName(fbxPath)}: importer configured (scale=1, Generic, ImportViaMaterialDescription); materials bound by exact slot name to {MatsFolder}/Clay_*.mat at prefab build");
        }

        private static void BuildPrefab(AssetSpec spec, StringBuilder sb, List<string> failures)
        {
            GameObject src = AssetDatabase.LoadAssetAtPath<GameObject>(spec.FbxPath);
            if (src == null) { failures.Add($"{spec.FbxPath}: model asset failed to load"); return; }

            GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(src);
            inst.name = Path.GetFileNameWithoutExtension(spec.FbxPath);

            // Safety net: any slot still unbound gets assigned by exact slot name.
            int fallbackBound = BindUnassignedSlotsByName(inst);

            Transform giftHold = null;
            if (spec.WireHeldGift)
            {
                giftHold = FindDeep(inst.transform, "GiftHold") ?? FindDeep(inst.transform, "GiftCarrySocket");
                if (giftHold == null)
                {
                    failures.Add($"{spec.PrefabPath}: no GiftHold/GiftCarrySocket socket for HeldHeroGift");
                }
                else
                {
                    Transform oldGift = giftHold.Find("HeldHeroGift");
                    if (oldGift != null) UnityEngine.Object.DestroyImmediate(oldGift.gameObject);
                    GameObject giftPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(GiftPrefabPath);
                    if (giftPrefab == null)
                    {
                        failures.Add($"{spec.PrefabPath}: missing {GiftPrefabPath} for HeldHeroGift wiring");
                    }
                    else
                    {
                        GameObject gift = (GameObject)PrefabUtility.InstantiatePrefab(giftPrefab);
                        gift.name = "HeldHeroGift";
                        gift.transform.SetParent(giftHold, false);
                        gift.transform.localScale = Vector3.one * 0.82f;
                        gift.SetActive(false);
                    }
                }
            }

            if (spec.WireNoseLight)
            {
                Transform nose = FindDeep(inst.transform, "NoseSocket");
                if (nose == null)
                {
                    failures.Add($"{spec.PrefabPath}: no NoseSocket for NoseLight");
                }
                else
                {
                    Transform oldLight = nose.Find("NoseLight");
                    if (oldLight != null) UnityEngine.Object.DestroyImmediate(oldLight.gameObject);
                    GameObject lightGo = new GameObject("NoseLight");
                    lightGo.transform.SetParent(nose, false);
                    Light l = lightGo.AddComponent<Light>();
                    l.type = LightType.Point;
                    l.color = new Color(1f, 0.231f, 0.188f, 1f); // #FF3B30
                    l.range = 2.4f;
                    l.intensity = 2.8f;
                    l.shadows = LightShadows.None;
                }
            }

            PrefabUtility.SaveAsPrefabAsset(inst, spec.PrefabPath);
            UnityEngine.Object.DestroyImmediate(inst);
            sb.AppendLine($"   built {spec.PrefabPath} (FBX-backed wrapper; {fallbackBound} slot(s) bound via name fallback; HeldGift={spec.WireHeldGift && giftHold != null}; NoseLight={spec.WireNoseLight})");
        }

        /// <summary>
        /// Binds every renderer slot by its exact material (slot) name to the canonical
        /// Assets/Styles/Materials/Clay_*.mat asset, replacing embedded FBX materials and
        /// filling nulls. Returns the number of slots (re)assigned.
        /// </summary>
        private static int BindUnassignedSlotsByName(GameObject root)
        {
            int bound = 0;
            foreach (Renderer r in root.GetComponentsInChildren<Renderer>(true))
            {
                Material[] mats = r.sharedMaterials;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    string slotName;
                    if (mats[i] != null)
                    {
                        slotName = mats[i].name;
                        // Strip Unity's import duplication suffixes ("Clay_Terracotta (Clone)"/" #1")
                        int paren = slotName.IndexOf(" (", StringComparison.Ordinal);
                        if (paren > 0) slotName = slotName.Substring(0, paren);
                    }
                    else
                    {
                        slotName = GetSlotName(r, i);
                    }
                    if (string.IsNullOrEmpty(slotName)) continue;
                    Material external = AssetDatabase.LoadAssetAtPath<Material>($"{MatsFolder}/{slotName}.mat");
                    if (external == null || mats[i] == external) continue;
                    mats[i] = external;
                    changed = true;
                    bound++;
                }
                if (changed) r.sharedMaterials = mats;
            }
            return bound;
        }

        private static string GetSlotName(Renderer r, int index)
        {
            // Unity names auto-imported FBX materials after the FBX material (slot) names.
            // For null slots, try the mesh's submesh-to-embedded-material index mapping.
            Mesh mesh = null;
            if (r is SkinnedMeshRenderer smr) mesh = smr.sharedMesh;
            else if (r is MeshRenderer) mesh = r.GetComponent<MeshFilter>()?.sharedMesh;
            if (mesh == null) return null;

            var embedded = LoadAllAssetsAtPath(AssetDatabase.GetAssetPath(mesh)).OfType<Material>()
                .Where(m => m.name.StartsWith("Clay_", StringComparison.OrdinalIgnoreCase)).ToList();
            if (embedded.Count == r.sharedMaterials.Length && index < embedded.Count) return embedded[index].name;
            if (embedded.Count == 1) return embedded[0].name;
            return null;
        }

        private static void VerifyPrefab(AssetSpec spec, StringBuilder sb, List<string> failures)
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(spec.PrefabPath);
            if (prefab == null) { failures.Add($"{spec.PrefabPath}: prefab missing after build"); return; }

            GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            try
            {
                string assetName = Path.GetFileNameWithoutExtension(spec.PrefabPath);
                var missing = new List<string>();

                // 1. Contract transforms exist
                foreach (string t in spec.RequiredTransforms)
                    if (FindDeep(inst.transform, t) == null) missing.Add(t);
                if (missing.Count > 0)
                    failures.Add($"{assetName}: missing contract transforms [{string.Join(", ", missing)}]");

                // 2. Bind-pose identity rotations on choreography pivot bones
                var rotated = new List<string>();
                foreach (string p in spec.IdentityPivots)
                {
                    Transform t = FindDeep(inst.transform, p);
                    if (t == null) continue;
                    float angle = 2f * Mathf.Acos(Mathf.Clamp(Mathf.Abs(t.localRotation.w), 0f, 1f)) * Mathf.Rad2Deg;
                    if (angle > 1.0f) rotated.Add($"{p}({angle:F2}deg)");
                }
                if (rotated.Count > 0)
                    failures.Add($"{assetName}: non-identity bind-pose localRotation on [{string.Join(", ", rotated)}] (spec invariant)");

                // 3. All material slots bound to canonical Clay_* materials (no null, no pink)
                int slots = 0, unbound = 0, nonCanonical = 0;
                var bad = new List<string>();
                foreach (Renderer r in inst.GetComponentsInChildren<Renderer>(true))
                {
                    Material[] mats = r.sharedMaterials;
                    for (int i = 0; i < mats.Length; i++)
                    {
                        slots++;
                        if (mats[i] == null) { unbound++; bad.Add($"{r.name}[{i}]=null"); }
                        else if (!mats[i].name.StartsWith("Clay_", StringComparison.OrdinalIgnoreCase))
                        { nonCanonical++; bad.Add($"{r.name}[{i}]={mats[i].name}"); }
                    }
                }
                if (unbound > 0 || nonCanonical > 0)
                    failures.Add($"{assetName}: material binding broken: {unbound} null, {nonCanonical} non-canonical ({string.Join("; ", bad.Take(6))})");

                // 4. Measured height in Unity meters (root at origin)
                float height = MeasureHeight(inst);
                if (Mathf.Abs(height - spec.TargetHeight) > spec.HeightTolerance)
                    failures.Add($"{assetName}: height {height:F2}m outside {spec.TargetHeight}m +/- {spec.HeightTolerance}");
                else
                    sb.Append($"   height {height:F2}m (target {spec.TargetHeight}m) OK; ");

                // 5. Socket wiring + sleigh elevation invariants
                string extras = "";
                if (spec.WireHeldGift)
                {
                    Transform giftHold = FindDeep(inst.transform, "GiftHold") ?? FindDeep(inst.transform, "GiftCarrySocket");
                    Transform held = giftHold != null ? giftHold.Find("HeldHeroGift") : null;
                    if (held == null) failures.Add($"{assetName}: HeldHeroGift not parented under GiftHold/GiftCarrySocket");
                    else extras += $"HeldHeroGift under {giftHold.name} (inactive={held.gameObject.activeSelf}) ";
                }
                if (spec.WireNoseLight)
                {
                    Transform nose = FindDeep(inst.transform, "NoseSocket");
                    Light nl = nose != null ? nose.GetComponentInChildren<Light>(true) : null;
                    if (nl == null) failures.Add($"{assetName}: NoseLight missing on NoseSocket");
                    else extras += $"NoseLight on NoseSocket (range={nl.range}, intensity={nl.intensity}) ";
                }
                if (spec.PrefabPath.EndsWith("sleigh.prefab", StringComparison.OrdinalIgnoreCase))
                {
                    Transform seat = FindDeep(inst.transform, "SeatSocket");
                    Transform hero = FindDeep(inst.transform, "HeroGiftSocket");
                    if (seat == null || hero == null)
                    {
                        failures.Add("sleigh: SeatSocket/HeroGiftSocket missing");
                    }
                    else
                    {
                        float seatY = seat.position.y, heroY = hero.position.y;
                        if (seatY < 0.50f) failures.Add($"sleigh: SeatSocket elevation {seatY:F3}m < 0.50m (spec ~0.52m, must clear bench)");
                        if (heroY < 0.66f) failures.Add($"sleigh: HeroGiftSocket elevation {heroY:F3}m < 0.66m (spec ~0.72m, must clear cargo deck)");
                        extras += $"SeatSocket.y={seatY:F3}m HeroGiftSocket.y={heroY:F3}m ";
                    }
                }

                // 6. FBX-backed discriminator (v1 primitive prefabs had no Armature node;
                //    the v2 sleigh imports flat, so its sockets are the discriminator)
                bool fbxBacked = FindDeep(inst.transform, "Armature") != null || FindDeep(inst.transform, "HeroGiftSocket") != null;
                if (!fbxBacked) failures.Add($"{assetName}: prefab does not look FBX-backed (no Armature/socket node)");
                else extras += "FBX-backed ";

                sb.AppendLine($"{assetName}: {slots} material slots all Clay_* canonical; {extras}");
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(inst);
            }
        }

        private static float MeasureHeight(GameObject root)
        {
            float minY = float.MaxValue, maxY = float.MinValue;
            foreach (Renderer r in root.GetComponentsInChildren<Renderer>(true))
            {
                if (!r.gameObject.activeInHierarchy) continue;
                if (r is SkinnedMeshRenderer || r is MeshRenderer)
                {
                    minY = Mathf.Min(minY, r.bounds.min.y);
                    maxY = Mathf.Max(maxY, r.bounds.max.y);
                }
            }
            return (minY > maxY) ? 0f : maxY - minY;
        }

        private static Transform FindDeep(Transform current, string name)
        {
            if (current == null) return null;
            if (string.Equals(current.name, name, StringComparison.OrdinalIgnoreCase)) return current;
            for (int i = 0; i < current.childCount; i++)
            {
                Transform found = FindDeep(current.GetChild(i), name);
                if (found != null) return found;
            }
            return null;
        }

        private static IEnumerable<UnityEngine.Object> LoadAllAssetsAtPath(string assetPath)
        {
            return AssetDatabase.LoadAllAssetsAtPath(assetPath) ?? Array.Empty<UnityEngine.Object>();
        }

        private static string ReadMetaGuid(string assetPath)
        {
            string meta = assetPath + ".meta";
            if (!File.Exists(meta)) return null;
            foreach (string line in File.ReadAllLines(meta))
            {
                string trimmed = line.Trim();
                if (trimmed.StartsWith("guid:", StringComparison.Ordinal))
                    return trimmed.Substring(5).Trim();
            }
            return null;
        }
    }
}
