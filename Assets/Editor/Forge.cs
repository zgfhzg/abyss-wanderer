using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Abyss;

public static class Forge {
    const string Root="Assets/Generated/";
    const string ScenePath=Root+"Dungeon.unity";
    static Material surface;
    static Material Shared(string name) {
        string path=Root+name+".mat";
        var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
        if(mat)return mat;
        var shader=Shader.Find("Abyss/"+name);
        if(!shader || ShaderUtil.ShaderHasError(shader))throw new System.Exception("Check shader "+name);
        mat=new Material(shader);
        AssetDatabase.CreateAsset(mat,path);
        return mat;
    }
    static Texture2D Grain() {
        string path=Root+"Grain.asset";
        var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        if(tex)return tex;
        tex=new Texture2D(256,256,TextureFormat.RGBA32,true,true);
        var rng=new System.Random(65);
        for(int y=0;y<256;y++)for(int x=0;x<256;x++) {
            float g=.5f+.42f*((float)rng.NextDouble()-.5f)+.54f*(Mathf.PerlinNoise(x*.058f,y*.058f)-.5f);
            tex.SetPixel(x,y,new Color(g,g,g));
        }
        tex.Apply(true);
        AssetDatabase.CreateAsset(tex,path);
        return tex;
    }
    static GameObject Make(int id) {
        string name=new[]{"Ash","Frost","Slime","Goblin","Archer","Warden","Keeper","Valkan","Elia","Kyle","Vault"}[id];
        var root=new GameObject(name);
        try {
            string file=System.IO.Path.Combine(Application.dataPath,"../Art",name+".meshbin");
            using(var reader=new System.IO.BinaryReader(System.IO.File.OpenRead(file))) {
                int count=reader.ReadInt32();
                for(int j=0;j<count;j++) {
                    string label=System.Text.Encoding.ASCII.GetString(reader.ReadBytes(16)).TrimEnd('\0');
                    Vector3 ReadPoint()=>new Vector3(reader.ReadSingle(),reader.ReadSingle(),reader.ReadSingle());
                    var pivot=ReadPoint();
                    int n=reader.ReadInt32(),faces=reader.ReadInt32();
                    var points=new Vector3[n];
                    var colors=new Color32[n];
                    var indices=new int[faces*3];
                    for(int i=0;i<n;i++) {
                        points[i]=ReadPoint()-pivot;
                        colors[i]=new Color32(reader.ReadByte(),reader.ReadByte(),reader.ReadByte(),reader.ReadByte());
                    }
                    for(int i=0;i<indices.Length;i++)indices[i]=reader.ReadUInt16();
                    string path=Root+name+label+".asset";
                    var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);
                    if(!mesh) {
                        mesh=new Mesh();
                        AssetDatabase.CreateAsset(mesh,path);
                    }
                    mesh.Clear();
                    mesh.vertices=points;mesh.colors32=colors;mesh.triangles=indices;
                    mesh.RecalculateNormals();mesh.RecalculateBounds();
                    EditorUtility.SetDirty(mesh);
                    var node=new GameObject(label);
                    node.transform.SetParent(root.transform,false);
                    node.transform.localPosition=pivot;
                    node.AddComponent<MeshFilter>().sharedMesh=mesh;
                    node.AddComponent<MeshRenderer>().sharedMaterial=surface;
                }
            }
            return PrefabUtility.SaveAsPrefabAsset(root,Root+name+".prefab");
        } finally { Object.DestroyImmediate(root); }
    }
    [MenuItem("Abyss/Generate prototype")]
    public static void Generate() {
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
        if(!AssetDatabase.IsValidFolder("Assets/Generated"))AssetDatabase.CreateFolder("Assets","Generated");
        var pipeline=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Root+"Pipeline.asset");
        if(!pipeline) {
            var renderer=ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(renderer,Root+"Renderer.asset");
            pipeline=ScriptableObject.CreateInstance<UniversalRenderPipelineAsset>();
            var settings=new SerializedObject(pipeline);
            var list=settings.FindProperty("m_RendererDataList");
            list.arraySize=1;
            list.GetArrayElementAtIndex(0).objectReferenceValue=renderer;
            settings.ApplyModifiedPropertiesWithoutUndo();
            pipeline.renderScale=.9f;
            AssetDatabase.CreateAsset(pipeline,Root+"Pipeline.asset");
        }
        GraphicsSettings.defaultRenderPipeline=pipeline;
        QualitySettings.renderPipeline=pipeline;
        PlayerSettings.defaultInterfaceOrientation=UIOrientation.LandscapeLeft;
        PlayerSettings.defaultWebScreenWidth=1280;
        PlayerSettings.defaultWebScreenHeight=720;
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        RenderSettings.ambientMode=AmbientMode.Flat;
        RenderSettings.ambientLight=new Color(.47f,.5f,.65f);
        surface=Shared("Relic");
        surface.SetTexture("_Grain",Grain());
        EditorUtility.SetDirty(surface);
        var game=new GameObject("Abyss").AddComponent<Wanderer>();
        game.models=new GameObject[11];
        for(int i=0;i<11;i++)game.models[i]=Make(i);
        game.trace=Shared("Trace");
        var cam=new GameObject("Quarter view").AddComponent<Camera>();
        cam.tag="MainCamera";
        cam.orthographic=true;
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=new Color(.035f,.026f,.08f);
        cam.transform.rotation=Quaternion.Euler(44,45,0);
        cam.transform.position=-cam.transform.forward*32;
        var sun=new GameObject("Moon").AddComponent<Light>();
        sun.type=LightType.Directional;
        sun.transform.rotation=Quaternion.Euler(48,32,0);
        sun.color=new Color(1,.91f,.82f);
        sun.intensity=1.32f;
        EditorSceneManager.SaveScene(scene,ScenePath);
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(ScenePath,true)};
        AssetDatabase.SaveAssets();
    }
}
