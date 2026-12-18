// CartoonPipeline: batch-mode shot renderer and style-kit validator.
//
// Invoke with Unity -batchmode:
//   Unity.exe -batchmode -quit -projectPath <unity dir> -executeMethod CartoonPipeline.RenderShot -shotJson <abs path to shot.json>
//   Unity.exe -batchmode -quit -projectPath <unity dir> -executeMethod CartoonPipeline.ValidateStyleKit
//
// Exit codes: 0 = success, 1 = any failure.
// Rendering is deterministic: time is sampled per frame (frame / fps), frames are
// rendered by calling Camera.Render() directly (no wall-clock capture), and the
// random seed comes from a stable FNV-1a hash of shot_id.

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Playables;

/// Shot contract. Field names must match the shot JSON written by the Python pipeline.
[Serializable]
public class ShotSpec
{
    public string shot_id;
    public string act;
    public string scene;
    public string[] characters;
    public string camera;
    public int start_frame;
    public int end_frame;
    public int frame_count;
    public string action;
    public string dialogue;
    public string audio_cue;
    public string output_dir;
    public int fps;
    public int[] resolution;
}

public static class CartoonPipeline
{
    const string ShotJsonFlag = "-shotJson";
    const string LogTag = "[CartoonPipeline]";
    const string ScenesDir = "Assets/Scenes";
    const string CharactersDir = "Assets/Characters";
    const string StylesDir = "Assets/Styles";
    const string ClayMaterialPrefix = "Clay_";

    static readonly string[] RequiredScenes = { "workshop", "village_square", "snowy_lane", "village_rooftops", "sleigh_ridge" };
    static readonly string[] RequiredPrefabs = { "santa_clay", "elf_clay", "juniper_clay", "reindeer_clay" };

    // -----------------------------------------------------------------------
    // Entry point: -executeMethod CartoonPipeline.RenderShot -shotJson <path>
    // -----------------------------------------------------------------------
    public static void RenderShot()
    {
        int exitCode = 1;
        try
        {
            ShotSpec shot = LoadShotSpec(GetArgValue(ShotJsonFlag));
            RenderShotInternal(shot);
            Debug.Log(LogTag + " shot " + shot.shot_id + " rendered " + shot.frame_count + " frames to " + shot.output_dir);
            exitCode = 0;
        }
        catch (Exception e)
        {
            Debug.LogError(LogTag + " RenderShot FAILED: " + e.Message + "\n" + e.StackTrace);
            exitCode = 1;
        }

        EditorApplication.Exit(exitCode);
    }

    // -----------------------------------------------------------------------
    // Entry point: -executeMethod CartoonPipeline.ValidateStyleKit
    // -----------------------------------------------------------------------
    public static void ValidateStyleKit()
    {
        int missing = 0;
        var report = new StringBuilder();
        report.AppendLine(LogTag + " style kit report");

        report.AppendLine("Scenes (" + ScenesDir + "):");
        foreach (string scene in RequiredScenes)
        {
            string path = ScenesDir + "/" + scene + ".unity";
            bool ok = File.Exists(ProjectFile(path));
            if (!ok) missing++;
            report.AppendLine("  " + (ok ? "OK      " : "MISSING ") + path);
        }

        report.AppendLine("Prefabs (" + CharactersDir + "):");
        foreach (string prefab in RequiredPrefabs)
        {
            string path = CharactersDir + "/" + prefab + ".prefab";
            bool ok = AssetDatabase.LoadAssetAtPath<GameObject>(path) != null;
            if (!ok) missing++;
            report.AppendLine("  " + (ok ? "OK      " : "MISSING ") + path);
        }

        report.AppendLine("Clay materials (" + StylesDir + ", " + ClayMaterialPrefix + "*):");
        List<string> clayMaterials = FindClayMaterials();
        if (clayMaterials.Count == 0)
        {
            missing++;
            report.AppendLine("  MISSING no " + ClayMaterialPrefix + "* material found");
        }
        foreach (string mat in clayMaterials)
        {
            report.AppendLine("  OK      " + mat);
        }

        report.AppendLine(missing == 0
            ? LogTag + " style kit complete"
            : LogTag + " style kit INCOMPLETE: " + missing + " missing item(s)");
        Debug.Log(report.ToString());

        EditorApplication.Exit(missing == 0 ? 0 : 1);
    }

