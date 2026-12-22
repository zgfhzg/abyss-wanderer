using UnityEngine;
using V=System.Numerics.Vector2;

namespace Abyss {
public partial class Wanderer:MonoBehaviour {
    public GameObject[] models;
    public Material trace;
    CombatArt art;
    RenderQuality renderQuality;
    readonly Transform[,] arms=new Transform[7,10];
    readonly Transform[,] bodies=new Transform[7,10];
    readonly Transform[,] leftArms=new Transform[7,10];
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
        ApplyArmor();
        korean=Resources.Load<Font>("NanumGothic");
        room=Instantiate(models[10]).transform;
        art=new CombatArt(trace,gameObject);
        renderQuality=new RenderQuality(cam);
        if(!created)OpenSelection();
        for(int i=0;i<7;i++) {
            var l=lines[i]=art.Line("Intent",33,i==0?new Color(.48f,.9f,1):new Color(1,.13f,.06f),.14f);
            l.loop=true;
        }
    }
    static readonly Color[] plateColors={
        Color.white,new Color(.82f,1.08f,.97f),new Color(.75f,.94f,1.24f),
        new Color(1.02f,.79f,1.21f),new Color(1.32f,1.09f,.72f),
        new Color(1.31f,.72f,.69f),new Color(.67f,.56f,1.26f)
    };
    void ApplyArmor() {
        Color tint=Color.white;
        foreach(var gear in p.bag)if(gear.worn && gear.slot==3) {
            tint=plateColors[Mathf.Clamp(gear.grade,0,plateColors.Length-1)]*(1+.008f*gear.rank);
            break;
        }
        Shader.SetGlobalVector("_PlateTint",new Vector4(tint.r,tint.g,tint.b,1));
    }
    void Save() {
        PlayerPrefs.SetString(Key,JsonUtility.ToJson(p));PlayerPrefs.Save();
    }
    static Vector3 World(V v) => new Vector3(v.X,0,v.Y);
    // Cached once per prefab. Only presentation transforms move, never the simulation.
    sealed class Gait {
        readonly Transform right,left,kneeR,kneeL,free,body;
        public Gait(Transform root) {
            right=root.Find("ThighR");left=root.Find("ThighL");
            kneeR=root.Find("ShinR");kneeL=root.Find("ShinL");
            kneeR.SetParent(right,true);kneeL.SetParent(left,true);
            free=root.Find("Brand");body=root.Find("Body");
            free.SetParent(body,true);
            root.Find("Blade").SetParent(body,true);
        }
        public void Pose(float phase,float amount,Transform sword,float cutTime,bool guard,bool fighting) {
            float stride=Mathf.Sin(phase)*amount;
            float lift=Mathf.Cos(phase)*amount;
            right.localRotation=Quaternion.Euler(-29*stride-8*amount,0,0);
            left.localRotation=Quaternion.Euler(29*stride-8*amount,0,0);
            kneeR.localRotation=Quaternion.Euler(43*Mathf.Max(0,lift),0,0);
            kneeL.localRotation=Quaternion.Euler(43*Mathf.Max(0,-lift),0,0);
            float breath=Mathf.Sin(Time.time*2.3f);
            body.localPosition=Vector3.up*(.006f*breath+.019f*Mathf.Abs(stride));
            bool cutting=cutTime<1;
            float swing=cutting ? Mathf.Sin(cutTime*Mathf.PI) : 0;
            float twist=cutting ? Mathf.Lerp(-36,38,cutTime)*swing : 0;
            body.localRotation=Quaternion.Euler(0,twist+(fighting?-9:0)+4*stride,0);
            free.localRotation=Quaternion.Euler(-19*stride+breath+31*swing,-13*swing,-6-12*swing);
            if(!cutting)sword.localRotation=guard?Quaternion.Euler(-78,-42,8):
                Quaternion.Euler(13*stride-2+breath-(fighting?16:0),fighting?19:0,6);
        }
    }
    readonly Gait[] gait=new Gait[2];
    float phase,motion;
    void Show(int slot,int id,V at,V facing,float tilt=0,Enemy enemy=null) {
        if(!pool[slot,id]) {
            pool[slot,id]=Instantiate(models[id]);
            var root=pool[slot,id].transform;
            arms[slot,id]=root.Find("Blade");
            bodies[slot,id]=root.Find("Body");
            leftArms[slot,id]=root.Find("Brand");
            if(slot==0) {
                gait[id]=new Gait(root);
                blades[id]=root.Find("Weapon");
                blades[id].SetParent(arms[slot,id],true);
                offhands[id]=Instantiate(blades[id],root.Find("Body/Brand"),false);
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
            if(cut) {
                float weight=Mathf.Sin(t*Mathf.PI);
                float direction=run.combo==2?-1:1;
                float arc=direction*Mathf.SmoothStep(-100,76,t);
                float chop=run.combo==3?Mathf.Lerp(-100,24,t):-54;
                arm.localRotation=Quaternion.Euler((chop-(p.silver?6:0))*weight,
                    Mathf.Lerp(19,arc,Mathf.Sqrt(weight)),6+(p.silver?16:10)*weight);
            } else arm.localRotation=Quaternion.identity;
            if(slot==0)gait[id].Pose(phase,motion,arm,cut?t:1,run.stage==Stage.Fight && run.guard>0,run.stage==Stage.Fight);
        }
        art.Shadow(slot,World(at),id==6?1.64f:.93f);
        var actor=pool[slot,id];
        if(live[slot]!=actor) {
            if(live[slot])live[slot].SetActive(false);
            live[slot]=actor;
        }
        if(enemy!=null) {
            float hit=Mathf.Clamp01(enemy.flash/.18f);
            float anticipation=enemy.wind>0 ? Mathf.Clamp01(1-enemy.wind/.7f) : 0;
            float pulse=Mathf.Sin(Time.time*(enemy.wind>0?11f:5.3f)+slot)*.045f;
            if(enemy.kind==0) {
                float height=1+pulse-anticipation*.22f-hit*.16f;
                actor.transform.localScale=new Vector3(2-height,height,2-height);
            } else {
                var torso=bodies[slot,id];
                if(torso)torso.localPosition=Vector3.up*(Mathf.Abs(pulse)*.55f-anticipation*.05f);
                if(arm)arm.localRotation=Quaternion.Euler(-16-anticipation*68+hit*26,pulse*215,-11);
                var left=leftArms[slot,id];
                if(left)left.localRotation=Quaternion.Euler(pulse*130-anticipation*25+hit*23,15,6);
            }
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
        if(choosing) {
            if(inspecting)RenderPreview();
            return;
        }
        if(Screen.width<Screen.height)return;
        var previousPosition=run.pos;
        bool fight=run.stage==Stage.Fight;
        if(fight) {
            art.Before(run);
            int kills=p.mastery;
            var c=Controls.Read(scale,origin);
            float dt=Mathf.Min(.1f,Time.deltaTime);
            int steps=Mathf.Max(1,Mathf.CeilToInt(dt*60));
            for(int j=0;j<steps;j++) {
                run.Step(c,dt/steps);
                c=new Command{move=c.move};
            }
            art.After(run);
            if(kills!=p.mastery || run.stage!=Stage.Fight)Save();
        }
        float distance=fight && run.dash<=0 ? (run.pos-previousPosition).Length() : 0;
        phase=Mathf.Repeat(phase+distance*3.7f,Mathf.PI*2);
        motion=Mathf.MoveTowards(motion,distance>.0001f?1:0,Time.deltaTime*12);
        bool village=run.stage==Stage.Village;
        cam.transform.rotation=Quaternion.Euler(village?7:39,45,0);
        Vector3 focus=village ? Vector3.up*.98f : World(run.pos)*.73f+Vector3.up*.48f;
        cam.transform.position=focus-cam.transform.forward*32+art.CameraOffset(cam);
        cam.orthographicSize=(village?1.43f:4.8f)*Mathf.Max(1,1.63f/cam.aspect);
        art.Draw(run,Mathf.Min(Time.deltaTime,.06f));
        if(last!=run.layout) {
            last=run.layout;
            room.localScale=new Vector3((run.Width+.85f)/9,1,(run.Depth+.85f)/7);
        }
        Shader.SetGlobalVector("_VaultScale",new Vector4(room.localScale.x,room.localScale.z,run.path==PathKind.Elite?1:0,run.corruption*.01f));
        for(int i=0;i<7;i++)lines[i].enabled=false;
        int used=1;
        if(village) {
            Show(0,p.silver?1:0,new V(-.49f,.49f),new V(-.31f,-1));
            if(created) { Show(1,npc+7,new V(.27f,-.27f),new V(-1,-.68f));used++; }
        } else {
            Show(0,p.silver?1:0,run.pos,run.face,run.flash>0?-14:run.dash>0?26:run.swing*32);
            art.TraceBlade(blades[p.silver?1:0]);
            if(run.guard>0 || run.dash>0)Outline(0,run.pos,run.face,1);
            else if(run.reaction>0)Outline(0,run.detonation,V.UnitY,3*(1-run.reaction/.35f));
            lines[0].startColor=lines[0].endColor=run.reaction>0?new Color(1,.45f,.07f):new Color(.48f,.9f,1);

            foreach(var m in run.foes) {
                Show(used,m.kind+2,m.pos,m.wind>0?m.aim:run.pos-m.pos,m.flash>0?-25:m.wind>0?-12:0,m);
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
    static readonly Color brass=new Color(.91f,.75f,.47f,.94f);
    static readonly Color glass=new Color(.025f,.036f,.071f,.79f);
    static void Fill(float x,float y,float w,float h,Color tint,float radius=0) {
        GUI.DrawTexture(new Rect(x,y,w,h),Texture2D.whiteTexture,ScaleMode.StretchToFill,true,0,tint,0,radius);
    }
    static void Disc(float x,float y,float radius,Color ring) {
        Fill(x-radius,y-radius,2*radius,2*radius,ring,radius);
        Fill(x-radius+2,y-radius+2,2*radius-4,2*radius-4,glass,radius-2);
    }
    void Status(Run r) {
        GUI.skin.label.fontSize=19;
        Fill(22,18,314,82,glass,9);
        Fill(38,59,282,10,new Color(.24f,.085f,.11f));
        Fill(38,59,282*Mathf.Clamp01((float)r.hp/r.Max),10,new Color(.82f,.22f,.25f));
        Fill(38,77,282*Mathf.Clamp01((float)p.xp/r.Need),4,brass);
        Label(25,15,307,$"Lv.{p.level}    체력 {r.hp}/{r.Max}    경험치 {p.xp}/{r.Need}");
        Fill(476,18,328,49,glass,8);
        GUI.contentColor=brass;
        Label(476,18,328,$"제 {r.floor}층    /    {paths[(int)r.path]} {r.roomIndex}    ·    침식 {r.corruption}%");
        Fill(966,18,294,48,glass,8);
        Label(966,18,294,$"{r.coins} G    ·    장비 {r.loot.Count}    ·    {r.combo}연타");
        GUI.contentColor=Color.white;
        GUI.skin.label.fontSize=16;
        Label(22,92,314,$"{types[r.Weapon]}    공격 {r.Power}    방어 {r.Defense}");
        if(r.Boosted)Label(476,63,328,"심연 보상 +25%");
        GUI.skin.label.fontSize=23;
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
        if(r.stage==Stage.Village) {
            Hub();
            if(GUI.Button(new Rect(1006, 73, 247, 40), renderQuality.Full?"그래픽  ·  높음":"그래픽  ·  낮음"))
                renderQuality.Toggle();
            return;
        }
        Status(r);
        if(r.stage==Stage.Fight) {
            GUI.skin.label.fontSize=18;
            foreach(var m in r.foes) {
                var pt=cam.WorldToScreenPoint(World(m.pos)+Vector3.up*(m.kind>=3?3.5f:2.1f));
                GUI.contentColor=m.wind>0?m.CanParry?new Color(1,.48f,.35f):new Color(1,.82f,.2f):Color.white;
                float x=Mathf.Clamp((pt.x-origin.x)/scale,96,1184);
                float y=Mathf.Clamp((Screen.height-pt.y-origin.y)/scale-48,95,640);
                Fill(x-48,y+39,96,4,glass);
                Fill(x-48,y+39,96*Mathf.Clamp01((float)m.hp/m.max),4,new Color(.92f,.37f,.22f));
                Label(x-187,y,374,mutations[m.mutation]+names[m.kind]+" "+m.hp+(m.kind==4?" P"+m.Phase:"")+(m.wind>0?"  "+(m.kind==0?"도약":m.kind==2?"사격":attacks[m.pattern]):""));
            }
            GUI.contentColor=Color.white;
            GUI.skin.label.fontSize=23;
            if(renderQuality.TouchInterface) {
                Disc(160,550,90,new Color(.61f,.69f,.83f,.28f));
                Disc(160+Controls.thumb.x,550+Controls.thumb.y,30,brass);
                string[] labels={ "공격","회피 "+r.charges,"패링\n"+r.guardCd.ToString("0.0"),"회전\n"+r.q.ToString("0.0"),"회복\n"+r.e.ToString("0.0")};
                for(int i=0;i<5;i++) {
                    var a=Controls.Keys[i];float s=i==0?76:62;
                    Disc(a.x,a.y,s-4,i==0?brass:new Color(.55f,.64f,.76f,.46f));
                    GUI.Label(new Rect(a.x-s,a.y-s,s*2,s*2),labels[i]);
                }
            } else Label(0,657,1280,$"Space  회피 x{r.charges}  {r.reload:0.0}      우클릭  패링 {r.guardCd:0.0}      Q  회전 {r.q:0.0}      E  회복 {r.e:0.0}");
            return;
        }
        Results();
    }
}
}
