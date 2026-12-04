using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// The world scene is the source (Cor, 2026-12-03): Main.unity is edited in place, never rebuilt. A mesh the scene
// uses must therefore be a real asset, not one stored only inside the scene file (a builder made it and never saved
// it), or it can only be remade by running a generator again.
//   PropHunt > Check scene for scene-only meshes   lists them
//   PropHunt > Save scene-only meshes as files     saves each into Assets/Udon/Generated/Scene and saves the scene
public static class SceneAssets
{
    const string Folder = "Assets/Udon/Generated/Scene";

    // a mesh with no file of its own: no path, or the scene's own path
    static bool SceneOnly(Mesh m)
    {
        if (m == null || (m.hideFlags & HideFlags.DontSave) != 0) return false;
        string p = AssetDatabase.GetAssetPath(m);
        return string.IsNullOrEmpty(p) || p.EndsWith(".unity");
    }

    // every scene-only mesh and the components that use it
    static Dictionary<Mesh, List<Component>> Find(UnityEngine.SceneManagement.Scene scene)
    {
        var d = new Dictionary<Mesh, List<Component>>();
        void Add(Mesh m, Component c) { if (!SceneOnly(m)) return; if (!d.TryGetValue(m, out var l)) d[m] = l = new List<Component>(); l.Add(c); }
        foreach (var root in scene.GetRootGameObjects())
        {
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true)) Add(mf.sharedMesh, mf);
            foreach (var mc in root.GetComponentsInChildren<MeshCollider>(true)) Add(mc.sharedMesh, mc);
            foreach (var sm in root.GetComponentsInChildren<SkinnedMeshRenderer>(true)) Add(sm.sharedMesh, sm);
        }
        return d;
    }

    static string PathOf(Transform t) { return t.parent == null ? t.name : PathOf(t.parent) + "/" + t.name; }

    [MenuItem("PropHunt/Check scene for scene-only meshes")]
    public static void Check()
    {
        var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
        var d = Find(scene);
        Debug.Log("[prophunt] scene-only meshes in " + scene.name + ": " + d.Count + "\n"
            + string.Join("\n", d.Select(kv => kv.Key.name + "  used by " + kv.Value.Count + ", first " + PathOf(kv.Value[0].transform))));
    }

    [MenuItem("PropHunt/Save scene-only meshes as files")]
    public static void Extract() { Extract(UnityEngine.SceneManagement.SceneManager.GetActiveScene(), null); }

    public static int Extract(UnityEngine.SceneManagement.Scene scene, List<string> log)
    {
        var d = Find(scene);
        if (d.Count == 0) { log?.Add("nothing to save"); return 0; }
        Directory.CreateDirectory(Folder);
        var used = new HashSet<string>();
        foreach (var kv in d)
        {
            var owner = kv.Value[0].transform;
            string baseName = (owner.parent != null ? owner.parent.name + "_" : "") + owner.name + "_" + kv.Key.name;
            foreach (var ch in Path.GetInvalidFileNameChars()) baseName = baseName.Replace(ch, '_');
            baseName = baseName.Replace("(", "").Replace(")", "").Replace(' ', '_');
            string path = Folder + "/" + baseName + ".asset";
            for (int k = 2; used.Contains(path) || File.Exists(path); k++) path = Folder + "/" + baseName + "_" + k + ".asset";
            used.Add(path);
            var copy = Object.Instantiate(kv.Key);
            copy.name = kv.Key.name;
            AssetDatabase.CreateAsset(copy, path);
            foreach (var c in kv.Value)
            {
                if (c is MeshFilter mf) mf.sharedMesh = copy;
                else if (c is MeshCollider mc) mc.sharedMesh = copy;
                else if (c is SkinnedMeshRenderer sm) sm.sharedMesh = copy;
                EditorUtility.SetDirty(c);
            }
            log?.Add(path + "  (" + kv.Value.Count + " users, first " + PathOf(owner) + ")");
        }
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        log?.Add("saved " + d.Count + " meshes and the scene");
        Debug.Log("[prophunt] saved " + d.Count + " scene-only meshes into " + Folder);
        return d.Count;
    }

    // batch: Unity -batchmode -projectPath . -executeMethod SceneAssets.ExtractMain -quit (only with no editor open on the project)
    public static void ExtractMain()
    {
        var log = new List<string>();
        try
        {
            var scene = EditorSceneManager.OpenScene("Assets/Scenes/Main.unity", OpenSceneMode.Single);
            log.Add("path of a scene-only mesh: " + string.Join(", ", Find(scene).Keys.Take(1).Select(m => "'" + AssetDatabase.GetAssetPath(m) + "'")));
            Extract(scene, log);
            log.Add("left after: " + Find(scene).Count);
        }
        catch (System.Exception e) { log.Add("FAILED " + e); }
        File.WriteAllLines("PropHunt_scene_assets.txt", log);
    }
}
