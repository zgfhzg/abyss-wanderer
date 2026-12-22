"""Geometry/texture check from the Unity export. Run in Blender, optionally -- before."""
import bpy,struct,mathutils,math,sys
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
before='before' in sys.argv
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=14
scene.cycles.use_denoising=False
scene.cycles.max_bounces=2
scene.world=bpy.data.worlds.new('Sky')
scene.world.color=(.034,.053,.12)
maps=[bpy.data.images.load(str(Path('Assets/Game/'+n+'.png').resolve())) for n in (('Order','Flagstone') if before else ('Order','Flagstone','Vigil','SilverFlow'))]
mats={}
def model(name,p,rot=0):
 f=open(('Builds/before/' if before else 'Art/')+name+'.meshbin','rb')
 def read(s):return struct.unpack('<'+s,f.read(struct.calcsize('<'+s)))
 for _ in range(read('I')[0]):
  label,x,y,z,n,t=read('16s3fII')
  data=[read('3f4B2f' if not before and name in ('Ash','Frost') else '3f4B') for i in range(n)]
  faces=[read('3H') for i in range(t)]
  mesh=bpy.data.meshes.new(name)
  mesh.from_pydata([(-a,-c,b) for a,b,c,*_ in data],[],[tri[::-1] for tri in faces])
  obj=bpy.data.objects.new(name,mesh)
  scene.collection.objects.link(obj)
  obj.location=p;obj.rotation_euler[2]=rot
  layer=mesh.uv_layers.new()
  for loop in mesh.loops:
   a,b,c,r,g,bl,tag,*uv=data[loop.vertex_index]
   if tag==64:uv=[a/4.85,c/4.85]
   if tag==80:uv=[.75+.48*(((-c-2 if abs(a)>8.5 else a)*.25)%1-.5)*4,.015+.46*min(1,max(0,(b-1.74)/2.24))]
   if uv:layer.data[loop.index].uv=uv
  slots={}
  for poly,idx in zip(mesh.polygons,faces):
   key=data[idx[0]][3:7];tag=key[3]
   if tag==16 and not before:key=(*key,data[idx[0]][8]>0)
   if tag==12:key=(*key,name)
   if key not in mats:
    mat=bpy.data.materials.new(str(key));mat.use_nodes=True
    bs=mat.node_tree.nodes['Principled BSDF']
    col=[(a/255)**2.2 for a in key[:3]]+[1]
    bs.inputs['Base Color'].default_value=col
    if tag in (128,160):bs.inputs['Metallic'].default_value=.55;bs.inputs['Roughness'].default_value=.34
    if tag==255:bs.inputs['Emission Color'].default_value=col;bs.inputs['Emission Strength'].default_value=5
    if not before and tag==16 and key[-1]:
     tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=maps[3]
     mix=mat.node_tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[1].default_value=col
     mat.node_tree.links.new(tex.outputs[0],mix.inputs[2]);mat.node_tree.links.new(mix.outputs[0],bs.inputs['Base Color'])
    if not before and tag==12:
     tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=maps[2]
     mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    if not before and tag in (32,48,64,80,160):
     tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=maps[int(tag==64)]
     mix=mat.node_tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[1].default_value=col
     mat.node_tree.links.new(tex.outputs[0],mix.inputs[2]);mat.node_tree.links.new(mix.outputs[0],bs.inputs['Base Color'])
     bump=mat.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.32;bump.inputs['Distance'].default_value=.024 if tag==64 else .004
     mat.node_tree.links.new(tex.outputs[0],bump.inputs['Height']);mat.node_tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    mats[key]=mat
   if key not in slots:slots[key]=len(slots);mesh.materials.append(mats[key])
   poly.material_index=slots[key];poly.use_smooth=True
 f.close()
def aim(obj,target):
 obj.rotation_euler=(mathutils.Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
for loc,co,power in [((2,4,7),(1,.81,.64),700),((-3,-4,5),(.42,.66,1),980),((5,-3,2),(.81,.83,1),180)]:
 bpy.ops.object.light_add(type='AREA',location=loc)
 l=bpy.context.object;l.data.energy=power;l.data.color=co;l.data.size=4;aim(l,(0,0,1))
model('Vault',(0,0,0))
for i in range(-8,9,4):
 bpy.ops.object.light_add(type='POINT',location=(-i,-6.24,1.38))
 l=bpy.context.object;l.data.energy=210;l.data.color=(.15,.49,1) if i%8 else (1,.37,.09)
for i in range(-6,7,4):
 bpy.ops.object.light_add(type='POINT',location=(-8.24,i,1.38))
 l=bpy.context.object;l.data.energy=210;l.data.color=(.15,.49,1)
model('Frost',(-1.7,-1.6,0),-1.25)
model('Warden',(-4.58,-2.62,0),1.89)
model('Goblin',(-1.65,-4.85,0),-3.1)
model('Archer',(1.4,-3.3,0),-2.07)
focus=mathutils.Vector((-1.24,-1.17,.48))
bpy.ops.object.camera_add(location=focus+mathutils.Vector((8,8,math.sqrt(128)*math.tan(math.radians(39)))))
cam=scene.camera=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=2*4.8*16/9;aim(cam,focus)
scene.render.resolution_x=1440;scene.render.resolution_y=810
Path('Builds').mkdir(exist_ok=True)
scene.render.filepath=str(Path('Builds/'+('old' if before else 'new')+'.png').resolve())
bpy.ops.render.render(write_still=True)
