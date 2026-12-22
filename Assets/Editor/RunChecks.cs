#if UNITY_EDITOR
using UnityEngine;
using UnityEditor;
#else
using System.Text.Json;
#endif
using Abyss;
using V=System.Numerics.Vector2;

public static class RunChecks {
    static void Check(bool ok,string label) {
        if(!ok)throw new System.Exception("Failed: "+label);
    }
    static void Wait(Run r,int frames) {
        for(int i=0;i<frames;i++)r.Step(default,1f/60);
    }
#if UNITY_EDITOR
    [MenuItem("Abyss/Run checks")]
#else
    static readonly JsonSerializerOptions Options=new JsonSerializerOptions{IncludeFields=true,IgnoreReadOnlyProperties=true};
    static void Main()=>Test();
#endif
    public static void Test() {
#if UNITY_EDITOR
        var b=JsonUtility.FromJson<Balance>(Resources.Load<TextAsset>("Balance").text);
#else
        var json=System.IO.File.ReadAllText(System.IO.Path.Combine(System.AppContext.BaseDirectory,"Balance.json"));
        var b=JsonSerializer.Deserialize<Balance>(json,Options);
#endif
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
        int recovered=r.loot.Count/2;
        r.coins=19;
        Wait(r,3600);
        Check(r.stage==Stage.Dead && p.gold==9 && p.level==2 && p.bag.Count==1+recovered,"death");
        foreach(int n in r.buffs)Check(n==0,"relic reset");
        r.Start();
        r.Step(new Command{dodge=true},.01f);
        Check(r.charges==1 && r.dash>.28f && r.dodges==1,"dodge");
        Wait(r,20);
        r.Step(new Command{dodge=true},.01f);
        Check(r.charges==0 && r.dodges==2,"second dodge");
        Wait(r,162);
        Check(r.charges==1,"serial recharge");
        r.Start();
        var enemy=r.foes[0];
        enemy.pos=r.pos-V.UnitY;
        enemy.aim=V.UnitY;enemy.wind=.01f;enemy.pattern=0;
        r.Step(new Command{parry=true},.02f);
        Check(r.hp==r.Max && r.foes.Count==1 && r.guardCd==3 && r.parryImpacts==1,"counter");
        var synergy=new Run(b,new Profile(),19);
        synergy.Start();
        synergy.buffs[5]=synergy.buffs[6]=1;
        var target=synergy.foes[0];
        target.hp=target.max=1000;target.pos=synergy.pos+V.UnitY;
        synergy.Step(new Command{spin=true},.016f);
        Check(synergy.reaction>0 && target.stacks==1 && target.burn>0,"toxic explosion");
        int beforeBurn=target.hp;
        Wait(synergy,31);
        Check(target.hp<beforeBurn,"periodic damage");
        var duel=new Run(b,new Profile(),6);
        duel.Start();duel.foes.Clear();
        var keeper=new Enemy{kind=4,hp=30,max=100,pos=duel.pos+V.UnitY,pattern=4,wind=.01f,target=duel.pos};
        duel.foes.Add(keeper);
        duel.Step(new Command{parry=true},.016f);
        Check(duel.hp<duel.Max && keeper.hp==30 && duel.parryImpacts==0,"grab cannot be parried");
        keeper.wind=.01f;keeper.rest=0;int wounded=duel.hp;
        duel.Step(new Command{dodge=true},.016f);
        Check(duel.hp==wounded,"roll through grab");
        var gate=new Run(b,new Profile(),5);
        gate.Start();gate.floor=10;gate.stage=Stage.Gate;gate.shards=8;gate.coins=100;
        gate.Return();gate.Return();
        Check(gate.p.gold==100 && gate.p.shards==8 && gate.stage==Stage.Returned,"safe return");
        var loss=new Run(b,new Profile(),3);
        loss.Start();
        for(int i=0;i<5;i++)loss.loot.Add(new Gear{value=i});
        loss.hp=1;loss.coins=13;loss.stones=7;loss.buffs[1]=2;
        Wait(loss,300);
        Check(loss.p.bag.Count==3 && loss.p.stones==0 && loss.p.gold==6 && loss.lostItems==3,"partial recovery");
#if !UNITY_EDITOR
        BalanceProbe.Compare(b);
#endif
        b.power=5000;b.reach=50;
        for(int f=1;f<=11;f++) {
            Check(r.floor==f && r.stage==Stage.Fight,"room "+f);
            if(f%5==0)Check(r.foes[0].kind==(f==5?3:4),"boss");
            for(int j=0;j<10 && r.stage==Stage.Fight;j++) {
                r.Step(new Command{attack=true},.016f);Wait(r,30);
            }
            if(f>1 && f%5!=0) {
                Check(r.stage==Stage.Route && r.safe!=r.risk,"branch");
                r.Route(f%2==0);
                if(r.stage==Stage.Shop)r.Buy(0);
                for(int j=0;j<10 && r.stage==Stage.Fight;j++) {
                    r.Step(new Command{attack=true},.016f);Wait(r,30);
                }
            }
            Check(r.stage==Stage.Reward,"clear "+f);
            if(f==11)break;
            r.Choose(0);
            if(f==10) { Check(r.stage==Stage.Gate,"gate");r.Descend();Check(r.Boosted && r.bonusUntil==20 && p.checkpoint==10,"abyss"); }
        }
        int gold=p.gold+r.coins,items=p.bag.Count+r.loot.Count;
        r.Return();r.Return();
#if UNITY_EDITOR
        var copy=JsonUtility.FromJson<Profile>(JsonUtility.ToJson(p));
#else
        var copy=JsonSerializer.Deserialize<Profile>(JsonSerializer.Serialize(p,Options),Options);
#endif
        Check(copy.silver && copy.name=="A" && copy.gold==gold && copy.bag.Count==items && items>1,"save");
        var resumed=new Run(b,copy,9);
        resumed.Start(21);Check(resumed.stage==Stage.Village,"locked");
        resumed.Start(11);Check(resumed.floor==11 && !resumed.Boosted && resumed.corruption==0,"checkpoint");
        var legacy=new Profile{mastery=17,equipped=1};
        legacy.swords.Add(7);
        var check=new Run(b,legacy,8);
        Check(check.slots[0]==7 && legacy.practice[0]==17,"migration");
        legacy.stones=20;legacy.gold=500;legacy.shards=5;
        legacy.Forge(2);check.Refresh();
        Check(check.Weapon==2 && check.Crit==20 && legacy.gold==470,"daggers");
        var weapon=legacy.bag[2];
        legacy.Salvage(weapon);Check(legacy.bag.Count==3,"worn items protected");
        Check(legacy.Upgrade(weapon) && weapon.rank==1 && legacy.gold==450,"upgrade");
        weapon.rank=10;
        Check(!legacy.Upgrade(weapon) && legacy.gold==450,"requires core");
        legacy.Learn(0);Check(legacy.shards==3 && legacy.traits[0]==1,"traits");
        var boss=new Enemy{max=100,hp=71,kind=4};
        Check(boss.Phase==1,"phase 1");
        boss.hp=70;Check(boss.Phase==2,"phase 2");
        boss.hp=30;boss.pattern=4;
        Check(boss.Phase==3 && boss.Rage && !boss.CanParry,"rage grab");
        for(int path=0;path<=5;path++) {
            var route=new Run(b,new Profile(),32);
            route.Start();route.floor=2;route.stage=Stage.Route;route.foes.Clear();
            route.coins=100;route.safe=(PathKind)path;route.hp=60;
            route.Route(false);
            if(path==0 || path==4)Check(route.stage==Stage.Fight && route.foes.Count>0,"fight");
            if(path==1)Check(route.hp>60,"rest");
            if(path==2)Check(route.loot.Count==1,"treasure");
            if(path==3) {route.Buy(1);Check(route.hp==route.Max && route.coins==100-route.Price,"shop");}
            if(path==5)Check(route.corruption==15 && route.buffs[0]==1,"curse");
        }
#if UNITY_EDITOR
        Debug.Log("Abyss checks passed");
#else
        System.Console.WriteLine("Abyss simulation checks passed");
#endif
    }
}
