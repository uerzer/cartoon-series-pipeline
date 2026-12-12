using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

public static class BuildStyleKit
{
    private const string StylesDir = "Assets/Styles";
    private const string MatsDir = "Assets/Styles/Materials";
    private const string CharsDir = "Assets/Characters";
    private const string SetsDir = "Assets/Sets";

    public static string BuildAll()
    {
        EnsureFolders();
        SetupURP();
        Texture2D normalTex = BuildClayNormalMap();
        Texture2D grainTex = BuildClayGrainMap();
        Dictionary<string, Material> mats = BuildClayMaterials(normalTex, grainTex);

        GameObject giftPrefab = BuildHeroGiftPrefab(mats);
        BuildSantaPrefab(mats);
        BuildElfPrefab(mats, giftPrefab);
        BuildReindeerPrefab(mats);
        GameObject sleighPrefab = BuildSleighPrefab(mats);
        GameObject squarePrefab = BuildVillageSquarePrefab(mats);

        BuildVillageSquareScene(mats, squarePrefab, sleighPrefab);
        BuildWorkshopInteriorScene(mats);

        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        return "StyleKit, Characters, Props, and Scenes built and locked successfully.";
    }

    private static void EnsureFolders()
    {
        foreach (string dir in new[] { StylesDir, MatsDir, CharsDir, SetsDir })
        {
            if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
        }
        AssetDatabase.Refresh();
    }

    private static void SetupURP()
    {
        PlayerSettings.colorSpace = ColorSpace.Linear;

        string rendererPath = StylesDir + "/ClayURPRenderer.asset";
        string assetPath = StylesDir + "/ClayURPAsset.asset";

        UniversalRendererData rendererData = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(rendererPath);
        if (rendererData == null)
        {
            rendererData = ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(rendererData, rendererPath);
        }

        UniversalRenderPipelineAsset urpAsset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(assetPath);
        if (urpAsset == null)
        {
            urpAsset = UniversalRenderPipelineAsset.Create(rendererData);
            AssetDatabase.CreateAsset(urpAsset, assetPath);
        }

        urpAsset.supportsHDR = true;
        urpAsset.msaaSampleCount = 4;
        urpAsset.shadowDistance = 45f;
        urpAsset.shadowCascadeCount = 2;

        SerializedObject so = new SerializedObject(urpAsset);
        SerializedProperty softShadows = so.FindProperty("m_SoftShadowsSupported");
        if (softShadows != null) softShadows.boolValue = true;
        SerializedProperty addLights = so.FindProperty("m_AdditionalLightsRenderingMode");
        if (addLights != null) addLights.intValue = 1; // PerPixel
        SerializedProperty maxLights = so.FindProperty("m_AdditionalLightsPerObjectLimit");
        if (maxLights != null) maxLights.intValue = 8;
        SerializedProperty mainShadowRes = so.FindProperty("m_MainLightShadowmapResolution");
        if (mainShadowRes != null) mainShadowRes.intValue = 2048;
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(urpAsset);

        GraphicsSettings.defaultRenderPipeline = urpAsset;
        int qCount = QualitySettings.names.Length;
        int origQ = QualitySettings.GetQualityLevel();
        for (int i = 0; i < qCount; i++)
        {
            QualitySettings.SetQualityLevel(i, false);
            QualitySettings.renderPipeline = urpAsset;
        }
        QualitySettings.SetQualityLevel(origQ, false);
        QualitySettings.renderPipeline = urpAsset;
    }

    private static Texture2D BuildClayNormalMap()
    {
        string path = StylesDir + "/ClayFingerprintNormal.png";
        int size = 256;
        float[,] h = new float[size, size];
        for (int y = 0; y < size; y++)
        {
            for (int x = 0; x < size; x++)
            {
                float u = x / (float)size * Mathf.PI * 2f;
                float v = y / (float)size * Mathf.PI * 2f;
                // Soft thumbprint dimples (tileable)
                float dimple = 0.55f * Mathf.Sin(u * 2f + 0.4f * Mathf.Cos(v * 2f)) * Mathf.Cos(v * 2f - 0.3f * Mathf.Sin(u * 2f));
                dimple += 0.30f * Mathf.Sin(u * 5f + v * 3f) * Mathf.Cos(v * 4f - u * 2f);
                // Subtle fingerprint swirl ridges (tileable)
                float swirl = 0.15f * Mathf.Sin(u * 22f + 2.5f * Mathf.Sin(v * 3f) + v * 14f);
                h[x, y] = dimple + swirl;
            }
        }

        Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        for (int y = 0; y < size; y++)
        {
            for (int x = 0; x < size; x++)
            {
                float hL = h[(x - 1 + size) % size, y];
                float hR = h[(x + 1) % size, y];
                float hD = h[x, (y - 1 + size) % size];
                float hU = h[x, (y + 1) % size];
                Vector3 n = new Vector3((hL - hR) * 0.45f, (hD - hU) * 0.45f, 1f).normalized;
                tex.SetPixel(x, y, new Color(n.x * 0.5f + 0.5f, n.y * 0.5f + 0.5f, n.z * 0.5f + 0.5f, 1f));
            }
        }
        tex.Apply();
        File.WriteAllBytes(path, tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex);
        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);

        TextureImporter ti = AssetImporter.GetAtPath(path) as TextureImporter;
        if (ti != null)
        {
            ti.textureType = TextureImporterType.NormalMap;
            ti.wrapMode = TextureWrapMode.Repeat;
            ti.SaveAndReimport();
        }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    private static Texture2D BuildClayGrainMap()
    {
        string path = StylesDir + "/ClayGrainAlbedo.png";
        int size = 128;
        Texture2D tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        for (int y = 0; y < size; y++)
        {
            for (int x = 0; x < size; x++)
            {
                float u = x / (float)size * Mathf.PI * 2f;
                float v = y / (float)size * Mathf.PI * 2f;
                float n = 0.955f + 0.03f * Mathf.Sin(u * 3f + Mathf.Cos(v * 4f)) + 0.015f * Mathf.Cos(u * 9f - v * 7f);
                tex.SetPixel(x, y, new Color(n, n * 0.995f, n * 0.985f, 1f));
            }
        }
        tex.Apply();
        File.WriteAllBytes(path, tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex);
        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    private static Dictionary<string, Material> BuildClayMaterials(Texture2D normalTex, Texture2D grainTex)
    {
        Shader lit = Shader.Find("Universal Render Pipeline/Lit");
        if (lit == null) throw new Exception("Universal Render Pipeline/Lit shader not found!");

        string masterPath = StylesDir + "/ClayMaster.mat";
        Material master = AssetDatabase.LoadAssetAtPath<Material>(masterPath);
        if (master == null)
        {
            master = new Material(lit);
            AssetDatabase.CreateAsset(master, masterPath);
        }
        master.shader = lit;
        master.SetColor("_BaseColor", new Color(0.84f, 0.56f, 0.42f, 1f));
        master.SetTexture("_BaseMap", grainTex);
        master.SetTextureScale("_BaseMap", new Vector2(3f, 3f));
        master.SetFloat("_Smoothness", 0.10f);
        master.SetFloat("_Metallic", 0.0f);
        master.SetTexture("_BumpMap", normalTex);
        master.SetTextureScale("_BumpMap", new Vector2(3f, 3f));
        master.SetFloat("_BumpScale", 0.35f);
        master.EnableKeyword("_NORMALMAP");
        EditorUtility.SetDirty(master);

        var specs = new (string key, Color col, float smooth, Color emission)[]
        {
            ("Red",       new Color(0.82f, 0.18f, 0.16f), 0.10f, Color.black),
            ("Cream",     new Color(0.95f, 0.92f, 0.85f), 0.08f, Color.black),
            ("Skin",      new Color(0.94f, 0.72f, 0.60f), 0.11f, Color.black),
            ("Rosy",      new Color(0.90f, 0.38f, 0.36f), 0.14f, Color.black),
            ("Green",     new Color(0.18f, 0.55f, 0.28f), 0.10f, Color.black),
            ("Pine",      new Color(0.11f, 0.36f, 0.20f), 0.08f, Color.black),
            ("Brown",     new Color(0.48f, 0.30f, 0.18f), 0.10f, Color.black),
            ("Tan",       new Color(0.76f, 0.60f, 0.42f), 0.10f, Color.black),
            ("Charcoal",  new Color(0.14f, 0.14f, 0.16f), 0.16f, Color.black),
            ("EyeBead",   new Color(0.06f, 0.06f, 0.08f), 0.68f, Color.black),
            ("Brass",     new Color(0.90f, 0.68f, 0.20f), 0.34f, Color.black),
            ("Snow",      new Color(0.90f, 0.93f, 0.98f), 0.09f, Color.black),
            ("Slate",     new Color(0.36f, 0.38f, 0.44f), 0.11f, Color.black),
            ("Plaster",   new Color(0.88f, 0.78f, 0.64f), 0.08f, Color.black),
            ("Brick",     new Color(0.62f, 0.26f, 0.22f), 0.09f, Color.black),
            ("Wood",      new Color(0.35f, 0.21f, 0.12f), 0.10f, Color.black),
            ("Cyan",      new Color(0.20f, 0.66f, 0.78f), 0.12f, Color.black),
            ("Berry",     new Color(0.74f, 0.18f, 0.44f), 0.12f, Color.black),
            ("WarmGlow",  new Color(1.00f, 0.82f, 0.40f), 0.25f, new Color(2.4f, 1.65f, 0.55f)),
            ("StarGlow",  new Color(1.00f, 0.90f, 0.48f), 0.30f, new Color(3.2f, 2.4f, 0.80f)),
            ("NoseGlow",  new Color(0.98f, 0.22f, 0.18f), 0.35f, new Color(2.2f, 0.32f, 0.20f)),
        };

        var dict = new Dictionary<string, Material>();
        foreach (var s in specs)
        {
            string p = $"{MatsDir}/Clay_{s.key}.mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (m == null)
            {
                m = new Material(master);
                AssetDatabase.CreateAsset(m, p);
            }
            m.CopyPropertiesFromMaterial(master);
            m.SetColor("_BaseColor", s.col);
            m.SetFloat("_Smoothness", s.smooth);
            if (s.emission.maxColorComponent > 0.01f)
            {
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", s.emission);
            }
            else
            {
                m.DisableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", Color.black);
            }
            EditorUtility.SetDirty(m);
            dict[s.key] = m;
        }
        return dict;
    }

    private static GameObject Part(string name, PrimitiveType type, Transform parent, Vector3 localPos, Vector3 localScale, Material mat, Vector3 localEuler = default)
    {
        GameObject go = GameObject.CreatePrimitive(type);
        go.name = name;
        Collider col = go.GetComponent<Collider>();
        if (col != null) UnityEngine.Object.DestroyImmediate(col);
        go.transform.SetParent(parent, false);
        go.transform.localPosition = localPos;
        go.transform.localEulerAngles = localEuler;
        go.transform.localScale = localScale;
        go.GetComponent<Renderer>().sharedMaterial = mat;
        return go;
    }

    private static Transform Pivot(string name, Transform parent, Vector3 localPos, Vector3 localEuler = default)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.localPosition = localPos;
        go.transform.localEulerAngles = localEuler;
        return go.transform;
    }

