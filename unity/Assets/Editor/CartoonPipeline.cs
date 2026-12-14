using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace CartoonPipeline
{
    [Serializable]
    public class ShotArgs
    {
        public string shot_id;
        public string scene;
        public string[] characters;
        public string camera;
        public int start_frame;
        public int end_frame;
        public string action;
        public string output_dir;
        public int width = 1920;
        public int height = 1080;
        public int target_fps = 12;
        public int render_fps = 24;
    }

    public static class CartoonPipeline
    {
        private class CharRig
        {
            public GameObject go;
            public Transform root;
            public Transform body;
            public Vector3 bodyBasePos;
            public Transform head;
            public Transform armL;
            public Transform armR;
            public Transform legL;
            public Transform legR;
            public Transform legFL;
            public Transform legFR;
            public Transform legBL;
            public Transform legBR;
            public Transform tail;
            public Transform giftHold;
            public Vector3 giftHoldBasePos;
            public GameObject heldGift;
            public Light noseLight;

            public static CharRig Bind(GameObject instance)
            {
                if (instance == null) return null;
                var r = new CharRig { go = instance, root = instance.transform };
                r.body = FindDeep(r.root, "BodyPivot", "Torso", "Body", "spine_01", "Chest") ?? r.root;
                r.bodyBasePos = r.body.localPosition;
                r.head = FindDeep(r.root, "HeadPivot", "Head", "head_bone");
                r.armL = FindDeep(r.root, "ArmLPivot", "UpperArm_L", "Arm_L", "arm_left", "LeftArm");
                r.armR = FindDeep(r.root, "ArmRPivot", "UpperArm_R", "Arm_R", "arm_right", "RightArm");
                r.giftHold = FindDeep(r.root, "GiftHold", "HandSocket", "prop_socket.R");
                if (r.giftHold != null)
                {
                    r.giftHoldBasePos = r.giftHold.localPosition;
                    Transform hg = r.giftHold.Find("HeldHeroGift");
                    if (hg != null) r.heldGift = hg.gameObject;
                }
                r.tail = FindDeep(r.root, "TailPivot", "Tail");
                if (r.head != null)
                {
                    Transform nl = FindDeep(r.head, "NoseLight", "NoseSocket");
                    if (nl != null) r.noseLight = nl.GetComponent<Light>();
                }
                r.legL = FindDeep(r.root, "LegLPivot", "UpperLeg_L", "Leg_L", "leg_left", "LeftLeg");
                r.legR = FindDeep(r.root, "LegRPivot", "UpperLeg_R", "Leg_R", "leg_right", "RightLeg");
                r.legFL = FindDeep(r.root, "LegFLPivot", "Leg_FL");
                r.legFR = FindDeep(r.root, "LegFRPivot", "Leg_FR");
                r.legBL = FindDeep(r.root, "LegBLPivot", "Leg_BL");
                r.legBR = FindDeep(r.root, "LegBRPivot", "Leg_BR");
                return r;
            }

            private static Transform FindDeep(Transform current, params string[] names)
            {
                if (current == null) return null;
                for (int i = 0; i < names.Length; i++)
                {
                    if (string.Equals(current.name, names[i], StringComparison.OrdinalIgnoreCase)) return current;
                }
                for (int i = 0; i < current.childCount; i++)
                {
                    Transform found = FindDeep(current.GetChild(i), names);
                    if (found != null) return found;
                }
                return null;
            }

            public void ResetPose()
            {
                body.localPosition = bodyBasePos;
                body.localEulerAngles = Vector3.zero;
                body.localScale = Vector3.one;
                if (giftHold != null) giftHold.localPosition = giftHoldBasePos;
                if (head != null) head.localEulerAngles = Vector3.zero;
                if (armL != null) armL.localEulerAngles = Vector3.zero;
                if (armR != null) armR.localEulerAngles = Vector3.zero;
                if (legL != null) legL.localEulerAngles = Vector3.zero;
                if (legR != null) legR.localEulerAngles = Vector3.zero;
                if (legFL != null) legFL.localEulerAngles = Vector3.zero;
                if (legFR != null) legFR.localEulerAngles = Vector3.zero;
                if (legBL != null) legBL.localEulerAngles = Vector3.zero;
                if (legBR != null) legBR.localEulerAngles = Vector3.zero;
                if (tail != null) tail.localEulerAngles = Vector3.zero;
            }

            public void SetSquash(float stretch)
            {
                float sxz = 1f - stretch * 0.08f;
                float sy = 1f + stretch * 0.11f;
                body.localScale = new Vector3(sxz, sy, sxz);
            }
        }


        private static Transform FindDeep(Transform root, params string[] names)
        {
            if (root == null) return null;
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
                foreach (var n in names)
                    if (t.name == n) return t;
            return null;
        }
        public static void RenderShot()
        {
            string rawArgs = GetArg("-args");
            if (string.IsNullOrEmpty(rawArgs))
            {
                Debug.LogError("[CartoonPipeline] Missing -args JSON payload.");
                if (Application.isBatchMode) EditorApplication.Exit(1);
                return;
            }
            try
            {
                RenderShotJson(rawArgs);
                if (Application.isBatchMode) EditorApplication.Exit(0);
            }
            catch (Exception ex)
            {
                Debug.LogException(ex);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }

        public static string RenderShotJson(string rawArgs)
        {
            ShotArgs shot = JsonUtility.FromJson<ShotArgs>(rawArgs);
            if (shot == null || string.IsNullOrEmpty(shot.shot_id))
            {
                throw new ArgumentException("[CartoonPipeline] Invalid ShotArgs JSON payload.");
            }

            string scenePath = $"Assets/Sets/{shot.scene}.unity";
            if (!File.Exists(scenePath))
            {
                throw new FileNotFoundException($"[CartoonPipeline] Required scene missing: {scenePath}");
            }

            if (EditorApplication.isPlaying)
            {
                EditorApplication.isPlaying = false;
            }

            // Always force a fresh scene reload to purge previously instantiated rigs, snow, and props
            Scene activeScene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            SetPass.Apply(shot.scene);
            SetDressingV2.Apply(shot.scene);

            bool isVillage = shot.scene == "village_square";
            CharRig santa = EnsureCharacter("santa_clay", shot.characters, isVillage && shot.action != "reindeer_warmup", activeScene);
            CharRig elf = EnsureCharacter("elf_clay", shot.characters, isVillage, activeScene);
            CharRig deer = EnsureCharacter("reindeer_clay", shot.characters, isVillage, activeScene);

            GameObject sleighObj = GameObject.Find("sleigh_prop") ?? GameObject.Find("sleigh_pottery") ?? GameObject.Find("SleighBody");
            if (sleighObj == null && isVillage)
            {
                GameObject sleighPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Characters/sleigh_pottery.fbx");
                if (sleighPrefab != null)
                {
                    sleighObj = (GameObject)PrefabUtility.InstantiatePrefab(sleighPrefab, activeScene);
                    sleighObj.name = "sleigh_pottery";
                    sleighObj.transform.position = new Vector3(0.0f, 0.0f, -0.60f);
                }
            }
            Transform sleighRoot = sleighObj != null ? sleighObj.transform : null;
            Transform sleighBody = FindDeep(sleighRoot, "SleighBody", "Body") ?? sleighRoot;
            Transform heroGiftSlot = FindDeep(sleighRoot, "HeroGiftSlot", "HeroGiftSocket");
            Transform santaSeatSlot = FindDeep(sleighRoot, "SantaSeatSlot", "SeatSocket");

            GameObject oldStageGift = GameObject.Find("StageHeroGift");
            if (oldStageGift != null) UnityEngine.Object.DestroyImmediate(oldStageGift);
            GameObject oldSnow = GameObject.Find("ClaySnowfall");
            if (oldSnow != null) UnityEngine.Object.DestroyImmediate(oldSnow);

            GameObject giftPrefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Sets/gift_hero.prefab");
            GameObject stageGift = null;
            if (giftPrefab != null && isVillage)
            {
                stageGift = (GameObject)PrefabUtility.InstantiatePrefab(giftPrefab, activeScene);
                stageGift.name = "StageHeroGift";
                stageGift.SetActive(false);
            }

            GameObject benchGift = GameObject.Find("BenchGift");
            Light treeGlowLight = GameObject.Find("HeroTreeGlowLight")?.GetComponent<Light>();
            Light fireLight = GameObject.Find("FireLight")?.GetComponent<Light>();

            List<Transform> snowFlakes = new List<Transform>();
            if (isVillage)
            {
                Material snowMat = AssetDatabase.LoadAssetAtPath<Material>("Assets/Styles/Materials/Clay_Snow.mat");
                Transform snowRoot = new GameObject("ClaySnowfall").transform;
                for (int i = 0; i < 48; i++)
                {
                    GameObject sf = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                    sf.name = $"Flake_{i}";
                    Collider c = sf.GetComponent<Collider>();
                    if (c != null) UnityEngine.Object.DestroyImmediate(c);
                    sf.transform.SetParent(snowRoot, false);
                    float sc = (i % 4 == 0) ? 0.082f : 0.052f;
                    sf.transform.localScale = Vector3.one * sc;
                    if (snowMat != null) sf.GetComponent<Renderer>().sharedMaterial = snowMat;
                    snowFlakes.Add(sf.transform);
                }
            }

            Camera cam = null;
            bool hasSpecificCamera = false;
            if (!string.IsNullOrEmpty(shot.camera))
            {
                GameObject camObj = GameObject.Find(shot.camera);
                if (camObj != null)
                {
                    cam = camObj.GetComponent<Camera>();
                    hasSpecificCamera = true;
                }
            }
            if (cam == null) cam = Camera.main;
            if (cam == null) throw new InvalidOperationException($"[CartoonPipeline] Camera '{shot.camera}' not found in {scenePath}");

            Vector3 camInitialPos = cam.transform.position;
            Quaternion camInitialRot = cam.transform.rotation;

            int width = shot.width > 0 ? shot.width : 1920;
            int height = shot.height > 0 ? shot.height : 1080;
            int renderFps = Mathf.Max(1, shot.render_fps);
            int targetFps = Mathf.Max(1, shot.target_fps);
            int stepRatio = Mathf.Max(1, renderFps / targetFps);

            string outDir = ResolveOutputPath(shot.output_dir);
            Directory.CreateDirectory(outDir);
            foreach (string oldPng in Directory.GetFiles(outDir, "frame_*.png"))
            {
                File.Delete(oldPng);
            }

            RenderTexture rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            rt.antiAliasing = 4;
            rt.hideFlags = HideFlags.HideAndDontSave;
            Texture2D tex = new Texture2D(width, height, TextureFormat.RGB24, false, false);
            tex.hideFlags = HideFlags.HideAndDontSave;

            RenderTexture prevTarget = cam.targetTexture;
            RenderTexture prevActive = RenderTexture.active;

            int localIdx = 0;
            int prevStepped = int.MinValue;
            byte[] cachedPng = null;

            try
            {
                cam.targetTexture = rt;
                cam.Render(); // warmup render: first batch frame after scene load crushes (stale fog/light globals, verified 2026-12-12)
                int span = Mathf.Max(1, shot.end_frame - shot.start_frame);

                for (int f = shot.start_frame; f <= shot.end_frame; f++)
                {
                    int rel = f - shot.start_frame;
                    int steppedRel = (rel / stepRatio) * stepRatio;

                    if (steppedRel != prevStepped || cachedPng == null)
                    {
                        float u = Mathf.Clamp01(steppedRel / (float)span);
                        float t = steppedRel / (float)renderFps;

                        AnimateSnowfall(snowFlakes, shot.start_frame / (float)renderFps + t);
                        DirectShot(shot.action, u, t, cam, hasSpecificCamera, camInitialPos, camInitialRot, santa, elf, deer, sleighRoot, sleighBody, heroGiftSlot, santaSeatSlot, stageGift, benchGift, treeGlowLight, fireLight);

                        cam.Render();
                        RenderTexture.active = rt;
                        tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                        tex.Apply();
                        cachedPng = tex.EncodeToPNG();
                        prevStepped = steppedRel;
                    }

                    string framePath = Path.Combine(outDir, $"frame_{localIdx:D4}.png");
                    File.WriteAllBytes(framePath, cachedPng);
                    localIdx++;
                }
            }
            finally
            {
                cam.targetTexture = prevTarget;
                RenderTexture.active = prevActive;
                UnityEngine.Object.DestroyImmediate(rt);
                UnityEngine.Object.DestroyImmediate(tex);
            }

            string msg = $"[CartoonPipeline] Rendered {shot.shot_id} ({shot.action}): {localIdx} frames ({width}x{height} URP sRGB) -> {outDir}";
            Debug.Log(msg);
            return msg;
        }

        private static string ResolveOutputPath(string rawPath)
        {
            if (Path.IsPathRooted(rawPath)) return Path.GetFullPath(rawPath);
            DirectoryInfo unityDir = Directory.GetParent(Application.dataPath);
            DirectoryInfo repoRoot = unityDir?.Parent ?? unityDir;
            return Path.GetFullPath(Path.Combine(repoRoot.FullName, rawPath));
        }

        private static CharRig EnsureCharacter(string charName, string[] requested, bool forceForContinuity, Scene scene)
        {
            bool want = forceForContinuity;
            if (!want && requested != null)
            {
                for (int i = 0; i < requested.Length; i++)
                {
                    if (requested[i] == charName) { want = true; break; }
                }
            }
            if (!want) return null;

            GameObject existing = GameObject.Find(charName);
            if (existing != null)
            {
                UnityEngine.Object.DestroyImmediate(existing);
            }
            string prefabPath = $"Assets/Characters/{charName}.prefab";
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null)
            {
                prefabPath = $"Assets/Characters/{charName}.fbx";
                prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            }
            if (prefab == null) throw new FileNotFoundException($"Missing character asset: Assets/Characters/{charName}.[prefab|fbx]" );
            GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
            inst.name = charName;
            return CharRig.Bind(inst);
        }

        private static void AnimateSnowfall(List<Transform> flakes, float globalTime)
        {
            for (int i = 0; i < flakes.Count; i++)
            {
                float seed = i * 1.37f;
                float xBase = -6.5f + (i % 12) * 1.25f + Mathf.Sin(seed * 3.1f) * 0.45f;
                float zBase = -2.8f + (i / 12) * 2.3f + Mathf.Cos(seed * 2.3f) * 0.55f;
                float speed = 0.52f + (i % 5) * 0.13f;
                float y = 5.5f - ((globalTime * speed + seed * 1.9f) % 5.7f);
                float swayX = Mathf.Sin(globalTime * 1.5f + seed) * 0.22f;
                float swayZ = Mathf.Cos(globalTime * 1.2f + seed) * 0.15f;
                flakes[i].position = new Vector3(xBase + swayX, y, zBase + swayZ);
            }
        }

        private static void PoseIdleReindeer(CharRig deer, Vector3 pos, float rotY, float t, float noseIntensity = 2.8f)
        {
            if (deer == null) return;
            deer.ResetPose();
            deer.root.SetParent(null, true);
            deer.root.position = pos;
            deer.root.eulerAngles = new Vector3(0f, rotY, 0f);
            deer.body.localPosition = deer.bodyBasePos + new Vector3(0f, Mathf.Sin(t * 3.2f) * 0.025f, 0f);
            if (deer.head != null)
                deer.head.localEulerAngles = new Vector3(Mathf.Sin(t * 2.4f) * 6f, Mathf.Sin(t * 1.7f) * 10f, 0f);
            if (deer.tail != null)
                deer.tail.localEulerAngles = new Vector3(0f, Mathf.Sin(t * 7.5f) * 18f, 0f);
            if (deer.legFL != null)
                deer.legFL.localEulerAngles = new Vector3(Mathf.Max(0f, Mathf.Sin(t * 3.2f)) * -14f, 0f, 0f);
            if (deer.noseLight != null)
                deer.noseLight.intensity = noseIntensity + Mathf.Sin(t * 5.0f) * 0.4f;
        }

        private static void DirectShot(
            string action,
            float u,
            float t,
            Camera cam,
            bool preserveSceneCam,
            Vector3 sceneCamPos,
            Quaternion sceneCamRot,
            CharRig santa,
            CharRig elf,
            CharRig deer,
            Transform sleighRoot,
            Transform sleighBody,
            Transform heroGiftSlot,
            Transform santaSeatSlot,
            GameObject stageGift,
            GameObject benchGift,
            Light treeGlowLight,
            Light fireLight)
        {
            Vector3 sleighHomePos = new Vector3(0.75f, 0.03f, 0.30f);
            Vector3 sleighHomeRot = new Vector3(0f, 102f, 0f);
            Vector3 deerHitchPos = new Vector3(2.84f, 0.02f, -0.14f);

            if (sleighRoot != null)
            {
                sleighRoot.position = sleighHomePos;
                sleighRoot.eulerAngles = sleighHomeRot;
            }
            if (sleighBody != null)
            {
                sleighBody.localPosition = Vector3.zero;
                sleighBody.localEulerAngles = Vector3.zero;
            }

            switch (action)
            {
                case "workshop_discovery":
                case "workshop_prep":
                {
                    if (fireLight != null) fireLight.intensity = 4.3f + Mathf.Sin(t * 11f) * 0.55f;
                    if (deer != null)
                    {
                        PoseIdleReindeer(deer, new Vector3(1.25f, 0.02f, 0.95f), 205f, t, 3.0f);
                    }
                    if (santa != null)
                    {
                        santa.ResetPose();
                        santa.root.position = new Vector3(0.45f, 0.02f, 0.72f);
                        santa.root.eulerAngles = new Vector3(0f, 212f, 0f);
                        if (santa.armR != null) santa.armR.localEulerAngles = new Vector3(-35f + Mathf.Sin(t * 5f) * 12f, 0f, 20f);
                    }
                    if (elf != null)
                    {
                        elf.ResetPose();
                        if (u < 0.50f)
                        {
                            if (elf.heldGift != null) elf.heldGift.SetActive(false);
                            if (benchGift != null)
                            {
                                benchGift.SetActive(true);
                                float pulse = 1f + Mathf.Sin(t * 12f) * 0.04f;
                                benchGift.transform.localScale = new Vector3(0.88f * pulse, 0.88f / pulse, 0.88f * pulse);
                            }
                            elf.root.position = new Vector3(-0.98f, 0.02f, 0.86f);
                            elf.root.eulerAngles = new Vector3(0f, 154f, 0f);
                            float tap = Mathf.Abs(Mathf.Sin(t * 13f));
                            elf.body.localEulerAngles = new Vector3(10f + tap * 5f, 0f, 0f);
                            if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(-48f - tap * 42f, 0f, 0f);
                            if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(-64f, 0f, 0f);
                            if (elf.head != null) elf.head.localEulerAngles = new Vector3(14f, -6f, Mathf.Sin(t * 6.5f) * 5f);
                        }
                        else if (u < 0.68f)
                        {
                            float gu = Smooth((u - 0.50f) / 0.18f);
                            bool grabbed = u >= 0.58f;
                            if (benchGift != null) benchGift.SetActive(!grabbed);
                            if (elf.heldGift != null) elf.heldGift.SetActive(grabbed);
                            float hop = Mathf.Sin(gu * Mathf.PI) * 0.18f;
                            elf.root.position = new Vector3(Mathf.Lerp(-0.98f, -0.45f, gu), 0.02f + hop, Mathf.Lerp(0.86f, 0.25f, gu));
                            elf.root.eulerAngles = new Vector3(0f, Mathf.Lerp(154f, 112f, gu), 0f);
                            elf.SetSquash(hop * 1.4f);
                            if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(-78f, 0f, 0f);
                            if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(-78f, 0f, 0f);
                            if (elf.head != null) elf.head.localEulerAngles = new Vector3(-12f, 18f, 0f);
                        }
                        else
                        {
                            if (benchGift != null) benchGift.SetActive(false);
                            if (elf.heldGift != null) elf.heldGift.SetActive(true);
                            float ru = (u - 0.68f) / 0.32f;
                            float stride = Mathf.Sin(t * 17f);
                            float hop = Mathf.Abs(stride) * 0.10f;
                            elf.root.position = new Vector3(Mathf.Lerp(-0.45f, 1.95f, ru), 0.02f + hop, Mathf.Lerp(0.25f, -0.15f, ru));
                            elf.root.eulerAngles = new Vector3(0f, 96f, 0f);
                            elf.body.localEulerAngles = new Vector3(14f, 0f, 0f);
                            if (elf.legL != null) elf.legL.localEulerAngles = new Vector3(stride * 42f, 0f, 0f);
                            if (elf.legR != null) elf.legR.localEulerAngles = new Vector3(-stride * 42f, 0f, 0f);
                            if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(-70f, 0f, 0f);
                            if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(-70f, 0f, 0f);
                        }
                    }
                    break;
                }

                case "wave_greeting":
                {
                    PoseIdleReindeer(deer, deerHitchPos, 110f, t, 2.8f);
                    if (stageGift != null) stageGift.SetActive(false);
                    if (treeGlowLight != null) treeGlowLight.intensity = 4.2f + Mathf.Sin(t * 3f) * 0.3f;

                    if (elf != null)
                    {
                        elf.ResetPose();
                        if (elf.heldGift != null) elf.heldGift.SetActive(true);
                        if (u < 0.44f)
                        {
                            float ru = Smooth(u / 0.44f);
                            float x = Mathf.Lerp(-3.25f, -0.95f, ru);
                            float stride = Mathf.Sin(t * 16f);
                            float hop = Mathf.Abs(stride) * 0.09f;
                            elf.root.position = new Vector3(x, 0.02f + hop, -0.38f);
                            elf.root.eulerAngles = new Vector3(0f, 96f, 0f);
                            elf.body.localEulerAngles = new Vector3(11f, 0f, 0f);
                            if (elf.legL != null) elf.legL.localEulerAngles = new Vector3(stride * 38f, 0f, 0f);
                            if (elf.legR != null) elf.legR.localEulerAngles = new Vector3(-stride * 38f, 0f, 0f);
                            if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(-64f, 0f, 0f);
                            if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(-64f, 0f, 0f);
                        }
                        else
                        {
                            float su = Mathf.Clamp01((u - 0.44f) / 0.56f);
                            float hop = (su < 0.25f) ? Mathf.Sin((su / 0.25f) * Mathf.PI) * 0.16f : Mathf.Abs(Mathf.Sin(t * 5.5f)) * 0.04f;
                            elf.root.position = new Vector3(-0.95f, 0.02f + hop, -0.38f);
                            elf.root.eulerAngles = new Vector3(0f, Mathf.Lerp(96f, 136f, Smooth(Mathf.Clamp01(su * 2.5f))), 0f);
                            elf.SetSquash(hop * 1.4f);
                            if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(-78f, 0f, 0f);
                            if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(-78f, 0f, 0f);
                            if (elf.head != null) elf.head.localEulerAngles = new Vector3(-10f + Mathf.Sin(t * 6f) * 5f, -8f, 0f);
                        }
                    }

                    if (santa != null)
                    {
                        santa.ResetPose();
                        santa.root.position = new Vector3(-0.02f, 0.02f, -0.24f);
                        float turnU = Smooth(Mathf.Clamp01((u - 0.20f) / 0.28f));
                        santa.root.eulerAngles = new Vector3(0f, Mathf.Lerp(82f, 188f, turnU), 0f);

                        if (u >= 0.34f)
                        {
                            float wu = Mathf.Clamp01((u - 0.34f) / 0.16f);
                            float waveOsc = Mathf.Sin((t - 1.5f) * 10.5f) * 22f;
                            float chuckle = Mathf.Abs(Mathf.Sin(t * 5.2f)) * 0.05f;
                            santa.body.localPosition = santa.bodyBasePos + new Vector3(0f, chuckle, 0f);
                            santa.SetSquash(chuckle * 1.6f);
                            if (santa.armR != null)
                                santa.armR.localEulerAngles = new Vector3(0f, 0f, Mathf.Lerp(0f, 138f, Smooth(wu)) + waveOsc * wu);
                            if (santa.armL != null)
                                santa.armL.localEulerAngles = new Vector3(-18f, 0f, -12f);
                            if (santa.head != null)
                                santa.head.localEulerAngles = new Vector3(Mathf.Sin(t * 5.2f) * 6f, 12f, Mathf.Sin(t * 5.2f) * 4f);
                        }
                    }

                    break;
                }

                case "gift_handoff":
                {
                    PoseIdleReindeer(deer, deerHitchPos, 110f, t, 3.2f);

                    if (elf != null)
                    {
                        elf.ResetPose();
                        float stepU = Smooth(Mathf.Clamp01(u / 0.36f));
                        elf.root.position = new Vector3(Mathf.Lerp(-0.95f, -0.70f, stepU), 0.02f, -0.32f);
                        if (u < 0.42f)
                        {
                            if (elf.heldGift != null) elf.heldGift.SetActive(true);
                            elf.root.eulerAngles = new Vector3(0f, 108f, 0f);
                            float lift = Smooth(u / 0.42f);
                            if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(Mathf.Lerp(-65f, -96f, lift), 0f, 0f);
                            if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(Mathf.Lerp(-65f, -96f, lift), 0f, 0f);
                            if (elf.giftHold != null) elf.giftHold.localPosition = new Vector3(0f, Mathf.Lerp(0.16f, 0.38f, lift), 0.42f);
                        }
                        else
                        {
                            if (elf.heldGift != null) elf.heldGift.SetActive(false);
                            float cheerU = Smooth(Mathf.Clamp01((u - 0.70f) / 0.20f));
                            float hop = (u > 0.72f) ? Mathf.Abs(Mathf.Sin((t - 3.0f) * 8.5f)) * 0.11f : 0f;
                            elf.root.position += new Vector3(0f, hop, 0f);
                            elf.root.eulerAngles = new Vector3(0f, Mathf.Lerp(108f, 152f, cheerU), 0f);
                            elf.SetSquash(hop * 1.5f);
                            if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(0f, 0f, Mathf.Lerp(-20f, -138f, cheerU));
                            if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(0f, 0f, Mathf.Lerp(20f, 138f, cheerU));
                        }
                    }

                    if (santa != null)
                    {
                        santa.ResetPose();
                        santa.root.position = new Vector3(-0.02f, 0.02f, -0.22f);
                        if (u < 0.42f)
                        {
                            float reach = Smooth(u / 0.42f);
                            santa.root.eulerAngles = new Vector3(0f, Mathf.Lerp(190f, 248f, reach), 0f);
                            if (santa.armL != null) santa.armL.localEulerAngles = new Vector3(Mathf.Lerp(-15f, -72f, reach), 0f, 0f);
                            if (santa.armR != null) santa.armR.localEulerAngles = new Vector3(Mathf.Lerp(-15f, -72f, reach), 0f, 0f);
                        }
                        else if (u < 0.74f)
                        {
                            float arcU = Smooth((u - 0.42f) / 0.32f);
                            santa.root.eulerAngles = new Vector3(0f, Mathf.Lerp(248f, 102f, arcU), 0f);
                            if (santa.armL != null) santa.armL.localEulerAngles = new Vector3(-76f, 0f, 0f);
                            if (santa.armR != null) santa.armR.localEulerAngles = new Vector3(-76f, 0f, 0f);
                        }
                        else
                        {
                            float doneU = Smooth((u - 0.74f) / 0.26f);
                            santa.root.eulerAngles = new Vector3(0f, Mathf.Lerp(102f, 168f, doneU), 0f);
                            float chuckle = Mathf.Abs(Mathf.Sin(t * 7f)) * 0.05f;
                            santa.body.localPosition = santa.bodyBasePos + new Vector3(0f, chuckle, 0f);
                            if (santa.armR != null) santa.armR.localEulerAngles = new Vector3(0f, 0f, Mathf.Lerp(25f, 135f, doneU));
                            if (santa.armL != null) santa.armL.localEulerAngles = new Vector3(0f, 0f, Mathf.Lerp(-25f, -125f, doneU));
                        }
                    }

                    if (stageGift != null && heroGiftSlot != null)
                    {
                        if (u < 0.42f)
                        {
                            stageGift.SetActive(false);
                        }
                        else if (u < 0.74f)
                        {
                            stageGift.SetActive(true);
                            float gu = Smooth((u - 0.42f) / 0.32f);
                            Vector3 p0 = new Vector3(-0.42f, 0.92f, -0.28f);
                            Vector3 p1 = heroGiftSlot.position;
                            Vector3 pos = Vector3.Lerp(p0, p1, gu);
                            pos.y += Mathf.Sin(gu * Mathf.PI) * 0.48f;
                            stageGift.transform.position = pos;
                            stageGift.transform.eulerAngles = new Vector3(0f, Mathf.Lerp(20f, 102f, gu), Mathf.Sin(gu * Mathf.PI) * -12f);
                            stageGift.transform.localScale = Vector3.one * Mathf.Lerp(0.85f, 1.0f, gu);
                        }
                        else
                        {
                            stageGift.SetActive(true);
                            float bu = Mathf.Clamp01((u - 0.74f) / 0.20f);
                            float squash = Mathf.Sin(bu * Mathf.PI * 2f) * Mathf.Exp(-bu * 4f) * 0.16f;
                            if (sleighBody != null)
                                sleighBody.localPosition = new Vector3(0f, -Mathf.Sin(bu * Mathf.PI) * 0.05f, 0f);
                            stageGift.transform.position = heroGiftSlot.position;
                            stageGift.transform.rotation = heroGiftSlot.rotation;
                            stageGift.transform.localScale = new Vector3(1f + squash, 1f - squash, 1f + squash);
                        }
                    }

                    if (treeGlowLight != null)
                    {
                        float glowU = Smooth(Mathf.Clamp01((u - 0.70f) / 0.25f));
                        treeGlowLight.intensity = Mathf.Lerp(4.2f, 9.2f, glowU);
                    }

                    break;
                }

                case "sleigh_board_and_rev":
                {
                    if (treeGlowLight != null) treeGlowLight.intensity = 8.4f;
                    if (elf != null)
                    {
                        elf.ResetPose();
                        if (elf.heldGift != null) elf.heldGift.SetActive(false);
                        float hop = Mathf.Abs(Mathf.Sin(t * 6.5f)) * 0.08f;
                        elf.root.position = new Vector3(-1.10f, 0.02f + hop, -0.42f);
                        elf.root.eulerAngles = new Vector3(0f, 122f, 0f);
                        if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(0f, 0f, -130f + Mathf.Sin(t * 9f) * 18f);
                        if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(0f, 0f, 130f - Mathf.Sin(t * 9f) * 18f);
                    }

                    if (sleighBody != null && u >= 0.32f && u <= 0.56f)
                    {
                        float du = (u - 0.32f) / 0.24f;
                        float dip = Mathf.Sin(du * Mathf.PI * 2f) * Mathf.Exp(-du * 3.2f);
                        sleighBody.localPosition = new Vector3(0f, -Mathf.Abs(dip) * 0.08f, 0f);
                        sleighBody.localEulerAngles = new Vector3(dip * 4.5f, 0f, 0f);
                    }

                    if (stageGift != null && heroGiftSlot != null)
                    {
                        stageGift.SetActive(true);
                        stageGift.transform.position = heroGiftSlot.position;
                        stageGift.transform.rotation = heroGiftSlot.rotation;
                        stageGift.transform.localScale = Vector3.one;
                    }

                    if (santa != null && santaSeatSlot != null)
                    {
                        santa.ResetPose();
                        if (u < 0.34f)
                        {
                            float ju = Smooth(u / 0.34f);
                            Vector3 p0 = new Vector3(0.02f, 0.02f, -0.24f);
                            Vector3 p1 = santaSeatSlot.position;
                            Vector3 pos = Vector3.Lerp(p0, p1, ju);
                            pos.y += Mathf.Sin(ju * Mathf.PI) * 0.52f;
                            santa.root.position = pos;
                            santa.root.eulerAngles = new Vector3(0f, Mathf.Lerp(145f, 102f, ju), 0f);
                            if (santa.legL != null) santa.legL.localEulerAngles = new Vector3(-45f * ju, 0f, 0f);
                            if (santa.legR != null) santa.legR.localEulerAngles = new Vector3(-45f * ju, 0f, 0f);
                        }
                        else
                        {
                            santa.root.position = santaSeatSlot.position;
                            santa.root.rotation = santaSeatSlot.rotation;
                            if (santa.legL != null) santa.legL.localEulerAngles = new Vector3(-72f, 0f, 0f);
                            if (santa.legR != null) santa.legR.localEulerAngles = new Vector3(-72f, 0f, 0f);
                            if (santa.armL != null) santa.armL.localEulerAngles = new Vector3(-58f, 0f, 0f);
                            float pointU = Smooth(Mathf.Clamp01((u - 0.44f) / 0.16f));
                            if (santa.armR != null)
                                santa.armR.localEulerAngles = new Vector3(Mathf.Lerp(-20f, -112f, pointU), 0f, Mathf.Lerp(15f, 28f, pointU));
                            if (santa.head != null)
                                santa.head.localEulerAngles = new Vector3(-8f * pointU, -10f, 0f);
                        }
                    }

                    if (deer != null)
                    {
                        deer.ResetPose();
                        deer.root.position = deerHitchPos;
                        deer.root.eulerAngles = new Vector3(0f, 104f, 0f);
                        if (u < 0.48f)
                        {
                            PoseIdleReindeer(deer, deerHitchPos, 104f, t, 3.2f);
                        }
                        else if (u < 0.86f)
                        {
                            float ru = (u - 0.48f) / 0.38f;
                            float rear = Mathf.Sin(ru * Mathf.PI);
                            deer.body.localPosition = deer.bodyBasePos + new Vector3(0f, rear * 0.24f, -rear * 0.08f);
                            deer.body.localEulerAngles = new Vector3(-rear * 26f, 0f, 0f);
                            float paw = Mathf.Sin(t * 18f) * 34f * rear;
                            if (deer.legFL != null) deer.legFL.localEulerAngles = new Vector3(-35f * rear + paw, 0f, 0f);
                            if (deer.legFR != null) deer.legFR.localEulerAngles = new Vector3(-35f * rear - paw, 0f, 0f);
                            if (deer.legBL != null) deer.legBL.localEulerAngles = new Vector3(18f * rear, 0f, 0f);
                            if (deer.legBR != null) deer.legBR.localEulerAngles = new Vector3(18f * rear, 0f, 0f);
                            if (deer.head != null) deer.head.localEulerAngles = new Vector3(-14f * rear, -12f * rear, 0f);
                            if (deer.noseLight != null) deer.noseLight.intensity = Mathf.Lerp(3.2f, 11.5f, Smooth(Mathf.Clamp01(ru * 1.6f)));
                        }
                        else
                        {
                            float cu = Smooth((u - 0.86f) / 0.14f);
                            deer.body.localPosition = deer.bodyBasePos + new Vector3(0f, -0.06f * cu, 0f);
                            deer.body.localEulerAngles = new Vector3(6f * cu, 0f, 0f);
                            if (deer.noseLight != null) deer.noseLight.intensity = 11.5f;
                        }
                    }

                    break;
                }

                case "sleigh_departure":
                {
                    if (treeGlowLight != null) treeGlowLight.intensity = 8.8f;

                    if (elf != null)
                    {
                        elf.ResetPose();
                        if (elf.heldGift != null) elf.heldGift.SetActive(false);
                        float jump = Mathf.Abs(Mathf.Sin(t * 7.5f)) * 0.16f;
                        elf.root.position = new Vector3(-1.35f, 0.02f + jump, -0.45f);
                        elf.root.eulerAngles = new Vector3(0f, Mathf.Lerp(115f, 95f, u), 0f);
                        elf.SetSquash(jump * 1.3f);
                        float w = Mathf.Sin(t * 11f) * 20f;
                        if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(0f, 0f, -140f + w);
                        if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(0f, 0f, 140f + w);
                        if (elf.head != null) elf.head.localEulerAngles = new Vector3(Mathf.Lerp(-5f, -24f, u), 0f, 0f);
                    }

                    float dist = (0.30f * u + 0.70f * u * u) * 10.6f;
                    float climbU = Mathf.Clamp01((u - 0.26f) / 0.74f);
                    float climbY = Mathf.Pow(climbU, 1.42f) * 5.2f;
                    float pitch = -Mathf.Sin(Mathf.Clamp01(climbU * 1.3f) * Mathf.PI * 0.5f) * 19f;
                    float bank = -Mathf.Sin(climbU * Mathf.PI) * 7f;
                    float yaw = Mathf.Lerp(102f, 80f, Smooth(climbU));

                    Vector3 sleighPos = new Vector3(0.75f + dist, 0.03f + climbY, 0.30f + climbU * 2.4f);
                    Quaternion sleighRot = Quaternion.Euler(pitch, yaw, bank);

                    if (sleighRoot != null)
                    {
                        sleighRoot.position = sleighPos;
                        sleighRoot.rotation = sleighRot;
                    }

                    if (stageGift != null && heroGiftSlot != null)
                    {
                        stageGift.SetActive(true);
                        stageGift.transform.position = heroGiftSlot.position;
                        stageGift.transform.rotation = heroGiftSlot.rotation;
                        stageGift.transform.localScale = Vector3.one;
                    }

                    if (santa != null && santaSeatSlot != null)
                    {
                        santa.ResetPose();
                        santa.root.position = santaSeatSlot.position;
                        santa.root.rotation = santaSeatSlot.rotation;
                        if (santa.legL != null) santa.legL.localEulerAngles = new Vector3(-72f, 0f, 0f);
                        if (santa.legR != null) santa.legR.localEulerAngles = new Vector3(-72f, 0f, 0f);
                        if (santa.armR != null) santa.armR.localEulerAngles = new Vector3(-58f, 0f, 0f);
                        if (santa.armL != null)
                            santa.armL.localEulerAngles = new Vector3(0f, 0f, -138f + Mathf.Sin(t * 11f) * 22f);
                        if (santa.head != null)
                            santa.head.localEulerAngles = new Vector3(0f, 28f, 0f);
                    }

                    if (deer != null)
                    {
                        deer.ResetPose();
                        Vector3 forwardOffset = sleighRot * new Vector3(0f, 0.05f, 2.15f);
                        float gallopPhase = t * 15.5f;
                        float bound = Mathf.Sin(gallopPhase) * 0.08f;
                        deer.root.position = sleighPos + forwardOffset + Vector3.up * bound;
                        deer.root.rotation = sleighRot * Quaternion.Euler(Mathf.Cos(gallopPhase) * 7f, 0f, 0f);
                        if (deer.legFL != null) deer.legFL.localEulerAngles = new Vector3(Mathf.Sin(gallopPhase) * 46f, 0f, 0f);
                        if (deer.legFR != null) deer.legFR.localEulerAngles = new Vector3(Mathf.Sin(gallopPhase + 0.5f) * 46f, 0f, 0f);
                        if (deer.legBL != null) deer.legBL.localEulerAngles = new Vector3(-Mathf.Sin(gallopPhase + 0.2f) * 44f, 0f, 0f);
                        if (deer.legBR != null) deer.legBR.localEulerAngles = new Vector3(-Mathf.Sin(gallopPhase + 0.7f) * 44f, 0f, 0f);
                        if (deer.tail != null) deer.tail.localEulerAngles = new Vector3(15f, Mathf.Sin(gallopPhase * 1.5f) * 20f, 0f);
                        if (deer.noseLight != null) deer.noseLight.intensity = 11.5f;
                    }

                    break;
                }

                case "reindeer_warmup":
                {
                    if (treeGlowLight != null) treeGlowLight.intensity = 5.5f + Mathf.Sin(t * 3.5f) * 0.5f;
                    if (elf != null)
                    {
                        elf.ResetPose();
                        if (elf.heldGift != null) elf.heldGift.SetActive(false);
                        float bounce = Mathf.Abs(Mathf.Sin(t * 6f)) * 0.07f;
                        elf.root.position = new Vector3(1.95f, 0.02f + bounce, -0.55f);
                        elf.root.eulerAngles = new Vector3(0f, 52f, 0f);
                        if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(-68f + Mathf.Sin(t * 8f) * 24f, 0f, 18f);
                        if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(-42f, 0f, -20f);
                    }
                    if (deer != null)
                    {
                        deer.ResetPose();
                        float prance = Mathf.Abs(Mathf.Sin(t * 9f)) * 0.16f;
                        deer.root.position = deerHitchPos + new Vector3(0f, prance, 0f);
                        deer.root.eulerAngles = new Vector3(-Mathf.Sin(t * 9f) * 8f, 128f + Mathf.Sin(t * 2.5f) * 14f, 0f);
                        if (deer.legFL != null) deer.legFL.localEulerAngles = new Vector3(Mathf.Sin(t * 9f) * 35f, 0f, 0f);
                        if (deer.legFR != null) deer.legFR.localEulerAngles = new Vector3(-Mathf.Sin(t * 9f) * 35f, 0f, 0f);
                        if (deer.noseLight != null) deer.noseLight.intensity = Mathf.Lerp(2.5f, 12.0f, Smooth(u));
                    }
                    break;
                }

                case "tree_lighting":
                {
                    float flare = Smooth(Mathf.Clamp01((u - 0.35f) / 0.25f));
                    if (treeGlowLight != null) treeGlowLight.intensity = Mathf.Lerp(0.8f, 11.5f, flare);
                    PoseIdleReindeer(deer, deerHitchPos, 145f, t, Mathf.Lerp(2.5f, 7.5f, flare));
                    if (santa != null)
                    {
                        santa.ResetPose();
                        santa.root.position = new Vector3(-0.35f, 0.02f, -0.35f);
                        santa.root.eulerAngles = new Vector3(0f, Mathf.Lerp(175f, 35f, Smooth(Mathf.Clamp01(u * 2f))), 0f);
                        if (santa.armR != null) santa.armR.localEulerAngles = new Vector3(-115f * flare, 0f, 35f);
                        if (santa.armL != null) santa.armL.localEulerAngles = new Vector3(-115f * flare, 0f, -35f);
                    }
                    if (elf != null)
                    {
                        elf.ResetPose();
                        if (elf.heldGift != null) elf.heldGift.SetActive(false);
                        float jump = flare * Mathf.Abs(Mathf.Sin(t * 9f)) * 0.18f;
                        elf.root.position = new Vector3(-1.30f, 0.02f + jump, -0.45f);
                        elf.root.eulerAngles = new Vector3(0f, 42f, 0f);
                        if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(0f, 0f, -140f * flare);
                        if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(0f, 0f, 140f * flare);
                    }
                    break;
                }

                default:
                {
                    if (treeGlowLight != null) treeGlowLight.intensity = 8.2f + Mathf.Sin(t * 4f) * 0.8f;
                    if (stageGift != null && heroGiftSlot != null)
                    {
                        stageGift.SetActive(true);
                        stageGift.transform.position = heroGiftSlot.position;
                        stageGift.transform.rotation = heroGiftSlot.rotation;
                    }
                    if (santa != null)
                    {
                        santa.ResetPose();
                        santa.root.position = new Vector3(-0.15f, 0.02f, -0.55f);
                        santa.root.eulerAngles = new Vector3(0f, 178f, 0f);
                        float bow = (u > 0.65f) ? Mathf.Sin(((u - 0.65f) / 0.35f) * Mathf.PI) * 22f : 0f;
                        santa.body.localEulerAngles = new Vector3(bow, 0f, 0f);
                        if (santa.armR != null) santa.armR.localEulerAngles = new Vector3(0f, 0f, 138f + Mathf.Sin(t * 9f) * 20f);
                    }
                    if (elf != null)
                    {
                        elf.ResetPose();
                        if (elf.heldGift != null) elf.heldGift.SetActive(false);
                        float hop = Mathf.Abs(Mathf.Sin(t * 7f)) * 0.12f;
                        elf.root.position = new Vector3(-1.25f, 0.02f + hop, -0.58f);
                        elf.root.eulerAngles = new Vector3(0f, 162f, 0f);
                        if (elf.armL != null) elf.armL.localEulerAngles = new Vector3(0f, 0f, -136f + Mathf.Sin(t * 10f) * 18f);
                        if (elf.armR != null) elf.armR.localEulerAngles = new Vector3(0f, 0f, 136f - Mathf.Sin(t * 10f) * 18f);
                    }
                    if (deer != null)
                    {
                        PoseIdleReindeer(deer, new Vector3(1.55f, 0.02f, -0.45f), 208f, t, 6.0f);
                    }
                    break;
                }
            }
        }

        private static float Smooth(float x)
        {
            x = Mathf.Clamp01(x);
            return x * x * (3f - 2f * x);
        }

        private static string GetArg(string name)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (args[i] == name) return args[i + 1];
            }
            return null;
        }
    }
}