    // -----------------------------------------------------------------------
    // Shot rendering
    // -----------------------------------------------------------------------
    static void RenderShotInternal(ShotSpec shot)
    {
        string scenePath = ScenesDir + "/" + shot.scene + ".unity";
        if (!File.Exists(ProjectFile(scenePath)))
        {
            throw new FileNotFoundException("Scene not found: " + scenePath);
        }

        EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);

        Camera cam = FindNamed<Camera>(shot.camera);
        if (cam == null)
        {
            Debug.LogWarning(LogTag + " camera '" + shot.camera + "' not found in scene; falling back to Camera.main");
            cam = Camera.main;
        }
        if (cam == null)
        {
            throw new InvalidOperationException("No camera available for shot " + shot.shot_id);
        }

        PlaceCharacters(shot.characters);

        PlayableDirector director = FindNamed<PlayableDirector>(shot.action);
        Animator animator = director == null ? FindNamed<Animator>(shot.action) : null;
        AnimationClip animatorClip = animator == null ? null : FindClip(animator, shot.action);
        if (director == null && animator == null)
        {
            Debug.Log(LogTag + " no PlayableDirector or Animator named '" + shot.action + "'; rendering static pose");
        }

        int frameCount = shot.frame_count;
        int expected = shot.end_frame - shot.start_frame + 1;
        if (expected != frameCount)
        {
            Debug.LogWarning(LogTag + " frame_count (" + frameCount + ") != end_frame - start_frame + 1 (" + expected + "); using frame_count");
        }

        Directory.CreateDirectory(shot.output_dir);
        UnityEngine.Random.InitState(StableHash(shot.shot_id));