    private static GameObject SavePrefab(GameObject root, string path)
    {
        GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, path);
        UnityEngine.Object.DestroyImmediate(root);
        return prefab;
    }

    private static GameObject BuildHeroGiftPrefab(Dictionary<string, Material> m)
    {
        GameObject root = new GameObject("gift_hero");
        Part("Box", PrimitiveType.Cube, root.transform, new Vector3(0, 0.22f, 0), new Vector3(0.44f, 0.44f, 0.44f), m["Brass"]);
        Part("Lid", PrimitiveType.Cube, root.transform, new Vector3(0, 0.43f, 0), new Vector3(0.48f, 0.09f, 0.48f), m["Brass"]);
        Part("RibbonA", PrimitiveType.Cube, root.transform, new Vector3(0, 0.24f, 0), new Vector3(0.49f, 0.48f, 0.09f), m["Red"]);
        Part("RibbonB", PrimitiveType.Cube, root.transform, new Vector3(0, 0.24f, 0), new Vector3(0.09f, 0.48f, 0.49f), m["Red"]);
        Part("BowL", PrimitiveType.Sphere, root.transform, new Vector3(-0.10f, 0.52f, 0), new Vector3(0.20f, 0.12f, 0.12f), m["Red"], new Vector3(0, 0, 22f));
        Part("BowR", PrimitiveType.Sphere, root.transform, new Vector3(0.10f, 0.52f, 0), new Vector3(0.20f, 0.12f, 0.12f), m["Red"], new Vector3(0, 0, -22f));
        Part("BowKnot", PrimitiveType.Sphere, root.transform, new Vector3(0, 0.50f, 0), new Vector3(0.10f, 0.10f, 0.10f), m["StarGlow"]);
        return SavePrefab(root, SetsDir + "/gift_hero.prefab");
    }

    private static void BuildSantaPrefab(Dictionary<string, Material> m)
    {
        GameObject root = new GameObject("santa_clay");
        Transform body = Pivot("BodyPivot", root.transform, new Vector3(0, 0.52f, 0));

        // Chubby clay coat & belly
        Part("Belly", PrimitiveType.Sphere, body, new Vector3(0, 0.42f, 0.03f), new Vector3(0.92f, 0.96f, 0.88f), m["Red"]);
        Part("CoatSkirt", PrimitiveType.Cylinder, body, new Vector3(0, 0.14f, 0), new Vector3(0.86f, 0.20f, 0.82f), m["Red"]);
        Part("FurHem", PrimitiveType.Cylinder, body, new Vector3(0, 0.0f, 0), new Vector3(0.92f, 0.07f, 0.88f), m["Cream"]);
        Part("FurTrimFront", PrimitiveType.Cube, body, new Vector3(0, 0.44f, 0.42f), new Vector3(0.15f, 0.78f, 0.08f), m["Cream"]);
        Part("Belt", PrimitiveType.Cylinder, body, new Vector3(0, 0.34f, 0.02f), new Vector3(0.95f, 0.07f, 0.91f), m["Charcoal"]);
        Part("Buckle", PrimitiveType.Cube, body, new Vector3(0, 0.34f, 0.47f), new Vector3(0.22f, 0.18f, 0.06f), m["Brass"]);

        // Head
        Transform head = Pivot("HeadPivot", body, new Vector3(0, 0.94f, 0));
        Part("Head", PrimitiveType.Sphere, head, new Vector3(0, 0.22f, 0), new Vector3(0.54f, 0.52f, 0.52f), m["Skin"]);
        Part("Nose", PrimitiveType.Sphere, head, new Vector3(0, 0.22f, 0.27f), new Vector3(0.14f, 0.12f, 0.13f), m["Rosy"]);
        Part("CheekL", PrimitiveType.Sphere, head, new Vector3(-0.16f, 0.18f, 0.21f), new Vector3(0.12f, 0.09f, 0.08f), m["Rosy"]);
        Part("CheekR", PrimitiveType.Sphere, head, new Vector3(0.16f, 0.18f, 0.21f), new Vector3(0.12f, 0.09f, 0.08f), m["Rosy"]);
        Part("EyeL", PrimitiveType.Sphere, head, new Vector3(-0.11f, 0.28f, 0.24f), new Vector3(0.07f, 0.08f, 0.06f), m["EyeBead"]);
        Part("EyeR", PrimitiveType.Sphere, head, new Vector3(0.11f, 0.28f, 0.24f), new Vector3(0.07f, 0.08f, 0.06f), m["EyeBead"]);
        Part("BrowL", PrimitiveType.Capsule, head, new Vector3(-0.11f, 0.35f, 0.23f), new Vector3(0.06f, 0.09f, 0.06f), m["Cream"], new Vector3(0, 0, 82f));
        Part("BrowR", PrimitiveType.Capsule, head, new Vector3(0.11f, 0.35f, 0.23f), new Vector3(0.06f, 0.09f, 0.06f), m["Cream"], new Vector3(0, 0, -82f));

        // Sculpted clay beard & mustache
        Part("BeardMain", PrimitiveType.Sphere, head, new Vector3(0, 0.03f, 0.17f), new Vector3(0.50f, 0.42f, 0.36f), m["Cream"]);
        Part("BeardTip", PrimitiveType.Sphere, head, new Vector3(0, -0.14f, 0.21f), new Vector3(0.32f, 0.26f, 0.24f), m["Cream"]);
        Part("StacheL", PrimitiveType.Capsule, head, new Vector3(-0.09f, 0.15f, 0.27f), new Vector3(0.09f, 0.13f, 0.09f), m["Cream"], new Vector3(0, 0, 74f));
        Part("StacheR", PrimitiveType.Capsule, head, new Vector3(0.09f, 0.15f, 0.27f), new Vector3(0.09f, 0.13f, 0.09f), m["Cream"], new Vector3(0, 0, -74f));

        // Santa Hat
        Part("HatBrim", PrimitiveType.Cylinder, head, new Vector3(0, 0.40f, 0), new Vector3(0.58f, 0.07f, 0.56f), m["Cream"], new Vector3(-6f, 0, 4f));
        Part("HatBase", PrimitiveType.Sphere, head, new Vector3(0.03f, 0.50f, -0.03f), new Vector3(0.48f, 0.34f, 0.46f), m["Red"]);
        Part("HatTail", PrimitiveType.Capsule, head, new Vector3(0.18f, 0.62f, -0.10f), new Vector3(0.24f, 0.22f, 0.24f), m["Red"], new Vector3(20f, 0, -48f));
        Part("HatPom", PrimitiveType.Sphere, head, new Vector3(0.34f, 0.56f, -0.16f), new Vector3(0.18f, 0.18f, 0.18f), m["Cream"]);

        // Arms
        Transform armL = Pivot("ArmLPivot", body, new Vector3(-0.46f, 0.72f, 0));
        Part("UpperArmL", PrimitiveType.Capsule, armL, new Vector3(-0.10f, -0.18f, 0), new Vector3(0.24f, 0.25f, 0.24f), m["Red"], new Vector3(0, 0, -18f));
        Part("CuffL", PrimitiveType.Cylinder, armL, new Vector3(-0.16f, -0.36f, 0), new Vector3(0.25f, 0.05f, 0.25f), m["Cream"], new Vector3(0, 0, -18f));
        Part("MittenL", PrimitiveType.Sphere, armL, new Vector3(-0.19f, -0.46f, 0.02f), new Vector3(0.21f, 0.23f, 0.19f), m["Green"]);

        Transform armR = Pivot("ArmRPivot", body, new Vector3(0.46f, 0.72f, 0));
        Part("UpperArmR", PrimitiveType.Capsule, armR, new Vector3(0.10f, -0.18f, 0), new Vector3(0.24f, 0.25f, 0.24f), m["Red"], new Vector3(0, 0, 18f));
        Part("CuffR", PrimitiveType.Cylinder, armR, new Vector3(0.16f, -0.36f, 0), new Vector3(0.25f, 0.05f, 0.25f), m["Cream"], new Vector3(0, 0, 18f));
        Part("MittenR", PrimitiveType.Sphere, armR, new Vector3(0.19f, -0.46f, 0.02f), new Vector3(0.21f, 0.23f, 0.19f), m["Green"]);

        // Legs
        Transform legL = Pivot("LegLPivot", root.transform, new Vector3(-0.20f, 0.46f, 0));
        Part("LegL", PrimitiveType.Capsule, legL, new Vector3(0, -0.18f, 0), new Vector3(0.26f, 0.22f, 0.26f), m["Red"]);
        Part("BootL", PrimitiveType.Capsule, legL, new Vector3(0, -0.38f, 0.06f), new Vector3(0.26f, 0.18f, 0.26f), m["Charcoal"], new Vector3(90f, 0, 0));

        Transform legR = Pivot("LegRPivot", root.transform, new Vector3(0.20f, 0.46f, 0));
        Part("LegR", PrimitiveType.Capsule, legR, new Vector3(0, -0.18f, 0), new Vector3(0.26f, 0.22f, 0.26f), m["Red"]);
        Part("BootR", PrimitiveType.Capsule, legR, new Vector3(0, -0.38f, 0.06f), new Vector3(0.26f, 0.18f, 0.26f), m["Charcoal"], new Vector3(90f, 0, 0));

        SavePrefab(root, CharsDir + "/santa_clay.prefab");
    }

    private static void BuildElfPrefab(Dictionary<string, Material> m, GameObject giftPrefab)
    {
        GameObject root = new GameObject("elf_clay");
        Transform body = Pivot("BodyPivot", root.transform, new Vector3(0, 0.36f, 0));

        Part("Tunic", PrimitiveType.Sphere, body, new Vector3(0, 0.28f, 0), new Vector3(0.56f, 0.64f, 0.52f), m["Green"]);
        Part("TunicHem", PrimitiveType.Cylinder, body, new Vector3(0, 0.06f, 0), new Vector3(0.58f, 0.10f, 0.54f), m["Green"]);
        Part("Collar", PrimitiveType.Cylinder, body, new Vector3(0, 0.54f, 0), new Vector3(0.50f, 0.04f, 0.48f), m["Red"]);
        Part("Belt", PrimitiveType.Cylinder, body, new Vector3(0, 0.22f, 0), new Vector3(0.60f, 0.05f, 0.56f), m["Wood"]);
        Part("Buckle", PrimitiveType.Cube, body, new Vector3(0, 0.22f, 0.28f), new Vector3(0.14f, 0.12f, 0.05f), m["Brass"]);

        Transform head = Pivot("HeadPivot", body, new Vector3(0, 0.58f, 0));
        Part("Head", PrimitiveType.Sphere, head, new Vector3(0, 0.21f, 0), new Vector3(0.48f, 0.46f, 0.46f), m["Skin"]);
        Part("Nose", PrimitiveType.Sphere, head, new Vector3(0, 0.20f, 0.24f), new Vector3(0.11f, 0.10f, 0.11f), m["Rosy"]);
        Part("CheekL", PrimitiveType.Sphere, head, new Vector3(-0.14f, 0.16f, 0.19f), new Vector3(0.10f, 0.08f, 0.07f), m["Rosy"]);
        Part("CheekR", PrimitiveType.Sphere, head, new Vector3(0.14f, 0.16f, 0.19f), new Vector3(0.10f, 0.08f, 0.07f), m["Rosy"]);
        Part("EyeL", PrimitiveType.Sphere, head, new Vector3(-0.10f, 0.25f, 0.21f), new Vector3(0.07f, 0.08f, 0.06f), m["EyeBead"]);
        Part("EyeR", PrimitiveType.Sphere, head, new Vector3(0.10f, 0.25f, 0.21f), new Vector3(0.07f, 0.08f, 0.06f), m["EyeBead"]);
        Part("Smile", PrimitiveType.Capsule, head, new Vector3(0, 0.12f, 0.21f), new Vector3(0.05f, 0.08f, 0.05f), m["Rosy"], new Vector3(0, 0, 90f));
        Part("EarL", PrimitiveType.Capsule, head, new Vector3(-0.26f, 0.22f, 0), new Vector3(0.09f, 0.11f, 0.07f), m["Skin"], new Vector3(0, 0, 62f));
        Part("EarR", PrimitiveType.Capsule, head, new Vector3(0.26f, 0.22f, 0), new Vector3(0.09f, 0.11f, 0.07f), m["Skin"], new Vector3(0, 0, -62f));

        // Elf Hat
        Part("HatBrim", PrimitiveType.Cylinder, head, new Vector3(0, 0.38f, 0), new Vector3(0.50f, 0.05f, 0.48f), m["Red"], new Vector3(-8f, 0, 0));
        Part("HatCone1", PrimitiveType.Capsule, head, new Vector3(0, 0.52f, -0.04f), new Vector3(0.36f, 0.22f, 0.36f), m["Green"], new Vector3(-18f, 0, 0));
        Part("HatCone2", PrimitiveType.Capsule, head, new Vector3(0, 0.68f, -0.14f), new Vector3(0.20f, 0.18f, 0.20f), m["Green"], new Vector3(-38f, 0, 0));
        Part("HatBell", PrimitiveType.Sphere, head, new Vector3(0, 0.76f, -0.25f), new Vector3(0.13f, 0.13f, 0.13f), m["Brass"]);

        // Arms
        Transform armL = Pivot("ArmLPivot", body, new Vector3(-0.30f, 0.48f, 0));
        Part("ArmL", PrimitiveType.Capsule, armL, new Vector3(-0.07f, -0.14f, 0), new Vector3(0.16f, 0.19f, 0.16f), m["Green"], new Vector3(0, 0, -16f));
        Part("MittenL", PrimitiveType.Sphere, armL, new Vector3(-0.12f, -0.30f, 0.02f), new Vector3(0.15f, 0.16f, 0.14f), m["Red"]);

        Transform armR = Pivot("ArmRPivot", body, new Vector3(0.30f, 0.48f, 0));
        Part("ArmR", PrimitiveType.Capsule, armR, new Vector3(0.07f, -0.14f, 0), new Vector3(0.16f, 0.19f, 0.16f), m["Green"], new Vector3(0, 0, 16f));
        Part("MittenR", PrimitiveType.Sphere, armR, new Vector3(0.12f, -0.30f, 0.02f), new Vector3(0.15f, 0.16f, 0.14f), m["Red"]);

        // Held gift anchor in front of chest
        Transform giftHold = Pivot("GiftHold", body, new Vector3(0, 0.16f, 0.40f));
        if (giftPrefab != null)
        {
            GameObject g = (GameObject)PrefabUtility.InstantiatePrefab(giftPrefab);
            g.name = "HeldHeroGift";
            g.transform.SetParent(giftHold, false);
            g.transform.localScale = Vector3.one * 0.82f;
        }

        // Legs
        Transform legL = Pivot("LegLPivot", root.transform, new Vector3(-0.13f, 0.34f, 0));
        Part("LegL", PrimitiveType.Capsule, legL, new Vector3(0, -0.13f, 0), new Vector3(0.16f, 0.17f, 0.16f), m["Red"]);
        Part("BootL", PrimitiveType.Capsule, legL, new Vector3(0, -0.28f, 0.06f), new Vector3(0.17f, 0.15f, 0.17f), m["Wood"], new Vector3(90f, 0, 0));
        Part("CurlL", PrimitiveType.Sphere, legL, new Vector3(0, -0.24f, 0.19f), new Vector3(0.10f, 0.10f, 0.10f), m["Brass"]);

        Transform legR = Pivot("LegRPivot", root.transform, new Vector3(0.13f, 0.34f, 0));
        Part("LegR", PrimitiveType.Capsule, legR, new Vector3(0, -0.13f, 0), new Vector3(0.16f, 0.17f, 0.16f), m["Cream"]);
        Part("BootR", PrimitiveType.Capsule, legR, new Vector3(0, -0.28f, 0.06f), new Vector3(0.17f, 0.15f, 0.17f), m["Wood"], new Vector3(90f, 0, 0));
        Part("CurlR", PrimitiveType.Sphere, legR, new Vector3(0, -0.24f, 0.19f), new Vector3(0.10f, 0.10f, 0.10f), m["Brass"]);

        SavePrefab(root, CharsDir + "/elf_clay.prefab");
    }

    private static void BuildReindeerPrefab(Dictionary<string, Material> m)
    {
        GameObject root = new GameObject("reindeer_clay");
        Transform body = Pivot("BodyPivot", root.transform, new Vector3(0, 0.68f, 0));

        // Sculpted barrel torso facing +Z
        Part("Torso", PrimitiveType.Capsule, body, new Vector3(0, 0, 0), new Vector3(0.56f, 0.54f, 0.56f), m["Brown"], new Vector3(90f, 0, 0));
        Part("Chest", PrimitiveType.Sphere, body, new Vector3(0, 0.06f, 0.32f), new Vector3(0.58f, 0.58f, 0.54f), m["Tan"]);
        Part("Collar", PrimitiveType.Cylinder, body, new Vector3(0, 0.18f, 0.38f), new Vector3(0.46f, 0.05f, 0.46f), m["Red"], new Vector3(38f, 0, 0));
        Part("Bell1", PrimitiveType.Sphere, body, new Vector3(0, 0.06f, 0.59f), new Vector3(0.12f, 0.12f, 0.12f), m["Brass"]);
        Part("Bell2", PrimitiveType.Sphere, body, new Vector3(-0.16f, 0.10f, 0.54f), new Vector3(0.09f, 0.09f, 0.09f), m["Brass"]);
        Part("Bell3", PrimitiveType.Sphere, body, new Vector3(0.16f, 0.10f, 0.54f), new Vector3(0.09f, 0.09f, 0.09f), m["Brass"]);

        Transform tail = Pivot("TailPivot", body, new Vector3(0, 0.16f, -0.50f));
        Part("Tail", PrimitiveType.Sphere, tail, new Vector3(0, 0.08f, -0.06f), new Vector3(0.18f, 0.24f, 0.18f), m["Cream"], new Vector3(-28f, 0, 0));

        // Neck + Head
        Transform head = Pivot("HeadPivot", body, new Vector3(0, 0.28f, 0.42f));
        Part("Neck", PrimitiveType.Capsule, head, new Vector3(0, 0.14f, 0.04f), new Vector3(0.30f, 0.22f, 0.30f), m["Brown"], new Vector3(18f, 0, 0));
        Part("Skull", PrimitiveType.Sphere, head, new Vector3(0, 0.34f, 0.12f), new Vector3(0.42f, 0.40f, 0.44f), m["Brown"]);
        Part("Snout", PrimitiveType.Capsule, head, new Vector3(0, 0.28f, 0.32f), new Vector3(0.26f, 0.20f, 0.26f), m["Tan"], new Vector3(95f, 0, 0));
        Part("RedNose", PrimitiveType.Sphere, head, new Vector3(0, 0.31f, 0.49f), new Vector3(0.16f, 0.15f, 0.16f), m["NoseGlow"]);
        GameObject noseLightGo = new GameObject("NoseLight");
        noseLightGo.transform.SetParent(head, false);
        noseLightGo.transform.localPosition = new Vector3(0, 0.31f, 0.58f);
        Light noseLight = noseLightGo.AddComponent<Light>();
        noseLight.type = LightType.Point;
        noseLight.color = new Color(1.0f, 0.24f, 0.16f);
        noseLight.intensity = 2.8f;
        noseLight.range = 4.8f;
        noseLight.shadows = LightShadows.None;
        Part("EyeL", PrimitiveType.Sphere, head, new Vector3(-0.15f, 0.38f, 0.26f), new Vector3(0.08f, 0.09f, 0.07f), m["EyeBead"]);
        Part("EyeR", PrimitiveType.Sphere, head, new Vector3(0.15f, 0.38f, 0.26f), new Vector3(0.08f, 0.09f, 0.07f), m["EyeBead"]);
        Part("EarL", PrimitiveType.Capsule, head, new Vector3(-0.24f, 0.44f, 0.06f), new Vector3(0.10f, 0.14f, 0.07f), m["Brown"], new Vector3(0, 0, 56f));
        Part("EarR", PrimitiveType.Capsule, head, new Vector3(0.24f, 0.44f, 0.06f), new Vector3(0.10f, 0.14f, 0.07f), m["Brown"], new Vector3(0, 0, -56f));

        // Sculpted Antlers
        Part("AntlerMainL", PrimitiveType.Capsule, head, new Vector3(-0.15f, 0.64f, 0.04f), new Vector3(0.07f, 0.22f, 0.07f), m["Tan"], new Vector3(-10f, 0, 22f));
        Part("AntlerBranchL1", PrimitiveType.Capsule, head, new Vector3(-0.24f, 0.70f, 0.10f), new Vector3(0.06f, 0.12f, 0.06f), m["Tan"], new Vector3(24f, 0, 58f));
        Part("AntlerBranchL2", PrimitiveType.Capsule, head, new Vector3(-0.12f, 0.76f, 0.08f), new Vector3(0.05f, 0.10f, 0.05f), m["Tan"], new Vector3(18f, 0, -16f));
        Part("AntlerMainR", PrimitiveType.Capsule, head, new Vector3(0.15f, 0.64f, 0.04f), new Vector3(0.07f, 0.22f, 0.07f), m["Tan"], new Vector3(-10f, 0, -22f));
        Part("AntlerBranchR1", PrimitiveType.Capsule, head, new Vector3(0.24f, 0.70f, 0.10f), new Vector3(0.06f, 0.12f, 0.06f), m["Tan"], new Vector3(24f, 0, -58f));
        Part("AntlerBranchR2", PrimitiveType.Capsule, head, new Vector3(0.12f, 0.76f, 0.08f), new Vector3(0.05f, 0.10f, 0.05f), m["Tan"], new Vector3(18f, 0, 16f));

        // 4 Articulated Legs
        (string n, Vector3 p)[] legSpecs =
        {
            ("LegFLPivot", new Vector3(-0.17f, 0.56f, 0.30f)),
            ("LegFRPivot", new Vector3(0.17f, 0.56f, 0.30f)),
            ("LegBLPivot", new Vector3(-0.17f, 0.56f, -0.32f)),
            ("LegBRPivot", new Vector3(0.17f, 0.56f, -0.32f)),
        };
        foreach (var ls in legSpecs)
        {
            Transform lp = Pivot(ls.n, root.transform, ls.p);
            Part("Leg", PrimitiveType.Capsule, lp, new Vector3(0, -0.24f, 0), new Vector3(0.15f, 0.26f, 0.15f), m["Brown"]);
            Part("Hoof", PrimitiveType.Cylinder, lp, new Vector3(0, -0.50f, 0.01f), new Vector3(0.16f, 0.06f, 0.17f), m["Charcoal"]);
        }

        SavePrefab(root, CharsDir + "/reindeer_clay.prefab");
    }

    private static GameObject BuildSleighPrefab(Dictionary<string, Material> m)
    {
        GameObject root = new GameObject("sleigh");
        Transform body = Pivot("SleighBody", root.transform, Vector3.zero);

        // Runners
        foreach (float sx in new[] { -0.62f, 0.62f })
        {
            string s = sx < 0 ? "L" : "R";
            Part("Runner" + s, PrimitiveType.Cube, body, new Vector3(sx, 0.06f, 0.0f), new Vector3(0.08f, 0.07f, 2.30f), m["Brass"]);
            Part("RunnerCurl" + s, PrimitiveType.Cylinder, body, new Vector3(sx, 0.32f, 1.18f), new Vector3(0.08f, 0.30f, 0.08f), m["Brass"], new Vector3(-38f, 0, 0));
            Part("RunnerTip" + s, PrimitiveType.Sphere, body, new Vector3(sx, 0.56f, 1.35f), new Vector3(0.15f, 0.15f, 0.15f), m["Brass"]);
            Part("StrutF" + s, PrimitiveType.Cylinder, body, new Vector3(sx, 0.22f, 0.58f), new Vector3(0.07f, 0.16f, 0.07f), m["Brass"]);
            Part("StrutB" + s, PrimitiveType.Cylinder, body, new Vector3(sx, 0.22f, -0.62f), new Vector3(0.07f, 0.16f, 0.07f), m["Brass"]);
        }

        // Sleigh Tub
        Part("Floor", PrimitiveType.Cube, body, new Vector3(0, 0.36f, -0.05f), new Vector3(1.30f, 0.10f, 1.95f), m["Wood"]);
        Part("SideL", PrimitiveType.Cube, body, new Vector3(-0.63f, 0.66f, -0.05f), new Vector3(0.10f, 0.56f, 1.90f), m["Red"]);
        Part("SideR", PrimitiveType.Cube, body, new Vector3(0.63f, 0.66f, -0.05f), new Vector3(0.10f, 0.56f, 1.90f), m["Red"]);
        Part("TrimL", PrimitiveType.Cube, body, new Vector3(-0.64f, 0.95f, -0.05f), new Vector3(0.12f, 0.06f, 1.94f), m["Brass"]);
        Part("TrimR", PrimitiveType.Cube, body, new Vector3(0.64f, 0.95f, -0.05f), new Vector3(0.12f, 0.06f, 1.94f), m["Brass"]);
        Part("BackRest", PrimitiveType.Cube, body, new Vector3(0, 0.82f, -0.98f), new Vector3(1.34f, 0.86f, 0.14f), m["Red"], new Vector3(-10f, 0, 0));
        Part("FrontHood", PrimitiveType.Cylinder, body, new Vector3(0, 0.66f, 0.88f), new Vector3(0.56f, 0.64f, 0.45f), m["Red"], new Vector3(0, 0, 90f));
        Part("Bench", PrimitiveType.Cube, body, new Vector3(0, 0.60f, 0.12f), new Vector3(1.18f, 0.10f, 0.48f), m["Wood"]);

        // Toy Sack & Colorful Presents in back of sleigh
        Part("ToySack", PrimitiveType.Sphere, body, new Vector3(-0.14f, 0.86f, -0.52f), new Vector3(0.88f, 0.84f, 0.78f), m["Tan"]);
        Part("GiftCyan", PrimitiveType.Cube, body, new Vector3(0.32f, 0.74f, -0.44f), new Vector3(0.38f, 0.38f, 0.38f), m["Cyan"], new Vector3(6f, 18f, -5f));
        Part("GiftCyanRib", PrimitiveType.Cube, body, new Vector3(0.32f, 0.74f, -0.44f), new Vector3(0.40f, 0.40f, 0.08f), m["Cream"], new Vector3(6f, 18f, -5f));
        Part("GiftBerry", PrimitiveType.Cube, body, new Vector3(0.20f, 1.06f, -0.60f), new Vector3(0.32f, 0.32f, 0.32f), m["Berry"], new Vector3(-8f, -15f, 8f));
        Part("GiftGreen", PrimitiveType.Cube, body, new Vector3(-0.34f, 1.18f, -0.56f), new Vector3(0.30f, 0.30f, 0.30f), m["Green"], new Vector3(10f, 24f, 6f));

        // Hitch poles connecting sleigh to reindeer
        Part("HitchPoleL", PrimitiveType.Cylinder, body, new Vector3(-0.34f, 0.48f, 1.48f), new Vector3(0.05f, 0.58f, 0.05f), m["Wood"], new Vector3(86f, 0, 0));
        Part("HitchPoleR", PrimitiveType.Cylinder, body, new Vector3(0.34f, 0.48f, 1.48f), new Vector3(0.05f, 0.58f, 0.05f), m["Wood"], new Vector3(86f, 0, 0));
        Part("CrossBar", PrimitiveType.Cylinder, body, new Vector3(0f, 0.52f, 2.02f), new Vector3(0.05f, 0.38f, 0.05f), m["Brass"], new Vector3(0, 0, 90f));

        // Slot where the final Hero Gift lands!
        Pivot("HeroGiftSlot", body, new Vector3(0.05f, 1.14f, -0.34f));
        Pivot("SantaSeatSlot", body, new Vector3(0.0f, 0.42f, 0.18f));

        return SavePrefab(root, SetsDir + "/sleigh.prefab");
    }

    private static void BuildCottage(Transform parent, string name, Vector3 pos, float rotY, Vector3 size, Material wallMat, Material roofMat, Dictionary<string, Material> m)
    {
        Transform c = Pivot(name, parent, pos, new Vector3(0, rotY, 0));
        Part("Walls", PrimitiveType.Cube, c, new Vector3(0, size.y * 0.5f, 0), size, wallMat);
        // Timber beams
        Part("BeamL", PrimitiveType.Cube, c, new Vector3(-size.x * 0.49f, size.y * 0.5f, size.z * 0.49f), new Vector3(0.16f, size.y, 0.16f), m["Wood"]);
        Part("BeamR", PrimitiveType.Cube, c, new Vector3(size.x * 0.49f, size.y * 0.5f, size.z * 0.49f), new Vector3(0.16f, size.y, 0.16f), m["Wood"]);
        // Pitched snow-covered clay roof (two angled slabs)
        float rw = size.x * 0.72f;
        Part("RoofL", PrimitiveType.Cube, c, new Vector3(-size.x * 0.27f, size.y + 0.55f, 0), new Vector3(rw, 0.18f, size.z + 0.5f), roofMat, new Vector3(0, 0, 32f));
        Part("RoofR", PrimitiveType.Cube, c, new Vector3(size.x * 0.27f, size.y + 0.55f, 0), new Vector3(rw, 0.18f, size.z + 0.5f), roofMat, new Vector3(0, 0, -32f));
        Part("RoofSnowL", PrimitiveType.Cube, c, new Vector3(-size.x * 0.27f, size.y + 0.65f, 0), new Vector3(rw + 0.08f, 0.14f, size.z + 0.58f), m["Snow"], new Vector3(0, 0, 32f));
        Part("RoofSnowR", PrimitiveType.Cube, c, new Vector3(size.x * 0.27f, size.y + 0.65f, 0), new Vector3(rw + 0.08f, 0.14f, size.z + 0.58f), m["Snow"], new Vector3(0, 0, -32f));
        // Chimney + clay smoke puffs
        Part("Chimney", PrimitiveType.Cube, c, new Vector3(size.x * 0.28f, size.y + 1.05f, -0.2f), new Vector3(0.48f, 1.0f, 0.48f), m["Brick"]);
        Part("Smoke1", PrimitiveType.Sphere, c, new Vector3(size.x * 0.30f, size.y + 1.72f, -0.2f), new Vector3(0.36f, 0.32f, 0.36f), m["Cream"]);
        Part("Smoke2", PrimitiveType.Sphere, c, new Vector3(size.x * 0.42f, size.y + 2.08f, -0.15f), new Vector3(0.48f, 0.40f, 0.46f), m["Cream"]);
        // Door + Wreath
        float fz = size.z * 0.5f + 0.03f;
        Part("Door", PrimitiveType.Cube, c, new Vector3(0, 0.72f, fz), new Vector3(0.76f, 1.42f, 0.10f), m["Wood"]);
        Part("Wreath", PrimitiveType.Cylinder, c, new Vector3(0, 1.02f, fz + 0.06f), new Vector3(0.38f, 0.05f, 0.38f), m["Green"], new Vector3(90f, 0, 0));
        Part("WreathBow", PrimitiveType.Sphere, c, new Vector3(0, 1.18f, fz + 0.09f), new Vector3(0.14f, 0.10f, 0.10f), m["Red"]);
        // Glowing Warm Windows
        foreach (float wx in new[] { -size.x * 0.30f, size.x * 0.30f })
        {
            Part("WinFrame", PrimitiveType.Cube, c, new Vector3(wx, 1.25f, fz), new Vector3(0.68f, 0.68f, 0.08f), m["Wood"]);
            Part("WinGlow", PrimitiveType.Cube, c, new Vector3(wx, 1.25f, fz + 0.03f), new Vector3(0.54f, 0.54f, 0.05f), m["WarmGlow"]);
            Part("WinSillSnow", PrimitiveType.Cube, c, new Vector3(wx, 0.89f, fz + 0.08f), new Vector3(0.74f, 0.11f, 0.18f), m["Snow"]);
        }
    }

    private static void BuildPineTree(Transform parent, string name, Vector3 pos, float scale, bool heroTree, Dictionary<string, Material> m)
    {
        Transform t = Pivot(name, parent, pos);
        t.localScale = Vector3.one * scale;
        Part("Trunk", PrimitiveType.Cylinder, t, new Vector3(0, 0.45f, 0), new Vector3(0.42f, 0.45f, 0.42f), m["Wood"]);
        float[] radii = { 1.85f, 1.50f, 1.15f, 0.80f, 0.46f };
        float[] heights = { 0.95f, 1.65f, 2.30f, 2.90f, 3.42f };
        for (int i = 0; i < radii.Length; i++)
        {
            Part($"Tier{i}", PrimitiveType.Sphere, t, new Vector3(0, heights[i], 0), new Vector3(radii[i], 0.85f, radii[i]), m["Pine"]);
            Part($"Snow{i}", PrimitiveType.Sphere, t, new Vector3(0, heights[i] + 0.14f, 0), new Vector3(radii[i] * 0.88f, 0.42f, radii[i] * 0.88f), m["Snow"]);
        }
        if (heroTree)
        {
            Material[] ornMats = { m["Red"], m["Brass"], m["Cyan"], m["Berry"] };
            Transform lightsRoot = Pivot("HeroTreeLights", t, Vector3.zero);
            for (int ring = 0; ring < 4; ring++)
            {
                int count = 7 - ring;
                float r = radii[ring] * 0.48f;
                float y = heights[ring] - 0.05f;
                for (int k = 0; k < count; k++)
                {
                    float ang = (k / (float)count) * Mathf.PI * 2f + ring * 0.5f;
                    Vector3 op = new Vector3(Mathf.Cos(ang) * r, y, Mathf.Sin(ang) * r);
                    Part($"Orn_{ring}_{k}", PrimitiveType.Sphere, t, op, Vector3.one * 0.18f, ornMats[(ring + k) % ornMats.Length]);
                    Part($"Bulb_{ring}_{k}", PrimitiveType.Sphere, lightsRoot, op + new Vector3(0.08f, 0.12f, 0.06f), Vector3.one * 0.12f, m["WarmGlow"]);
                }
            }
            Part("TopStarA", PrimitiveType.Cube, t, new Vector3(0, 3.98f, 0), new Vector3(0.42f, 0.42f, 0.14f), m["StarGlow"]);
            Part("TopStarB", PrimitiveType.Cube, t, new Vector3(0, 3.98f, 0), new Vector3(0.42f, 0.42f, 0.14f), m["StarGlow"], new Vector3(0, 0, 45f));
        }
    }

    private static void BuildStreetLamp(Transform parent, string name, Vector3 pos, Dictionary<string, Material> m)
    {
        Transform l = Pivot(name, parent, pos);
        Part("Base", PrimitiveType.Cylinder, l, new Vector3(0, 0.15f, 0), new Vector3(0.36f, 0.15f, 0.36f), m["Charcoal"]);
        Part("Post", PrimitiveType.Cylinder, l, new Vector3(0, 1.35f, 0), new Vector3(0.13f, 1.20f, 0.13f), m["Charcoal"]);
        Part("LanternGlass", PrimitiveType.Sphere, l, new Vector3(0, 2.66f, 0), new Vector3(0.38f, 0.44f, 0.38f), m["WarmGlow"]);
        Part("LanternCap", PrimitiveType.Cylinder, l, new Vector3(0, 2.92f, 0), new Vector3(0.46f, 0.07f, 0.46f), m["Charcoal"]);
        Part("SnowCap", PrimitiveType.Sphere, l, new Vector3(0, 2.98f, 0), new Vector3(0.40f, 0.14f, 0.40f), m["Snow"]);

        GameObject plGo = new GameObject("LampLight");
        plGo.transform.SetParent(l, false);
        plGo.transform.localPosition = new Vector3(0, 2.55f, 0);
        Light pl = plGo.AddComponent<Light>();
        pl.type = LightType.Point;
        pl.color = new Color(1.0f, 0.78f, 0.42f);
        pl.intensity = 3.2f;
        pl.range = 8.5f;
        pl.shadows = LightShadows.None;
    }

    private static GameObject BuildVillageSquarePrefab(Dictionary<string, Material> m)
    {
        GameObject root = new GameObject("village_square");

        // Snow-blanketed clay ground + rolling drifts
        Part("SnowGround", PrimitiveType.Cylinder, root.transform, new Vector3(0, -0.25f, 2f), new Vector3(42f, 0.25f, 42f), m["Snow"]);
        Part("DriftBackL", PrimitiveType.Sphere, root.transform, new Vector3(-9f, 0.2f, 11f), new Vector3(14f, 2.2f, 8f), m["Snow"]);
        Part("DriftBackR", PrimitiveType.Sphere, root.transform, new Vector3(9f, 0.2f, 12f), new Vector3(15f, 2.4f, 8f), m["Snow"]);
        Part("DriftForeL", PrimitiveType.Sphere, root.transform, new Vector3(-6.2f, -0.15f, -2.6f), new Vector3(5.5f, 0.9f, 3.2f), m["Snow"]);

        // Cobblestone lane running left-to-right across the square
        for (int i = -12; i <= 16; i++)
        {
            float x = i * 0.68f;
            float z = 0.25f + Mathf.Sin(i * 0.22f) * 0.35f;
            Part($"CobbleA_{i}", PrimitiveType.Cylinder, root.transform, new Vector3(x, 0.01f, z - 0.42f), new Vector3(0.56f, 0.03f, 0.46f), m["Slate"], new Vector3(0, i * 23f, 0));
            Part($"CobbleB_{i}", PrimitiveType.Cylinder, root.transform, new Vector3(x + 0.30f, 0.01f, z + 0.38f), new Vector3(0.52f, 0.03f, 0.48f), m["Slate"], new Vector3(0, i * -19f, 0));
        }

        // Cozy background cottages
        BuildCottage(root.transform, "CottageBakery", new Vector3(-6.2f, 0, 7.6f), 18f, new Vector3(4.2f, 2.7f, 3.2f), m["Plaster"], m["Brick"], m);
        BuildCottage(root.transform, "CottageToyshop", new Vector3(6.4f, 0, 7.8f), -20f, new Vector3(4.4f, 2.9f, 3.2f), m["Red"], m["Wood"], m);
        BuildCottage(root.transform, "CottageInn", new Vector3(-1.8f, 0, 10.2f), 4f, new Vector3(3.8f, 3.2f, 3.0f), m["Tan"], m["Slate"], m);

        // Hero Christmas Tree + flanking pines
        BuildPineTree(root.transform, "HeroChristmasTree", new Vector3(1.6f, 0, 6.4f), 1.35f, true, m);
        BuildPineTree(root.transform, "PineL1", new Vector3(-9.6f, 0.2f, 6.0f), 1.10f, false, m);
        BuildPineTree(root.transform, "PineL2", new Vector3(-4.0f, 0.1f, 8.8f), 0.90f, false, m);
        BuildPineTree(root.transform, "PineR1", new Vector3(9.8f, 0.2f, 5.8f), 1.15f, false, m);
        BuildPineTree(root.transform, "PineR2", new Vector3(4.2f, 0.1f, 9.2f), 0.85f, false, m);

        // Vintage Streetlamps
        BuildStreetLamp(root.transform, "LampL", new Vector3(-3.8f, 0, 2.4f), m);
        BuildStreetLamp(root.transform, "LampR", new Vector3(4.4f, 0, 2.5f), m);
        BuildStreetLamp(root.transform, "LampBack", new Vector3(-0.6f, 0, 5.4f), m);

        // Cute Clay Snowman on left side of square
        Transform sm = Pivot("Snowman", root.transform, new Vector3(-3.3f, 0, 1.3f), new Vector3(0, 28f, 0));
        Part("SmBase", PrimitiveType.Sphere, sm, new Vector3(0, 0.36f, 0), new Vector3(0.78f, 0.72f, 0.78f), m["Snow"]);
        Part("SmMid", PrimitiveType.Sphere, sm, new Vector3(0, 0.88f, 0), new Vector3(0.56f, 0.52f, 0.56f), m["Snow"]);
        Part("SmHead", PrimitiveType.Sphere, sm, new Vector3(0, 1.28f, 0), new Vector3(0.40f, 0.38f, 0.40f), m["Snow"]);
        Part("SmScarf", PrimitiveType.Cylinder, sm, new Vector3(0, 1.10f, 0), new Vector3(0.44f, 0.05f, 0.44f), m["Red"]);
        Part("SmCarrot", PrimitiveType.Capsule, sm, new Vector3(0, 1.28f, 0.22f), new Vector3(0.07f, 0.11f, 0.07f), m["Brass"], new Vector3(90f, 0, 0));
        Part("SmHatBrim", PrimitiveType.Cylinder, sm, new Vector3(0, 1.46f, 0), new Vector3(0.46f, 0.03f, 0.46f), m["Charcoal"]);
        Part("SmHatTop", PrimitiveType.Cylinder, sm, new Vector3(0, 1.62f, 0), new Vector3(0.30f, 0.16f, 0.30f), m["Charcoal"]);

        // Distant snowy clay mountain range + glowing moon & clay stars for aerial departure shots
        Part("MtnL", PrimitiveType.Sphere, root.transform, new Vector3(-13f, 1.2f, 24f), new Vector3(16f, 9.5f, 9f), m["Snow"]);
        Part("MtnC", PrimitiveType.Sphere, root.transform, new Vector3(1.5f, 1.6f, 27f), new Vector3(19f, 11.5f, 10f), m["Snow"]);
        Part("MtnR", PrimitiveType.Sphere, root.transform, new Vector3(15f, 1.4f, 23f), new Vector3(17f, 10.2f, 9f), m["Snow"]);
        Part("FullMoon", PrimitiveType.Sphere, root.transform, new Vector3(8.5f, 11.2f, 29f), new Vector3(3.4f, 3.4f, 0.6f), m["WarmGlow"]);
        Transform stars = Pivot("NightStars", root.transform, Vector3.zero);
        for (int s = 0; s < 36; s++)
        {
            float sx = -18f + (s * 1.05f) + Mathf.Sin(s * 2.7f) * 0.6f;
            float sy = 5.8f + (s % 7) * 1.45f + Mathf.Cos(s * 1.9f) * 0.45f;
            float sz = 28f + (s % 3) * 1.5f;
            float rad = (s % 5 == 0) ? 0.22f : 0.13f;
            Part($"Star_{s}", PrimitiveType.Sphere, stars, new Vector3(sx, sy, sz), Vector3.one * rad, m["StarGlow"]);
        }

        return SavePrefab(root, SetsDir + "/village_square.prefab");
    }

    private static void AddClayPostVolume(string profilePath, bool warmInterior)
    {
        VolumeProfile profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(profilePath);
        if (profile == null)
        {
            profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, profilePath);
        }
        profile.components.Clear();

        Tonemapping tone = profile.Add<Tonemapping>(true);
        tone.mode.Override(TonemappingMode.Neutral);

        Bloom bloom = profile.Add<Bloom>(true);
        bloom.threshold.Override(1.02f);
        bloom.intensity.Override(warmInterior ? 0.55f : 0.48f);
        bloom.scatter.Override(0.66f);

        ColorAdjustments col = profile.Add<ColorAdjustments>(true);
        col.postExposure.Override(warmInterior ? 0.18f : 0.15f);
        col.contrast.Override(12f);
        col.saturation.Override(10f);

        Vignette vig = profile.Add<Vignette>(true);
        vig.intensity.Override(0.18f);
        vig.smoothness.Override(0.45f);

        EditorUtility.SetDirty(profile);

        GameObject volGo = new GameObject("ClayPostVolume");
        Volume vol = volGo.AddComponent<Volume>();
        vol.isGlobal = true;
        vol.priority = 10f;
        vol.sharedProfile = profile;
    }

    private static void SetupTwilightLighting()
    {
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.20f, 0.27f, 0.46f);
        RenderSettings.ambientEquatorColor = new Color(0.30f, 0.28f, 0.36f);
        RenderSettings.ambientGroundColor = new Color(0.18f, 0.16f, 0.22f);
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogColor = new Color(0.09f, 0.13f, 0.24f);
        RenderSettings.fogDensity = 0.016f;

        // Warm Key Light (moon + warm village lantern rake for clay normal bump visibility)
        GameObject keyGo = new GameObject("ClayKeyLight");
        Light key = keyGo.AddComponent<Light>();
        key.type = LightType.Directional;
        key.color = new Color(1.0f, 0.89f, 0.74f);
        key.intensity = 1.55f;
        key.shadows = LightShadows.Soft;
        key.shadowStrength = 0.72f;
        keyGo.transform.eulerAngles = new Vector3(36f, -34f, 0f);

        // Cool Winter Rim/Fill Light
        GameObject rimGo = new GameObject("ClayRimLight");
        Light rim = rimGo.AddComponent<Light>();
        rim.type = LightType.Directional;
        rim.color = new Color(0.44f, 0.60f, 0.95f);
        rim.intensity = 0.65f;
        rim.shadows = LightShadows.None;
        rimGo.transform.eulerAngles = new Vector3(24f, 148f, 0f);
    }

    private static Camera MakeShotCamera(string name, Vector3 pos, Vector3 lookAt, float fov)
    {
        GameObject go = new GameObject(name);
        Camera cam = go.AddComponent<Camera>();
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.07f, 0.10f, 0.20f, 1f);
        cam.fieldOfView = fov;
        cam.nearClipPlane = 0.15f;
        cam.farClipPlane = 120f;
        cam.allowHDR = true;
        cam.allowMSAA = true;
        go.transform.position = pos;
        go.transform.LookAt(lookAt);

        var camData = go.GetComponent<UniversalAdditionalCameraData>() ?? go.AddComponent<UniversalAdditionalCameraData>();
        camData.antialiasing = AntialiasingMode.FastApproximateAntialiasing;
        camData.renderPostProcessing = true;
        return cam;
    }

    private static void BuildVillageSquareScene(Dictionary<string, Material> m, GameObject squarePrefab, GameObject sleighPrefab)
    {
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        SetupTwilightLighting();
        AddClayPostVolume(StylesDir + "/ClayExteriorVolume.asset", false);

        GameObject env = (GameObject)PrefabUtility.InstantiatePrefab(squarePrefab, scene);
        env.name = "village_square";

        GameObject sleigh = (GameObject)PrefabUtility.InstantiatePrefab(sleighPrefab, scene);
        sleigh.name = "sleigh_prop";
        sleigh.transform.position = new Vector3(0.85f, 0.03f, 0.15f);
        sleigh.transform.eulerAngles = new Vector3(0f, 78f, 0f); // Facing right (+X) toward departure lane!

        // Tree warm spotlight / point light
        GameObject treeLightGo = new GameObject("HeroTreeGlowLight");
        treeLightGo.transform.position = new Vector3(1.6f, 2.8f, 5.2f);
        Light tl = treeLightGo.AddComponent<Light>();
        tl.type = LightType.Point;
        tl.color = new Color(1.0f, 0.84f, 0.42f);
        tl.intensity = 4.5f;
        tl.range = 10f;

        // Locked Shot Cameras
        Camera master = MakeShotCamera("master_cam", new Vector3(-0.3f, 2.05f, -5.6f), new Vector3(0.3f, 1.25f, 1.2f), 38f);
        master.tag = "MainCamera";
        MakeShotCamera("closeup_cam", new Vector3(0.2f, 1.65f, -3.5f), new Vector3(1.1f, 1.05f, 0.15f), 34f);
        MakeShotCamera("tracking_cam", new Vector3(1.0f, 2.15f, -5.8f), new Vector3(1.8f, 1.20f, 0.4f), 40f);
        MakeShotCamera("wide_cam", new Vector3(0.0f, 2.75f, -7.8f), new Vector3(0.4f, 1.45f, 2.4f), 42f);

        EditorSceneManager.SaveScene(scene, SetsDir + "/village_square.unity");
    }

    private static void BuildWorkshopInteriorScene(Dictionary<string, Material> m)
    {
        Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.46f, 0.34f, 0.26f);
        RenderSettings.ambientEquatorColor = new Color(0.38f, 0.28f, 0.22f);
        RenderSettings.ambientGroundColor = new Color(0.24f, 0.18f, 0.14f);
        RenderSettings.fog = false;
        AddClayPostVolume(StylesDir + "/ClayInteriorVolume.asset", true);

        // Cozy wooden workshop room
        Transform room = new GameObject("workshop_interior").transform;
        Part("Floor", PrimitiveType.Cube, room, new Vector3(0, -0.1f, 0), new Vector3(16f, 0.2f, 14f), m["Wood"]);
        Part("Rug", PrimitiveType.Cylinder, room, new Vector3(-0.2f, 0.01f, 0.4f), new Vector3(4.8f, 0.02f, 3.6f), m["Red"]);
        Part("RugBorder", PrimitiveType.Cylinder, room, new Vector3(-0.2f, 0.005f, 0.4f), new Vector3(5.1f, 0.015f, 3.9f), m["Brass"]);
        Part("BackWall", PrimitiveType.Cube, room, new Vector3(0, 2.5f, 4.8f), new Vector3(16f, 5.2f, 0.3f), m["Plaster"]);
        Part("Wainscot", PrimitiveType.Cube, room, new Vector3(0, 0.65f, 4.64f), new Vector3(15.8f, 1.3f, 0.08f), m["Wood"]);
        Part("SideWallL", PrimitiveType.Cube, room, new Vector3(-6.5f, 2.5f, 0), new Vector3(0.3f, 5.2f, 14f), m["Plaster"]);
        Part("SideWallR", PrimitiveType.Cube, room, new Vector3(6.5f, 2.5f, 0), new Vector3(0.3f, 5.2f, 14f), m["Plaster"]);

        // Frosted Night Window on back wall
        Part("WinFrameBig", PrimitiveType.Cube, room, new Vector3(-2.6f, 2.35f, 4.63f), new Vector3(1.9f, 1.7f, 0.12f), m["Wood"]);
        Part("WinNightPane", PrimitiveType.Cube, room, new Vector3(-2.6f, 2.35f, 4.60f), new Vector3(1.65f, 1.45f, 0.06f), m["Cyan"]);
        Part("WinMullionV", PrimitiveType.Cube, room, new Vector3(-2.6f, 2.35f, 4.57f), new Vector3(0.08f, 1.5f, 0.08f), m["Wood"]);
        Part("WinMullionH", PrimitiveType.Cube, room, new Vector3(-2.6f, 2.35f, 4.57f), new Vector3(1.7f, 0.08f, 0.08f), m["Wood"]);

        // Toy shelf + colorful wrapped gifts
        Part("ToyShelf", PrimitiveType.Cube, room, new Vector3(-2.6f, 1.25f, 4.35f), new Vector3(2.4f, 0.10f, 0.48f), m["Wood"]);
        Part("ShelfGiftA", PrimitiveType.Cube, room, new Vector3(-3.2f, 1.48f, 4.35f), new Vector3(0.36f, 0.36f, 0.34f), m["Berry"]);
        Part("ShelfGiftB", PrimitiveType.Cube, room, new Vector3(-2.5f, 1.46f, 4.35f), new Vector3(0.32f, 0.32f, 0.32f), m["Green"]);
        Part("ShelfBall", PrimitiveType.Sphere, room, new Vector3(-1.9f, 1.45f, 4.35f), new Vector3(0.30f, 0.30f, 0.30f), m["Brass"]);

        // Elf-height foreground/midground Workbench angled for 3/4 camera view + Hero BenchGift on top
        Part("WorkbenchTop", PrimitiveType.Cube, room, new Vector3(-0.82f, 0.74f, 0.35f), new Vector3(1.65f, 0.10f, 0.78f), m["Wood"], new Vector3(0, -14f, 0));
        Part("WorkbenchBase", PrimitiveType.Cube, room, new Vector3(-0.82f, 0.36f, 0.35f), new Vector3(1.42f, 0.70f, 0.62f), m["Tan"], new Vector3(0, -14f, 0));
        GameObject giftPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(SetsDir + "/gift_hero.prefab");
        if (giftPrefab != null)
        {
            GameObject bg = (GameObject)PrefabUtility.InstantiatePrefab(giftPrefab, scene);
            bg.name = "BenchGift";
            bg.transform.position = new Vector3(-0.74f, 0.79f, 0.32f);
            bg.transform.eulerAngles = new Vector3(0f, 22f, 0f);
            bg.transform.localScale = Vector3.one * 0.88f;
        }

        // Stone Hearth Fireplace + warm glowing fire
        Part("Fireplace", PrimitiveType.Cube, room, new Vector3(2.55f, 1.25f, 4.25f), new Vector3(2.35f, 2.5f, 0.9f), m["Brick"]);
        Part("Mantel", PrimitiveType.Cube, room, new Vector3(2.55f, 2.45f, 4.12f), new Vector3(2.65f, 0.18f, 1.08f), m["Wood"]);
        Part("FireHearth", PrimitiveType.Cube, room, new Vector3(2.55f, 0.55f, 3.85f), new Vector3(1.25f, 0.95f, 0.25f), m["Charcoal"]);
        Part("FireGlow", PrimitiveType.Sphere, room, new Vector3(2.55f, 0.52f, 3.78f), new Vector3(0.88f, 0.68f, 0.42f), m["WarmGlow"]);
        BuildPineTree(room, "WorkshopTree", new Vector3(0.35f, 0, 3.35f), 0.92f, true, m);

        GameObject keyGo = new GameObject("WorkshopKeyLight");
        Light key = keyGo.AddComponent<Light>();
        key.type = LightType.Directional;
        key.color = new Color(1.0f, 0.88f, 0.72f);
        key.intensity = 1.45f;
        key.shadows = LightShadows.Soft;
        keyGo.transform.eulerAngles = new Vector3(38f, -28f, 0f);

        GameObject fillGo = new GameObject("WorkshopFillLight");
        Light fill = fillGo.AddComponent<Light>();
        fill.type = LightType.Directional;
        fill.color = new Color(0.55f, 0.68f, 0.95f);
        fill.intensity = 0.45f;
        fill.shadows = LightShadows.None;
        fillGo.transform.eulerAngles = new Vector3(22f, 145f, 0f);

        GameObject firePt = new GameObject("FireLight");
        firePt.transform.position = new Vector3(2.55f, 1.15f, 3.25f);
        Light fl = firePt.AddComponent<Light>();
        fl.type = LightType.Point;
        fl.color = new Color(1.0f, 0.68f, 0.30f);
        fl.intensity = 4.2f;
        fl.range = 11f;

        Camera master = MakeShotCamera("master_cam", new Vector3(-0.15f, 1.65f, -3.85f), new Vector3(-0.15f, 0.98f, 0.65f), 38f);
        master.tag = "MainCamera";
        MakeShotCamera("closeup_cam", new Vector3(-0.25f, 1.48f, -2.85f), new Vector3(-0.72f, 0.95f, 0.55f), 35f);
        MakeShotCamera("wide_cam", new Vector3(0.10f, 2.15f, -5.4f), new Vector3(0.15f, 1.15f, 1.4f), 42f);

        EditorSceneManager.SaveScene(scene, SetsDir + "/workshop_interior.unity");
    }
}
