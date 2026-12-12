"""Blender 4.3 receiver test. No shipped asset is changed.
blender -b --factory-startup -t 2 -P qa/receiver_light/verify.py
"""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from shutil import copyfile
import bpy
import numpy as np
from mathutils import Vector

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT/'src'))
from check_film_light import studio
from check_lights import render
from film_light import CUE
from rig_handles import RIGS

LIB = Path(sys.argv[sys.argv.index('--')+1]).resolve() if '--' in sys.argv else ROOT/'AssetLibrary/IROBAN-Assets.blend'
ANCHOR = Vector((12,-7,2))
CURRENT = 109
PROBE = 'QA • experimental target pivot'


def append_object(source, name):
    assert bpy.ops.wm.append(directory=str(source/'Object')+'/',filename=name,link=False) == {'FINISHED'}
    return bpy.data.objects[name]


def snap(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(area=area,region=region):
        assert bpy.ops.view3d.snap_selected_to_cursor(use_offset=False) == {'FINISHED'}
    bpy.context.view_layer.update()
    np.testing.assert_allclose(obj.matrix_world.translation, ANCHOR, atol=1e-6)


def impact(obj, scene):
    scene.view_layers[0].update()
    origin = obj.matrix_world.translation
    axis = obj.matrix_world.to_quaternion() @ Vector((0,0,-1))
    t = (ANCHOR.z-origin.z) / axis.z
    return dict(origin=list(origin), hit_world=list(origin+t*axis), distance_to_plane=t)


def metrics(base,other):
    diff = np.abs(other-base)
    # Focus on the machined targets and not the distant floor.
    target = diff[75:177, 30:450]
    return dict(mean_linear=float(diff.mean()), changed_fraction=float((diff.max(axis=2)>.015).mean()),
                target_changed_fraction=float((target.max(axis=2)>.015).mean()))


def experimental_wrapper(path, donor):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cue = append_object(donor, CUE)
    bank = bpy.data.collections.new('QA • cue only')
    bank.objects.link(cue)
    for owner in list(cue.users_collection):
        if owner != bank:
            owner.objects.unlink(cue)
    pivot = bpy.data.objects.new(PROBE,None)
    pivot.instance_type = 'COLLECTION'
    pivot.instance_collection = bank
    pivot.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def run():
    with TemporaryDirectory(prefix='iroban-offorigin-') as temp:
        receiver = Path(temp)/'receiver.blend'
        proposed = Path(temp)/'proposed.blend'
        donor = Path(temp)/'v170.blend'
        copyfile(LIB, donor)
        experimental_wrapper(proposed, donor)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        studio(scene)
        scene.name = '既存ショット • 109f'
        scene.eevee.taa_render_samples = 6
        scene.render.resolution_x,scene.render.resolution_y = 480,270
        for obj in scene.objects:
            obj.location += ANCHOR
        scene.cursor.location = ANCHOR
        scene.frame_set(CURRENT)
        cam_pose = np.asarray(scene.camera.matrix_world.copy())
        original_names = {obj.name for obj in scene.objects}
        bpy.ops.wm.save_as_mainfile(filepath=str(receiver))
        baseline = render(scene,OUT/'00-existing.png')
        report = dict(blender=bpy.app.version_string, library_sha256=sha256(LIB.read_bytes()).hexdigest(),
                      target=ANCHOR[:], existing_frame=CURRENT, before_object_count=len(original_names),
                      camera=scene.camera.name, existing_camera_orthographic_width=scene.camera.data.ortho_scale)
        cue = append_object(donor, CUE)
        assert original_names == {obj.name for obj in scene.objects if obj != cue}
        assert scene.frame_current==CURRENT
        scene.frame_set(25)
        np.testing.assert_array_equal(np.asarray(scene.camera.matrix_world),cam_pose)
        authored_position = cue.location.copy()
        authored = render(scene,OUT/'01-append-at-saved-location.png')
        report['cue_append_origin'] = impact(cue,scene)
        report['append_on_existing_subject'] = metrics(baseline,authored)
        snap(cue)
        snapped = render(scene,OUT/'02-cue-snap-to-subject.png')
        report['cue_snap_to_subject'] = impact(cue,scene)
        report['snap_on_existing_subject'] = metrics(baseline,snapped)
        cue.location = authored_position
        cue.delta_location = ANCHOR
        bpy.context.view_layer.update()
        corrected = render(scene,OUT/'03-cue-offset-corrected.png')
        report['cue_target_offset'] = impact(cue,scene)
        report['corrected_on_subject'] = metrics(baseline,corrected)
        assert abs(report['cue_snap_to_subject']['distance_to_plane']) < 1e-6
        np.testing.assert_allclose(report['cue_target_offset']['hit_world'], ANCHOR, atol=2e-5)
        assert report['corrected_on_subject']['target_changed_fraction'] > .04
        assert report['append_on_existing_subject']['target_changed_fraction'] < .01
        assert report['snap_on_existing_subject']['target_changed_fraction'] < .01
        scene.frame_set(CURRENT)
        offcut = render(scene,OUT/'04-cue-after-strip.png')
        report['correct_location_after_strip'] = metrics(baseline,offcut)
        strip = cue.animation_data.nla_tracks[0].strips[0]
        strip.frame_start_ui = CURRENT-24
        scene.frame_set(CURRENT)
        middle = render(scene,OUT/'05-cue-retimed-to-109.png')
        report['current_shot_after_retiming'] = metrics(baseline,middle)
        assert metrics(corrected,middle)['mean_linear'] < .001
        bpy.ops.wm.open_mainfile(filepath=str(receiver))
        scene = bpy.context.scene
        handle = append_object(proposed,PROBE)
        snap(handle)
        scene.frame_set(25)
        wrapped = render(scene,OUT/'06-experimental-pivot.png')
        report['nonshipping_pivot_snap_vs_corrected'] = metrics(corrected,wrapped)
        assert report['nonshipping_pivot_snap_vs_corrected']['mean_linear'] < .001
        measured = {}
        for i,(name,_) in enumerate(RIGS):
            bpy.ops.wm.open_mainfile(filepath=str(receiver))
            scene = bpy.context.scene
            rig = append_object(donor,name)
            def positions():
                return {j.object.data.type: list(j.matrix_world.translation)
                        for j in bpy.context.evaluated_depsgraph_get().object_instances
                        if j.is_instance and j.object.type=='LIGHT'}
            raw = positions()
            first = render(scene,OUT/f'0{7+i*2}-rig-{i+1}-append.png')
            snap(rig)
            placed = positions()
            for kind in ('SUN','AREA'):
                np.testing.assert_allclose(np.array(placed[kind])-raw[kind],ANCHOR,atol=1e-5)
            second=render(scene,OUT/f'{8+i*2:02d}-rig-{i+1}-snapped.png')
            measured[name]=dict(appended_origin=[0,0,0], raw_lights=raw, placed_lights=placed,
                                initial_vs_placed=metrics(first,second))
        report['static_rigs']=measured
        report['result']='PASS'
        (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('OFF ORIGIN RECEIVER PASS',json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    run()