        int width = shot.resolution[0];
        int height = shot.resolution[1];
        var rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32);
        var tex = new Texture2D(width, height, TextureFormat.RGB24, false);
        RenderTexture prevActive = RenderTexture.active;
        RenderTexture prevTarget = cam.targetTexture;

        try
        {
            cam.targetTexture = rt;
            for (int i = 0; i < frameCount; i++)
            {
                // Timelines and clips are shot-local: frame 0 of the shot is t = 0.
                double seconds = (double)i / shot.fps;
                SampleAction(director, animator, animatorClip, seconds);

                cam.Render();

                RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                tex.Apply(false);

                string fileName = string.Format("frame_{0:0000}.png", i + 1);
                File.WriteAllBytes(Path.Combine(shot.output_dir, fileName), tex.EncodeToPNG());
            }
        }
        finally
        {
            cam.targetTexture = prevTarget;
            RenderTexture.active = prevActive;
            UnityEngine.Object.DestroyImmediate(tex);
            rt.Release();
            UnityEngine.Object.DestroyImmediate(rt);
        }
    }

    static void SampleAction(PlayableDirector director, Animator animator, AnimationClip clip, double seconds)
    {
        if (director != null)
        {
            director.Pause();
            director.time = seconds;
            director.Evaluate();
        }
        else if (animator != null && clip != null)
        {
            // Edit-mode safe: writes the clip's pose at this time directly, no Play Mode needed.
            clip.SampleAnimation(animator.gameObject, (float)seconds);
        }
    }

    static void PlaceCharacters(string[] characters)
    {
        foreach (string name in characters)
        {
            if (string.IsNullOrEmpty(name)) continue;
            if (FindNamed<Transform>(name) != null) continue;

            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(CharactersDir + "/" + name + ".prefab");
            if (prefab == null)
            {
                Debug.LogWarning(LogTag + " character prefab missing: " + CharactersDir + "/" + name + ".prefab");
                continue;
            }
            PrefabUtility.InstantiatePrefab(prefab);
        }
    }

    // -----------------------------------------------------------------------
    // Helpers
    // -----------------------------------------------------------------------
    static string GetArgValue(string flag)
    {
        string[] args = Environment.GetCommandLineArgs();
        for (int i = 0; i < args.Length - 1; i++)
        {
            if (args[i] == flag) return args[i + 1];
        }
        throw new ArgumentException("Missing " + flag + " <absolute path to shot JSON>");
    }

    static ShotSpec LoadShotSpec(string path)
    {
        if (string.IsNullOrEmpty(path) || !Path.IsPathRooted(path))
        {
            throw new ArgumentException(ShotJsonFlag + " must be an absolute path, got: " + path);
        }
        if (!File.Exists(path))
        {
            throw new FileNotFoundException("Shot JSON not found: " + path);
        }

        ShotSpec shot = JsonUtility.FromJson<ShotSpec>(File.ReadAllText(path));
        if (shot == null) throw new InvalidDataException("Could not parse shot JSON: " + path);

        if (string.IsNullOrEmpty(shot.shot_id)) throw new InvalidDataException("shot_id is required");
        if (string.IsNullOrEmpty(shot.scene) || Path.GetFileName(shot.scene) != shot.scene)
            throw new InvalidDataException("scene must be a bare scene name, got: " + shot.scene);
        if (string.IsNullOrEmpty(shot.camera)) throw new InvalidDataException("camera is required");
        if (shot.fps <= 0) throw new InvalidDataException("fps must be > 0");
        if (shot.frame_count <= 0) throw new InvalidDataException("frame_count must be > 0");
        if (string.IsNullOrEmpty(shot.output_dir) || !Path.IsPathRooted(shot.output_dir))
            throw new InvalidDataException("output_dir must be an absolute path");
        if (shot.resolution == null || shot.resolution.Length != 2 || shot.resolution[0] <= 0 || shot.resolution[1] <= 0)
            throw new InvalidDataException("resolution must be [width, height] with positive values");
        if (shot.characters == null) shot.characters = new string[0];

        return shot;
    }

    static T FindNamed<T>(string name) where T : Component
    {
        if (string.IsNullOrEmpty(name)) return null;
        foreach (T component in UnityEngine.Object.FindObjectsByType<T>(FindObjectsInactive.Include, FindObjectsSortMode.None))
        {
            if (component.gameObject.name == name) return component;
        }
        return null;
    }

    static AnimationClip FindClip(Animator animator, string name)
    {
        if (animator.runtimeAnimatorController == null) return null;
        foreach (AnimationClip clip in animator.runtimeAnimatorController.animationClips)
        {
            if (clip != null && clip.name == name) return clip;
        }
        Debug.LogWarning(LogTag + " Animator '" + name + "' has no clip named '" + name + "'; static pose");
        return null;
    }

    static List<string> FindClayMaterials()
    {
        var result = new List<string>();
        if (!Directory.Exists(ProjectFile(StylesDir))) return result;

        string[] guids = AssetDatabase.FindAssets("t:Material", new[] { StylesDir });
        foreach (string guid in guids)
        {
            string assetPath = AssetDatabase.GUIDToAssetPath(guid);
            if (Path.GetFileNameWithoutExtension(assetPath).StartsWith(ClayMaterialPrefix, StringComparison.Ordinal))
            {
                result.Add(assetPath);
            }
        }
        return result;
    }

    // Project-relative asset path -> absolute file path (Application.dataPath is <project>/Assets).
    static string ProjectFile(string assetPath)
    {
        return Path.Combine(Path.GetDirectoryName(Application.dataPath), assetPath);
    }

    // FNV-1a 32-bit. string.GetHashCode is randomized per process in .NET, so it cannot seed deterministically.
    static int StableHash(string s)
    {
        unchecked
        {
            uint hash = 2166136261;
            foreach (char c in s ?? string.Empty)
            {
                hash ^= (uint)c;
                hash *= 16777619;
            }
            return (int)hash;
        }
    }
}
