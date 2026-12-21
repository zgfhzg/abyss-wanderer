using System;
using System.Collections.Generic;

namespace Abyss {
[Serializable] public sealed class Gear {
    public int slot,weapon,grade,value,rank;
    public bool worn;
    public int Bonus => value+rank*2+rank/5*3;
}
public partial class Profile {
    public int checkpoint,stones,shards,cores,contracts,elites;
    public int[] stats,traits,practice;
    public List<Gear> bag;
    public void Restore() {
        if(stats==null || stats.Length!=5)stats=new int[5];
        if(traits==null || traits.Length!=3)traits=new int[3];
        if(practice==null || practice.Length!=3)practice=new[]{mastery,0,0};
        if(bag==null)bag=new List<Gear>();
        if(bag.Count==0) {
            if(swords!=null)for(int i=0;i<swords.Count;i++)
                bag.Add(new Gear{value=swords[i],worn=i==equipped});
            if(bag.Count==0)bag.Add(new Gear{worn=true});
            if(!bag.Exists(g=>g.worn))bag[0].worn=true;
            if(swords!=null)swords.Clear();
        }
    }
    public int Points {
        get {
            int n=2*(level-1);
            foreach(int spent in stats)n-=spent;
            return n;
        }
    }
    public int UpgradeCost(Gear g)=>20+10*g.rank;
    public int StoneCost(Gear g)=>1+g.rank/5;
    public int CoreCost(Gear g)=>g.rank>=10?1:0;
    public bool Upgrade(Gear g) {
        if(!bag.Contains(g)||g.rank>=20||gold<UpgradeCost(g)||stones<StoneCost(g)||cores<CoreCost(g))return false;
        gold-=UpgradeCost(g);stones-=StoneCost(g);cores-=CoreCost(g);g.rank++;
        return true;
    }
    public void Equip(Gear g) {
        if(!bag.Contains(g))return;
        foreach(var item in bag)if(item.slot==g.slot)item.worn=item==g;
    }
    public void Salvage(Gear g) {
        if(!g.worn && bag.Remove(g))stones+=1+g.grade+g.rank/2;
    }
    public void Forge(int type) {
        if(type<0||type>=3||gold<30||stones<2)return;
        gold-=30;stones-=2;
        var g=new Gear{weapon=type,grade=1,value=5};
        bag.Add(g);Equip(g);
    }
    public void Learn(int branch) {
        int price=2+traits[branch];
        if(shards<price || traits[branch]>=10)return;
        shards-=price;traits[branch]++;
    }
    public void Claim() {
        if(elites<(contracts+1)*3)return;
        contracts++;stones+=3;gold+=50;
    }
}
public enum PathKind { Battle, Rest, Treasure, Shop, Elite, Curse, Boss }
public partial class Run {
    public int stones,shards,cores,corruption,bonusUntil,roomIndex;
    public int keptItems,lostItems;
    public PathKind path,safe,risk;
    public readonly int[] slots=new int[8];
    public int Weapon {get;private set;}
    public int Grade {get;private set;}
    public int Training=>1+p.practice[Weapon]/5;
    public int Crit=>Math.Min(80,5+p.stats[1]+slots[4]+(Weapon==2?15:0)+buffs[9]*7);
    public float Speed=>b.speed+.6f*buffs[3]+.04f*slots[6];
    public float Reach=>b.reach+(Weapon==1?.55f:Weapon==2?-.45f:0);
    public float Recharge=>b.recharge/(1+.04f*p.traits[2]);
    public bool Boosted=>floor>0 && floor<=bonusUntil;
    public float Threat=>1+b.growth*(floor-1)+.008f*corruption;
    public int Price=>b.shopCost+floor;
    public void Refresh() {
        Array.Clear(slots,0,slots.Length);
        foreach(var item in p.bag)if(item.worn) {
            slots[item.slot]=item.Bonus;
            if(item.slot==0) { Weapon=item.weapon;Grade=item.grade; }
        }
    }
    int RewardAmount(int n)=>Boosted?n+n/4:n;
    void Drop(bool premium=false) {
        int roll=rng.Next(100)+Math.Min(42,p.stats[4]+floor/3+corruption/4)+(premium?24:0);
        int grade=roll<45?0:roll<76?1:roll<93?2:roll<110?3:roll<128?4:floor<51?5:6;
        int slot=floor==1 && loot.Count==0?0:rng.Next(8);
        loot.Add(new Gear{slot=slot,weapon=slot==0 && floor>1?rng.Next(3):0,grade=grade,
            value=RewardAmount(floor+1+grade*2+rng.Next(3))});
    }
    void CompleteRoom() {
        if(roomIndex==1 && floor>1 && floor%5!=0) {
            safe=(PathKind)rng.Next(4);
            if(safe==PathKind.Shop && coins<Price)safe=PathKind.Rest;
            risk=rng.Next(100)<(floor>=6?75:50)?PathKind.Elite:PathKind.Curse;
            stage=Stage.Route;
            return;
        }
        if(floor%10==0)p.checkpoint=Math.Max(p.checkpoint,floor);
        for(int i=0;i<3;i++) {
            int id;
            do { id=rng.Next(buffs.Length); } while(Array.IndexOf(offers,id,0,i)>=0);
            offers[i]=id;
        }
        stage=Stage.Reward;
    }
    public void Route(bool dangerous) {
        if(stage!=Stage.Route)return;
        path=dangerous?risk:safe;
        roomIndex=2;
        switch(path) {
            case PathKind.Rest:hp=Math.Min(Max,hp+Max/3);break;
            case PathKind.Treasure:Drop(true);break;
            case PathKind.Shop:stage=Stage.Shop;return;
            case PathKind.Curse:
                corruption=Math.Min(100,corruption+15);
                hp=Math.Max(1,hp-Max/5);Drop(true);buffs[0]++;break;
            default:Spawn();return;
        }
        CompleteRoom();
    }
    public void Buy(int option) {
        if(stage!=Stage.Shop)return;
        if(option!=0) {
            if(coins<Price)return;
            coins-=Price;
            if(option==1)hp=Max;else Drop(true);
        }
        CompleteRoom();
    }
}
}
