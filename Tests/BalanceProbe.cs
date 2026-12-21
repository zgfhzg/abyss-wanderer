using Abyss;
using System;
using System.Linq;
using V=System.Numerics.Vector2;

// Deterministic inputs for offline regression only. Never linked into the player.
static class BalanceProbe {
    public static void Compare(Balance b) {
        for(int mode=0;mode<3;mode++) {
            int won=0,slow=0,fast=int.MaxValue;
            for(int seed=0;seed<24;seed++) {
                var p=new Profile();
                var r=new Run(b,p,seed);
                if(mode==2) {
                    p.gold=1000;p.stones=20;
                    for(int i=0;i<10;i++)if(!p.Upgrade(p.bag[0]))throw new Exception("upgrade");
                }
                r.Start();
                int frame=0;
                while(r.stage!=Stage.Gate && r.stage!=Stage.Dead) {
                    if(frame>60*60*15)throw new Exception("timeout");
                    if(r.stage==Stage.Reward) {r.Choose(0);continue;}
                    if(r.stage==Stage.Route) {r.Route(false);continue;}
                    if(r.stage==Stage.Shop) {r.Buy(1);continue;}
                    if(r.stage!=Stage.Fight)throw new Exception("bad stage");
                    var m=r.foes.OrderBy(a=>(a.pos-r.pos).Length()).First();
                    var d=m.pos-r.pos;
                    bool danger=mode==1 && r.foes.Any(a=>a.wind>0&&a.wind<.128f&&a.Hits(r.pos));
                    bool grab=r.foes.Any(a=>a.wind>0&&a.wind<.128f&&!a.CanParry&&a.Hits(r.pos));
                    var c=new Command {
                        attack=true,spin=d.Length()<3.2f,
                        move=d.Length()>1.75f?V.Normalize(d):V.Zero,
                        parry=danger&&!grab,dodge=danger&&(grab||r.guardCd>0&&r.guard==0),
                        heal=r.hp<=r.Max-b.heal
                    };
                    r.Step(c,1f/60);
                    frame++;
                }
                if(r.stage==Stage.Gate) {
                    won++;
                    fast=Math.Min(fast,frame/60);slow=Math.Max(slow,frame/60);
                }
            }
            string label=mode==0?"Starter":mode==1?"Timed defenses":"Sword +10";
            Console.WriteLine(label+" cleared "+won+"/24"+(won>0?$" in {fast}-{slow} combat seconds":""));
        }
    }
}
