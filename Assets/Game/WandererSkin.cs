using UnityEngine;

namespace Abyss {
// All samples are parent-local rotations. Movement and hits stay in Run.
public sealed class WandererSkin : MonoBehaviour {
    [System.Serializable]
    public class Motion {
        public Quaternion[] samples;
        public Quaternion At(int joint,int count,float time) {
            float f=Mathf.Clamp01(time)*(samples.Length/count-1);
            int a=(int)f;
            int i=a*count+joint;
            return i+count>=samples.Length ? samples[i] :
                Quaternion.SlerpUnclamped(samples[i],samples[i+count],f-a);
        }
    }
    public Transform[] joints;
    public int legStart;
    public Transform weapon, leftGrip;
    public Motion idle, stride, block, slash, backhand, cleave;
    float guard;

    public void Pose(float phase,float running,float cutTime,int combo,bool parry) {
        int n=joints.Length;
        float breath=Mathf.Repeat(Time.time*.39f,1);
        float step=phase/(2*Mathf.PI);
        guard=Mathf.MoveTowards(guard,parry?1:0,Time.deltaTime*24);
        Motion cut=combo==3?cleave:combo==2?backhand:slash;
        float strength=Mathf.Clamp01(Mathf.Min(cutTime,1-cutTime)*8);
        for(int j=0;j<n;j++) {
            Quaternion q=idle.At(j,n,breath);
            if(running>0)q=Quaternion.Slerp(q,stride.At(j,n,step),running);
            // Legs continue to run through attacks.
            if(j<legStart) {
                if(strength>0)q=Quaternion.Slerp(q,cut.At(j,n,cutTime),strength);
                if(guard>0)q=Quaternion.Slerp(q,block.At(j,n,0),guard);
            }
            joints[j].localRotation=q;
        }
    }
}
}
