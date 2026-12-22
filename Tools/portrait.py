import bpy,mathutils
from pathlib import Path
s=bpy.context.scene
Path('Builds').mkdir(exist_ok=True)
if s.camera:
 s.render.filepath=str(Path('Builds/Order.png').resolve())
 bpy.ops.render.render(write_still=True)
 raise SystemExit(0)
s.world=bpy.data.worlds.new('Cave');s.world.color=(.038,.056,.105)
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.max_bounces=2;s.cycles.use_denoising=False
def aim(o,at):o.rotation_euler=(mathutils.Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
for loc,col,power in [((-3,-3,4),(1,.75,.52),550),((1,1.65,3),(.38,.65,1),1050),((2,-3,2),(.7,.85,1),240)]:
 bpy.ops.object.light_add(type='AREA',location=loc)
 l=bpy.context.object;l.data.energy=power;l.data.color=col;l.data.size=2;aim(l,(0,0,1))
bpy.ops.object.camera_add(location=(0,-6,1.68))
c=s.camera=bpy.context.object;c.data.type='ORTHO';c.data.ortho_scale=3.57;aim(c,(0,0,.97))
s.render.resolution_x=1440;s.render.resolution_y=956
bpy.data.objects['Ash'].rotation_euler.z=.31;bpy.data.objects['Frost'].rotation_euler.z=-.21
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_perspective='CAMERA'
  area.spaces.active.overlay.show_overlays=False
  area.spaces.active.shading.color_type='MATERIAL'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path('Models/Order.blend').resolve()),compress=True)
s.render.filepath=str(Path('Builds/Order.png').resolve())
bpy.ops.render.render(write_still=True)
