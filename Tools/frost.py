"""Frost's head sculpt, frontal projection and fitted armour. Blender 4.3+."""
from math import exp, sin, cos, pi
from pathlib import Path
import bpy, bmesh
from mathutils import Vector
from wanderer_heads import Head, OVAL, reference, interpolate, gaussian

def face_points(vertices):
    out=[]
    for x,y,z in vertices:
        # Raise the chin and shorten the lower face without moving the hairline.
        w,=interpolate(y,[(-9.5,.68),(-8,.72),(-6,.76),(-3,.88),(0,1),(4,1),(9,.98)])
        eye=gaussian(abs(x),3.2,2.1)*gaussian(y,2.65,1.45)
        nose=gaussian(x,0,1.63)*gaussian(y,-.5,2.24)
        cheek=gaussian(abs(x),3.97,1.8)*gaussian(y,.3,1.4)
        brow=gaussian(abs(x),3,2.1)*gaussian(y,4.6,.9)
        chin=gaussian(x,0,2.7)*gaussian(y,-8.2,1.4)
        side=1 if x>0 else -1
        px=.01365*x*w*(1-.115*nose)+.0022*eye*(x-3.15*side)
        py=1.715+.0122*y+.0034*eye*(y-2.5)+.0017*eye*(abs(x)-3.15)+.002*nose
        pz=.052+.0135*z-.010*nose+.007*eye+.004*cheek-.004*brow-.004*chin
        out.append((px,py,pz))
    return out

def project(x,y):
    # Control rows in the square 1254 px frontal study, from chin through forehead.
    row,scale=interpolate(y,[(-9.41,1228,55),(-7,1117,58),(-5.36,1037,61),
        (-4,968,66),(-3.4,919,67),(-2.05,839,68),(-1.12,785,68),
        (0,705,69),(2.64,514,71),(4.6,409,67),(6.5,275,56),(8.3,142,51)])
    a=abs(x)
    row-=gaussian(y,2.65,1.05)*18*(a-3.1)*gaussian(a,3.2,2.9)
    row-=30*gaussian(y,4.73,1.17)*(a-3.8)*gaussian(a,3.5,3.8)
    # Compress temple UVs so the printed hair never crosses the 3D hairline.
    dx=scale*min(a,4.65)+max(0,a-4.65)*26
    return (.75+(dx if x<0 else -dx)/2508,1-row/1254)

def face_material(root):
    mat=bpy.data.materials.get('Frost complexion') or bpy.data.materials.new('Frost complexion')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    nodes.clear()
    tex=nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(root/'Assets/Game/FrostFace.png'),check_existing=True)
    tex.image.pack()
    uv=nodes.new('ShaderNodeTexCoord')
    scale=nodes.new('ShaderNodeMapping')
    scale.inputs['Scale'].default_value=(2,1,1)
    scale.inputs['Location'].default_value=(-1,0,0)
    bs=nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value=.57
    bs.inputs['Specular IOR Level'].default_value=.22
    out=nodes.new('ShaderNodeOutputMaterial')
    for i,node in enumerate((uv,scale,tex,bs,out)):node.location=((i-2)*310,0)
    link(uv.outputs['UV'],scale.inputs[0]);link(scale.outputs[0],tex.inputs[0])
    link(tex.outputs[0],bs.inputs[0]);link(bs.outputs[0],out.inputs[0])
    return mat

def face(head,root):
    source,polygons,_=reference(root)
    points=face_points(source)
    vertices=[];lookup={}
    for p,orig in zip(points,source):
        x,y,z=p
        v=head.mesh.verts.new((-x,-z,y))
        v[head.vertex_color]=(1,1,1,12/255)
        vertices.append(v);lookup[v]=project(*orig[:2])
    head.vertices.extend(vertices)
    for poly in polygons:head.face(tuple(vertices[i] for i in poly))
    previous=[vertices[i] for i in OVAL]
    for j in range(1,11):
        angle=pi*j/22
        ring=[]
        for index in OVAL:
            x,y,z=points[index]
            v=head.mesh.verts.new((-x*cos(angle),.123*sin(angle)-z*(1-sin(angle)),1.72+(y-1.72)*cos(angle)))
            v[head.vertex_color]=(1,1,1,12/255)
            ring.append(v);head.vertices.append(v)
            lookup[v]=(.75+(-.143 if x>0 else .143),.45)
        for i in range(len(ring)):
            head.face((previous[i-1],previous[i],ring[i],ring[i-1]))
        previous=ring
    head.face(previous)
    for poly in head.faces:
        for l in poly.loops:l[head.uv_layer].uv=lookup[l.vert]

