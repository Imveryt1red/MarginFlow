// Import settings for the files of the W124 and a menu command that puts the car together as a prefab.
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace W124.EditorTools
{
    public sealed class W124Import : AssetPostprocessor
    {
        // only files that lie in the folder of the rig table, or one below it, are touched
        bool Ours { get { var d = Path.GetDirectoryName(assetPath); return File.Exists(Path.Combine(d, "w124-rig.json")) || File.Exists(Path.Combine(Path.GetDirectoryName(d) ?? "", "w124-rig.json")); } }

        void OnPreprocessTexture() { if (!Ours) return; var i = (TextureImporter)assetImporter; if (assetPath.EndsWith("-normal.jpg")) i.textureType = TextureImporterType.NormalMap; i.wrapMode = TextureWrapMode.Repeat; i.anisoLevel = 6; }

        void OnPreprocessModel() { if (!Ours) return; var i = (ModelImporter)assetImporter; i.preserveHierarchy = true; i.importAnimation = false; i.animationType = ModelImporterAnimationType.None; i.importBlendShapes = false; i.importCameras = false; i.importLights = false; }

        void OnPreprocessAudio()
        {
            if (!Ours) return; var i = (AudioImporter)assetImporter; i.forceToMono = true; var s = i.defaultSampleSettings;      // short clips that must start at once and loop without a gap
            s.loadType = AudioClipLoadType.DecompressOnLoad; s.compressionFormat = AudioCompressionFormat.PCM; i.defaultSampleSettings = s;
        }

        [MenuItem("Tools/Mercedes W124/Make prefab")]
        static void MakePrefab()
        {
            var chosen = Selection.activeObject != null ? AssetDatabase.GetAssetPath(Selection.activeObject) : ""; string rigPath = AssetDatabase.FindAssets("w124-rig").Select(AssetDatabase.GUIDToAssetPath).FirstOrDefault(p => p.EndsWith("w124-rig.json"));
            if (rigPath == null) { EditorUtility.DisplayDialog("W124", "Copy the whole W124 folder into Assets first: w124-rig.json was not found.", "OK"); return; }
            string dir = Path.GetDirectoryName(rigPath).Replace('\\', '/'); var models = AssetDatabase.FindAssets("t:Model", new[] { dir }).Select(AssetDatabase.GUIDToAssetPath).Where(p => Path.GetFileName(p).StartsWith("mercedes-w124") && !p.EndsWith(".obj")).ToList();
            string path = models.Contains(chosen) ? chosen : models.OrderBy(p => p.Length).FirstOrDefault(); if (path == null) { EditorUtility.DisplayDialog("W124", "No mercedes-w124 model in " + dir, "OK"); return; }

            var rig = AssetDatabase.LoadAssetAtPath<TextAsset>(rigPath); var table = Json.Parse(rig.text); string name = Path.GetFileNameWithoutExtension(path), mats = dir + "/Materials-" + name; if (!AssetDatabase.IsValidFolder(mats)) AssetDatabase.CreateFolder(dir, "Materials-" + name);
            var root = new GameObject("Mercedes W124"); var body = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path)); body.transform.SetParent(root.transform, false);
            var made = new Dictionary<Material, Material>();
            foreach (var r in body.GetComponentsInChildren<Renderer>(true))
            {
                var ms = r.sharedMaterials; for (int k = 0; k < ms.Length; k++) if (ms[k] != null) { if (!made.TryGetValue(ms[k], out var m)) made[ms[k]] = m = Own(ms[k], mats, dir, table); ms[k] = m; }
                r.sharedMaterials = ms;
            }
            var car = root.AddComponent<W124Car>(); car.rig = rig; car.clips = AssetDatabase.FindAssets("t:AudioClip", new[] { dir }).Select(g => AssetDatabase.LoadAssetAtPath<AudioClip>(AssetDatabase.GUIDToAssetPath(g))).ToArray();
            int sounds = car.clips.Length; string to = dir + "/" + name + ".prefab"; var prefab = PrefabUtility.SaveAsPrefabAsset(root, to); Object.DestroyImmediate(root); AssetDatabase.SaveAssets(); Selection.activeObject = prefab; Debug.Log("W124: prefab ready at " + to + ", materials: " + made.Count + ", sounds: " + sounds);
        }

        static Material Own(Material from, string folder, string dir, Json table)
        {
            string at = folder + "/" + from.name + ".mat"; var old = AssetDatabase.LoadAssetAtPath<Material>(at); if (old != null) return old;               // keeps changes made by hand
            var m = new Material(from) { name = from.name, enableInstancing = true };
            if (table["textures"].Map.TryGetValue(from.name, out var t))
            {
                if (t.Map.TryGetValue("color", out var c)) { Set(m, Picture(dir, c.S), "_BaseMap", "_BaseColorMap", "_MainTex"); foreach (var n in new[] { "_BaseColor", "_Color" }) if (m.HasProperty(n)) m.SetColor(n, Color.white); }
                if (t.Map.TryGetValue("normal", out var b)) { Set(m, Picture(dir, b.S), "_BumpMap", "_NormalMap"); foreach (var n in new[] { "_BumpScale", "_NormalScale" }) if (m.HasProperty(n)) m.SetFloat(n, t["strength"].F); m.EnableKeyword("_NORMALMAP"); m.EnableKeyword("_NORMALMAP_TANGENT_SPACE"); }
            }
            AssetDatabase.CreateAsset(m, at); return m;
        }
        static Texture Picture(string dir, string file) => AssetDatabase.FindAssets(Path.GetFileNameWithoutExtension(file) + " t:Texture", new[] { dir }).Select(AssetDatabase.GUIDToAssetPath).Where(p => Path.GetFileName(p) == file).Select(p => AssetDatabase.LoadAssetAtPath<Texture>(p)).FirstOrDefault();
        static void Set(Material m, Texture t, params string[] names) { if (t != null) foreach (var n in names) if (m.HasProperty(n)) m.SetTexture(n, t); }
    }
}
