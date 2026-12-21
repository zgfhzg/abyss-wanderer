import bpy,struct,mathutils,math
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=8
scene.cycles.use_denoising=False
scene.cycles.max_bounces=2
scene.world=bpy.data.worlds.new('Sky')
scene.world.color=(.055,.078,.15)
mats={}
def model(name,p,rot=0):
 f=open('Art/'+name+'.meshbin','rb')
 def read(s):return struct.unpack('<'+s,f.read(struct.calcsize('<'+s)))
 for _ in range(read('I')[0]):
  label,x,y,z,n,t=read('16s3fII')
  data=[read('3f4B') for i in range(n)]
  faces=[read('3H') for i in range(t)]
  mesh=bpy.data.meshes.new(name)
  mesh.from_pydata([(a,-c,b) for a,b,c,*_ in data],[],faces)
  obj=bpy.data.objects.new(name,mesh)
  scene.collection.objects.link(obj)
  obj.location=p;obj.rotation_euler[2]=rot
  slots={}
  for poly,idx in zip(mesh.polygons,faces):
   key=data[idx[0]][3:]
   if key not in mats:
    mat=bpy.data.materials.new(str(key));mat.use_nodes=True
    bs=mat.node_tree.nodes['Principled BSDF']
    col=[(a/255)**2.2 for a in key[:3]]+[1]
    bs.inputs['Base Color'].default_value=col
    if key[3]==128:bs.inputs['Metallic'].default_value=.65;bs.inputs['Roughness'].default_value=.35
    if key[3]==255:bs.inputs['Emission Color'].default_value=col;bs.inputs['Emission Strength'].default_value=4
    mats[key]=mat
   if key not in slots:slots[key]=len(slots);mesh.materials.append(mats[key])
   poly.material_index=slots[key];poly.use_smooth=True
def aim(obj,target):
 obj.rotation_euler=(mathutils.Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
for loc,co,power in [((-3,-4,5),(1,.77,.57),560),((2,2,3),(.35,.61,1),920),((4,-3,2),(.81,.83,1),180)]:
 bpy.ops.object.light_add(type='AREA',location=loc)
 l=bpy.context.object;l.data.energy=power;l.data.color=co;l.data.size=3;aim(l,(0,0,1))
bpy.ops.object.camera_add(location=(0,-6,2.1))
cam=scene.camera=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=3.75;aim(cam,(0,0,.96))
scene.render.resolution_x=1152;scene.render.resolution_y=800
model('Ash',(-.77,0,0),.22);model('Frost',(.94,0,0),-.12)
bpy.ops.mesh.primitive_plane_add(size=20);floor=bpy.context.object
bpy.data.objects.remove(floor,do_unlink=True)
model('Vault',(0,0,0),math.pi)
for x in [-4,0,4]:
 bpy.ops.object.light_add(type='POINT',location=(x,5.8,1.38))
 l=bpy.context.object;l.data.energy=140;l.data.color=(.15,.49,1) if x else (1,.37,.09)
scene.render.filepath=str(Path('Builds/heroes.png').resolve())
bpy.ops.render.render(write_still=True)

cam.location=(6,-6,7.6)
cam.data.ortho_scale=10
aim(cam,(-1,1.4,.73))
model('Keeper',(-3,3,0),.82)
model('Goblin',(1,2,0),-.5)
model('Archer',(-3,-1,0),1.75)
scene.render.filepath=str(Path('Builds/vault.png').resolve())
bpy.ops.render.render(write_still=True)
