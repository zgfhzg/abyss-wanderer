using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;
using Abyss;

// Import Blender's AW01 companion file in the exact same vertex order as meshbin.
static class SkinImport {
    static void Require(bool ok,string message) {
        if(!ok)throw new InvalidDataException(message);
    }
    public static void Bake(GameObject root, Material material) {
        var parts=new List<Transform>();
        foreach(Transform child in root.transform)parts.Add(child);
        string file=Path.Combine(Application.dataPath,"../Art",root.name+".skinbin");
        using(var r=new BinaryReader(File.OpenRead(file))) {
            string Label()=>Encoding.ASCII.GetString(r.ReadBytes(16)).TrimEnd('\0');
            Require(Encoding.ASCII.GetString(r.ReadBytes(4))=="AW01",file);
            int n=r.ReadInt32();
            Require(n==(root.name=="Frost"?18:17) && r.ReadInt32()==6,file);
            var skin=root.AddComponent<WandererSkin>();
            var joints=skin.joints=new Transform[n];
            var bind=new Matrix4x4[n];
            Transform right=null;
            for(int j=0;j<n;j++) {
                string label=Label();
                int parent=r.ReadInt32();
                Require(parent>=-1 && parent<j,label);
                var node=joints[j]=new GameObject(label).transform;
                node.SetParent(root.transform,false);
                node.localPosition=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                if(parent>=0)node.SetParent(joints[parent],true);
                bind[j]=node.worldToLocalMatrix*root.transform.localToWorldMatrix;
                if(label=="GripR")right=node;
                if(label=="GripL")skin.leftGrip=node;
                if(label=="ThighR")skin.legStart=j;
            }
            Require(right && skin.leftGrip && skin.legStart==n-6,file);
            WandererSkin.Motion Clip(string name) {
                Require(Label()==name,name);
                int frames=r.ReadInt32();
                Require(frames>=2 && frames<=128,name);
                var q=new Quaternion[n*frames];
                for(int i=0;i<q.Length;i++) {
                    q[i]=new Quaternion(r.ReadSingle(),r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                    Require(Mathf.Abs(Quaternion.Dot(q[i],q[i])-1)<.001f,name);
                }
                return new WandererSkin.Motion{samples=q};
            }
            skin.idle=Clip("Idle");skin.stride=Clip("Run");skin.block=Clip("Parry");
            skin.slash=Clip("Slash");skin.backhand=Clip("Return");skin.cleave=Clip("Cleave");

            var weights=new List<BoneWeight>();
            var pieces=new List<CombineInstance>();
            foreach(var part in parts) {
                var source=part.GetComponent<MeshFilter>().sharedMesh;
                Require(Label()==part.name && r.ReadInt32()==source.vertexCount,part.name);
                bool blade=part.name=="Weapon";
                for(int i=0;i<source.vertexCount;i++) {
                    int a=r.ReadByte(),b=r.ReadByte();
                    float w=r.ReadUInt16()/65535f;
                    Require(a<n && b<n && w>=.5f,part.name);
                    if(!blade)weights.Add(new BoneWeight{boneIndex0=a,boneIndex1=b,weight0=w,weight1=1-w});
                }
                if(blade) {
                    skin.weapon=part;
                    part.SetParent(right,true);
                    Require(part.localPosition.sqrMagnitude<.00001f,"Check weapon grip");
                } else {
                    pieces.Add(new CombineInstance{mesh=source,transform=root.transform.worldToLocalMatrix*part.localToWorldMatrix});
                }
            }
            Require(r.BaseStream.Position==r.BaseStream.Length && weights.Count<65536,file);
            string path="Assets/Generated/"+root.name+"Skin.asset";
            var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(!mesh) {mesh=new Mesh();AssetDatabase.CreateAsset(mesh,path);}
            mesh.Clear();
            mesh.CombineMeshes(pieces.ToArray(),true,true);
            Require(mesh.vertexCount==weights.Count && mesh.uv.Length==weights.Count &&
                    mesh.colors32.Length==weights.Count,"Skin vertex channels");
            mesh.bindposes=bind;
            mesh.boneWeights=weights.ToArray();
            mesh.RecalculateBounds();
            EditorUtility.SetDirty(mesh);
            foreach(var part in parts)if(part!=skin.weapon)Object.DestroyImmediate(part.gameObject);
            var renderer=root.AddComponent<SkinnedMeshRenderer>();
            renderer.sharedMesh=mesh;renderer.sharedMaterial=material;
            renderer.bones=joints;renderer.rootBone=root.transform;
            renderer.quality=SkinQuality.Bone2;
            renderer.localBounds=new Bounds(Vector3.up,new Vector3(3.8f,3.5f,3.8f));
        }
    }
    public static void Check(GameObject prefab) {
        var skin=prefab.GetComponent<WandererSkin>();
        var renderer=prefab.GetComponent<SkinnedMeshRenderer>();
        Require(skin && renderer && skin.weapon && skin.leftGrip && renderer.sharedMesh &&
            renderer.bones.Length==skin.joints.Length && renderer.sharedMesh.bindposes.Length==skin.joints.Length,
            prefab.name+" skin references");
        // Exercise the serialized prefab in the local editor before packaging.
        // No animation controller, root motion or play mode is required.
        var copy=Object.Instantiate(prefab);
        var sample=new Mesh();
        try {
            var actor=copy.GetComponent<WandererSkin>();
            var view=copy.GetComponent<SkinnedMeshRenderer>();
            var grip=actor.weapon.position;
            view.BakeMesh(sample);
            var rest=sample.vertices;
            actor.Pose(0,0,.5f,1,false);
            view.BakeMesh(sample);
            var cut=sample.vertices;
            int moved=0;
            Require(rest.Length==cut.Length && cut.Length>0,prefab.name+" missing skin");
            for(int i=0;i<cut.Length;i++) {
                Require(cut[i].sqrMagnitude<25,prefab.name+" invalid skin position");
                if((rest[i]-cut[i]).sqrMagnitude>.0001f)moved++;
            }
            Require(moved>100 && (actor.weapon.position-grip).sqrMagnitude>.01f,
                prefab.name+" skin or weapon failed to follow attack");
        } finally {
            Object.DestroyImmediate(sample);
            Object.DestroyImmediate(copy);
        }
    }
}
