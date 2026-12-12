"""blender -b --python-exit-code 3 -P verify_blender.py -- /path/to/IROBAN-Assets.blend
Tests files in memory. Does not modify delivered scenes.
"""
import json
import sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parent
catalog=json.loads((ROOT/'catalog.json').read_text())['items']
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
kit=Path(arg[0]).resolve() if arg else None
qa=Path(arg[1]).resolve() if len(arg)>1 else None
results=[]
for row in catalog:
    d=row['detail'];num=row['list']['number']
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/d['scene']))
    sc=bpy.context.scene
    assert sc.render.engine=='BLENDER_EEVEE_NEXT' and sc.camera
    dst=d['iroban_target']
    obj=bpy.data.objects[dst['object']]
    ng=next((mod.node_group for mod in obj.modifiers if mod.type=='NODES'),None)
    motion=67<=int(num)<=82
    if motion:
        actions=[o.animation_data.action for o in sc.objects if o.animation_data and o.animation_data.action]
        assert any(abs(fc.evaluate(16)-fc.evaluate(1))>.001 or abs(fc.evaluate(25)-fc.evaluate(1))>.001 for a in actions for fc in a.fcurves)
    if int(num)>=83:
        assert ng
        assert len(ng.links)>=4
    if kit:
        with bpy.data.libraries.load(str(kit),link=False) as (source,dest):
            assert dst['asset'] in source.materials
            dest.materials=[dst['asset']]
        m=dest.materials[0]
        if ng:
            node=next(n for n in ng.nodes if n.bl_idname=='GeometryNodeSetMaterial')
            node.inputs['Material'].default_value=m
            assert node.inputs['Material'].default_value == m
        else:
            obj.data.materials[0]=m
            assert obj.material_slots[0].material == m
        bpy.context.view_layer.update()
        if qa and num in {'051','067','089'}:
            sc.render.filepath=str(qa/f'{num}-iroban.png')
            bpy.ops.render.render(write_still=True)
    results.append({'number':num,'reopened':True,'motion_curve_sampled':motion,'geometry_nodes_checked':bool(ng),'iroban_material_assigned':bool(kit),'iroban_test_render':bool(kit and qa and num in {'051','067','089'})})
    print('VERIFIED',num,flush=True)
if qa:
    (qa/'blender-qa.json').write_text(json.dumps({'blender':bpy.app.version_string,'items':results},ensure_ascii=False,indent=2))

