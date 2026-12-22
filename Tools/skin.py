"""Blender 4.3+ pass on Order.blend. Keep the 4.5 source intact.
blender -b Models/Order.blend --python-exit-code 1 -P Tools/skin.py
"""
import bpy, struct, math
from mathutils import Vector, Quaternion
from pathlib import Path
from math import sin, cos, pi, radians

# Coordinates in this file are Unity bind coordinates. The Blender scene uses Z up.
def blender(p): return Vector((-p[0], -p[2], p[1]))
def unity(p): return (-p.x, p.z, -p.y)
def rot(x=0,y=0,z=0):
    return (Quaternion((0,0,-1),radians(y)) @ Quaternion((1,0,0),radians(x))
            @ Quaternion((0,1,0),radians(z)))

def bind(name):
    arm=bpy.data.objects[name+' Rig']
    parts=sorted((o for o in bpy.data.objects if o.get('hero')==name),key=lambda o:o['index'])
    pivots={o['part']:unity(o.location) for o in parts}
    joints={'Hips':('',(0,.91,0)), 'Chest':('Hips',(0,1.13,0)), 'Head':('Chest',(0,1.55,0)),
            'Mantle':('Chest',(0,1.48,-.14)), 'Hem':('Mantle',(-.13,.88,-.42))}
    if name=='Frost':joints['Ponytail']=('Head',(-.04,1.827,-.124))
    for side,upper,s in [('R','Blade',1),('L','Brand',-1)]:
        knee=pivots['Shin'+side]
        joints[upper]=('Chest',pivots[upper])
        joints['Elbow'+side]=(upper,(s*.352,1.112,.03))
        joints['Grip'+side]=('Elbow'+side,(s*.423,.899,.189))
        joints['Thigh'+side]=('Hips',pivots['Thigh'+side])
        joints['Shin'+side]=('Thigh'+side,knee)
        joints['Foot'+side]=('Shin'+side,(knee[0]+s*.035,.134,knee[2]-.06))
    joints=dict(sorted(joints.items(),key=lambda item:item[0].startswith(('Thigh','Shin','Foot'))))
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='EDIT')
    bones=arm.data.edit_bones
    for bone in list(bones):bones.remove(bone)
    for label,(parent,p) in joints.items():
        b=bones.new(label);b.head=blender(p);b.tail=b.head+Vector((0,.12,0))
        if parent:b.parent=bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for obj in parts:
        obj.vertex_groups.clear()
        groups={label:obj.vertex_groups.new(name=label) for label in joints}
        label=obj['part']
        tags=obj.data.color_attributes['Tint'].data
        for v in obj.data.vertices:
            x,y,z=unity(obj.matrix_local@v.co)
            tag=round(tags[v.index].color[3]*255)
            def rigid(b):groups[b].add([v.index],1,'REPLACE')
            def mix(a,b,t):
                t=min(1,max(0,t))
                t=t*t*(3-2*t)
                if t<.002:rigid(a)
                elif t>.998:rigid(b)
                else:
                    groups[a].add([v.index],1-t,'REPLACE')
                    groups[b].add([v.index],t,'REPLACE')
            if label=='Body':
                if tag==32:mix('Mantle','Hem',(1.23-y)/.66)
                elif tag==16 and name=='Frost' and z<-.15:
                    mix('Head','Ponytail',(-z-.15)/.145)
                elif tag in (12,16):rigid('Head')
                elif y>1.52 and tag==0:mix('Chest','Head',(y-1.52)/.09)
                elif y<.93 and abs(x)>.121:
                    mix('Hips','ThighR' if x>0 else 'ThighL',(.93-y)*2.6)
                else:mix('Hips','Chest',(y-1.016)/.22)
            elif label in ('Blade','Brand'):
                side='R' if label=='Blade' else 'L'
                if y<1.012:mix('Elbow'+side,'Grip'+side,(.975-y)/.08)
                else:mix(label,'Elbow'+side,(1.19-y)/.145)
            elif label=='Weapon':rigid('GripR')
            elif label.startswith('Thigh'):mix('Shin'+label[-1],label,(y-.45)/.128)
            elif y>.4:mix(label,'Thigh'+label[-1],(y-.48)/.145)
            else:mix('Foot'+label[-1],label,(y-.112)/.086)
        obj.modifiers[0].name='Order skin'
    return arm,parts,joints

