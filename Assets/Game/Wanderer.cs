using UnityEngine;
using V=System.Numerics.Vector2;

namespace Abyss {
public class Wanderer:MonoBehaviour {
    public GameObject[] models;
    public Material[] palette;
    const string Key="Abyss.v01";
    Run run;
    Profile p;
    Camera cam;
    GameObject[,] pool=new GameObject[7,10];
    GameObject[] live=new GameObject[7];
    LineRenderer[] lines=new LineRenderer[7];
    Transform room;
    int last=-1,page,npc;
    float scale;
    Vector2 origin;
    bool created;
    readonly string[] relics={"Ember   +5 ATK","Heart   +20 Max HP","Fang   +4 HP / kill","Gale   +0.6 speed","Iron   -3 damage"};
    readonly string[] names={"Slime","Goblin","Archer","Gaoler","Keeper of Oblivion"};
    readonly string[] town={"Valkan   /   Smith","Elia   /   Scholar","Kyle   /   Guild"};
    void Start() {
        cam=Camera.main;
        created=PlayerPrefs.HasKey(Key);
        p=created ? JsonUtility.FromJson<Profile>(PlayerPrefs.GetString(Key)) : new Profile{name="Wanderer"};
        run=new Run(JsonUtility.FromJson<Balance>(Resources.Load<TextAsset>("Balance").text),p,System.Environment.TickCount);
        room=new GameObject("Prison").transform;
        for(int x=-4;x<=4;x++)for(int z=-3;z<=3;z++) {
            var cell=Instantiate(models[10],room);
            cell.transform.localPosition=new Vector3(x,0,z);
            if(Mathf.Abs(x)==4 && z%2==0 || Mathf.Abs(z)==3 && x%2==0) {
                var pillar=Instantiate(models[10],cell.transform);
                pillar.transform.localPosition=Vector3.up*.73f;
                pillar.transform.localScale=new Vector3(.4f,6,.4f);
                var flame=Instantiate(models[10],cell.transform);
                flame.transform.localPosition=Vector3.up*1.6f;
                flame.transform.localScale=new Vector3(.19f,1.6f,.19f);
                flame.GetComponentInChildren<Renderer>().sharedMaterial=palette[9];
            }
        }
        StaticBatchingUtility.Combine(room.gameObject);
        for(int i=0;i<7;i++) {
            var l=lines[i]=new GameObject("Intent").AddComponent<LineRenderer>();
            l.widthMultiplier=.09f;l.sharedMaterial=palette[i==0?7:6];
            l.loop=true;l.positionCount=33;
        }
    }
    void Save() {
        PlayerPrefs.SetString(Key,JsonUtility.ToJson(p));PlayerPrefs.Save();
    }
    static Vector3 World(V v) => new Vector3(v.X,0,v.Y);
    void Show(int slot,int id,V at,V facing,float tilt=0) {
        if(!pool[slot,id])pool[slot,id]=Instantiate(models[id]);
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
        bool fight=run.stage==Stage.Fight;
        if(fight) {
            int kills=p.mastery;
            var c=Controls.Read(scale,origin);
            float dt=Mathf.Min(.1f,Time.deltaTime);
            int steps=Mathf.Max(1,Mathf.CeilToInt(dt*60));
            for(int j=0;j<steps;j++) {
                run.Step(c,dt/steps);
                c=new Command{move=c.move};
            }
            if(kills!=p.mastery || run.stage!=Stage.Fight)Save();
        }
        bool village=run.stage==Stage.Village;
        cam.orthographicSize=(village?3.3f:9.4f)*Mathf.Max(1,1.55f/cam.aspect);
        if(last!=run.floor) {
            last=run.floor;
            room.localScale=new Vector3((run.Width+.9f)/4,1,(run.Depth+.9f)/3);
        }
        for(int i=0;i<7;i++)lines[i].enabled=false;
        int used=1;
        if(village) {
            Show(0,p.silver?1:0,new V(-1,1),new V(-1,-1));
            if(created) { Show(1,npc+7,new V(.55f,-.55f),new V(-1,-1));used++; }
        } else {
            Show(0,p.silver?1:0,run.pos,run.face,run.flash>0?-24:run.dash>0?47:run.swing*170);
            if(run.guard>0 || run.dash>0)Outline(0,run.pos,run.face,1);
            else if(run.swing>0)Outline(0,run.pos,run.face,run.q>run.b.spinCd-.2f?4:run.b.reach,run.q>run.b.spinCd-.2f?360:180);
            foreach(var m in run.foes) {
                Show(used,m.kind+2,m.pos,m.wind>0?m.aim:run.pos-m.pos,m.flash>0?-32:m.wind>0?-14:0);
                if(m.wind>0)Outline(used,m.pattern==1?m.target:m.pos,m.aim,m.pattern==1?1.8f:m.Range,m.pattern==0?180:360,m.pattern==2);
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
        GUI.skin.button.fontSize=23;GUI.skin.label.fontSize=23;
        GUI.skin.textField.fontSize=28;GUI.skin.box.fontSize=22;
        GUI.skin.label.alignment=TextAnchor.MiddleCenter;
        GUI.skin.box.alignment=TextAnchor.MiddleCenter;
        GUI.backgroundColor=new Color(.45f,.7f,.83f);
        if(Screen.width<Screen.height) { Label(0,330,1280,"Rotate to landscape");return; }
        var r=run;
        if(r.stage==Stage.Village) {
            Panel(0,0,1280,88);
            GUI.contentColor=new Color(.99f,.79f,.48f);
            Label(0,20,1280,"A B Y S S   /   W A N D E R E R      +      "+(created?"LAST REFUGE":"CHOOSE YOUR WANDERER"));
            GUI.contentColor=Color.white;
            if(!created) {
                Panel(770,155,425,420);
                Label(800,182,365,"One blade. One descent.");
                p.name=GUI.TextField(new Rect(806,252,350,52),p.name,16);
                if(Button(806,330,169,(p.silver?"":"* ")+"Male"))p.silver=false;
                if(Button(986,330,170,(p.silver?"* ":"")+"Female"))p.silver=true;
                if(Button(806,447,350,"Enter refuge") && !string.IsNullOrWhiteSpace(p.name)) {
                    p.name=p.name.Trim();created=true;Save();
                }
                return;
            }
            Panel(30,138,355,435);Panel(873,138,375,435);
            Label(30,152,355,p.name+"   Lv."+p.level);
            Label(30,204,355,"Gold "+p.gold+"   /   Best F"+p.best);
            Label(30,255,355,"ATK "+r.Power+"   /   Mastery "+p.mastery);
            for(int i=0;i<3;i++)if(Button(54,319+78*i,307,town[i]))npc=i;
            if(npc==0) {
                Label(873,150,375,"One-handed swords");
                for(int i=0;i<4;i++) {
                    int index=page*4+i;
                    if(index<p.swords.Count && Button(896,210+i*70,328,(p.equipped==index?"Equipped":"Equip")+"   +"+p.swords[index])) {
                        p.equipped=index;Save();
                    }
                }
                if(Button(896,494,150,"<"))page=Mathf.Max(0,page-1);
                if(Button(1075,494,149,">"))page=Mathf.Min((p.swords.Count-1)/4,page+1);
            } else Label(873,297,375,npc==1?"Relics fade on return.":"Parry as the red mark fades.");
            if(Button(435,610,410,"Descend   /   Floor 1")) { r.Start();Save(); }
            return;
        }
        Panel(0,0,1280,76);
        Label(0,12,1280,$"PRISON   F{r.floor}      HP {r.hp}/{r.Max}      Lv.{p.level}   XP {p.xp}/{r.Need}      +{r.coins} G      Swords {r.loot.Count}      Chain {r.combo}");
        if(r.stage==Stage.Fight) {
            foreach(var m in r.foes) {
                var pt=cam.WorldToScreenPoint(World(m.pos)+Vector3.up*(m.kind>=3?3.5f:2.1f));
                GUI.contentColor=m.wind>0?new Color(1,.48f,.35f):Color.white;
                Label((pt.x-origin.x)/scale-160,(Screen.height-pt.y-origin.y)/scale-40,320,names[m.kind]+" "+m.hp+(m.Rage?" II":""));
            }
            GUI.contentColor=Color.white;
            if(Input.touchSupported || Application.isMobilePlatform) {
                GUI.Box(new Rect(70,460,180,180),"");
                GUI.Box(new Rect(130+Controls.thumb.x,520+Controls.thumb.y,60,60),"+");
                string[] labels={"Strike","Roll "+r.charges,"Parry\n"+r.guardCd.ToString("0.0"),"Spin\n"+r.q.ToString("0.0"),"Heal\n"+r.e.ToString("0.0")};
                for(int i=0;i<5;i++) {
                    var a=Controls.Keys[i];float s=i==0?76:62;
                    GUI.Box(new Rect(a.x-s,a.y-s,s*2,s*2),labels[i]);
                }
            } else Label(0,657,1280,$"Space  Roll x{r.charges}  {r.reload:0.0}      RMB  Parry {r.guardCd:0.0}      Q  Spin {r.q:0.0}      E  Heal {r.e:0.0}");
            return;
        }
        Panel(190,165,900,400);
        if(r.stage==Stage.Reward) {
            Label(190,198,900,"FLOOR CLEARED   /   Choose one relic to continue");
            for(int i=0;i<3;i++)if(Button(209+i*290,320,280,relics[r.offers[i]])) {
                r.Choose(i);Save();return;
            }
            if(r.floor%10!=0 && Button(480,449,320,"Return with loot")) { r.Return();Save(); }
        } else if(r.stage==Stage.Gate) {
            Label(190,230,900,"THE ABYSS OPENS");
            if(Button(300,345,320,"Safe return")) { r.Return();Save(); }
            if(Button(660,345,320,"Enter abyss")) { r.Descend();Save(); }
        } else {
            Label(190,238,900,(r.stage==Stage.Dead?"FALLEN":"RETURNED")+"   /   Banked "+r.banked+" gold");
            if(Button(460,355,360,"Back to refuge"))r.stage=Stage.Village;
        }
    }
}
}
