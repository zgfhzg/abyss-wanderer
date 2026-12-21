using UnityEngine;
using UnityEditor;
using Abyss;
using V=System.Numerics.Vector2;

public static class RunChecks {
    static void Check(bool ok,string label) {
        if(!ok)throw new System.Exception("Failed: "+label);
    }
    static void Wait(Run r,int frames) {
        for(int i=0;i<frames;i++)r.Step(default,1f/60);
    }
    [MenuItem("Abyss/Run checks")]
    public static void Test() {
        var b=JsonUtility.FromJson<Balance>(Resources.Load<TextAsset>("Balance").text);
        var p=new Profile{name="A",silver=true};
        var r=new Run(b,p,123);
        r.Start();
        Wait(r,60);
        r.Step(new Command{spin=true},.016f);
        Wait(r,30);
        r.Step(new Command{attack=true},.016f);
        Check(r.stage==Stage.Reward && p.level==2 && r.loot.Count>0,"first room");
        Check(r.offers[0]!=r.offers[1] && r.offers[1]!=r.offers[2] && r.offers[0]!=r.offers[2],"offers");
        r.Choose(0);
        Check(r.floor==2 && p.best==2,"advance");
        r.coins=19;
        Wait(r,3600);
        Check(r.stage==Stage.Dead && p.gold==9 && p.level==2 && p.swords.Count==1,"death");
        foreach(int n in r.buffs)Check(n==0,"relic reset");
        r.Start();
        r.Step(new Command{dodge=true},.01f);
        Check(r.charges==1 && r.dash>.28f,"dodge");
        Wait(r,20);
        r.Step(new Command{dodge=true},.01f);
        Check(r.charges==0,"second dodge");
        Wait(r,162);
        Check(r.charges==1,"serial recharge");
        r.Start();
        var enemy=r.foes[0];
        enemy.pos=r.pos-V.UnitY;
        enemy.aim=V.UnitY;enemy.wind=.01f;enemy.pattern=0;
        r.Step(new Command{parry=true},.02f);
        Check(r.hp==r.Max && r.foes.Count==1 && r.guardCd==3,"counter");
        b.power=5000;b.reach=50;
        for(int f=1;f<=11;f++) {
            Check(r.floor==f && r.stage==Stage.Fight,"room "+f);
            if(f%5==0)Check(r.foes[0].kind==(f==5?3:4),"boss");
            for(int j=0;j<10 && r.stage==Stage.Fight;j++) {
                r.Step(new Command{attack=true},.016f);Wait(r,30);
            }
            Check(r.stage==Stage.Reward,"clear "+f);
            if(f==11)break;
            r.Choose(0);
            if(f==10) { Check(r.stage==Stage.Gate,"gate");r.Descend(); }
        }
        int gold=p.gold+r.coins,items=p.swords.Count+r.loot.Count;
        r.Return();r.Return();
        var copy=JsonUtility.FromJson<Profile>(JsonUtility.ToJson(p));
        Check(copy.silver && copy.name=="A" && copy.gold==gold && copy.swords.Count==items && items>1,"save");
        Debug.Log("Abyss checks passed");
    }
}