# One cycle or attack per Action. Local bones only, no root motion or damage events.
def pose(clip,t):
    a=t*2*pi
    s=sin(a);c=cos(a)
    p={'Blade':(-4,5,6),'Brand':(-3,1,-6),'ElbowR':(-4,0,0),'Head':(0,0,0)}
    if clip=='Idle':
        p.update(Chest=(1.7*s,0,0),Head=(-1.3*s,3*c,0),Hem=(3*c,4*s,0),Mantle=(2,0,s))
    elif clip=='Run':
        p.update(Chest=(8,10*s,2*c),Head=(-7,-8*s,0),Blade=(16*s-21,14,8),
                 Brand=(-25*s,0,-10),ElbowL=(-23+9*s,0,0),ElbowR=(-12,0,0),
                 Mantle=(17+4*c,7*s,0),Hem=(8+5*sin(2*a),-6*c,s*4))
        for side,d in [('R',1),('L',-1)]:
            p['Thigh'+side]=(-11-32*s*d,0,0)
            p['Shin'+side]=(5+48*max(0,c*d),0,0)
            p['Foot'+side]=(6+27*s*d-9*max(0,c*d),0,0)
    elif clip=='Parry':
        p.update(Chest=(6,-19,0),Head=(-4,18,0),Blade=(-42,-30,19),ElbowR=(-44,0,0),
                 GripR=(-16,0,14),Brand=(-26,18,-15),ElbowL=(-32,0,0),Mantle=(8,0,0))
    else:
        # Discrete anticipation, contact, overshoot and recovery beats.
        i=round(t*4)
        d=-1 if clip=='Return' else 1
        high=clip=='Cleave'
        twist=[0,-24,4,27,0][i]*d
        p.update(Chest=([0,-6,8,13,0][i],twist,0),Head=(0,-twist*.84,0),
            Blade=(([ -4,-86,-53,-17,-4] if high else [-4,-38,-49,-27,-4])[i],
                   ([5,12,0,-12,5] if high else [5,-50,-6,48,5])[i]*d,[6,28,16,12,6][i]),
            ElbowR=([-4,-36,-11,-7,-4][i],0,0),GripR=([0,-17,5,13,0][i],0,0),
            Brand=([-3,10,18,-8,-3][i],-twist*.4,-10),ElbowL=(-19*sin(pi*t),0,0),
            Mantle=(14*sin(pi*t),-twist*.4,0),Hem=(8*sin(pi*t),-twist*.62,0))
    if clip=='Idle':p['Ponytail']=(3*s,3*c,28+4*s)
    elif clip=='Run':p['Ponytail']=(7*sin(2*a),7*c,12+5*s)
    else:p['Ponytail']=(4*s,10*sin(pi*t),28-18*sin(pi*t))
    return p

def bake(arm,name,joints):
    arm.animation_data_create()
    clips=[]
    for clip,n in [('Idle',8),('Run',16),('Parry',1),('Slash',4),('Return',4),('Cleave',4)]:
        action=bpy.data.actions.new(name+' '+clip);action.use_fake_user=True
        arm.animation_data.action=action
        for k in range(n+1):
            p=pose(clip,k/n)
            if name=='Frost' and clip=='Idle':
                p.update(Blade=(-6,5,0),Brand=(-6,1,0))
            for label in joints:
                bone=arm.pose.bones[label]
                bone.rotation_mode='QUATERNION'
                bone.rotation_quaternion=rot(*p.get(label,()))
                bone.keyframe_insert(data_path='rotation_quaternion',frame=1+k*4)
        frames=[]
        for frame in range(1,4*n+2,2):
            bpy.context.scene.frame_set(frame)
            for label in joints:
                q=arm.pose.bones[label].rotation_quaternion.normalized()
                frames.append((q.x,-q.z,q.y,q.w))
        clips.append((clip,frames))
    arm.animation_data.action=bpy.data.actions[name+' Idle']
    bpy.context.scene.frame_set(1)
    return clips

def write(name,parts,joints,clips):
    labels=list(joints)
    with open('Art/'+name+'.skinbin','wb') as f,open('Art/'+name+'.meshbin','rb') as source:
        def pack(fmt,*values):f.write(struct.pack('<'+fmt,*values))
        def read(fmt):return struct.unpack('<'+fmt,source.read(struct.calcsize('<'+fmt)))
        pack('4sII',b'AW01',len(labels),len(clips))
        for label,(parent,pos) in joints.items():
            pack('16si3f',label.encode(),labels.index(parent) if parent else -1,*pos)
        for clip,frames in clips:
            pack('16sI',clip.encode(),len(frames)//len(labels))
            for q in frames:pack('4f',*q)
        assert read('I')[0]==len(parts)
        for obj in parts:
            mesh=obj.data;mesh.calc_loop_triangles()
            keys={}
            for tri in mesh.loop_triangles:
                for l in reversed(tri.loops[:]):
                    keys[(mesh.loops[l].vertex_index,*mesh.uv_layers['Atlas'].data[l].uv)]=None
            label,x,y,z,n,t=read('16s3fII')
            assert n==len(keys) and label.rstrip(b'\0').decode()==obj['part']
            pack('16sI',label,n)
            for i,u,v in keys:
                a,b,c,*_=read('3f4B2f')
                vertex=mesh.vertices[i]
                assert (obj.matrix_local@vertex.co-blender((a,b,c))).length<1e-5
                pairs=sorted([(g.weight,labels.index(obj.vertex_groups[g.group].name)) for g in vertex.groups],reverse=True)
                assert 1<=len(pairs)<=2 and abs(sum(w for w,j in pairs)-1)<.0001
                pack('BBH',pairs[0][1],pairs[-1][1],round(65535*pairs[0][0]))
            source.seek(t*6,1)
        assert not source.read()
    print(name,len(labels),'joints',len(clips),'clips')

for name in ('Ash','Frost'):
    arm,parts,joints=bind(name)
    write(name,parts,joints,bake(arm,name,joints))
bpy.context.scene.frame_end=33
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path('Models/WandererRig.blend').resolve()),compress=True)
