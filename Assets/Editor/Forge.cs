using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Abyss;

public static class Forge {
    const string Root="Assets/Generated/";
    const string ScenePath=Root+"Dungeon.unity";
    static Material[] paints;
    static GameObject model;
    static void Part(string name,int paint,float x,float y,float z,float w,float h,float d,float angle=0) {
        var a=GameObject.CreatePrimitive(PrimitiveType.Cube);
        Object.DestroyImmediate(a.GetComponent<Collider>());
        a.name=name;
        a.transform.SetParent(model.transform,false);
        a.transform.localPosition=new Vector3(x,y,z);
        a.transform.localScale=new Vector3(w,h,d);
        a.transform.localRotation=Quaternion.Euler(0,0,angle);
        a.GetComponent<Renderer>().sharedMaterial=paints[paint];
    }
    static GameObject Make(int id) {
        model=new GameObject(new[]{"Ash","Frost","Slime","Goblin","Archer","Warden","Keeper","Valkan","Elia","Kyle","Cell"}[id]);
        if(id==10) {
            Part("flagstone",0,0,-.14f,0,1.97f,.25f,1.97f);
        } else if(id==2) {
            Part("ooze",5,0,.35f,0,1,.7f,.92f);
            Part("crest",5,0,.76f,0,.65f,.2f,.62f);
            Part("eyes",6,0,.48f,.47f,.55f,.1f,.05f);
        } else {
            int armor=id==3?4:id==8?3:id==5||id==6?0:1;
            for(int s=-1;s<=1;s+=2) {
                Part("boot",0,.16f*s,.28f,0,.23f,.56f,.31f);
                Part("arm",s==1 && id==8?7:s==1 && id==7?9:armor,.39f*s,.9f,0,.18f,.56f,.26f,10*s);
                Part("pauldron",armor,.37f*s,1.16f,0,.32f,.22f,.44f,12*s);
                if(id==6||id==3)Part("horn",9,.32f*s,1.77f,0,.13f,.57f,.14f,-30*s);
            }
            Part("mail",armor,0,.87f,0,.57f,.72f,.39f);
            Part("cloak",id<2?3:4,0,.72f,-.26f,.75f,1.04f,.12f);
            Part("head",id==3?5:id==4?2:id==6?0:8,0,1.5f,0,.47f,.49f,.45f);
            Part("brow",id==0||id==7?4:id==1?2:0,0,1.76f,0,.54f,.19f,.51f);
            if(id==1)Part("braid",2,0,1.37f,-.28f,.32f,.7f,.19f);
            Part("visor",id>=3&&id<=6?6:0,0,1.53f,.23f,.37f,.06f,.03f);
            Part("brand",id==9?9:7,0,1,.21f,.18f,.18f,.05f,45);
            if(id==7||id==9)Part("scar",4,-.1f,1.52f,.26f,id==7?.14f:.04f,.32f,.02f,24);
            if(id==8)Part("lantern",9,.46f,.5f,.2f,.26f,.35f,.27f);
            else if(id==4) {
                for(int s=-1;s<=1;s+=2)Part("bow",9,.5f,.92f+s*.29f,.3f,.08f,.67f,.09f,s*24);
            } else {
                Part("blade",2,.53f,1.16f,.31f,.13f,1.24f,.09f,-13);
                Part("hilt",9,.43f,.79f,.31f,.44f,.09f,.13f);
            }
            if(id==5||id==6)model.transform.localScale=Vector3.one*(id==5?1.3f:1.65f);
        }
        var prefab=PrefabUtility.SaveAsPrefabAsset(model,Root+model.name+".prefab");
        Object.DestroyImmediate(model);
        return prefab;
    }
    [MenuItem("Abyss/Generate prototype")]
    public static void Generate() {
        if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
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
        string[] hex={"303344","AEBFD2","EAF8FF","233978","803D27","78CD92","FF4735","42F5ED","E4AC80","FFB658"};
        paints=new Material[hex.Length];
        for(int i=0;i<hex.Length;i++) {
            string path=Root+"Tint"+i+".mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!mat) {
                mat=new Material(Shader.Find(i==6||i==7||i==9?"Universal Render Pipeline/Unlit":"Universal Render Pipeline/Simple Lit"));
                ColorUtility.TryParseHtmlString("#"+hex[i],out var color);
                mat.SetColor("_BaseColor",color);
                AssetDatabase.CreateAsset(mat,path);
            }
            paints[i]=mat;
        }
        var game=new GameObject("Abyss").AddComponent<Wanderer>();
        game.models=new GameObject[11];
        for(int i=0;i<11;i++)game.models[i]=Make(i);
        game.palette=paints;
        var cam=new GameObject("Quarter view").AddComponent<Camera>();
        cam.tag="MainCamera";
        cam.orthographic=true;
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=new Color(.035f,.026f,.08f);
        cam.transform.rotation=Quaternion.Euler(44,45,0);
        cam.transform.position=-cam.transform.forward*32;
        var sun=new GameObject("Moon").AddComponent<Light>();
        sun.type=LightType.Directional;
        sun.transform.rotation=Quaternion.Euler(48,-32,0);
        sun.intensity=1.45f;
        EditorSceneManager.SaveScene(scene,ScenePath);
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(ScenePath,true)};
        AssetDatabase.SaveAssets();
    }
}
