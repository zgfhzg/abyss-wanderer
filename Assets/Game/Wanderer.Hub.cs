using UnityEngine;

namespace Abyss {
public partial class Wanderer {
    int startAt=1,tab,selected;
    static readonly string[] grades={"일반","고급","희귀","영웅","전설","신화","심연"};
    static readonly string[] types={"한손검","대검","쌍단검"};
    static readonly string[] gearNames={"무기","투구","목걸이","갑옷","반지","장갑","신발","유물"};
    static readonly string[] bonusNames={"공격","생명 ×3","회전 피해","생명 ×4 / 방어","치명 %","공격 ×0.5","속도 ×0.04","회전 피해"};
    static readonly string[] upgrades={"힘  ·  공격 +2","민첩  ·  공속 / 치명","지능  ·  회전 피해 +3","체력  ·  생명 / 방어","운  ·  장비 등급 보너스"};
    static readonly string[] paths={"전투","휴식","보물","상점","정예","저주","보스"};
    static readonly string[] routeInfo={"일반 전투와 추가 경험치","최대 체력의 1/3 회복","등급 보너스 장비 1개","회복 또는 장비 구매","변이 적 2마리 · 강화석과 장비","체력 20% 소모 · 침식 +15\n장비 1개와 탐험 중 공격 +5"};
    static readonly string[] mutations={"","광폭 ","철갑 ","재생 ","흡혈 "};
    static readonly string[] attacks={"횡베기","내려찍기","돌진","충격파","잡기 · 회피 필수","검기"};
    static readonly string[] relicText={
        "잿불  ·  공격 +5","심장  ·  최대 체력 +20","송곳니  ·  처치 회복 +4",
        "질풍  ·  이동 +0.6","철벽  ·  방어 +3","화염  ·  2초 화상\n독 + 3타로 독성 폭발",
        "독  ·  5회까지 중첩\n화염 + 회전으로 폭발","서리  ·  적 이동 둔화\n번개와 조합 시 피해 증가",
        "번개  ·  20% 추가타\n서리와 조합 시 피해 증가","정밀  ·  치명 +7%","반격파  ·  패링 광역 피해\n서리와 조합 시 적 경직","집중  ·  회전 대기 감소"
    };
    string ItemName(Gear g)=>grades[g.grade]+" "+(g.slot==0?types[g.weapon]:gearNames[g.slot])+" +"+g.rank;
    void Commit() { run.Refresh();ApplyArmor();Save(); }
    void Hub() {
        var r=run;
        GUI.skin.button.fontSize=21;
        Panel(0,0,1280,86);
        Label(15,16,940,$"{p.name}   Lv.{p.level}     최고 {p.best}층      {p.gold} G      강화석 {p.stones}      조각 {p.shards}      핵 {p.cores}");
        if(Button(1010,12,244,"이름 · 외형 변경")) { OpenSelection();return; }
        Panel(15,113,343,458);
        Label(15,123,343,$"체력 {r.Max}  ·  공격 {r.Power}  ·  방어 {r.Defense}");
        Label(15,170,343,$"{types[r.Weapon]} 숙련 Lv.{r.Training}  ·  치명 {r.Crit}%");
        for(int i=0;i<4;i++) {
            GUI.contentColor=i==tab?new Color(1,.81f,.49f):Color.white;
            if(Button(35,235+i*79,303,i==3?"방랑자  ·  능력치":town[i])) {
                tab=i;npc=Mathf.Min(i,2);
            }
        }
        GUI.contentColor=Color.white;
        Panel(830,102,438,480);
        if(tab==0)Smith();
        if(tab==1) {
            Label(834,116,430,"엘리아  /  영구 특성");
            Label(834,174,430,p.checkpoint>0?"수문장도 왕국의 사람이었어.":"심연석은 내 팔부터 잠식했지.");
            Label(834,228,430,"보스가 남긴 심연의 조각으로 연구");
            for(int i=0;i<3;i++) {
                int n=p.traits[i];
                string label=i==0?"파괴 · 공격 +3":i==1?"생존 · 체력 +12":"기교 · 충전 / 패링";
                GUI.enabled=n<10 && p.shards>=n+2;
                if(Button(850,296+i*84,398,$"{label}   Lv.{n}   /   조각 {n+2}")) { p.Learn(i);Commit(); }
                GUI.enabled=true;
            }
        }
        if(tab==2) {
            Label(835,120,425,"카일  /  마지막 원정대");
            Label(835,178,425,"내 동료들은 모두 저 문 너머에 있다.");
            Label(835,242,425,$"정예 토벌  {p.elites-p.contracts*3} / 3");
            GUI.enabled=p.elites>=3*(p.contracts+1);
            if(Button(853,300,392,"보상 받기   ·   50 G / 강화석 3")) { p.Claim();Save(); }
            GUI.enabled=true;
            Label(835,390,425,"무기별 숙련  ·  5처치마다 1레벨");
            Label(835,442,425,"Lv.5 회전 강화  /  Lv.10 반격 강화");
            Label(835,492,425,"Lv.20  3타에 검기 발사");
        }
        if(tab==3) {
            Label(830,115,438,$"능력치 분배   /   남은 점수 {p.Points}");
            for(int i=0;i<5;i++) {
                GUI.enabled=p.Points>0;
                if(Button(850,169+i*67,398,$"{upgrades[i]}     {p.stats[i]}  +")) { p.stats[i]++;Commit(); }
            }
            GUI.enabled=true;
            if(Button(850,509,398,"포인트 회수")) { System.Array.Clear(p.stats,0,5);Commit(); }
        }
        Panel(0,600,1280,120);
        if(Button(210,628,90,"<"))startAt=Mathf.Max(1,startAt-10);
        if(Button(980,628,90,">"))startAt=Mathf.Min(p.checkpoint+1,startAt+10);
        if(Button(320,628,640,$"심연의 문     /     {startAt}층에서 출발")) { r.Start(startAt);Save(); }
    }
    bool crafting;
    void Smith() {
        if(Button(847,113,401,crafting?"발칸   /   장비 관리로 돌아가기":"발칸   /   무기 제작으로 이동"))crafting=!crafting;
        if(crafting) {
            Label(834,192,430,"30 G + 강화석 2개  ·  제작 후 장착");
            for(int i=0;i<3;i++) {
                GUI.enabled=p.gold>=30 && p.stones>=2;
                if(Button(850,265+90*i,398,types[i]+(i==0?"  /  균형":i==1?"  /  강타와 긴 사거리":"  /  연타와 치명타"))) {
                    p.Forge(i);selected=p.bag.Count-1;crafting=false;Commit();
                }
            }
            GUI.enabled=true;return;
        }
        selected=Mathf.Clamp(selected,0,p.bag.Count-1);

        if(Button(845,190,64,"<"))selected=(selected+p.bag.Count-1)%p.bag.Count;
        if(Button(1188,190,64,">"))selected=(selected+1)%p.bag.Count;
        var g=p.bag[selected];
        Label(910,197,277,$"{ItemName(g)}  ({selected+1}/{p.bag.Count})");
        Label(830,260,438,$"{bonusNames[g.slot]}   +{g.Bonus}"+(g.slot==0&&g.grade>=4?"  ·  3타 강화":""));
        GUI.enabled=!g.worn;
        if(Button(850,323,188,g.worn?"장착 중":"장착")) { p.Equip(g);Commit(); }
        if(Button(1050,323,196,$"분해  ·  돌 +{1+g.grade+g.rank/2}")) { p.Salvage(g);Commit(); }
        GUI.enabled=true;
        Label(831,394,438,g.rank==20?"최대 강화":$"{p.UpgradeCost(g)} G   /   강화석 {p.StoneCost(g)}   /   핵 {p.CoreCost(g)}");
        GUI.enabled=p.bag.Contains(g)&&g.rank<20 && p.gold>=p.UpgradeCost(g)&&p.stones>=p.StoneCost(g)&&p.cores>=p.CoreCost(g);
        if(Button(850,465,398,"확정 강화   /   파괴 없음")) { p.Upgrade(g);Commit(); }
        GUI.enabled=true;
    }
    void Results() {
        var r=run;
        GUI.skin.button.fontSize=21;
        Panel(97,137,1086,454);
        string summary=$"{r.coins} G   ·   장비 {r.loot.Count}   ·   강화석 {r.stones}   ·   조각 {r.shards}   ·   핵 {r.cores}";
        if(r.stage==Stage.Route) {
            Label(110,169,1060,"갈림길   /   두 번째 방을 선택하세요");
            Label(110,226,1060,summary);
            for(int i=0;i<2;i++) {
                int route=(int)(i==0?r.safe:r.risk);
                int x=145+508*i;
                if(Button(x,306,480,(i==0?"안전 경로   /   ":"위험 경로   /   ")+paths[route])) {
                    r.Route(i==1);Save();return;
                }
                GUI.Label(new Rect(x,383,480,106),routeInfo[route]);
            }
        } else if(r.stage==Stage.Shop) {
            Label(100,208,1080,$"심연 상점  /  소지금 {r.coins} G");
            for(int i=0;i<3;i++)if(Button(120+i*350,355,330,i==0?"그냥 통과":(i==1?"완전 회복":"장비 구매")+"   "+r.Price+" G")) {
                r.Buy(i);Save();return;
            }
        } else if(r.stage==Stage.Reward) {
            Label(100,155,1080,$"{r.floor}층 돌파   /   유물 하나를 선택하세요");
            Label(100,209,1080,summary);
            if(r.loot.Count>0)Label(100,260,1080,"최근 획득   ·   "+ItemName(r.loot[r.loot.Count-1]));
            string combos=(r.buffs[5]>0 && r.buffs[6]>0?"독성 폭발    ":"")+
                (r.buffs[7]>0 && r.buffs[8]>0?"초전도    ":"")+
                (r.buffs[7]>0 && r.buffs[10]>0?"빙결 반격":"");
            if(combos.Length!=0)Label(100,438,1080,"활성 조합   /   "+combos);
            for(int i=0;i<3;i++)if(GUI.Button(new Rect(120+350*i,327,332,112),relicText[r.offers[i]])) {
                r.Choose(i);Save();return;
            }
            if(r.floor%10!=0 && Button(425,482,430,"전리품을 챙겨 귀환")) {r.Return();Save();}
        } else if(r.stage==Stage.Gate) {
            Label(100,179,1080,$"{r.floor}층 보스 격파   /   다음 출발 지점 {r.floor+1}층 해금");
            Label(100,250,1080,summary);
            Label(100,320,1080,"심연 진입 시 다음 10층 보상 +25%   ·   침식 +25   ·   미정산 전리품 위험");
            if(Button(158,427,450,"안전 귀환   /   모두 보존")) { r.Return();Save(); }
            if(Button(671,427,450,"심연 진입")) { r.Descend();Save(); }
        } else {
            Label(110,213,1060,r.stage==Stage.Dead?"쓰러졌습니다   /   경험치와 숙련도 보존":"안전 귀환");
            Label(110,301,1060,$"정산 {r.banked} G   /   장비 {r.keptItems}개 회수   ·   {r.lostItems}개 소실");
            if(Button(422,427,436,"마을로 돌아가기"))r.stage=Stage.Village;
        }
    }
}
}
