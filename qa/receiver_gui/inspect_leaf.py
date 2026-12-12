"""Reopen a GUI-edited drop after taking the temporary library offline.

Run in a fresh Blender process with -- SCRATCH RESULT.json IROBAN-Assets.blend.
"""
import hashlib,json,sys
from pathlib import Path
import bpy
import numpy as np
scratch,out,release=(Path(v) for v in sys.argv[sys.argv.index('--')+1:])
telemetry=json.loads((scratch/'telemetry.json').read_text())
lib=scratch/'library'/'IROBAN-Assets.blend'
source=hashlib.sha256(lib.read_bytes()).hexdigest()
assert source==hashlib.sha256(release.read_bytes()).hexdigest()
retired=scratch/'unavailable-library'
lib.parent.rename(retired)
bpy.ops.wm.open_mainfile(filepath=str(scratch/'receiver.blend'))
obj=bpy.data.objects['IROBAN • 配置用 06 葉のパッチ']
mod,=obj.modifiers
density=next(i.identifier for i in mod.node_group.interface.items_tree if i.name=='密度')
assert abs(mod[density]-.04)<1e-6 and bpy.context.scene.objects.get('Receiver cube') and bpy.context.scene.objects.get('Receiver floor')
assert not bpy.data.libraries
evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
mesh=evaluated.to_mesh()
attr=mesh.attributes['iroban_leaf_id']
ids=np.zeros(len(attr.data),dtype=np.int32);attr.data.foreach_get('value',ids)
assert set(ids)=={0}
count=len(mesh.vertices)
evaluated.to_mesh_clear()
snapshots={h['label']:h for h in telemetry['history']}
initial=snapshots['leaf-drop']['objects'][obj.name]
after=snapshots['leaf-density-0.04']['objects'][obj.name]
assert initial['vertices']==16*count and after['vertices']==count
output={'result':'PASS','blender':bpy.app.version_string,'source_sha256':source,'operation':'Japanese Asset Browser physical mouse drop and modifier density keyboard edit','floor_target':snapshots['leaf-drop']['world_targets']['flower'],'object_translation':initial['location'],'mesh_floor_bounds':initial['bounds'],'default_density':initial['modifier_inputs']['密度'],'edited_density':mod[density],'vertices_before_after':[initial['vertices'],count],'reopened_ids':[0],'donor_folder_removed_before_reopen':True,'linked_libraries':len(bpy.data.libraries)}
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
print(output)
