"""Paired head sculpts, frontal projection and fitted armour. Blender 4.3+."""
from math import exp, sin, cos, pi
from pathlib import Path
import bpy, bmesh
from mathutils import Vector
from wanderer_heads import Head, EYES, OVAL, reference, interpolate, gaussian

def face_points(vertices):
    out=[]
    for x,y,z in vertices:
        # Raise the chin and shorten the lower face without moving the hairline.
        w,=interpolate(y,[(-9.5,.78),(-8,.79),(-6,.82),(-3,.88),(0,1),(4,1),(9,.98)])
        eye=gaussian(abs(x),3.2,2.1)*gaussian(y,2.65,1.45)
        nose=gaussian(x,0,1.63)*gaussian(y,-.5,2.24)
        cheek=gaussian(abs(x),3.97,1.8)*gaussian(y,.3,1.4)
        brow=gaussian(abs(x),3,2.1)*gaussian(y,4.6,.9)
        chin=gaussian(x,0,2.7)*gaussian(y,-8.2,1.4)
        side=1 if x>0 else -1
        px=.01335*x*w*(1-.115*nose)+.0022*eye*(x-3.15*side)
        py=1.715+.0122*y+.003*eye*(y-2.5)+.00065*eye*(abs(x)-3.15)+.002*nose
        pz=.052+.0135*z-.013*nose+.004*eye+.004*cheek-.004*brow-.002*chin
        # Recede the crown into the scalp above the natural hairline.
        pz-=.042*max(0,(y-5.65)/2.65)**2
        out.append((px,py,pz))
    return out

def project(x,y,female):
    # Correspondence with the two frontal studies in Vigil.png.
    row,scale=interpolate(y,[(-9.41,879,40),(-7,827,43),(-5.36,769,47),
        (-4.24,708,52),(-3.4,672,53),(-2.05,600,54),(-1.12,553,56),
        (0,491,56),(2.64,366,54),(4.6,297,54),(6.5,187,44),(8.3,87,40)])
    a=abs(x)
    row-=gaussian(y,2.65,1.05)*6*(a-3.1)*gaussian(a,3.2,2.9)
    row-=15*gaussian(y,4.73,1.17)*(a-3.8)*gaussian(a,3.5,3.8)
    if not female:row-=12+8*gaussian(y,2.65,1.45)
    dx=scale*min(a,4.55)+max(0,a-4.55)*15
    return ((1342 if female else 465)+(dx if x<0 else -dx))/1774,1-row/887

def face_material(root):
    mat=bpy.data.materials.get('Vigil complexion') or bpy.data.materials.new('Vigil complexion')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    nodes.clear()
    tex=nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(root/'Assets/Game/Vigil.png'),check_existing=True)
    tex.image.pack()
    uv=nodes.new('ShaderNodeTexCoord')
    scale=nodes.new('ShaderNodeMapping')
    scale.inputs['Scale'].default_value=(1,1,1)
    scale.inputs['Location'].default_value=(0,0,0)
    bs=nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value=.57
    bs.inputs['Specular IOR Level'].default_value=.22
    out=nodes.new('ShaderNodeOutputMaterial')
    for i,node in enumerate((uv,scale,tex,bs,out)):node.location=((i-2)*310,0)
    link(uv.outputs['UV'],scale.inputs[0]);link(scale.outputs[0],tex.inputs[0])
    link(tex.outputs[0],bs.inputs[0]);link(bs.outputs[0],out.inputs[0])
    return mat

