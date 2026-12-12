using System.IO;
using UnityEngine;

public static class InvokeRenderShot
{
    public static string Run()
    {
        string projectRoot = Directory.GetParent(Application.dataPath).FullName;
        string argsPath = Path.Combine(projectRoot, "Temp", "current_shot_args.json");
        if (!File.Exists(argsPath))
        {
            throw new FileNotFoundException("Missing shot args file: " + argsPath);
        }
        string jsonPayload = File.ReadAllText(argsPath);
        return CartoonPipeline.CartoonPipeline.RenderShotJson(jsonPayload);
    }
}