def locks(head):
    # Crown, narrow temple strands, high tie and a curved fan of silver locks.
    silver=[(145,150,179),(182,186,208),(229,226,234),(200,199,221)]
    rows=[]
    for j in range(13):
        row=[];t=j/12
        for i in range(36):
            a=2*pi*i/36
            front=max(0,cos(a))
            base=1.661+.144*front**1.15+.007*sin(3*a)
            y=base+(1.878-base)*sin(1.545*t)
            w=.119*max(.0001,1-((y-1.733)/.146)**2)**.5
            z=(.148 if front>0 else .165)*max(.0001,1-((y-1.733)/.146)**2)**.5
            row.append(((w*sin(a),y,z*cos(a)-.012),(*silver[0],16)))
        rows.append(row)
    head.rings(rows,True)
    for s in (-1,1):
        for j in range(17):
            u=j/16
            head.strand(((.012,1.809+.059*u,.122-.15*u),
                (s*(.119+.023*u),1.885+.028*u,.116-.11*u),
                (s*.159,1.687+.178*u,-.104),
                (0,1.837,-.162)),.017+.006*sin(j)**2,silver[j%4],j%4!=0)
        for j in range(7):
            u=j/6
            head.strand(((.018+s*.007*u,1.849-.04*u,.075+.037*u),
                         (s*(.14-.03*u),1.86-.047*u,.16+.006*u),
                         (s*(.073+.048*u),1.699,.106+.01*u),
                         (s*(.12+.007*sin(j)),1.515+.16*u+.024*s,.096+.047*u)),
                         .008+.008*(1-u),silver[(j+1)%4],j%3!=0)
        for j in range(4):
            head.strand(((s*.097,1.759,-.014),(s*.143,1.694,-.074),
                (s*.092,1.637,-.126),(s*.15,1.547+.027*j,-.065)),.013,silver[j],False)
    for j in range(31):
        f=j/30;a=2*pi*f
        end=.238+.165*sin(pi*f)+.05*sin(7*a)
        head.strand(((-.01,1.827,-.112),
            (-.133+.119*cos(a),2.083+.05*sin(a),-.26+.094*sin(a)),
            (-.302+.103*cos(a),1.611+.069*cos(a),-.384+.071*sin(a)),
            (-end,1.348+.175*cos(a)+.053*sin(3*a),-.484+.091*sin(a))),
            .012+.013*sin(pi*f),silver[j%4],j%3!=0)
    for s in (-1,1):
        ear=[]
        for j in range(8):
            v=j/7;r=.013*sin(pi*v)+.002
            ear.append([((s*(.102+r*cos(i*pi/5)),1.669+.057*v,-.014+.02*sin(i*pi/5)),(207,152,133,0)) for i in range(10)])
        head.rings(ear,True)

def fit(obj):
    if obj.get('fitted'):return
    part=obj['part']
    for v in obj.data.vertices:
        p=v.co+obj.location
        x,y,z=-p.x,p.z,-p.y
        tag=round(obj.data.color_attributes['Tint'].data[v.index].color[3]*255)
        if part=='Body' and tag!=32:
            if tag==48 and y>1.39:
                x*=.86;z*=.83;y=1.405+(y-1.405)*.75
            elif y>1.53 and tag==0:
                x*=.8;z*=.8
            else:
                x*=1-.15*gaussian(y,1.085,.17)-.1*gaussian(y,1.46,.12)
                z*=1-.13*gaussian(y,1.09,.16)+.052*gaussian(y,1.358,.072)
                if .60<y<.95:y-=.058*gaussian(y,.69,.113)*min(1,abs(x)/.165)
        elif part in ('Blade','Brand'):
            s=1 if part=='Blade' else -1
            if y>=1.235:
                x=s*.213+(x-s*.24)*.748
                y=1.37+(y-1.37)*.77
                z*=.855
            else:
                t=max(0,min(1,(y-.935)/.31))
                x=s*(.423-.112*t)+(x-s*(.423-.089*t))*(1-.19*t)
                z*=1-.122*t
        elif part.startswith('Shin'):
            x=obj.location.x*-1+(x+obj.location.x)*.87
            z=obj.location.y*-1+(z+obj.location.y)*.94
        elif part.startswith('Thigh'):
            x*=.94
        v.co=Vector((-x,-z,y))-obj.location
    obj['fitted']=True
    obj.data.update()

def rebuild(root):
    obj=bpy.data.objects['Frost Body']
    mesh=bmesh.new();mesh.from_mesh(obj.data)
    tint=mesh.verts.layers.float_color['Tint']
    # Remove the old face, eyes and hair as connected islands; preserve the neck.
    pending=set(mesh.verts);remove=[]
    while pending:
        island=[pending.pop()]
        for v in island:
            for e in v.link_edges:
                q=e.other_vert(v)
                if q in pending:pending.remove(q);island.append(q)
        tags={round(v[tint][3]*255) for v in island}
        if tags & {12,16} or (tags=={0} and min(v.co.z for v in island)>1.59):
            remove.extend(island)
    bmesh.ops.delete(mesh,geom=remove,context='VERTS')
    mesh.to_mesh(obj.data);mesh.free()
    for piece in bpy.data.objects:
        if piece.get('hero')=='Frost':fit(piece)
    mesh=bmesh.new();mesh.from_mesh(obj.data)
    mat=face_material(root)
    if obj.data.materials.find(mat.name)<0:obj.data.materials.append(mat)
    head=Head(mesh,mesh.verts.layers.float_color['Tint'],mesh.loops.layers.uv['Atlas'],obj.data.materials.find(mat.name))
    face(head,root)
    head.material_index=obj.data.materials.find('Leather and skin')
    locks(head)
    bmesh.ops.recalc_face_normals(mesh,faces=head.faces)
    weights=mesh.verts.layers.deform.verify()
    for v in head.vertices:
        v.co.z-=.025
        v[weights][obj.vertex_groups['Body'].index]=1
    mesh.to_mesh(obj.data);mesh.free();obj.data.update()
