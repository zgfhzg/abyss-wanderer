"""Export two normalized Poly Haven Modular Fort 01 modules for Unity.

blender -b Fort.blend -P Tools/import_fort.py -- /absolute/path/to/Assets/Art/Vault
"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

output = Path(sys.argv[sys.argv.index('--') + 1])
part_names = {
    "Gate": "modular_fort_01_wall_thin_gate_01",
    "Stairs": "modular_fort_01_wall_stairs_straight_01",
}
for label, source in part_names.items():
    part = bpy.data.objects[source]
    mesh = part.data.copy()
    obj = bpy.data.objects.new(label, mesh)
    bpy.context.scene.collection.objects.link(obj)
    coords = [Vector((-v.co.y, v.co.x, v.co.z)) for v in mesh.vertices]
    center = Vector(((max(v.x for v in coords) + min(v.x for v in coords))/2,
                     (max(v.y for v in coords) + min(v.y for v in coords))/2,
                     min(v.z for v in coords)))
    for vertex, point in zip(mesh.vertices, coords):
        vertex.co = (point - center) * .64
    mesh.uv_layers.active = mesh.uv_layers['UVMap_00']
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(output/(label+'.fbx')), use_selection=True,
                             add_leaf_bones=False, bake_anim=False,
                             axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL')
    bpy.data.objects.remove(obj, do_unlink=True)
