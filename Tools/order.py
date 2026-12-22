"""Blender 4.3 authoring. Build editable armor from the base body, or export hand edits.
blender -b -t 4 -P Tools/order.py
blender -b Models/Order.blend -P Tools/order.py -- export
blender -b Models/Order.blend -P Tools/order.py -- heads
"""
import bpy, struct, sys, math
from pathlib import Path
from math import sin,cos,pi,tau
from mathutils import Vector
root=Path.cwd()
art=root/'Art'
names=['Ash','Frost']
def xyz(x,y,z):return (-x,-z,y)
def unity(v):return (-v.x,v.z,-v.y)
def export():
 for name in names:
  parts=sorted((o for o in bpy.data.objects if o.get('hero')==name),key=lambda o:o['index'])
  assert len(parts)==8
  count=0
  with (art/(name+'.meshbin')).open('wb') as f:
   f.write(struct.pack('<I',len(parts)))
   for obj in parts:
    mesh=obj.data;mesh.calc_loop_triangles()
    buf={};indices=[]
    for tri in mesh.loop_triangles:
     for l in reversed(tri.loops[:]):
      i=mesh.loops[l].vertex_index
      uv=tuple(mesh.uv_layers['Atlas'].data[l].uv)
      key=(i,*uv)
      indices.append(buf.setdefault(key,len(buf)))
    assert len(buf)<65536
    mat=obj.parent.matrix_world.inverted()@obj.matrix_world
    f.write(struct.pack('<16s3fII',obj['part'].encode(),*unity(mat.translation),len(buf),len(indices)//3))
    for (i,u,v) in buf:
     rgba=[round(255*c) for c in mesh.color_attributes['Tint'].data[i].color]
     f.write(struct.pack('<3f4B2f',*unity(mat@mesh.vertices[i].co),*rgba,u,v))
    f.write(struct.pack('<%dH'%len(indices),*indices))
    count+=len(indices)//3
  print(name,count,'triangles')
def update_heads():
 sys.path.insert(0,str(root/'Tools'))
 from wanderer_heads import replace_heads
 replace_heads(root/'Assets/StreamingAssets/Selection/wanderers.png')

def frost():
 sys.path.insert(0,str(root/'Tools'))
 from frost import rebuild
 rebuild(root)

if 'frost' in sys.argv:
 frost()
 names=['Frost']
 export()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(root/'Models/Order.blend'),compress=True)
elif 'heads' in sys.argv:
 update_heads()
 frost()
 export()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(root/'Models/Order.blend'),compress=True)
elif 'export' in sys.argv:
 export()
else:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 atlas=bpy.data.images.load(str(root/'Assets/Game/Order.png'));atlas.pack()
 materials={}
 def material(tag):
  if tag in materials:return materials[tag]
  m=bpy.data.materials.new({32:'Mantle',48:'Wool',160:'Cuirass',128:'Brass',255:'Brand'}.get(tag,'Leather and skin'))
  materials[tag]=m;m.use_nodes=True
  nodes=m.node_tree.nodes;link=m.node_tree.links.new;bs=nodes['Principled BSDF']
  tint=nodes.new('ShaderNodeVertexColor');tint.layer_name='Tint';tint.location=(-600,60)
  col=tint.outputs[0]
  gamma=nodes.new('ShaderNodeGamma');gamma.inputs[1].default_value=2.2;gamma.location=(-390,30)
  link(col,gamma.inputs[0]);col=gamma.outputs[0]
  if tag in (32,48,160):
   tex=nodes.new('ShaderNodeTexImage');tex.image=atlas;tex.location=(-500,420)
   mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.location=(-130,180)
   link(col,mix.inputs[1]);link(tex.outputs[0],mix.inputs[2]);col=mix.outputs[0]
   bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.26;bump.inputs['Distance'].default_value=.004
   link(tex.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
  link(col,bs.inputs['Base Color'])
  if tag in (128,160):
   bs.inputs['Metallic'].default_value=.55;bs.inputs['Roughness'].default_value=.34
  if tag==255:
   link(col,bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=3
  return m
 def patch(n,h,fn,tag,quadrant=None,tint='ffffff',flip=False):
  # Open quad surfaces with a UV seam at the back. Each row may follow a different curve.
  start=len(points)
  for j in range(h+1):
   for i in range(n+1):
    u=i/n;v=j/h
    pt=fn(u,v)
    points.append(pt)
    uv.append((.5*(quadrant%2)+.012+.476*u,.5*(1-quadrant//2)+.012+.476*v) if quadrant!=None else (0,0))
    ao=.72+.28*sin(pi*v)**.42
    colors.append((*[round(c*ao) for c in bytes.fromhex(tint)],tag))
    if i*j:
     k=start+j*(n+1)+i
     face=(k-n-2,k-n-1,k,k-1)
     faces.append(face[::-1] if flip else face)
 def edge(n,fn,t,width=.008,c='ba925b'):
  patch(n,1,lambda u,v:fn(u,t+width*v),128,None,c)
 def torso(f):
  w=.208 if f else .244
  waist=.131 if f else .163
  # Draped and split mantle, swept off the sword side. UV follows the pleats.
  def mantle(u,v):
   a=2*u-1;t=1-v
   x=a*(.245+.264*t)-.42*t*t+.066*sin(7*t)*t
   y=1.525-t*(1.29-.22*a*a)+(.055*sin(u*38)+.06*a+.106*abs(sin(u*19))**12)*t**8
   z=-.147-.32*t-.34*t*t+(.022+.058*t)*sin(12*a+2*t)+.067*a*a
   return x,y,z
  patch(36,18,mantle,32,3)
  # Flexible waist lames taper to the buckle.
  for j in range(4):
   def lame(u,v):
    a=tau*u-pi
    return ((waist+.026-.02*v+.012*j/3)*sin(a),1.015+j*.063+.096*v-.042*max(0,cos(a))**5,(.15-.022*v)*cos(a))
   patch(18,3,lame,160,0,'c5c6cc')
   edge(18,lambda u,v:tuple(q*(1.014 if i!=1 else 1) for i,q in enumerate(lame(u,v))),0,.059)
  def breast(u,v):
   a=(u-.5)*pi
   b=sin(v*pi*.8)
   return ((waist+(w-waist)*b)*sin(a),1.16+.32*v+.064*abs(sin(a))*(1-v),(.14+.057*sin(v*pi)-.012*v)*cos(a)+.012*max(0,cos(6*a))**6*cos(a)**8)
  patch(24,10,breast,160,2)
  edge(24,lambda u,v:tuple(q*(1.009 if i!=1 else 1) for i,q in enumerate(breast(u,v))),0,.023)
  # Flared tassets and unequal tails
  for s in (-1,1):
   for j in range(3):
    def skirt(u,v):
     a=.22+2.14*u
     return (s*((.251 if f else .274)-.021*j-.032*v)*sin(a),.631+.093*j+.133*v+.091*u-.058*sin(pi*u)**4,(.195-.009*j-.02*v)*cos(a))
    patch(14,4,skirt,160,0,'ced3df' if j==2 else '9496a3',s<0)
    edge(14,lambda u,v:tuple(q*(1.01 if i!=1 else 1) for i,q in enumerate(skirt(u,v))),0,.042)
  patch(10,7,lambda u,v:((u-.5)*(.136+.045*v)-.045*(1-v),.456+.498*v+.114*abs(2*u-1)*(1-v),.192+.01*sin(8*u)-.032*v),48,3)
  for j in range(3):
   def wrap(u,v):
    a=tau*u-pi
    return ((.224-j*.027+.018*sin(pi*v))*sin(a),1.422+.038*j+.061*v+.043*abs(sin(a))+.026*sin(a*2+j),(.174+.022*sin(pi*v)-j*.019)*cos(a))
   patch(24,4,wrap,48,1)
  # Broad shoulder strap and buckle in place of the old round cord
  def strap(u,v):
   x=.158-.34*v+.052*(u-.5)
   return x,1.018+.45*v+.04*(u-.5),.114+.089*sin(pi*v*.91)+.016
  patch(3,14,strap,0,None,'58392c')
  for t in [.22,.27,.81]:edge(3,lambda u,v:(strap(u,v)[0],strap(u,v)[1],strap(u,v)[2]+.003),t,.016)
  # Raised reliquary at the cloak clasp, buckle studs and the leather keeper.
  def stud(x,y,z,r,tag,c):
   patch(8,3,lambda u,v:(x+r*cos(tau*u)*sin(.04+v*3.06),y+r*sin(tau*u)*sin(.04+v*3.06),z-.64*r*cos(.04+v*3.06)),tag,None,c)
  stud(-.172,1.474,.168,.039,128,'b18a56')
  stud(-.172,1.474,.188,.021,255,'883af1')
  for i in range(4):
   a=tau*i/4
   stud(-.172+.034*cos(a),1.474+.034*sin(a),.184,.0051,128,'ecd090')
  for x in (-.073,.073):stud(x,.987,.164,.011,128,'d1a564')
  if f:
   # Locks share a curved centre line, with a slightly different twist, length
   # and wind curl for each ribbon. Ends settle behind the pauldron.
   for j in range(14):
    def hair(u,v):
     a=tau*j/14+v*.87
     r=(.022+.052*sin(pi*v)**.6)*(1-.68*v**4)
     length=.51+.12*cos(j*2.4)
     x=-.025-.379*v+.063*sin(7*v)-.064*sin(3*v)+r*cos(a)
     y=1.837+.168*sin(4.61*v)-length*v*v+.047*sin(6*v)*cos(a)+.061*sin(a)*v
     z=-.144-.34*v-.047*sin(pi*v)+r*sin(a)+.052*v*v*cos(4*j)
     width=(.014+.023*sin(pi*v)**.57)*(1-.94*v**3)
     return x+width*cos(tau*u),y+width*sin(tau*u)*(1-v),z+width*sin(tau*u)*(.15+v)
    patch(5,10,hair,0,None,['abb0be','ebedf4','c9cbd6','939baa'][j%4])
 def shoulder(s,f):
  def elbow(u,v):
   a=(u-.5)*tau
   return (s*(.369-.034*v+.085*sin(a)),1.065+.165*v,.081-.067*v+.081*cos(a))
  patch(12,3,elbow,48,1,flip=s<0)
  for t in (.38,.86):edge(12,lambda u,v:(elbow(u,v)[0]*1.004,elbow(u,v)[1],elbow(u,v)[2]*1.02),t,.043)
  # Winged asymmetric pauldrons. Upper plate carries the order's seal.
  for j in range(3):
   def shell(u,v):
    a=pi*(u-.5)
    radius=(.159-.018*j-(.017 if f else 0))*(1-.45*v*v)
    x=(.232 if f else .268)+.029*j-.049*v+radius*sin(a)
    y=1.358-.067*j+.162*v+.052*abs(sin(a))+.036*max(0,sin(a))**4-.023*cos(a)**6
    return s*x,y,(.164-.012*j)*cos(a)*(1-.81*v*v)
   patch(16,5,shell,160,2 if not j else 0,'ffffff' if not j else 'b4b7c1',s<0)
   def back(u,v):
    x,y,z=shell(u,v)
    return x,y,-z
   patch(16,5,back,160,0,'c2c6cf',s>0)
   for fn in (shell,back):
    edge(16,lambda u,v:(fn(u,v)[0],fn(u,v)[1]-.002,fn(u,v)[2]*1.018),0,.048)
   patch(16,2,lambda u,v:(shell(u,1)[0],shell(u,1)[1]+.01*sin(pi*v),shell(u,1)[2]*(1-2*v)),160,0)
  for j in range(3):
   def vambrace(u,v):
    a=(u-.5)*tau;r=.063+.009*j-.013*v
    t=.08+.25*j+.32*v
    return (s*(.423-.071*t+r*sin(a)),.899+.233*t+.036*cos(a),.189-.159*t+r*cos(a))
   patch(12,3,vambrace,160,0,'c1c4cb',s<0)
 for f,name in enumerate(names):
  parent=bpy.data.objects.new(name,None);bpy.context.scene.collection.objects.link(parent)
  parent.location.x=(f-.5)*1.59
  with (root/'Builds/Base'/(name+'.meshbin')).open('rb') as stream:
   def read(fmt):return struct.unpack('<'+fmt,stream.read(struct.calcsize('<'+fmt)))
   for index in range(read('I')[0]):
    label,x,y,z,n,t=read('16s3fII');label=label.rstrip(b'\0').decode()
    data=[read('3f4B') for _ in range(n)]
    points=[];faces=[];colors=[];uv=[];used={}
    for _ in range(t):
     tri=read('3H')
     a,b,c,r,g,bl,tag=data[tri[0]]
     if label=='Body':
      if f and tri[0]>=n-13*42:continue
      if tag==32 or (b<1.57 and tag==160):continue
      if .68<b<.939 and tag==128:continue
      if b<.94 and abs(a)<.14 and c>.12:continue
      if 1.02<b<1.62 and (tag==128 or (r,g,bl) in [(24,39,66),(36,56,89),(87,57,47),(130,84,57)]):continue
     if label in ('Blade','Brand') and b>1.196 and tag in (128,160):continue
     for i in tri:
      if i in used:continue
      px,py,pz,*col=data[i]
      if label=='Body' and py>1.58 and pz>-.15:
       px*=.967
      if label=='Body' and pz<-.17 and f:
       px-=.25*max(0,1.88-py)
       pz-=.24*max(0,1.88-py)
      used[i]=len(points);points.append((px,py,pz));colors.append(col);uv.append((0,0))
     faces.append(tuple(used[i] for i in tri))
    if label=='Body':torso(f)
    if label in ('Blade','Brand'):shoulder(1 if label=='Blade' else -1,f)
    if label=='Blade':
     # The hand seal rides on the outermost bracer.
     def seal(u,v):
      x=(.009+.032*sin(pi*v))*(u-.5)*2
      return .414-.057*v+x,.929+.178*v,.258-.128*v-abs(x)*.31
     for side in (0,1):
      def line(u,v):
       a=abs(2*v-1)
       return seal(.5+(.5-side)*(.88-.83*a)+(u-.5)*.108,v)
      patch(2,10,line,255,None,'b05fff')
    if label.startswith('Shin'):
     side=1 if label=='ShinR' else -1
     def toe(u,v):
      a=(u-.5)*pi
      return (x+side*.035+.086*sin(a)*(1-.42*v**2),.039+(.094-.055*v)*cos(a),z+.005+.167*v)
     patch(10,4,toe,160,0,'c7cad6')
     for t in (.18,.48):edge(10,lambda u,v:(toe(u,v)[0],toe(u,v)[1]+.002,toe(u,v)[2]),t,.032)

     s=1 if label.endswith('R') else -1
     def greave(u,v):
      a=pi*(u-.5)
      return (x+s*.035*(1-v)+(.077+.018*v)*sin(a),.129+.317*v+.046*abs(sin(a)),z-.045+.04*v+(.096+.021*v)*cos(a))
     patch(12,6,greave,160,0,'c4c8d4')
     def knee(u,v):
      a=pi*(u-.5)
      return (x+.097*sin(a)*(.61+.39*sin(pi*v)),.378+.224*v+.045*abs(sin(a))*(1-2*v),z+.054+(.061+.045*sin(pi*v))*cos(a))
     patch(14,6,knee,160,2)
     edge(14,lambda u,v:(knee(u,v)[0],knee(u,v)[1],knee(u,v)[2]+.002),.936,.053)
    pivot=Vector(xyz(x,y,z))
    mesh=bpy.data.meshes.new(name+' '+label)
    mesh.from_pydata([Vector(xyz(*p))-pivot for p in points],[],[tri[::-1] for tri in faces])
    obj=bpy.data.objects.new(name+' '+label,mesh)
    bpy.context.scene.collection.objects.link(obj);obj.parent=parent;obj.location=pivot
    obj['index']=index;obj['hero']=name;obj['part']=label
    for tag in sorted(set(c[3] for c in colors)):mesh.materials.append(material(tag))
    layer=mesh.uv_layers.new(name='Atlas')
    col=mesh.color_attributes.new(name='Tint',type='FLOAT_COLOR',domain='POINT')
    for i,c in enumerate(colors):col.data[i].color=tuple(q/255 for q in c)
    for l in mesh.loops:layer.data[l.index].uv=uv[l.vertex_index]
    for poly in mesh.polygons:
     poly.use_smooth=True
     poly.material_index=mesh.materials.find(material(colors[poly.vertices[0]][3]).name)
  # Non-destructive rigid weights, matching the runtime pivot hierarchy.
  rig=bpy.data.armatures.new(name+' Skeleton')
  arm=bpy.data.objects.new(name+' Rig',rig)
  bpy.context.scene.collection.objects.link(arm);arm.parent=parent
  rig.display_type='STICK';arm.show_in_front=False
  bpy.context.view_layer.objects.active=arm;arm.select_set(True)
  bpy.ops.object.mode_set(mode='EDIT')
  links={'Blade':'Body','Brand':'Body','Weapon':'Blade','ShinL':'ThighL','ShinR':'ThighR'}
  pieces={o['part']:o for o in parent.children if o.type=='MESH'}
  for label,obj in pieces.items():
   bone=rig.edit_bones.new(label)
   bone.head=obj.location
   bone.tail=bone.head+Vector((0,0,1.32 if label=='Body' else -.32))
  for child,base in links.items():rig.edit_bones[child].parent=rig.edit_bones[base]
  bpy.ops.object.mode_set(mode='OBJECT');arm.select_set(False)
  for label,obj in pieces.items():
   group=obj.vertex_groups.new(name=label)
   group.add(list(range(len(obj.data.vertices))),1,'REPLACE')
   mod=obj.modifiers.new('Rigid '+label,'ARMATURE');mod.object=arm
 update_heads()
 frost()
 export()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(root/'Models/Order.blend'),compress=True)
