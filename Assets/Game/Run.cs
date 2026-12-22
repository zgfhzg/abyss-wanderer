using System;
using System.Collections.Generic;
using V = System.Numerics.Vector2;

namespace Abyss {
[Serializable] public class Balance {
    public int shopCost,health,power,defense,charges,heal,xpStep,xp,gold;
    public float speed,reach,interval,chain,recharge,iframe,dashSpeed,guard,guardCd,spinCd,healCd,drop,growth;
    public int[] enemyHp,damage;
    public float[] pace,warning;
}
[Serializable] public partial class Profile {
    public string name;
    public bool silver;
    public int level=1,xp,gold,best,mastery,equipped;
    public List<int> swords=new List<int>{0};
}
public struct Command {
    public V move;
    public bool attack,dodge,parry,spin,heal;
}
public enum Stage { Village, Fight, Reward, Gate, Dead, Returned, Route, Shop }
public class Enemy {
    public V pos,aim,target;
    public int kind,hp,max,pattern=-1;
    public float wind,rest,flash;
    public int mutation,sequence;
    public float slow,regen,burn,venom,pulse;
    public int stacks;
    public int Phase => kind!=4?1:hp*10<=max*3?3:hp*10<=max*7?2:1;
    public bool Rage => Phase==3 || mutation==1;
    public bool CanParry=>pattern!=4;
    public bool Lane=>pattern==2 || pattern==5;
    public float Radius=>pattern==4?1.25f:1.8f;
    public float Range => pattern==3 ? 4.6f : kind>=3 ? 3.1f : 1.65f;
    public bool Hits(V point) {
        V d=point-pos;
        switch(pattern) {
            case 1: case 4: return V.Distance(point,target)<=Radius;
            case 2: case 5: return V.Distance(d,aim*Math.Clamp(V.Dot(d,aim),0,7))<0.85f;
            case 3: return d.Length()<=Range;
            default: return d.Length()<=Range && V.Dot(d,aim)>=-0.1f;
        }
    }
}
public partial class Run {
    public readonly Balance b;
    public readonly Profile p;
    readonly Random rng;
    public readonly List<Enemy> foes=new List<Enemy>();
    public readonly List<Gear> loot=new List<Gear>();
    public readonly int[] buffs=new int[12], offers=new int[3];
    public Stage stage;
    public int floor,hp,coins,charges,combo,banked;
    public float dash,guard,reload,guardCd,q,e,flash,swing;
    public bool spinning;
    // Transient presentation counters. They do not affect combat or saves.
    public int parryImpacts { get; private set; }
    public int weaponSwings { get; private set; }
    public int dodges { get; private set; }
    public V parryPoint { get; private set; }
    public int layout;
    public float reaction;
    public V detonation;
    public V pos,face=V.UnitY;
    V direction;
    float chain,delay;
    public int Max => b.health+5*(p.level-1)+20*buffs[1]+8*p.stats[3]+12*p.traits[1]+slots[1]*3+slots[3]*4;
    public int Power => b.power+p.level-1+Training/2+slots[0]+slots[5]/2+2*p.stats[0]+3*p.traits[0]+5*buffs[0];
    public int Defense => b.defense+3*buffs[4]+p.stats[3]/3+slots[3]/4;
    public int Need => b.xpStep+10*(p.level-1);
    public float Width => layout==2?6:8;
    public float Depth => layout==1?5:6;
    public Run(Balance data,Profile player,int seed) { b=data;p=player;rng=new Random(seed);p.Restore();Refresh(); }
    public void Start(int from=1) {
        if(from<1 || from>p.checkpoint+1 || (from-1)%10!=0)return;
        Refresh();
        corruption=bonusUntil=stones=shards=cores=keptItems=lostItems=0;
        Array.Clear(buffs,0,buffs.Length);
        floor=from-1;coins=banked=0;
        loot.Clear();
        hp=Max;
        NextRoom();
    }
    void NextRoom() {
        floor++;
        p.best=Math.Max(p.best,floor);
        roomIndex=1;
        path=floor%5==0?PathKind.Boss:PathKind.Battle;
        Spawn();
    }
    void Spawn() {
        stage=Stage.Fight;
        foes.Clear();
        layout=floor==1?1:path==PathKind.Boss?0:rng.Next(3);
        pos=new V(0,floor==1?-2:-3);
        reaction=0;
        face=V.UnitY;
        charges=b.charges;
        combo=0;
        flash=swing=delay=chain=dash=guard=reload=guardCd=q=e=0;
        bool boss=floor%5==0;
        bool elite=path==PathKind.Elite;
        int count=boss?1:elite?2:Math.Min(6,2+(floor-1)/2);
        int rotation=floor==1?0:rng.Next(3);
        for(int i=0;i<count;i++) {
            int k=boss ? (floor%10==0 ? 4 : 3) : (i+rotation)%3;
            int life=(int)(b.enemyHp[k]*Threat*(elite?1.8f:1)*(boss?1:1+.12f*Math.Min(9,floor-1)));
            int mod=boss?0:elite || (floor>5 && rng.Next(100)<Math.Min(75,floor+corruption))?rng.Next(1,5):0;
            V spawn=new V((i-(count-1)*.5f)*1.8f,2+i%2);
            if(!boss && floor>1) {
                float angle=(float)(Math.PI*(i+.5)/count);
                spawn=new V((Width-1)*(float)Math.Cos(angle),(Depth-1)*(float)Math.Sin(angle));
                if(layout==1)spawn.Y-=1;
                if(layout==2)spawn.X*=.62f;
            }
            foes.Add(new Enemy{mutation=mod,kind=k,max=life,hp=life,pos=spawn});
        }
    }
    public void Choose(int i) {
        if(stage!=Stage.Reward)return;
        int id=offers[i];
        buffs[id]++;
        hp=Math.Min(Max,hp+12+(id==1?20:0));
        if(floor%10==0)stage=Stage.Gate;
        else NextRoom();
    }
    public void Descend() {
        if(stage==Stage.Gate) {
            bonusUntil=floor+10;
            corruption=Math.Min(100,corruption+25);
            NextRoom();
        }
    }
    public void Return() {
        if(stage==Stage.Gate || (stage==Stage.Reward && floor%10!=0)) Finish(false);
    }
    void Finish(bool dead) {
        banked=dead ? coins/2 : coins;
        p.gold+=banked;
        keptItems=dead?loot.Count/2:loot.Count;
        lostItems=loot.Count-keptItems;
        for(int i=0;i<keptItems;i++)p.bag.Add(loot[i]);
        if(!dead) { p.stones+=stones;p.shards+=shards;p.cores+=cores; }
        stones=shards=cores=corruption=bonusUntil=0;
        loot.Clear();
        coins=0;
        Array.Clear(buffs,0,buffs.Length);
        stage=dead ? Stage.Dead : Stage.Returned;
    }
    void Kill(Enemy m) {
        foes.Remove(m);
        p.mastery++;
        p.practice[Weapon]++;
        bool premium=path==PathKind.Elite || m.kind>=3;
        coins+=RewardAmount((b.gold+floor-1)*(premium?2:1));
        if(path==PathKind.Elite) { stones+=2;p.elites++; }
        if(m.kind>=3) { shards+=RewardAmount(m.kind==4?8:3);cores++;stones+=3; }
        p.xp+=b.xp;
        while(p.xp>=Need) { p.xp-=Need;p.level++;hp=Math.Min(Max,hp+20); }
        hp=Math.Min(Max,hp+4*buffs[2]);
        if(rng.NextDouble()<b.drop || (foes.Count==0 && (floor==1 || premium)))Drop(premium);
        if(foes.Count==0)CompleteRoom();
    }
    V Bound(V a) => V.Clamp(a,new V(-Width,-Depth),new V(Width,Depth));
    static V Unit(V a) => a.LengthSquared()<.0001f ? V.UnitY : V.Normalize(a);
    static void Tick(ref float n,float dt) { n=Math.Max(0,n-dt); }
    public void Step(Command c,float dt) {
        if(stage!=Stage.Fight)return;
        Tick(ref reaction,dt);Tick(ref delay,dt);Tick(ref chain,dt);Tick(ref dash,dt);Tick(ref guard,dt);
        Tick(ref guardCd,dt);Tick(ref q,dt);Tick(ref e,dt);Tick(ref flash,dt);Tick(ref swing,dt);
        if(charges<b.charges && (reload-=dt)<=0) {
            charges++;
            reload=charges<b.charges ? Recharge : 0;
        }
        if(c.move.LengthSquared()>1)c.move=Unit(c.move);
        if(c.move!=V.Zero) face=Unit(c.move);
        if(c.dodge && charges>0 && dash==0) {
            if(charges--==b.charges)reload=Recharge;
            dash=b.iframe;direction=face;guard=0;dodges++;
        }
        pos=Bound(pos+(dash>0 ? direction*b.dashSpeed : c.move*Speed)*dt);
        if(dash==0) {
            if(c.parry && guardCd==0) { guard=b.guard;guardCd=b.guardCd/(1+.04f*p.traits[2]); }
            if(c.heal && e==0) { hp=Math.Min(Max,hp+b.heal);e=b.healCd; }
            bool spin=c.spin && q==0;
            if(spin || (c.attack && delay==0)) {
                float near=float.MaxValue;
                foreach(var enemy in foes) {
                    V d=enemy.pos-pos;
                    if(d.Length()<near) { near=d.Length();face=Unit(d); }
                }
                spinning=spin;
                if(spin)q=b.spinCd/(1+.05f*buffs[11]);
                else { combo=chain>0 ? combo%3+1 : 1;chain=b.chain; }
                delay=b.interval*(combo==3 ? 1.35f : 1)*(Weapon==1?1.48f:Weapon==2?0.68f:1)/(1+.025f*p.stats[1]);
                bool bolt=!spin && combo==3 && Training>=20;
                swing=.18f;weaponSwings++;
                bool explode=false;
                for(int i=foes.Count-1;i>=0;i--) {
                    Enemy m=foes[i];
                    V d=m.pos-pos;
                    if(d.Length()>(spin?4:Reach) || (!spin && V.Dot(d,face)<0)) {
                        if(!bolt || V.Dot(d,face)<0 || V.Dot(d,face)>7 || Math.Abs(d.X*face.Y-d.Y*face.X)>.75f)continue;
                    }
                    int raw=Power+(spin?3*p.stats[2]+slots[2]+slots[7]+(Training>=5?6:0):0);
                    int hit=(int)(raw*(Weapon==1?1.55f:Weapon==2?0.76f:1));
                    if(spin || combo==3)hit*=2;
                    if(rng.Next(100)<Crit)hit+=hit/2;
                    if(m.mutation==2 && !spin && combo!=3)hit=hit*2/3;
                    if(buffs[5]>0)m.burn=2.1f;
                    if(buffs[6]>0) { m.venom=3.1f;m.stacks=Math.Min(5,m.stacks+1); }
                    if(buffs[7]>0)m.slow=1.6f;
                    if(buffs[8]>0 && rng.Next(5)==0)hit+=Power*buffs[8];
                    if(buffs[7]>0 && buffs[8]>0)hit+=hit/4;
                    if(!explode && m.burn>0 && m.venom>0 && (spin || combo==3)) {
                        explode=true;detonation=m.pos;reaction=.35f;
                    }
                    if(Grade>=4 && !spin && combo==3)hit+=Power;
                    m.hp-=Math.Max(1,hit);
                    m.flash=.12f;
                    m.pos=Bound(m.pos+Unit(d)*.22f);
                    if(m.hp<=0)Kill(m);
                }
                if(explode)for(int i=foes.Count-1;i>=0;i--) {
                    var m=foes[i];
                    if(V.Distance(m.pos,detonation)>3)continue;
                    m.hp-=Power;m.flash=.12f;
                    if(m.hp<=0)Kill(m);
                }
            }
        }
        for(int i=foes.Count-1;i>=0 && stage==Stage.Fight;i--) {
            int before=foes.Count;
            EnemyStep(foes[i],dt);
            if(foes.Count<before)break;
        }
    }
    void EnemyStep(Enemy m,float dt) {
        Tick(ref m.flash,dt);Tick(ref m.rest,dt);
        Tick(ref m.slow,dt);
        Tick(ref m.burn,dt);Tick(ref m.venom,dt);
        if(m.venom<=0)m.stacks=0;
        if((m.burn>0 || m.venom>0) && (m.pulse+=dt)>=.5f) {
            m.pulse-=.5f;
            m.hp-=(m.burn>0?2*buffs[5]:0)+m.stacks*buffs[6];
            if(m.hp<=0) { Kill(m);return; }
        }
        if(m.mutation==3 && (m.regen+=dt)>=2) { m.regen=0;m.hp=Math.Min(m.max,m.hp+Math.Max(1,m.max/18)); }
        if(m.rest>0)return;
        int k=m.kind;
        V d=pos-m.pos;
        if(m.wind<=0) {
            float range=k==2?7:k==4 && m.Phase>1?5:k>=3?2.6f:k==0?2.7f:k==1 && m.sequence%2==1?4:1.3f;
            if(d.Length()>range) {
                m.pos=Bound(m.pos+Unit(d)*b.pace[k]*dt*(m.Rage?1.5f:1)*(m.slow>0?0.55f:1));
                return;
            }
            int n=m.sequence++;
            if(k==4) {
                if(m.Phase==1)m.pattern=n%2;
                else if(m.Phase==2)m.pattern=n%4==0?2:n%4==3?3:5;
                else m.pattern=n%6==0?2:n%6==1?0:n%6==2?4:n%6==3?1:n%6==4?5:3;
                if((m.pattern==0 || m.pattern==1)&&d.Length()>3)m.pattern=2;
            } else if(k==3)m.pattern=n%3==2?4:n%3;
            else m.pattern=k==2?5:k==0?1:n%2==1?2:0;
            m.wind=b.warning[k]*(m.Rage?0.68f:1)*(m.pattern==4?1.35f:1);
            m.aim=Unit(d);m.target=pos;
            return;
        }
        if((m.wind-=dt)>0)return;
        bool hit=m.Hits(pos);
        if(m.pattern==2)m.pos=Bound(m.pos+m.aim*Math.Min(7,V.Distance(m.pos,m.target)+.55f));
        if(k==0)m.pos=m.target;
        if(k==2 && d.Length()<3)m.pos=Bound(m.pos-Unit(d)*1.5f);
        m.rest=k==4 && m.pattern==5?0.16f:m.Rage?0.4f:.85f;
        if(!hit || dash>0)return;
        if(guard>0 && m.CanParry) {
            parryImpacts++;parryPoint=m.pos;
            m.hp-=Power*(Training>=10?3:2);m.rest=1.6f;m.flash=.18f;
            if(buffs[10]>0) {
                for(int i=foes.Count-1;i>=0;i--) {
                    Enemy target=foes[i];
                    if(V.Distance(target.pos,pos)>4 && target!=m)continue;
                    target.hp-=Power*buffs[10];
                    if(buffs[7]>0)target.rest=2;
                    if(target.hp<=0)Kill(target);
                }
            } else if(m.hp<=0)Kill(m);
            return;
        }
        // Existing enemy damage is tuned against a defense rating of 10.
        const int referenceDefense=10;
        int attack=referenceDefense+(int)(b.damage[k]*Threat*(m.pattern==4?1.4f:1));
        hp-=Math.Max(1,attack-Defense);
        if(m.mutation==4)m.hp=Math.Min(m.max,m.hp+attack/3);
        flash=.24f;
        if(hp<=0) { hp=0;Finish(true); }
    }
}
}