def face(head,root,female):
    source,polygons,_=reference(root)
    points=face_points(source)
    if not female:
        points=[(x*(1.045+.24*gaussian(y,-6,3)),py+.0013*y,
                 z+.007*gaussian(y,4.4,1.1)+.006*gaussian(y,-1,1.7))
                for (x,py,z),(_,y,_) in zip(points,source)]
    vertices=[];lookup={}
    for p,orig in zip(points,source):
        x,y,z=p
        v=head.mesh.verts.new((-x,-z,y))
        v[head.vertex_color]=(1,1,1,12/255)
        vertices.append(v);lookup[v]=project(*orig[:2],female)
    head.vertices.extend(vertices)
    for poly in polygons:
        if not any(set(poly).issubset(eye) for eye in EYES):
            head.face(tuple(vertices[i] for i in poly))
    # Build convex eyes inside the eyelid boundaries, preserving the painted iris.
    for eye in EYES:
        edge=[vertices[i] for i in eye]
        center=sum((v.co for v in edge),Vector())/len(edge)
        uv=sum((Vector(lookup[v]) for v in edge),Vector((0,0)))/len(edge)
        def eye_vertex(p,tex,r):
            v=head.mesh.verts.new(p)
            v.co.y-=.0042*(1-r*r)
            v[head.vertex_color]=(1,1,1,12/255)
            head.vertices.append(v)
            lookup[v]=tex
            return v
        mid=eye_vertex(center,uv,0)
        inner=[eye_vertex(center.lerp(v.co,.55),uv.lerp(Vector(lookup[v]),.55),.55) for v in edge]
        for i,v in enumerate(edge):
            head.face((edge[i-1],v,inner[i],inner[i-1]))
            head.face((inner[i-1],inner[i],mid))
    previous=[vertices[i] for i in OVAL]
    for j in range(1,7):
        angle=pi*j/14
        ring=[]
        for index in OVAL:
            x,y,z=points[index]
            v=head.mesh.verts.new((-x*cos(angle),.123*sin(angle)-z*(1-sin(angle)),1.72+(y-1.72)*cos(angle)))
            v[head.vertex_color]=(1,1,1,12/255)
            ring.append(v);head.vertices.append(v)
            lookup[v]=((.75 if female else .25)+(-.143 if x>0 else .143),.45)
        for i in range(len(ring)):
            head.face((previous[i-1],previous[i],ring[i],ring[i-1]))
        previous=ring
    head.face(previous)
    for poly in head.faces:
        for l in poly.loops:l[head.uv_layer].uv=lookup[l.vert]

def locks(head, obj, root, female):
    # Dark underlayer below the swept hair and high tie.
    roots=(90,87,102) if female else (38,28,27)
    rows=[]
    for j in range(8):
        row=[];t=j/7
        for i in range(36):
            a=2*pi*i/36
            front=max(0,cos(a))
            base=1.648+.159*front**1.08+.007*sin(3*a)
            y=base+(1.855-base)*sin(1.545*t)
            w=.109*max(.0001,1-((y-1.733)/.146)**2)**.5
            z=(.136 if front>0 else .145)*max(.0001,1-((y-1.733)/.146)**2)**.5
            row.append(((w*sin(a),y,z*cos(a)-.012),(*roots,16)))
        rows.append(row)
    head.rings(rows,True)
    import silver
    mat=silver.material(root)
    if obj.data.materials.find(mat.name)<0:obj.data.materials.append(mat)
    skin=head.material_index
    head.material_index=obj.data.materials.find(mat.name)
    begin=len(head.vertices)
    silver.style(head,female)
    if not female:
        for vertex in head.vertices[begin:]:
            vertex[head.vertex_color]=(.27,.201,.18,16/255)
    head.material_index=skin
    for s in (-1,1):
        ear=[]
        for j in range(8):
            v=j/7;r=.01*sin(pi*v)+.002
            ear.append([((s*(.101+r*cos(i*pi/5)),1.663+.061*v,-.014+.02*sin(i*pi/5)),(207,152,133,0)) for i in range(10)])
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

def rebuild(root,name='Frost'):
    female=name=='Frost'
    obj=bpy.data.objects[name+' Body']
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
        if female and piece.get('hero')=='Frost':fit(piece)
    mesh=bmesh.new();mesh.from_mesh(obj.data)
    mat=face_material(root)
    if obj.data.materials.find(mat.name)<0:obj.data.materials.append(mat)
    head=Head(mesh,mesh.verts.layers.float_color['Tint'],mesh.loops.layers.uv['Atlas'],obj.data.materials.find(mat.name))
    face(head,root,female)
    head.material_index=obj.data.materials.find('Leather and skin')
    locks(head,obj,root,female)
    bmesh.ops.recalc_face_normals(mesh,faces=head.faces)
    weights=mesh.verts.layers.deform.verify()
    for v in head.vertices:
        v.co.x*=.87
        v.co.y*=.88
        v.co.z=1.69+(v.co.z-1.715)*.91
        v[weights][obj.vertex_groups['Body'].index]=1
    mesh.to_mesh(obj.data);mesh.free();obj.data.update()
