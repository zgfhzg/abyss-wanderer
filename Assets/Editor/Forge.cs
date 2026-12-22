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
    static Texture2D Atlas(string name) {
        string path="Assets/Game/"+name+".png";
        var settings=AssetImporter.GetAtPath(path) as TextureImporter;
        if(!settings)throw new System.Exception("Missing texture "+path);
        // The custom shader explicitly converts the final colour from sRGB.
        int size=name=="FrostFace"?512:1024;
        if(settings.sRGBTexture || settings.maxTextureSize!=size || !settings.mipmapEnabled ||
           settings.wrapMode!=TextureWrapMode.Repeat || settings.isReadable) {
            settings.sRGBTexture=false;settings.maxTextureSize=size;
            settings.mipmapEnabled=true;settings.wrapMode=TextureWrapMode.Repeat;
            settings.isReadable=false;settings.SaveAndReimport();
        }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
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
                    var uv=new Vector2[n];
                    var colors=new Color32[n];
                    var indices=new int[faces*3];
                    for(int i=0;i<n;i++) {
                        points[i]=ReadPoint()-pivot;
                        colors[i]=new Color32(reader.ReadByte(),reader.ReadByte(),reader.ReadByte(),reader.ReadByte());
                        if(id<2)uv[i]=new Vector2(reader.ReadSingle(),reader.ReadSingle());
                    }
                    for(int i=0;i<indices.Length;i++)indices[i]=reader.ReadUInt16();
                    string path=Root+name+label+".asset";
                    var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);
                    if(!mesh) {
                        mesh=new Mesh();
                        AssetDatabase.CreateAsset(mesh,path);
                    }
                    mesh.Clear();
                    mesh.vertices=points;if(id<2)mesh.uv=uv;mesh.colors32=colors;mesh.triangles=indices;
                    mesh.RecalculateNormals();mesh.RecalculateBounds();
                    EditorUtility.SetDirty(mesh);
                    var node=new GameObject(label);
                    node.transform.SetParent(root.transform,false);
                    node.transform.localPosition=pivot;
                    node.AddComponent<MeshFilter>().sharedMesh=mesh;
                    node.AddComponent<MeshRenderer>().sharedMaterial=surface;
                }
                if(reader.BaseStream.Position!=reader.BaseStream.Length)throw new System.IO.InvalidDataException(name);
            }
            if(id<2) { CheckHero(root); SkinImport.Bake(root,surface); }
            if(id==10)VaultArt.Dress(root.transform);
            return PrefabUtility.SaveAsPrefabAsset(root,Root+name+".prefab");
        } finally { Object.DestroyImmediate(root); }
    }
    static void CheckHero(GameObject prefab) {
        foreach(string part in new[]{"Body","Blade","Weapon","Brand","ThighR","ShinR","ThighL","ShinL"}) {
            var child=prefab.transform.Find(part);
            if(!child)throw new System.IO.InvalidDataException(prefab.name+" missing "+part);
            var mesh=child.GetComponent<MeshFilter>().sharedMesh;
            var uv=mesh.uv;
            var colors=mesh.colors32;
            if(uv.Length!=mesh.vertexCount || colors.Length!=mesh.vertexCount)
                throw new System.IO.InvalidDataException(part+" missing vertex channels");
            bool mapped=false,faceMapped=false;
            for(int i=0;i<colors.Length;i++) {
                byte tag=colors[i].a;
                if(tag!=12 && tag!=32 && tag!=48 && tag!=160)continue;
                if(!(uv[i].x>0 && uv[i].x<1 && uv[i].y>0 && uv[i].y<1))
                    throw new System.IO.InvalidDataException(part+" invalid atlas UV");
                if(tag==12)faceMapped=true;
                else mapped=true;
            }
            if(part=="Body" && !faceMapped)
                throw new System.IO.InvalidDataException(prefab.name+" missing face atlas UV");
            if(!mapped && (part=="Body" || part=="Blade" || part=="Brand"))
                throw new System.IO.InvalidDataException(part+" missing armor");
        }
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
        var order=Atlas("Order");
        surface=Shared("Relic");
        surface.SetTexture("_Order",order);
        surface.SetTexture("_Faces",Atlas("WandererFaces"));
        surface.SetTexture("_FrostFace",Atlas("FrostFace"));
        VaultArt.SetStoneMaps(surface);
        surface.SetTexture("_Grain",Grain());
        EditorUtility.SetDirty(surface);
        var game=new GameObject("Abyss").AddComponent<Wanderer>();
        game.models=new GameObject[11];
        for(int i=0;i<11;i++)game.models[i]=Make(i);
        for(int i=0;i<2;i++)SkinImport.Check(game.models[i]);
        game.trace=Shared("Trace");
        var cam=new GameObject("Quarter view").AddComponent<Camera>();
        cam.tag="MainCamera";
        cam.orthographic=true;cam.orthographicSize=4.8f;
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=new Color(.035f,.026f,.08f);
        cam.transform.rotation=Quaternion.Euler(39,45,0);
        cam.transform.position=-cam.transform.forward*32;
        var sun=new GameObject("Moon").AddComponent<Light>();
        sun.type=LightType.Directional;
        sun.transform.rotation=Quaternion.Euler(48,32,0);
        sun.color=new Color(.84f,.89f,1);
        sun.intensity=1.21f;
        VaultArt.Light(cam,sun,pipeline);
        EditorSceneManager.SaveScene(scene,ScenePath);
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(ScenePath,true)};
        AssetDatabase.SaveAssets();
    }
}
