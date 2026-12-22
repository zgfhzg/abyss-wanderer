using UnityEngine;
using V=System.Numerics.Vector2;

namespace Abyss {
/// Presentation only. Damage is observed after simulation, including lethal hits.
public sealed class CombatArt {
    readonly Material material;
    readonly LineRenderer[] sparks=new LineRenderer[16], shade=new LineRenderer[7];
    readonly LineRenderer arc,echo;
    readonly float[] age=new float[16];
    readonly Vector3[] origin=new Vector3[16],velocity=new Vector3[16];
    readonly Enemy[] targets=new Enemy[6];
    readonly int[] health=new int[6];
    int count,next;
    float life;
    bool spin;
    Vector3 heading;
    public float Progress=>1-life/.22f;
    static Vector3 Point(V p)=>new Vector3(p.X,0,p.Y);
    public CombatArt(Material trace) {
        material=trace;
        arc=Line("Crescent",42,new Color(.61f,.24f,1),.33f);
        echo=Line("Afterimage",42,new Color(.58f,.39f,1,.6f),.14f);
        for(int i=0;i<sparks.Length;i++)sparks[i]=Line("Ember",2,new Color(1,.56f,.15f),.066f);
        for(int i=0;i<shade.Length;i++) {
            var shadow=shade[i]=Line("Contact",2,new Color(.009f,.005f,.02f,.84f),.74f);
            shadow.alignment=LineAlignment.TransformZ;
            shadow.transform.rotation=Quaternion.Euler(90,0,0);
        }
    }
    public LineRenderer Line(string name,int n,Color color,float w) {
        var l=new GameObject(name).AddComponent<LineRenderer>();
        l.sharedMaterial=material;l.positionCount=n;l.enabled=false;
        l.startColor=l.endColor=color;l.widthMultiplier=w;
        l.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        return l;
    }
    public void Before(Run r) {
        count=r.foes.Count;
        for(int i=0;i<count;i++) {
            targets[i]=r.foes[i];health[i]=targets[i].hp;
        }
    }
    public void After(Run r,float previousSwing) {
        if(r.swing>previousSwing) {
            life=.22f;spin=r.spinning;
            heading=Point(r.face);
        }
        for(int i=0;i<count;i++) {
            if(targets[i].hp>=health[i])continue;
            Vector3 center=Point(targets[i].pos)+Vector3.up*.88f;
            for(int j=0;j<8;j++) {
                int k=next++%sparks.Length;
                origin[k]=center;age[k]=.27f;
                velocity[k]=Quaternion.Euler(0,j*137,0)*new Vector3(2+j*.32f,1+j%3,0);
            }
        }
    }
    public void Shadow(int slot,Vector3 point,float size) {
        var l=shade[slot];l.enabled=true;
        l.widthMultiplier=size*.84f;
        var offset=new Vector3(.46f,0,-.46f)*size;
        var center=point+Vector3.up*.025f;
        l.SetPosition(0,center-offset);l.SetPosition(1,center+offset);
    }
    public void Draw(Run r,float dt) {
        foreach(var l in shade)l.enabled=false;
        life=r.stage==Stage.Village?0:Mathf.Max(0,life-dt);
        arc.enabled=echo.enabled=life>0;
        Shader.SetGlobalVector("_CutLight",new Vector4(r.pos.X,.95f,r.pos.Y,life*4));
        if(life>0) {
            float t=Progress;
            float sweep=spin?360:180;
            float radius=spin?4:r.Reach;
            Vector3 center=Point(r.pos);
            float end=(t-.5f)*sweep;
            for(int j=0;j<42;j++) {
                float u=j/41f;
                float a=end-(1-u)*Mathf.Min(t,.64f)*sweep;
                Vector3 dir=Quaternion.Euler(0,a,0)*heading;
                Vector3 p=center+dir*radius+Vector3.up*(.65f+.35f*u);
                arc.SetPosition(j,p);echo.SetPosition(j,p-dir*.24f+Vector3.up*.12f);
            }
            arc.startColor=new Color(.32f,.09f,.81f,.05f);
            arc.endColor=new Color(.85f,.55f,1,1-t*t);
            echo.startColor=new Color(.18f,.05f,.58f,0);
            echo.endColor=new Color(.51f,.26f,1,.74f*(1-t));
            arc.startWidth=echo.startWidth=.005f;
            arc.endWidth=.46f*(1-t*t);echo.endWidth=.16f*(1-t*t);
        }
        for(int i=0;i<sparks.Length;i++) {
            var l=sparks[i];
            age[i]=Mathf.Max(0,age[i]-dt);
            l.enabled=age[i]>0 && r.stage!=Stage.Village;
            if(!l.enabled)continue;
            float t=.27f-age[i];
            Vector3 p=origin[i]+velocity[i]*t-Vector3.up*(9*t*t);
            l.SetPosition(0,p);l.SetPosition(1,p-velocity[i]*.052f);
            l.startWidth=.078f*age[i]/.27f;l.endWidth=.003f;
        }
    }
}
}
