"""Run with blender -b Models/Order.blend --python-exit-code 1 -P Tests/blender_check.py."""
import bpy,struct
from pathlib import Path
from mathutils import Vector
assert bpy.data.images['Order.png'].packed_file
for name in ['Ash','Frost']:
 rig=bpy.data.objects[name+' Rig']
 assert len(rig.data.bones)==8
 with Path('Art',name+'.meshbin').open('rb') as file:
  def read(fmt):return struct.unpack('<'+fmt,file.read(struct.calcsize('<'+fmt)))
  assert read('I')==(8,)
  for part in range(8):
   label,x,y,z,n,t=read('16s3fII')
   label=label.rstrip(b'\0').decode()
   obj=bpy.data.objects[name+' '+label]
   assert obj['index']==part and obj.modifiers[0].object==rig
   assert (rig.data.bones[label].head_local-Vector((-x,-z,y))).length<1e-5
   mesh=obj.data;mesh.calc_loop_triangles()
   assert len(mesh.loop_triangles)==t
   data=[read('3f4B2f') for _ in range(n)]
   for tri in mesh.loop_triangles:
    for idx,l in zip(read('3H'),reversed(tri.loops[:])):
     a,b,c,r,g,blue,tag,u,v=data[idx]
     i=mesh.loops[l].vertex_index
     assert obj.vertex_groups[label].weight(i)==1
     assert (obj.matrix_local@mesh.vertices[i].co-Vector((-a,-c,b))).length<1e-5
     assert (mesh.uv_layers['Atlas'].data[l].uv-Vector((u,v))).length<1e-5
     assert tuple(round(x*255) for x in mesh.color_attributes['Tint'].data[i].color)==(r,g,blue,tag)
  assert not file.read()
 print(name,'rig, vertices, UVs and colors match Unity input')
