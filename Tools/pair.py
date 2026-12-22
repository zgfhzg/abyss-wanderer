"""Side-by-side orthographic Blender study from the actual rig."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=24 if 'final' in sys.argv else 7
s.cycles.use_denoising=False
s.cycles.max_bounces=1
s.world.color=(.016,.015,.022)
cam=s.camera
cam.location=(0,-7,.7)
cam.rotation_euler=(Vector((0,0,.945))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=3.12
for obj in bpy.data.objects:
    if obj.type=='LIGHT':
        obj.data.energy*=.82
        obj.data.color=(.75,.77,1) if obj.location.y>0 else (1,.86,.82)
for name,x in [('Ash',-.775),('Frost',.775)]:
    obj=bpy.data.objects[name]
    obj.location.x=x;obj.rotation_euler.z=.38
    bpy.data.objects[name+' Rig'].animation_data.action=bpy.data.actions[name+' Idle']
s.frame_set(1)
s.render.resolution_x=1200 if 'final' in sys.argv else 700
s.render.resolution_y=s.render.resolution_x*2//3
s.render.resolution_percentage=100
s.render.filepath=str(Path('Assets/StreamingAssets/Selection/vigil.png' if 'final' in sys.argv else 'Builds/V54/pair.png').resolve())
if 'faces' in sys.argv:
    for name,x in [('Ash',-.225),('Frost',.225)]:
        actor=bpy.data.objects[name]
        actor.location.x=x
        actor.rotation_euler.z=.26 if name=='Ash' else -.32
    cam.location=(0,-6,1.74)
    cam.rotation_euler=(Vector((0,0,1.659))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=.95
    s.render.resolution_x=900;s.render.resolution_y=440;s.cycles.samples=18
    s.render.filepath=str(Path('Builds/V54/detail.png').resolve())
elif 'combat' in sys.argv:
    from math import radians,tan
    for name,action,angle in [('Ash','Slash',.9),('Frost','Parry',-.55)]:
        bpy.data.objects[name].rotation_euler.z=angle
        bpy.data.objects[name+' Rig'].animation_data.action=bpy.data.actions[name+' '+action]
    s.frame_set(9)
    cam.location=(0,-6,1+6*tan(radians(39)))
    cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=4.2
    s.render.resolution_x=900;s.render.resolution_y=550;s.cycles.samples=12
    s.render.filepath=str(Path('Builds/V54/combat.png').resolve())
Path(s.render.filepath).parent.mkdir(parents=True,exist_ok=True)
bpy.ops.render.render(write_still=True)
