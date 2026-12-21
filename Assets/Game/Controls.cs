using UnityEngine;
using V=System.Numerics.Vector2;

namespace Abyss {
public static class Controls {
    public static readonly Vector2 Stick=new Vector2(160,550);
    public static readonly Vector2[] Keys={new Vector2(1150,545),new Vector2(977,609),new Vector2(978,465),new Vector2(1070,343),new Vector2(1210,355)};
    public static Vector2 thumb;
    public static Command Read(float scale,Vector2 offset) {
        var c=new Command();
        Vector2 v=Vector2.zero;
        if(Input.touchCount==0) {
            v=new Vector2((Input.GetKey(KeyCode.D)?1:0)-(Input.GetKey(KeyCode.A)?1:0),
                          (Input.GetKey(KeyCode.W)?1:0)-(Input.GetKey(KeyCode.S)?1:0));
            c.attack=Input.GetMouseButton(0);
            c.parry=Input.GetMouseButtonDown(1);
            c.dodge=Input.GetKeyDown(KeyCode.Space);
            c.spin=Input.GetKeyDown(KeyCode.Q);
            c.heal=Input.GetKeyDown(KeyCode.E);
        }
        thumb=Vector2.zero;
        for(int i=0;i<Input.touchCount;i++) {
            var touch=Input.GetTouch(i);
            if(touch.phase==TouchPhase.Ended || touch.phase==TouchPhase.Canceled)continue;
            var pt=(new Vector2(touch.position.x,Screen.height-touch.position.y)-offset)/scale;
            if(pt.x<450 && pt.y>280) {
                thumb=Vector2.ClampMagnitude(pt-Stick,90);
                v=new Vector2(thumb.x,-thumb.y)/90;
            }
            if(touch.phase!=TouchPhase.Began && Vector2.Distance(pt,Keys[0])>76)continue;
            for(int j=0;j<5;j++) {
                var d=pt-Keys[j];
                if(Mathf.Max(Mathf.Abs(d.x),Mathf.Abs(d.y))>(j==0?76:62))continue;
                switch(j) {
                    case 0:c.attack=true;break;
                    case 1:c.dodge=true;break;
                    case 2:c.parry=true;break;
                    case 3:c.spin=true;break;
                    case 4:c.heal=true;break;
                }
            }
        }
        c.move=new V(v.x+v.y,v.y-v.x)*.70710678f;
        return c;
    }
}
}
