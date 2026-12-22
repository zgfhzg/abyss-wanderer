using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

static class VaultArt {
    const string Source = "Assets/Art/Vault/";
    const string Generated = "Assets/Generated/";

    static Texture2D Texture(string name, bool linear = false) {
        var path = Source + name + ".jpg";
        var importer = (TextureImporter)AssetImporter.GetAtPath(path);
        if (!importer) throw new System.IO.InvalidDataException("Missing "+path);
        if (importer.sRGBTexture == linear || importer.maxTextureSize != 1024 ||
            importer.textureCompression != TextureImporterCompression.Compressed) {
            importer.sRGBTexture = !linear;
            importer.maxTextureSize = 1024;
            importer.textureCompression = TextureImporterCompression.Compressed;
            importer.SaveAndReimport();
        }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    public static void SetStoneMaps(Material surface) {
        surface.SetTexture("_Stone", Texture("Floor"));
        surface.SetTexture("_StoneNormal", Texture("FloorNormal", true));
        surface.SetTexture("_StoneARM", Texture("FloorARM", true));
        surface.SetTexture("_Wall", Texture("Wall"));
        surface.SetTexture("_WallNormal", Texture("WallNormal", true));
        surface.SetTexture("_WallARM", Texture("WallARM", true));
    }

    static Material Masonry(string name, Color tint, float smoothness) {
        var path = Generated + name + ".mat";
        var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (!mat) {
            mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            AssetDatabase.CreateAsset(mat, path);
        }
        mat.SetTexture("_BaseMap", Texture(name));
        mat.SetColor("_BaseColor", tint);
        mat.SetFloat("_Smoothness", smoothness);
        EditorUtility.SetDirty(mat);
        return mat;
    }

    public static void Dress(Transform vault) {
        var wall = Masonry("FortWall", new Color(.75f,.74f,.80f), .24f);
        var trim = Masonry("FortTrim", new Color(.80f,.83f,.96f), .32f);
        Place("Gate", vault, new Vector3(-2.8f,0,6.86f), 0, new Vector3(1,1,.67f), wall, trim);
        Place("Stairs", vault, new Vector3(8.5f,-.52f,4.3f), 90,
              new Vector3(.54f,.57f,.49f), wall, trim);
    }

    static void Place(string name, Transform root, Vector3 at, float yaw, Vector3 scale,
                      Material wall, Material trim) {
        var asset = AssetDatabase.LoadAssetAtPath<GameObject>(Source+name+".fbx");
        if (!asset) throw new System.IO.InvalidDataException("Missing fort module "+name);
        var module = (GameObject)PrefabUtility.InstantiatePrefab(asset, root);
        module.transform.localPosition = at;
        // Blender export has the architecture height on the model's local Z axis.
        module.transform.localRotation = Quaternion.Euler(0,yaw,0)*Quaternion.Euler(-90,0,0);
        module.transform.localScale = scale;
        foreach (var renderer in module.GetComponentsInChildren<MeshRenderer>()) {
            var slots = renderer.sharedMaterials;
            for (int i=0;i<slots.Length;i++) {
                bool edge = slots[i] ? slots[i].name.Contains("trim") : i==1;
                slots[i] = edge ? trim : wall;
            }
            renderer.sharedMaterials = slots;
        }
    }

    public static void Light(Camera cam, Light moon, UniversalRenderPipelineAsset pipeline) {
        cam.allowHDR = true;
        cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        var volume = new GameObject("Dungeon grade").AddComponent<Volume>();
        volume.isGlobal = true;
        var path = Generated+"DungeonGrade.asset";
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
        if (!profile) {
            profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile,path);
            var bloom = profile.Add<Bloom>(false);
            bloom.threshold.Override(.94f);
            bloom.intensity.Override(.24f);
            bloom.scatter.Override(.65f);
            AssetDatabase.AddObjectToAsset(bloom, profile);
            var grade = profile.Add<ColorAdjustments>(false);
            grade.contrast.Override(8f);
            grade.saturation.Override(-8f);
            AssetDatabase.AddObjectToAsset(grade, profile);
        }
        if(profile.TryGet<Bloom>(out var bloomSettings)) {
            bloomSettings.intensity.Override(.24f);
            EditorUtility.SetDirty(bloomSettings);
        }
        if(profile.TryGet<ColorAdjustments>(out var color)) {
            color.postExposure.Override(-.24f);
            color.contrast.Override(13f);
            EditorUtility.SetDirty(color);
        }
        volume.sharedProfile = profile;
        pipeline.supportsHDR = true;
        pipeline.shadowDistance = 44f;
        moon.shadows = LightShadows.Soft;
        moon.shadowStrength = .73f;
        moon.shadowBias = .055f;
        moon.shadowNormalBias = .25f;
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.Linear;
        RenderSettings.fogColor = new Color(.045f,.059f,.105f);
        RenderSettings.fogStartDistance = 31;
        RenderSettings.fogEndDistance = 56;
        EditorUtility.SetDirty(pipeline);
    }
}
