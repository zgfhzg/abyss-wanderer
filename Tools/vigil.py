"""Tailor the two v0.5.3 Blender bases to the paired sentinels reference."""
import bpy,bmesh
from math import sin,cos,pi,tau
from mathutils import Vector
import frost

def tailor(obj):
    if obj.get('vigil'):return
    part=obj['part']
    female=obj['hero']=='Frost'
    m=bmesh.new();m.from_mesh(obj.data)
    tint=m.verts.layers.float_color['Tint']
    uv=m.loops.layers.uv['Atlas']
    weights=m.verts.layers.deform.verify()
    def point(v):
        p=v.co+obj.location
        return Vector((-p.x,p.z,-p.y))
    def local(p):
        x,y,z=p
        return Vector((-x,-z,y))-obj.location
    slots={}
    for tag,name in [(0,'Leather and skin'),(128,'Brass'),(255,'Brand'),(48,'Wool'),(160,'Cuirass')]:
        if obj.data.materials.find(name)<0:obj.data.materials.append(bpy.data.materials[name])
        slots[tag]=obj.data.materials.find(name)
    def color(v,c,tag):
        v[tint]=(*[q/255 for q in c],tag/255)
    pending=set(m.verts);remove=[]
    while pending:
        island=[pending.pop()]
        for v in island:
            for e in v.link_edges:
                q=e.other_vert(v)
                if q in pending:pending.remove(q);island.append(q)
        tag=round(island[0][tint][3]*255)
        pts=[point(v) for v in island]
        lo=min(p.y for p in pts);hi=max(p.y for p in pts)
        if part=='Body' and ((tag in (128,255) and lo>1.4) or (tag==0 and lo>.99 and hi>1.4 and min(p.z for p in pts)>.08)):
            remove.extend(island);continue
        if part=='Blade' and (tag==255 or (tag in (160,128) and .86<lo and hi<1.178)):
            remove.extend(island);continue
        if part=='Brand' and tag in (128,160) and hi>1.23:
            remove.extend(island);continue
        for p,v in zip(pts,island):
            x,y,z=p
            if tag==128:color(v,(154,138,127),128)
            if tag==160:color(v,(206,205,219) if y>1.15 else (166,164,177),160)
            if part=='Body':
                if tag==32:
                    x*=.95;z*=.81;x-=max(0,1.51-y)*.115
                    y+=max(0,.7-y)*(.25+.14*sin(50*x)+.09*sin(128*x))
                    color(v,(117,109,145),tag)
                elif tag==48 and lo>1.35:
                    x*=1.1;y+=.143*x-.018;z*=1.08
                    color(v,(150,138,172),tag)
                elif tag==48:
                    x-=.041;y-=.096*max(0,(.83-y)*3)+.012*sin(x*170)
                elif tag in (128,160) and lo>1.11 and hi>1.15:
                    y+=.057*abs(sin(x*18))*max(0,1-(y-1.15)*4)
                elif tag==0 and hi>1.6:
                    x*=.82;z*=.8;color(v,(153,105,87),0)
                if tag in (128,160) and .5<lo<.94:color(v,(97,88,99) if tag==160 else (122,107,94),tag)
            if part=='Brand' and tag==0 and y>1.34:
                x*=.76
                y=1.34+.32*(y-1.34)
            if part=='Blade':
                if tag in (160,128) and hi>1.23:
                    y-=max(0,y-1.42)*.47+max(0,abs(x)-.26)*.21
                    x*=.94
                if tag==128 and lo<.85:color(v,(111,74,80),tag)
            if part=='Weapon':
                x=.423+(x-.423)*.91
                y=.899+(y-.899)*.91
                z=.189+(z-.189)*.91
                if tag==255:color(v,(78,41,106),tag)
                elif hi-lo>.5:color(v,(215,207,208),128)
            if part.startswith('Shin') and tag==0:color(v,(54,45,47),0)
            v.co=local((x,y,z))
    bmesh.ops.delete(m,geom=remove,context='VERTS')
    def grid(n,k,fn,c,tag=0):
        prev=None
        for j in range(k+1):
            row=[]
            for i in range(n+1):
                v=m.verts.new(local(fn(i/n,j/k)))
                color(v,c,tag);v[weights][obj.vertex_groups[part].index]=1
                row.append(v)
                if i and j:
                    face=m.faces.new((prev[i-1],prev[i],v,row[i-1]))
                    face.smooth=True;face.material_index=slots[tag]
                    for loop,du,dv in zip(face.loops,(-1,0,0,-1),(-1,-1,0,0)):
                        loop[uv].uv=(.51+.46*(i+du)/n,.515+.46*(j+dv)/k) if tag==48 else (0,0)
            prev=row
    metal=(182,161,133)
    def tube(a,b,r,c=metal,tag=128,n=6):
        a,b=Vector(a),Vector(b)
        axis=(b-a).normalized()
        side=axis.orthogonal().normalized()
        other=axis.cross(side)
        grid(n,1,lambda u,t:a.lerp(b,t)+r*(side*cos(tau*u)+other*sin(tau*u)),c,tag)
    if part=='Blade':
        def arm(a,t,extra=0):
            r=(.043+.022*sin(2.17*t))*(.95 if female else 1)+extra
            return (.423-(.09 if female else .071)*t+r*sin(a),.902+.235*t+.048*cos(a),.189-.16*t+r*cos(a))
        grid(16,9,lambda u,t:arm(tau*u,t),(151,105,97))
        def sigil(fn,k,w,c):
            grid(1,k,lambda u,t:arm(fn(t)[0]+w*(u-.5),fn(t)[1],.003),(c,64,250),255)
        for s in (-1,1):
            sigil(lambda t:(.31+s*(.078+.31*sin(pi*t)**2+.11*sin(t*11)),.001+.94*t),18,.066,143)
            sigil(lambda t:(.31+s*(.15+.59*t),.55-.37*t+.036*sin(12*t)),9,.053,184)
        grid(24,1,lambda u,t:arm(.31+(.38+.09*t)*cos(tau*u),.58+(.101+.025*t)*sin(tau*u),.006),(202,112,255),255)
        for s in (-1,1):
            grid(1,9,lambda u,t:(.422+s*(.007+.019*t+.008*sin(8*t))+.004*u,
                          .947-.087*t,.251-.009*t-.011*(1-t)**4),(127,49,235),255)
        sigil(lambda t:(.31,.48+.21*t),4,.096,224)
    if part=='Brand':
        for i in range(3):
            def fold(u,v):
                a=tau*u
                r=(.159 if female else .183)-.043*v+.011*sin(pi*v)
                return (-.229+.087*v+r*sin(a),1.246+.108*v+.052*i+.107*sin(a)+.018*cos(a*2),r*cos(a)+.011)
            grid(22,4,fold,(140,130,173),48)
    if part=='Body':
        # Raised compass brooch, leather crossbelt, satchel and lantern.
        for i in range(4):
            a=i*pi/2
            def star(t):
                return (.119+.049*cos(t),1.491+.049*sin(t),.207 if female else .229)
            tube(star(a),star(a+pi/4),.0045)
            tube(star(a+pi/4),star(a+pi/2),.0045)
            tube(star(a),(.119,1.491,star(a)[2]+.018),.006)
        for j in range(3):
            grid(13,3,lambda u,t:(.12-.492*u+.026*t+.036*u**8,1.435+.037*j+.07*t-.157*u**2-.045*u**8,
                 .192+.015*sin(pi*t)-.10*u**3-.014*j-.199*u**11),(136,124,166),48)
        grid(3,12,lambda u,t:(.214-.113*t+.042*(u-.5),1.215+.265*t+.021*(u-.5),.074+.132*t+.018*sin(t*pi)),(64,45,43))
        grid(20,3,lambda u,t:(.216*sin(tau*u),.913+.044*t+.061*sin(tau*u),.177*cos(tau*u)),(57,40,36))
        for j in range(2):
            grid(12,3,lambda u,t:(.167+(.067+.007*j)*sin(tau*u),.796+.086*j+(.14-.079*j)*t+.019*sin(tau*u),.135+(.049+.012*j)*cos(tau*u)),(66+11*j,46+8*j,40+9*j))
        tube((.139,.903,.204),(.139,.939,.204),.009)
        tube((.061,.956,.185),(.061,.873,.215),.006)
        for i in range(5):
            a=tau*i/5
            tube((.061+.021*cos(a),.872,.211+.021*sin(a)),(.061+.019*cos(a),.809,.211+.019*sin(a)),.003)
        for y in [.807,.868]:tube((.061,y,.211),(.061,y+.008,.211),.026,n=10)
        tube((.061,.816,.211),(.061,.865,.211),.012,(221,158,86))
    if part.startswith('Shin'):
        s=1 if part=='ShinR' else -1
        x=-obj.location.x
        z=-obj.location.y
        for j in range(2):
            grid(16,2,lambda u,t:(x+s*.019+.084*sin(tau*u),.275+.088*j+.027*t+.034*sin(tau*u),z-.036+.103*cos(tau*u)),(87,68,63),0)
    if part.startswith('Thigh'):
        for j in range(2):
            s=1 if part=='ThighR' else -1
            grid(14,1,lambda u,t:(s*(.151+.089*sin(tau*u)),.616+.079*j+.026*t+.04*sin(tau*u),.015+.12*cos(tau*u)),(85,65,56),0)
    # Close the stance around the waist while keeping both wrists and pivots fixed.
    if part=='Body':
        for v in m.verts:
            x,y,z=point(v)
            if .77<y<1.35 and z>-.21:
                x*=1-(.105 if female else .048)*sin(pi*(y-.77)/.58)
            if .39<y<.93 and z>.15:
                y+=.06*(.93-y)
            v.co=local((x,y,z))
    m.to_mesh(obj.data);m.free();obj.data.update();obj['vigil']=True

def build(root):
    for name in ('Ash','Frost'):
        for obj in bpy.data.objects:
            if obj.get('hero')==name:tailor(obj)
        frost.rebuild(root,name)
