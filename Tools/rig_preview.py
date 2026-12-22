"""Blender proof sheet for the actions in WandererRig.blend."""
from pathlib import Path
import bpy
from mathutils import Vector
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=12;s.cycles.use_denoising=False;s.cycles.max_bounces=2
s.render.resolution_x=1100;s.render.resolution_y=720;s.render.resolution_percentage=100
out=Path('Builds/Rig').resolve();out.mkdir(exist_ok=True,parents=True)
cam=s.camera
if cam is None:
    bpy.ops.object.camera_add(location=(0,-6,1.68))
    cam=s.camera=bpy.context.object
    for loc,col,energy in [((-3,-3,4),(1,.75,.52),550),((1,1.65,3),(.38,.65,1),1050),((2,-3,2),(.7,.85,1),240)]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        light=bpy.context.object;light.data.energy=energy;light.data.color=col;light.data.size=2
        light.rotation_euler=(Vector((0,0,1))-light.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=4.45
cam.location=(0,-6,1.85)
cam.rotation_euler=(Vector((0,0,1.16))-cam.location).to_track_quat('-Z','Y').to_euler()
for k,(a,b,t) in enumerate([('Slash','Parry',10),('Run','Run',17),('Idle','Cleave',7)]):
    for name,clip,rot in [('Ash',a,.63),('Frost',b,-.38)]:
        bpy.data.objects[name].rotation_euler.z=rot
        arm=bpy.data.objects[name+' Rig']
        arm.animation_data.action=bpy.data.actions[name+' '+clip]
    if k==0:cam.location.x=-.25
    elif k==1:
        cam.location.x=0
        cam.data.ortho_scale=4.32
    else:
        cam.data.ortho_scale=4.86
        cam.location.z+=.21
    s.frame_set(t)
    s.render.filepath=str(out/(str(k)+'.png'))
    bpy.ops.render.render(write_still=True)
