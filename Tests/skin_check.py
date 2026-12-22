"""Compare Blender poses to independent linear blend skinning from the Unity inputs.
blender -b Models/WandererRig.blend --python-exit-code 1 -P Tests/skin_check.py
"""
import bpy, struct, math
from mathutils import Vector, Quaternion, Matrix

def read(stream,fmt):
    return struct.unpack('<'+fmt,stream.read(struct.calcsize('<'+fmt)))
def label(raw):return raw.rstrip(b'\0').decode()

def verify(name,src,geo):
    magic,n,count=read(src,'4sII')
    assert magic==b'AW01' and n==(18 if name=='Frost' else 17) and count==6
    bones=[]
    for j in range(n):
        raw,parent,x,y,z=read(src,'16si3f')
        assert -1<=parent<j
        bones.append((label(raw),parent,Vector((x,y,z))))
    assert bones[-6][0]=='ThighR'
    clips={}
    for clip in ('Idle','Run','Parry','Slash','Return','Cleave'):
        raw,nf=read(src,'16sI')
        assert label(raw)==clip and 2<=nf<=128
        frames=[]
        for k in range(nf):
            transforms=[]
            for _,parent,head in bones:
                x,y,z,w=read(src,'4f')
                q=Quaternion((w,x,y,z))
                assert abs(q.magnitude-1)<1e-4
                m=Matrix.Translation(head)@q.to_matrix().to_4x4()@Matrix.Translation(-head)
                transforms.append(transforms[parent]@m if parent>=0 else m)
            frames.append(transforms)
        clips[clip]=frames
    parts=[];mixed=0
    for _ in range(read(geo,'I')[0]):
        raw,x,y,z,num,t=read(geo,'16s3fII')
        assert read(src,'16sI')==(raw,num)
        obj=bpy.data.objects[name+' '+label(raw)]
        mesh=obj.data;mesh.calc_loop_triangles()
        keys={}
        for tri in mesh.loop_triangles:
            for l in reversed(tri.loops[:]):
                keys[(mesh.loops[l].vertex_index,*mesh.uv_layers['Atlas'].data[l].uv)]=None
        assert len(keys)==num
        verts=[]
        for i,u,v in keys:
            p=Vector(read(geo,'3f4B2f')[:3])
            a,b,weight=read(src,'BBH')
            assert a<n and b<n and 32768<=weight<=65535
            mixed+=weight<65535
            if label(raw)=='Weapon':assert bones[a][0]=='GripR' and weight==65535
            verts.append((i,p,a,b,weight/65535))
        geo.seek(t*6,1)
        parts.append((obj,verts))
    assert not src.read() and not geo.read() and mixed>300
    arm=bpy.data.objects[name+' Rig']
    worst=0;total=0
    for clip,frames in clips.items():
        arm.animation_data.action=bpy.data.actions[name+' '+clip]
        for k in sorted({1,len(frames)//2,len(frames)-2}):
            bpy.context.scene.frame_set(1+2*k)
            graph=bpy.context.evaluated_depsgraph_get()
            mat=frames[k]
            for obj,verts in parts:
                evaluated=obj.evaluated_get(graph)
                points=evaluated.data.vertices
                local=evaluated.matrix_local
                for i,p,a,b,w in verts:
                    actual=local@points[i].co
                    x,y,z=(mat[a]@p)*w+(mat[b]@p)*(1-w)
                    error=(actual-Vector((-x,-z,y))).length
                    assert error<.0001,(name,clip,k,obj.name,i,error)
                    worst=max(error,worst);total+=1
    print(name,n,'bones,',mixed,'blended weights,',total,'vertex comparisons, max error',worst)

for name in ('Ash','Frost'):
    with open('Art/'+name+'.skinbin','rb') as f,open('Art/'+name+'.meshbin','rb') as g:verify(name,f,g)
