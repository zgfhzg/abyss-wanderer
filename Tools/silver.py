"""Swept silver hair. Tangential strips with a shared opaque fiber map."""
from math import sin, cos, pi, exp
from random import Random
from mathutils import Vector
import bpy

def material(root):
    name='SilverFlow'
    if bpy.data.materials.get(name):return bpy.data.materials[name]
    image=bpy.data.images.get(name) or bpy.data.images.new(name,512,128,alpha=False)
    rng=Random(48)
    noise=[rng.uniform(-1,1) for _ in range(512)]
    pixels=[]
    for row in range(128):
        t=row/127
        for col in range(512):
            u=col/512
            x=u+.006*sin(5*t+9*u)+.004*sin(8*t-29*u)
            i=int(x*512)%512
            grain=.16*noise[i]+.075*sin(220*x+5*t)+.06*sin(85*x-t)
            depth=(.56+grain)*(.59+.41*sin(pi*t)**.56)*(.54+.46*sin(pi*u)**.36)
            pixels.extend((depth*.88,depth*.90,depth,1))
    image.pixels[:]=pixels
    image.filepath_raw=str(root/'Assets/Game/SilverFlow.png')
    image.file_format='PNG'
    image.save()
    image.pack()
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    nodes.clear()
    link=mat.node_tree.links.new
    tex=nodes.new('ShaderNodeTexImage');tex.image=image
    bs=nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value=.60
    bs.inputs["Specular IOR Level"].default_value=.25
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.28
    bump.inputs['Distance'].default_value=.00075
    link(tex.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    tint=nodes.new('ShaderNodeVertexColor');tint.layer_name='Tint'
    gamma=nodes.new('ShaderNodeGamma');gamma.inputs[1].default_value=2.2
    link(tint.outputs[0],gamma.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
    link(gamma.outputs[0],mix.inputs[1]);link(tex.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bs.inputs[0])
    link(bs.outputs[0],nodes.new('ShaderNodeOutputMaterial').inputs[0])
    return mat

def sweep(head,path,width,axis,steps=12,sides=6,depth=.38,offset=0):
    last=None
    for j in range(steps+1):
        t=j/steps
        center=path(t)
        tangent=(path(min(1,t+.001))-path(max(0,t-.001))).normalized()
        normal=tangent.cross(Vector(axis)).normalized()
        across=normal.cross(tangent)
        radius=width*(.44+.73*sin(pi*t)**.73)*(1-.98*t**3)
        ring=[]
        for i in range(sides):
            a=i*2*pi/sides
            x,y,z=center+radius*(across*cos(a)+normal*depth*sin(a))
            v=head.mesh.verts.new((-x,-z,y))
            v[head.vertex_color]=(1,1,1,16/255)
            ring.append(v);head.vertices.append(v)
        if last:
            for i in range(sides):
                k=(i+1)%sides
                head.face((last[i],last[k],ring[k],ring[i]))
                for loop,index,row in zip(head.faces[-1].loops,(i,k,k,i),(j-1,j-1,j,j)):
                    u=.5+.47*cos(index*2*pi/sides)
                    loop[head.uv_layer].uv=(u,.015+.96*(row/steps)*(1-offset)+offset*.65)
        last=ring

def curve(head,points,width,axis,**options):
    a,b,c,d=map(Vector,points)
    def path(t):
        q=1-t
        return a*q**3+b*(3*t*q*q)+c*(3*t*t*q)+d*t**3
    sweep(head,path,width,axis,**options)

def cap(head):
    # A continuous scalp surface, from an asymmetric part down to the tie.
    last=None
    for row in range(15):
        t=row/14
        ring=[]
        for i in range(80):
            a=2*pi*i/80
            start=.55+.077*sin(3*a+.5)+.65*(1-cos(a))+.68*max(0,-cos(a))**2
            b=start+(pi-.052-start)*t
            wave=sin(16*a+1.9*sin(4*a+3*t)+2*t)
            r=1+.021*wave+.013*sin(27*a+4*t)-.12*exp(-46*t)
            k=sin(b)*r
            x=.119*k*sin(a)-.012*(1-t)**3
            y=1.732+.143*k*cos(a)-.015*t
            z=-.001+.153*cos(b)*r
            v=head.mesh.verts.new((-x,-z,y))
            v[head.vertex_color]=(1,1,1,16/255)
            ring.append(v);head.vertices.append(v)
        if last:
            for i in range(80):
                k=(i+1)%80
                head.face((last[i],last[k],ring[k],ring[i]))
                for loop,index,j in zip(head.faces[-1].loops,(i,i+1,i+1,i),(row-1,row-1,row,row)):
                    u=(index%10 if index==i else i%10+1)/10
                    loop[head.uv_layer].uv=(.08+.84*u,.023+.95*j/14)
        last=ring

def style(head,female):
    cap(head)
    rng=Random(149)
    for s in (-1,1):
        for j in range(5):
            f=j/4
            curve(head,((-.015,1.798+.024*f,.082-.034*f),
                (s*(.087+.022*f),1.823+.021*f,.143-.035*f),
                (s*.141,1.706+.076*f,.037-.072*f),
                (s*.052,1.677+.03*f,-.134)),.017,(0,1,-.55),steps=14,depth=.38,offset=.23*f)
        if not female:
            for j in range(16):
                f=j/15
                curve(head,((-.026,1.815,.074-.163*f),
                    (s*.070,1.956-.091*f+.038*sin(j*6.8),.174-.25*f),
                    (s*.151,1.722+.14*f,.093-.215*f),
                    (s*(.116+.029*sin(8*j)),1.712+.065*sin(5*j),.042-.166*f)),
                    .015,(1,0,-.65*s),steps=10,sides=5,depth=.66)
            for j in range(9):
                f=j/8
                curve(head,((-.036,1.837,.035+.04*f), (s*.018,1.913-.04*f,.148),
                            (s*(.125-.071*f),1.8+.015*sin(j),.123+.018*f),
                            (s*(.13-.089*f),1.718+.068*f+.018*sin(j*1.73),.061+.065*f)),
                            .011 if j%3 else .004,(1,0,0),steps=11,sides=5,depth=.57)
            continue
        for j in range(5):
            f=j/4
            curve(head,((-.015+s*.035*f,1.817+.011*f,.096),
                (s*(.095-.033*f),1.827+.020*f,.158),
                (s*(.137-.025*f),1.688,.063+.022*f),
                (s*(.074+.049*f),1.554+.018*s+.072*f,.078+.019*f)),
                (.009 if not j else .004/(j+.25)),(1,0,-s*.6),steps=15,sides=5,depth=.43)
        for j in range(5):
            f=j/4
            curve(head,((s*.083,1.774-.046*f,.075),
                (s*.133,1.726-.085*f,.019),
                (s*(.122-.024*f),1.698-.067*f,-.107),
                (s*.009,1.706,-.163)),.014,(0,1,0),steps=11,sides=5,depth=.59)
        for j in range(3):
            curve(head,((s*.08,1.78,.048),(s*.148,1.71,.015),
                (s*.084,1.646,-.042),(s*(.107+.009*j),1.578+.022*j,-.013)),
                .007/(1+j),(1,0,1),steps=9,sides=4)
        for j in range(4):
            f=j/3
            curve(head,((-.016,1.813,.074),
                (s*(.113-.03*f),1.82-.016*f,.147),
                (s*(.062+.033*f),1.674+.025*f,.119),
                (s*(.107+.009*f),1.594+.03*s+.029*f,.064)),
                .006 if j==0 else .0019,(1,0,-.3*s),steps=11,sides=4,depth=.39)
    if not female:return
    # Gravity and a small lateral wave shape the high ponytail.
    for j in range(13):
        a=2*pi*j/13
        length=.277+.09*rng.random()
        def tail(t):
            phase=a+2*t
            spread=.018+.033*sin(pi*t)+.029*t*t
            return Vector((+.022+.174*t+.039*sin(8*t+a*.23)+spread*cos(phase),
                1.804+.091*sin(2*pi*t)-length*t**1.36+.016*sin(phase),
                -.091-.223*t**.78+spread*sin(phase)-.054*sin(5*t)))
        sweep(head,tail,.025 if j%4 else .009,(1,0,.4),steps=14,sides=5,depth=.64,offset=.24*rng.random())
