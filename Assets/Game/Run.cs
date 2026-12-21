using System;
using System.Collections.Generic;
using V = System.Numerics.Vector2;

namespace Abyss {
[Serializable] public class Balance {
    public int health,power,charges,heal,xpStep,xp,gold;
    public float speed,reach,interval,chain,recharge,iframe,dashSpeed,guard,guardCd,spinCd,healCd,drop,growth;
    public int[] enemyHp,damage;
    public float[] pace,warning;
}
[Serializable] public class Profile {
    public string name;
    public bool silver;
    public int level=1,xp,gold,best,mastery,equipped;
    public List<int> swords=new List<int>{0};
}
public struct Command {
    public V move;
    public bool attack,dodge,parry,spin,heal;
}
public enum Stage { Village, Fight, Reward, Gate, Dead, Returned }
public class Enemy {
    public V pos,aim,target;
    public int kind,hp,max,pattern=-1;
    public float wind,rest,flash;
    public bool Rage => kind==4 && hp*2<=max;
    public float Range => pattern==3 ? 4.6f : kind>=3 ? 3.1f : 1.65f;
    public bool Hits(V point) {
        V d=point-pos;
        switch(pattern) {
            case 1: return V.Distance(point,target)<=1.8f;
            case 2: return V.Distance(d,aim*Math.Clamp(V.Dot(d,aim),0,7))<0.85f;
            case 3: return d.Length()<=Range;
            default: return d.Length()<=Range && V.Dot(d,aim)>=-0.1f;
        }
    }
}
public class Run {
    public readonly Balance b;
    public readonly Profile p;
    readonly Random rng;
    public readonly List<Enemy> foes=new List<Enemy>();
    public readonly List<int> loot=new List<int>();
    public readonly int[] buffs=new int[5], offers=new int[3];
    public Stage stage;
    public int floor,hp,coins,charges,combo,banked;
    public float dash,guard,reload,guardCd,q,e,flash,swing;
    public V pos,face=V.UnitY;
    V direction;
    float chain,delay;
    public int Max => b.health+5*(p.level-1)+20*buffs[1];
    public int Power => b.power+p.level-1+p.mastery/10+p.swords[p.equipped]+5*buffs[0];
    public int Need => b.xpStep+10*(p.level-1);
    public float Width => floor%3==2 ? 6 : 8;
    public float Depth => floor%3==1 ? 5 : 6;
    public Run(Balance data,Profile player,int seed) { b=data;p=player;rng=new Random(seed); }
    public void Start() {
        Array.Clear(buffs,0,buffs.Length);
        floor=coins=banked=0;
        loot.Clear();
        hp=Max;
        NextRoom();
    }
    void NextRoom() {
        floor++;
        p.best=Math.Max(p.best,floor);
        stage=Stage.Fight;
        foes.Clear();
        pos=new V(0,-2);
        face=V.UnitY;
        charges=b.charges;
        combo=0;
        flash=swing=delay=chain=dash=guard=reload=guardCd=q=e=0;
        bool boss=floor%5==0;
        int count=boss ? 1 : Math.Min(6,2+(floor-1)/2);
        for(int i=0;i<count;i++) {
            int k=boss ? (floor%10==0 ? 4 : 3) : (i+floor-1)%3;
            int life=(int)(b.enemyHp[k]*(1+b.growth*(floor-1)));
            foes.Add(new Enemy{kind=k,max=life,hp=life,pos=new V((i-(count-1)*.5f)*1.8f,2+i%2)});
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
    public void Descend() { if(stage==Stage.Gate)NextRoom(); }
    public void Return() {
        if(stage==Stage.Gate || (stage==Stage.Reward && floor%10!=0)) Finish(false);
    }
    void Finish(bool dead) {
        banked=dead ? coins/2 : coins;
        p.gold+=banked;
        if(!dead) p.swords.AddRange(loot);
        loot.Clear();
        coins=0;
        Array.Clear(buffs,0,buffs.Length);
        stage=dead ? Stage.Dead : Stage.Returned;
    }
    void Kill(Enemy m) {
        foes.Remove(m);
        p.mastery++;
        coins+=b.gold+floor-1;
        p.xp+=b.xp;
        while(p.xp>=Need) { p.xp-=Need;p.level++;hp=Math.Min(Max,hp+20); }
        hp=Math.Min(Max,hp+4*buffs[2]);
        if(rng.NextDouble()<b.drop || (foes.Count==0 && (floor==1 || m.kind>=3)))
            loot.Add(floor+rng.Next(1,5));
        if(foes.Count!=0)return;
        for(int i=0;i<3;i++) {
            int id;
            do { id=rng.Next(buffs.Length); } while(Array.IndexOf(offers,id,0,i)>=0);
            offers[i]=id;
        }
        stage=Stage.Reward;
    }
    V Bound(V a) => V.Clamp(a,new V(-Width,-Depth),new V(Width,Depth));
    static V Unit(V a) => a.LengthSquared()<.0001f ? V.UnitY : V.Normalize(a);
    static void Tick(ref float n,float dt) { n=Math.Max(0,n-dt); }
    public void Step(Command c,float dt) {
        if(stage!=Stage.Fight)return;
        Tick(ref delay,dt);Tick(ref chain,dt);Tick(ref dash,dt);Tick(ref guard,dt);
        Tick(ref guardCd,dt);Tick(ref q,dt);Tick(ref e,dt);Tick(ref flash,dt);Tick(ref swing,dt);
        if(charges<b.charges && (reload-=dt)<=0) {
            charges++;
            reload=charges<b.charges ? b.recharge : 0;
        }
        if(c.move.LengthSquared()>1)c.move=Unit(c.move);
        if(c.move!=V.Zero) face=Unit(c.move);
        if(c.dodge && charges>0 && dash==0) {
            if(charges--==b.charges)reload=b.recharge;
            dash=b.iframe;direction=face;guard=0;
        }
        pos=Bound(pos+(dash>0 ? direction*b.dashSpeed : c.move*(b.speed+.6f*buffs[3]))*dt);
        if(dash==0) {
            if(c.parry && guardCd==0) { guard=b.guard;guardCd=b.guardCd; }
            if(c.heal && e==0) { hp=Math.Min(Max,hp+b.heal);e=b.healCd; }
            bool spin=c.spin && q==0;
            if(spin || (c.attack && delay==0)) {
                float near=float.MaxValue;
                foreach(var enemy in foes) {
                    V d=enemy.pos-pos;
                    if(d.Length()<near) { near=d.Length();face=Unit(d); }
                }
                if(spin)q=b.spinCd;
                else { combo=chain>0 ? combo%3+1 : 1;chain=b.chain; }
                delay=b.interval*(combo==3 ? 1.35f : 1);
                swing=.18f;
                for(int i=foes.Count-1;i>=0;i--) {
                    Enemy m=foes[i];
                    V d=m.pos-pos;
                    if(d.Length()>(spin ? 4 : b.reach) || (!spin && V.Dot(d,face)<0))continue;
                    m.hp-=Power*(spin || combo==3 ? 2 : 1);
                    m.flash=.12f;
                    m.pos=Bound(m.pos+Unit(d)*.22f);
                    if(m.hp<=0)Kill(m);
                }
            }
        }
        for(int i=foes.Count-1;i>=0 && stage==Stage.Fight;i--) EnemyStep(foes[i],dt);
    }
    void EnemyStep(Enemy m,float dt) {
        Tick(ref m.flash,dt);Tick(ref m.rest,dt);
        if(m.rest>0)return;
        int k=m.kind;
        V d=pos-m.pos;
        if(m.wind<=0) {
            if(d.Length()>(k==2 ? 7 : k>=3 ? 2.6f : 1.3f)) {
                m.pos=Bound(m.pos+Unit(d)*b.pace[k]*dt*(m.Rage?1.5f:1));
                return;
            }
            m.pattern=k==2 ? 2 : k>=3 ? (m.pattern+1)%(k==3?2:4) : 0;
            m.wind=b.warning[k]*(m.Rage ? 0.68f:1);
            m.aim=Unit(d);m.target=pos;
            return;
        }
        if((m.wind-=dt)>0)return;
        bool hit=m.Hits(pos);
        if(m.pattern==2 && k==4)m.pos=Bound(m.pos+m.aim*7);
        m.rest=m.Rage ? 0.4f:.85f;
        if(!hit || dash>0)return;
        if(guard>0) {
            m.hp-=Power*2;m.rest=1.6f;m.flash=.18f;
            if(m.hp<=0)Kill(m);
            return;
        }
        hp-=Math.Max(1,(int)(b.damage[k]*(1+b.growth*(floor-1)))-3*buffs[4]);
        flash=.24f;
        if(hp<=0) { hp=0;Finish(true); }
    }
}
}
