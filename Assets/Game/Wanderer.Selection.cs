using UnityEngine;
using System.Runtime.InteropServices;
using UnityEngine.Scripting;

namespace Abyss {
public partial class Wanderer {
    [System.Serializable] class Choice { public string name; public bool silver; }
    bool choosing,inspecting,closeUp;
    float yaw,poseStart;
    int previewPose;
    bool quarterView;
    static readonly string[] poseNames={"대기","달리기","패링","3연타"};

    // Preview advances only the renderer, never Run or the saved profile.
    void PreviewPose(WandererSkin skin) {
        float elapsed=Time.unscaledTime-poseStart;
        float cycle=Mathf.Repeat(elapsed,2.6f);
        int attack=Mathf.Min(2,(int)(cycle/.64f));
        float time=previewPose==3 ? Mathf.Clamp01((cycle-attack*.64f)/.58f) : 1;
        skin.Pose(Mathf.Repeat(elapsed*13,2*Mathf.PI),previewPose==1?1:0,time,attack+1,previewPose==2);
    }
#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")] static extern void AbyssResume();
#endif
    [Preserve]
    public void PreviewSelection(string silver) {
        if(!choosing || run.stage!=Stage.Village)return;
        draft.silver=silver=="1";
        quarterView=false;previewPose=0;poseStart=Time.unscaledTime;
        yaw=-14;motion=0;inspecting=true;closeUp=false;
        clearPreviewFocus=true;
    }
    bool clearPreviewFocus;
    void RenderPreview() {
        cam.transform.rotation=Quaternion.Euler(quarterView?39:6,45,0);
        cam.orthographicSize=(quarterView?4.8f:closeUp ? .56f:previewPose==3?1.95f:1.31f)*Mathf.Max(1,1.56f/cam.aspect);
        cam.transform.position=Vector3.up*(quarterView ? .48f:closeUp?1.456f:previewPose==3?1.31f:.96f)-cam.transform.forward*32;
        Shader.SetGlobalVector("_VaultScale",new Vector4(room.localScale.x,room.localScale.z,0,0));
        art.Draw(run,0);
        for(int i=1;i<live.Length;i++)if(live[i])live[i].SetActive(false);
        float angle=(225+yaw)*Mathf.Deg2Rad;
        Show(0,draft.silver?1:0,System.Numerics.Vector2.Zero,
             new System.Numerics.Vector2(Mathf.Sin(angle),Mathf.Cos(angle)));
    }
    void PreviewControls() {
        if(clearPreviewFocus){GUI.FocusControl(null);clearPreviewFocus=false;}
        GUI.skin.label.alignment=TextAnchor.MiddleCenter;
        GUI.skin.label.fontSize=23;GUI.skin.button.fontSize=23;
        Panel(24,26,291,64);
        Label(24,34,291,draft.silver?"여성 방랑자  ·  게임 모델":"남성 방랑자  ·  게임 모델");
        if(Button(985,26,268,"캐릭터 선택으로")) {
            inspecting=false;
#if UNITY_WEBGL && !UNITY_EDITOR
            AbyssResume();
#endif
        }
        if(Button(44,322,114,"좌 30°"))yaw-=30;
        if(Button(1122,322,114,"우 30°"))yaw+=30;
        if(Button(985,616,268,closeUp?"전신 보기":"얼굴과 갑옷 보기")) {
            quarterView=false;closeUp=!closeUp;
        }
        if(Button(985,535,268,quarterView?"모델 시점":"전투 시점")) {
            quarterView=!quarterView;closeUp=false;
        }
        for(int i=0;i<poseNames.Length;i++) {
            GUI.contentColor=i==previewPose?brass:Color.white;
            if(Button(335+i*154,616,145,poseNames[i])) {
                previewPose=i;poseStart=Time.unscaledTime;
            }
        }
        GUI.contentColor=Color.white;
        if(Button(24,616,268,"정면 보기"))yaw=0;
    }
    Choice draft;
    Font korean;
    Texture2D portraits;
    int details=-1;
#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")] static extern void AbyssSelect(string url,string current);
#endif
    void OpenSelection() {
        choosing=true;
        details=-1;
        draft=new Choice {name=p.name,silver=p.silver};
#if UNITY_WEBGL && !UNITY_EDITOR
        WebGLInput.captureAllKeyboardInput=false;
        var url=Application.streamingAssetsPath+"/Selection/index.html"+
            $"?game=1&hp={run.Max}&atk={run.Power}&def={run.Defense}&crit={run.Crit}&speed={run.Speed:0.##}&level={p.level}&silver={(p.silver?1:0)}"+(created?"&edit=1":"");
        AbyssSelect(url,p.name);
#else
        if(!portraits) {
            portraits=new Texture2D(2,2);
            portraits.LoadImage(System.IO.File.ReadAllBytes(System.IO.Path.Combine(Application.streamingAssetsPath,"Selection/wanderers.png")),true);
        }
#endif
    }
    [Preserve]
    public void ConfirmSelection(string json) {
        if(!choosing || run.stage!=Stage.Village)return;
        var selected=JsonUtility.FromJson<Choice>(json);
        if(selected==null || string.IsNullOrWhiteSpace(selected.name) || selected.name.Length>12) {
            OpenSelection();return;
        }
        p.name=selected.name.Trim();
        p.silver=selected.silver;
        created=true;
        choosing=false;
        Save();
#if UNITY_WEBGL && !UNITY_EDITOR
        WebGLInput.captureAllKeyboardInput=true;
#else
        if(portraits)Destroy(portraits);
        GUI.FocusControl(null);
#endif
    }
    void DrawSelection() {
        if(inspecting){PreviewControls();return;}
        Panel(0,0,1280,720);
#if !UNITY_WEBGL || UNITY_EDITOR
        GUI.skin.label.alignment=TextAnchor.MiddleCenter;
        GUI.skin.button.fontSize=21;GUI.skin.textField.fontSize=24;
        var gold=new Color(1,.82f,.56f);
        var muted=new Color(.68f,.71f,.78f);
        void Text(float x,float y,float w,string value,int size,Color color) {
            GUI.contentColor=color;GUI.skin.label.fontSize=size;
            Label(x,y,w,value);
            GUI.contentColor=Color.white;
        }
        for(int i=0;i<2;i++) {
            float x=40+330*i;
            bool selected=draft.silver==(i==1);
            GUI.color=selected?gold:new Color(.27f,.29f,.34f);
            GUI.DrawTexture(new Rect(x,86,310,548),Texture2D.whiteTexture);
            GUI.color=Color.white;
            Panel(x+3,89,304,542);
            GUI.DrawTextureWithTexCoords(new Rect(x+5,91,300,400),portraits,new Rect(.5f*i,0,.5f,1));
            Text(x,507,310,i==0?"남성 방랑자":"여성 방랑자",27,Color.white);
            Text(x,562,310,selected?"선택됨":"선택하기",21,selected?gold:muted);
            if(GUI.Button(new Rect(x+14,425,52,52),"i"))details=details==i?-1:i;
            if(GUI.Button(new Rect(x,86,310,548),GUIContent.none,GUIStyle.none)) {
                draft.silver=i==1;details=-1;
            }
        }
        Text(715,102,510,"심연의 방랑자",44,gold);
        Text(715,166,510,"당신의 방랑자를 선택하세요.",23,muted);
        Text(715,226,510,"캐릭터 이름  ·  최대 12자",21,Color.white);
        draft.name=GUI.TextField(new Rect(755,279,430,52),draft.name,12);
        for(int i=0;i<3;i++) {
            float x=748+150*i;
            Text(x,371,144,i==0?"체력":i==1?"공격력":"방어력",20,muted);
            Text(x,412,144,(i==0?run.Max:i==1?run.Power:run.Defense).ToString(),30,gold);
        }
        Text(715,455,510,$"치명타 {run.Crit}%    이동 속도 {run.Speed:0.##}    레벨 {p.level}",18,muted);
        GUI.enabled=!string.IsNullOrWhiteSpace(draft.name);
        GUI.backgroundColor=gold;
        if(Button(754,511,432,created?"변경 사항 저장":"여정 시작"))ConfirmSelection(JsonUtility.ToJson(draft));
        GUI.enabled=true;GUI.backgroundColor=Color.white;
        if(Button(754,580,432,"게임 모델 보기"))PreviewSelection(draft.silver?"1":"0");
        if(details>=0)Text(60,644,1160,(details==0?"짙은 갈색 머리와 낡은 은빛 견갑":"묶은 은발과 날렵한 은빛 경갑")+"  ·  두 방랑자의 전투 성능은 같습니다.",21,gold);
#endif
    }
}
}
