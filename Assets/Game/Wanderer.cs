using UnityEngine;
using V=System.Numerics.Vector2;

namespace Abyss {
public partial class Wanderer:MonoBehaviour {
    public GameObject[] models;
    public Material trace;
    CombatArt art;
    Transform[,] arms=new Transform[7,10];
    const string Key="Abyss.v01";
    Run run;
    Profile p;
    Camera cam;
    GameObject[,] pool=new GameObject[7,10];
    GameObject[] live=new GameObject[7];
    LineRenderer[] lines=new LineRenderer[7];
    Transform room;
    int last=-1,npc;
    float scale;
    Vector2 origin;
    bool created;
    readonly string[] names={"슬라임","고블린","해골 궁수","감옥의 간수","망각의 수문장"};
    readonly string[] town={"발칸  ·  대장간","엘리아  ·  연구소","카일  ·  길드"};
    readonly Transform[] blades=new Transform[2],offhands=new Transform[2];
    void Start() {
        cam=Camera.main;
        created=PlayerPrefs.HasKey(Key);
        p=created ? JsonUtility.FromJson<Profile>(PlayerPrefs.GetString(Key)) : new Profile{name="",silver=true};
        run=new Run(JsonUtility.FromJson<Balance>(Resources.Load<TextAsset>("Balance").text),p,System.Environment.TickCount);
        korean=Resources.Load<Font>("NanumGothic");
        room=Instantiate(models[10]).transform;
        art=new CombatArt(trace);
        if(!created)OpenSelection();
        for(int i=0;i<7;i++) {
            var l=lines[i]=art.Line("Intent",33,i==0?new Color(.48f,.9f,1):new Color(1,.13f,.06f),.14f);
            l.loop=true;
        }
    }
    void Save() {
        PlayerPrefs.SetString(Key,JsonUtility.ToJson(p));PlayerPrefs.Save();
    }
    static Vector3 World(V v) => new Vector3(v.X,0,v.Y);
    void Show(int slot,int id,V at,V facing,float tilt=0) {
        if(!pool[slot,id]) {
            pool[slot,id]=Instantiate(models[id]);
            var root=pool[slot,id].transform;
            arms[slot,id]=root.Find("Blade");
            if(slot==0) {
                blades[id]=root.Find("Weapon");
                blades[id].SetParent(arms[slot,id],true);
                offhands[id]=Instantiate(blades[id],root.Find("Brand"),false);
                var h=blades[id].localPosition;
                offhands[id].localPosition=new Vector3(-h.x,h.y,h.z);
            }
        }
        if(slot==0) {
            blades[id].localScale=run.Weapon==1?new Vector3(2,1.05f,1.34f):run.Weapon==2?Vector3.one*.61f:Vector3.one;
            offhands[id].gameObject.SetActive(run.Weapon==2);
            offhands[id].localScale=new Vector3(-.61f,.61f,.61f);
        }
        var arm=arms[slot,id];
        if(arm) {
            float t=art.Progress;
            bool cut=slot==0 && run.stage!=Stage.Village && t<1;
            arm.localRotation=cut ? Quaternion.Euler((p.silver?-63:-45)*Mathf.Sin(t*Mathf.PI),Mathf.Lerp(-95,85,t),p.silver?22:9) : Quaternion.identity;
        }
        art.Shadow(slot,World(at),id==6?1.64f:.93f);
        var actor=pool[slot,id];
        if(live[slot]!=actor) {
            if(live[slot])live[slot].SetActive(false);
            live[slot]=actor;
        }
        actor.SetActive(true);
        actor.transform.SetPositionAndRotation(World(at),Quaternion.LookRotation(World(facing==V.Zero?V.UnitY:facing))*Quaternion.Euler(tilt,0,0));
    }
    void Outline(int i,V center,V axis,float radius,float arc=360,bool lane=false) {
        var line=lines[i];line.enabled=true;
        var side=new V(axis.Y,-axis.X);
        for(int j=0;j<=32;j++) {
            float a=(j/32f-.5f)*arc*Mathf.Deg2Rad;
            V pt=center+radius*(axis*Mathf.Cos(a)+side*Mathf.Sin(a));
            if(lane)pt=center+axis*(j<8||j>=24?0:7)+side*(j<16?.85f:-.85f);
            line.SetPosition(j,World(pt)+Vector3.up*.08f);
        }
    }
    void Update() {
        scale=Mathf.Min(Screen.width/1280f,Screen.height/720f);
        origin=new Vector2(Screen.width-1280*scale,Screen.height-720*scale)*.5f;
        if(choosing || Screen.width<Screen.height)return;
        bool fight=run.stage==Stage.Fight;
        if(fight) {
            art.Before(run);
            float previousSwing=run.swing;
            int kills=p.mastery;
            var c=Controls.Read(scale,origin);
            float dt=Mathf.Min(.1f,Time.deltaTime);
            int steps=Mathf.Max(1,Mathf.CeilToInt(dt*60));
            for(int j=0;j<steps;j++) {
                run.Step(c,dt/steps);
                c=new Command{move=c.move};
            }
            art.After(run,previousSwing);
            if(kills!=p.mastery || run.stage!=Stage.Fight)Save();
        }
        bool village=run.stage==Stage.Village;
        cam.transform.rotation=Quaternion.Euler(village?12:42,45,0);
        Vector3 focus=village ? Vector3.up*.98f : World(run.pos)*.58f+Vector3.up*.48f;
        cam.transform.position=focus-cam.transform.forward*32;
        cam.orthographicSize=(village?1.53f:6.4f)*Mathf.Max(1,1.63f/cam.aspect);
        art.Draw(run,Mathf.Min(Time.deltaTime,.06f));
        if(last!=run.layout) {
            last=run.layout;
            room.localScale=new Vector3((run.Width+.85f)/9,1,(run.Depth+.85f)/7);
        }
        Shader.SetGlobalVector("_VaultScale",new Vector4(room.localScale.x,room.localScale.z,run.path==PathKind.Elite?1:0,run.corruption*.01f));
        for(int i=0;i<7;i++)lines[i].enabled=false;
        int used=1;
        if(village) {
            Show(0,p.silver?1:0,new V(-.45f,.45f),new V(-.74f,-1));
            if(created) { Show(1,npc+7,new V(.45f,-.45f),new V(-1,-.68f));used++; }
        } else {
            Show(0,p.silver?1:0,run.pos,run.face,run.flash>0?-24:run.dash>0?47:run.swing*42);
            if(run.guard>0 || run.dash>0)Outline(0,run.pos,run.face,1);
            else if(run.reaction>0)Outline(0,run.detonation,V.UnitY,3*(1-run.reaction/.35f));
            lines[0].startColor=lines[0].endColor=run.reaction>0?new Color(1,.45f,.07f):new Color(.48f,.9f,1);

            foreach(var m in run.foes) {
                Show(used,m.kind+2,m.pos,m.wind>0?m.aim:run.pos-m.pos,m.flash>0?-32:m.wind>0?-14:0);
                if(m.wind>0) {
                    bool spot=m.pattern==1 || m.pattern==4;
                    Color warning=m.CanParry?new Color(1,.13f,.06f):new Color(1,.65f,.05f);
                    lines[used].startColor=lines[used].endColor=warning;
                    Outline(used,spot?m.target:m.pos,m.aim,spot?m.Radius:m.Range,m.pattern==0?180:360,m.Lane);
                }
                used++;
            }
        }
        for(int i=used;i<7;i++)if(live[i])live[i].SetActive(false);
    }
    bool Button(float x,float y,float w,string title) => GUI.Button(new Rect(x,y,w,62),title);
    void Label(float x,float y,float w,string text) => GUI.Label(new Rect(x,y,w,48),text);
    void Panel(float x,float y,float w,float h) {
        GUI.color=new Color(.045f,.055f,.11f,.94f);
        GUI.DrawTexture(new Rect(x,y,w,h),Texture2D.whiteTexture);
        GUI.color=Color.white;
    }
    void OnGUI() {
        if(scale<=0)return;
        GUI.matrix=Matrix4x4.TRS(origin,Quaternion.identity,Vector3.one*scale);
        GUI.skin.font=korean;
        if(choosing) { DrawSelection();return; }
        GUI.skin.button.fontSize=23;GUI.skin.label.fontSize=23;
        GUI.skin.textField.fontSize=28;GUI.skin.box.fontSize=22;
        GUI.skin.label.alignment=TextAnchor.MiddleCenter;
        GUI.skin.box.alignment=TextAnchor.MiddleCenter;
        GUI.backgroundColor=new Color(.45f,.7f,.83f);
        if(Screen.width<Screen.height) { Label(0,330,1280,"가로 화면으로 돌려 주세요");return; }
        var r=run;
        if(r.stage==Stage.Village) { Hub();return; }
        Panel(0,0,1280,88);
        Label(0,0,1280,$"{r.floor}층  ·  {paths[(int)r.path]} {r.roomIndex}      체력 {r.hp}/{r.Max}      Lv.{p.level}   경험치 {p.xp}/{r.Need}      {r.coins} G     장비 {r.loot.Count}     침식 {r.corruption}%");
        GUI.skin.label.fontSize=18;
        Label(0,40,1280,$"{types[r.Weapon]}    {r.combo}연타    ·    회피 {r.charges} / {r.b.charges}    ·    공격 {r.Power}    ·    방어 {r.Defense}"+(r.Boosted?"    ·    심연 보상 +25%":""));
        GUI.skin.label.fontSize=23;
        if(r.stage==Stage.Fight) {
            GUI.skin.label.fontSize=18;
            foreach(var m in r.foes) {
                var pt=cam.WorldToScreenPoint(World(m.pos)+Vector3.up*(m.kind>=3?3.5f:2.1f));
                GUI.contentColor=m.wind>0?m.CanParry?new Color(1,.48f,.35f):new Color(1,.82f,.2f):Color.white;
                Label(Mathf.Clamp((pt.x-origin.x)/scale-187,0,906),Mathf.Clamp((Screen.height-pt.y-origin.y)/scale-40,84,655),374,mutations[m.mutation]+names[m.kind]+" "+m.hp+(m.kind==4?" P"+m.Phase:"")+(m.wind>0?"  "+(m.kind==0?"도약":m.kind==2?"사격":attacks[m.pattern]):""));
            }
            GUI.contentColor=Color.white;
            GUI.skin.label.fontSize=23;
            if(Input.touchSupported || Application.isMobilePlatform) {
                GUI.Box(new Rect(70,460,180,180),"");
                GUI.Box(new Rect(130+Controls.thumb.x,520+Controls.thumb.y,60,60),"+");
                string[] labels={ "공격","회피 "+r.charges,"패링\n"+r.guardCd.ToString("0.0"),"회전\n"+r.q.ToString("0.0"),"회복\n"+r.e.ToString("0.0")};
                for(int i=0;i<5;i++) {
                    var a=Controls.Keys[i];float s=i==0?76:62;
                    GUI.Box(new Rect(a.x-s,a.y-s,s*2,s*2),labels[i]);
                }
            } else Label(0,657,1280,$"Space  회피 x{r.charges}  {r.reload:0.0}      우클릭  패링 {r.guardCd:0.0}      Q  회전 {r.q:0.0}      E  회복 {r.e:0.0}");
            return;
        }
        Results();
    }
}
}
