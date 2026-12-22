using UnityEngine;
using V=System.Numerics.Vector2;

namespace Abyss {
/// Presentation only. Damage is observed after simulation, including lethal hits.
public sealed class CombatArt {
    readonly Material material;
    readonly LineRenderer[] sparks=new LineRenderer[16], shade=new LineRenderer[7];
    readonly LineRenderer arc, echo, ring, dust;
    readonly AudioSource audio;
    readonly AudioClip swingSound, impactSound, dodgeSound, parrySound, hurtSound;
    readonly Vector3[] bladePath = new Vector3[18];
    int bladeCount, swings, dodges, parries, playerHealth;
    float hitStop, shake, wave, dustLife;
    Vector3 waveCenter, dustCenter;
    Color waveColor;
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
    public CombatArt(Material trace,GameObject owner) {
        audio=owner.AddComponent<AudioSource>();
        audio.playOnAwake=false;
        audio.spatialBlend=0;
        swingSound=Resources.Load<AudioClip>("Combat/Swing");
        impactSound=Resources.Load<AudioClip>("Combat/Impact");
        dodgeSound=Resources.Load<AudioClip>("Combat/Dodge");
        parrySound=Resources.Load<AudioClip>("Combat/Parry");
        hurtSound=Resources.Load<AudioClip>("Combat/Hurt");
        material=trace;
        arc=Line("Crescent",42,new Color(.61f,.24f,1),.33f);
        echo=Line("Afterimage",42,new Color(.58f,.39f,1,.6f),.14f);
        ring=Line("Shockwave",33,new Color(.67f,.39f,1),.085f);
        dust=Line("Dodge dust",33,new Color(.63f,.60f,.66f),.10f);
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
        swings=r.weaponSwings;dodges=r.dodges;parries=r.parryImpacts;playerHealth=r.hp;
        count=r.foes.Count;
        for(int i=0;i<count;i++) {
            targets[i]=r.foes[i];health[i]=targets[i].hp;
        }
    }
    void Sound(AudioClip clip,float volume) {
        if(clip)audio.PlayOneShot(clip,volume);
    }
    void Hit(Vector3 center,Color color,float strength) {
        waveCenter=center;waveColor=color;wave=.23f;
        hitStop=strength*.042f;shake=strength*.17f;
    }
    public void After(Run r) {
        bool attack=r.weaponSwings!=swings;
        bool parry=r.parryImpacts!=parries;
        if(attack) {
            life=.22f;spin=r.spinning;bladeCount=0;
            heading=Point(r.face);
            Sound(swingSound,.39f);
        }
        if(r.dodges!=dodges) {
            dustCenter=Point(r.pos);dustLife=.26f;
            Sound(dodgeSound,.56f);
        }
        if(parry) {
            Hit(Point(r.parryPoint),new Color(.42f,.90f,1),1.25f);
            Sound(parrySound,.66f);
        }
        if(r.hp<playerHealth) {
            Hit(Point(r.pos),new Color(1,.27f,.15f),.86f);
            Sound(hurtSound,.55f);
        }
        bool struck=false;
        for(int i=0;i<count;i++) {
            if(targets[i].hp>=health[i])continue;
            Vector3 point=Point(targets[i].pos);
            if(attack && !parry && !struck) {
                Hit(point,new Color(.73f,.42f,1),r.combo==3?1.15f:.73f);
                Sound(impactSound,.62f);struck=true;
            }
            for(int j=0;j<8;j++) {
                int k=next++%sparks.Length;
                origin[k]=point+Vector3.up*.88f;age[k]=.27f;
                sparks[k].startColor=sparks[k].endColor=parry?new Color(.45f,.9f,1):new Color(1,.61f,.20f);
                velocity[k]=Quaternion.Euler(0,j*137,0)*new Vector3(2+j*.32f,1+j%3,0);
            }
        }
    }
    public Vector3 CameraOffset(Camera camera) {
        float t=Time.unscaledTime;
        return (camera.transform.right*Mathf.Sin(t*109)+camera.transform.up*Mathf.Sin(t*147))*(shake*.34f);
    }
    public void TraceBlade(Transform blade) {
        if(life<=0 || spin || !blade) return;
        var point=blade.TransformPoint(new Vector3(.31f,-.74f,.87f));
        if(bladeCount==bladePath.Length) {
            System.Array.Copy(bladePath,1,bladePath,0,bladePath.Length-1);
            bladeCount--;
        }
        if(bladeCount==0 || (point-bladePath[bladeCount-1]).sqrMagnitude>.0002f)
            bladePath[bladeCount++]=point;
        arc.enabled=bladeCount>=2;
        if(!arc.enabled)return;
        arc.positionCount=bladeCount;
        for(int i=0;i<bladeCount;i++)arc.SetPosition(i,bladePath[i]);
    }
    void Circle(LineRenderer line, Vector3 center,float t,float radius,Color color) {
        line.enabled=t<1;
        if(!line.enabled)return;
        line.startColor=line.endColor=new Color(color.r,color.g,color.b,(1-t)*.78f);
        line.widthMultiplier=.12f*(1-t)+.02f;
        for(int i=0;i<line.positionCount;i++) {
            float angle=i*2*Mathf.PI/(line.positionCount-1);
            line.SetPosition(i,center+new Vector3(Mathf.Cos(angle)*radius,.037f,Mathf.Sin(angle)*radius));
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
        float paused=Mathf.Min(dt,hitStop);
        hitStop-=paused;
        shake=Mathf.Max(0,shake-dt);
        life=r.stage==Stage.Village?0:Mathf.Max(0,life-(dt-paused));
        arc.enabled=echo.enabled=life>0 && spin;
        wave=Mathf.Max(0,wave-dt);
        dustLife=Mathf.Max(0,dustLife-dt);
        float burst=1-wave/.23f;
        float skid=1-dustLife/.26f;
        Circle(ring,waveCenter,burst,.24f+1.7f*burst,waveColor);
        Circle(dust,dustCenter,skid,.18f+.94f*skid,new Color(.61f,.59f,.53f));
        Shader.SetGlobalVector("_CutLight",new Vector4(r.pos.X,.95f,r.pos.Y,life*4));
        if(life>0) {
            float t=Progress;
            float sweep=spin?360:180;
            float radius=spin?4:r.Reach;
            Vector3 center=Point(r.pos);
            float end=(t-.5f)*sweep;
            if(spin) {
            arc.positionCount=42;
            for(int j=0;j<42;j++) {
                float u=j/41f;
                float a=end-(1-u)*Mathf.Min(t,.64f)*sweep;
                Vector3 dir=Quaternion.Euler(0,a,0)*heading;
                Vector3 p=center+dir*radius+Vector3.up*(.65f+.35f*u);
                arc.SetPosition(j,p);echo.SetPosition(j,p-dir*.24f+Vector3.up*.12f);
            }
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
