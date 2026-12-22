"""Render Frost from the Blender rig. Pass -- before or -- after."""
import bpy, sys
from mathutils import Vector
from pathlib import Path
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.max_bounces=2
scene.cycles.use_denoising=False
out=Path('Builds/Frost').resolve();out.mkdir(exist_ok=True,parents=True)
label=sys.argv[-1]
cam=scene.camera
for obj in bpy.data.objects:
    if obj.name.startswith('Ash'):obj.hide_render=True
actor=bpy.data.objects['Frost']
rig=bpy.data.objects['Frost Rig']
rig.animation_data.action=bpy.data.actions['Frost Idle']
actor.location=(0,0,0)
scene.frame_set(1)
for prefix,angle,center,scale,w,h in [('face',-.2,1.67,.58,660,660),('body',-.22,.983,2.56,1100,930)]:
    actor.rotation_euler.z=angle
    cam.location=(-.19 if prefix=='body' else 0,-6,center+.19)
    cam.rotation_euler=(Vector((cam.location.x,0,center))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=scale
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
    scene.render.filepath=str(out/f'{prefix}-{label}.png')
    bpy.ops.render.render(write_still=True)

# Cropped view at the combat camera's 39-degree elevation. Rotate the actor
# relative to the camera to show the blade and ponytail from opposite sides.
from math import radians, tan
actor.rotation_euler.z=radians(-36)
rig.animation_data.action=bpy.data.actions['Frost Slash']
scene.frame_set(8)
center=Vector((0,0,1))
cam.location=center+Vector((0,-6,6*tan(radians(39))))
cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=3.45
scene.render.resolution_x=900
scene.render.resolution_y=780
scene.render.filepath=str(out/f'quarter-{label}.png')
bpy.ops.render.render(write_still=True)
