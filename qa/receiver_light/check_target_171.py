"""Run Blender -b --factory-startup -P qa/receiver_light/check_target_171.py -- AssetLibrary/IROBAN-Assets.blend
The donor and all saved receiver projects are disposable copies. This test writes only in v171/.
"""
from hashlib import sha256
import json
from math import degrees
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'src'))
from check_film_light import receive, test_motion, studio
from check_lights import render
from film_light import CUE, TARGET, EDITABLE_RIG


def check_target(source, out, previous_midframe):
    """Exercise both drop-ready instancing and independently timed real collections."""
    anchor = Vector((12, -7, 2))

    def scene_at_anchor():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = bpy.context.scene
        studio(s)
        s.render.resolution_x, s.render.resolution_y = 480,270
        s.eevee.taa_render_samples = 6
        for o in s.objects:
            o.location += anchor
        s.cursor.location = anchor
        s.frame_set(109)
        return s

    def place(root, point):
        bpy.ops.object.select_all(action='DESELECT')
        root.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.context.scene.cursor.location = point
        area = next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        region = next(r for r in area.regions if r.type=='WINDOW')
        with bpy.context.temp_override(area=area, region=region):
            assert bpy.ops.view3d.snap_selected_to_cursor(use_offset=False) == {'FINISHED'}
        bpy.context.view_layer.update()

    def ground_hit(matrix):
        origin = matrix.translation
        axis = matrix.to_quaternion() @ Vector((0,0,-1))
        return origin + axis * ((anchor.z-origin.z)/axis.z)

    with TemporaryDirectory(prefix='iroban-cue-target-') as work:
        library = Path(work)/'library.blend'
        receiving = Path(work)/'receiver.blend'
        copyfile(source, library)
        scene = scene_at_anchor()
        initial = set(scene.objects)
        assert bpy.ops.wm.append(directory=str(library/'Object')+'/',filename=TARGET,link=False) == {'FINISHED'}
        target = bpy.data.objects[TARGET]
        assert set(scene.objects)-initial == {target} and target.type=='EMPTY'
        assert target.instance_collection.name==EDITABLE_RIG and target.instance_collection.asset_data is None
        place(target, anchor)
        points = {}
        for frame in (1,25,49):
            scene.frame_set(frame)
            optics = [i.matrix_world.copy() for i in bpy.context.evaluated_depsgraph_get().object_instances
                      if i.is_instance and i.object.type=='LIGHT']
            assert len(optics)==1
            points[frame] = list(ground_hit(optics[0]))
        np.testing.assert_allclose(points[25], anchor, atol=2e-5)
        assert points[49][0]-points[1][0] > 9.7
        scene.frame_set(25)
        target_pixels = render(scene, out/'target-off-origin.png')
        target_error = float(np.abs(previous_midframe-target_pixels).mean())
        assert target_error < 1e-5, target_error

        scene = scene_at_anchor()

        def append_real(position):
            before = set(scene.objects)
            assert bpy.ops.wm.append(directory=str(library/'Collection')+'/', filename=EDITABLE_RIG,link=False,
                                     instance_collections=False,do_reuse_local_id=False) == {'FINISHED'}
            added = set(scene.objects)-before
            parent, = [o for o in added if o.type=='EMPTY']
            lamp, = [o for o in added if o.type=='LIGHT']
            assert len(added)==2 and lamp.parent==parent and parent.instance_type=='NONE'
            assert lamp.library is None and lamp.data.library is None
            assert lamp.animation_data.nla_tracks[0].strips[0].frame_start == 1
            place(parent,position)
            return parent,lamp

        first_parent, first = append_real(anchor)
        second_parent, second = append_real(anchor+Vector((40,0,0)))
        assert first != second and first_parent != second_parent and first.data != second.data
        reference_power = first.data.energy
        second.data.energy = reference_power*.35
        assert first.data.energy == reference_power
        first.animation_data.nla_tracks[0].strips[0].frame_start_ui = 85
        assert second.animation_data.nla_tracks[0].strips[0].frame_start == 1
        names = (first.name, second.name)
        bpy.ops.wm.save_as_mainfile(filepath=str(receiving))
        library.unlink()
        bpy.ops.wm.open_mainfile(filepath=str(receiving))
        scene=bpy.context.scene
        first,second = (bpy.data.objects[name] for name in names)
        scene.frame_set(109)
        np.testing.assert_allclose(ground_hit(first.matrix_world),anchor,atol=2e-5)
        assert abs(degrees(first.delta_rotation_euler.z))<.002
        assert abs(degrees(second.delta_rotation_euler.z)+70)<.002
        assert first.data.energy==reference_power and abs(second.data.energy-reference_power*.35)<1e-4
        first_power, second_power = first.data.energy, second.data.energy
        edited_pixels = render(scene,out/'independent-rig-f109.png')
        edited_error = float(np.abs(target_pixels-edited_pixels).mean())
        assert edited_error < .001, edited_error
    return dict(target_asset=TARGET, editable_collection=EDITABLE_RIG, target=list(anchor),
                placed_target_footprints=points, target_vs_raw_centre_mean_delta=target_error,
                editable_start_frames=[85,1], independent_light_data=True, independently_edited_watts=[first_power,second_power],
                source_removed_before_reopen=True,
                editable_vs_target_mean_delta=edited_error)


def image_pixels(path):
    im=bpy.data.images.load(str(path),check_existing=False)
    try:
        data=np.empty(len(im.pixels),dtype=np.float32)
        im.pixels.foreach_get(data)
        return data.reshape(im.size[1],im.size[0],4)[:,:,:3].copy()
    finally:
        bpy.data.images.remove(im)


def proof(out):
    from PIL import Image,ImageDraw,ImageFont
    canvas=Image.new('RGB',(1048,398),'#F8F5EC')
    draw=ImageDraw.Draw(canvas)
    jp=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    try:
        font=ImageFont.truetype(str(jp) if jp.exists() else 'DejaVuSans.ttf',21)
    except OSError:
        font=ImageFont.load_default()
    for x,path,title,english in [
            (32,HERE/'02-cue-snap-to-subject.png','v1.7.0    生スポットを照射先にスナップ','v1.7.0    Emitter snapped to subject'),
            (536,out/'target-off-origin.png','v1.7.1    照射ターゲットを同じ位置へ','v1.7.1    Target placed on subject')]:
        draw.text((x,26),title if jp.exists() else english, font=font,fill='#1C3337')
        with Image.open(path) as im:
            assert im.size==(480,270)
            canvas.paste(im.convert('RGB'),(x,71))
    label='カメラ固定 ／ 25f ／ 被写体 (12, −7, 2)' if jp.exists() else 'Fixed camera  /  frame 25  /  subject (12, -7, 2)'
    draw.text((32,352),label,font=font,fill='#1C3337')
    canvas.save(out/'comparison.png')


def main():
    source=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    out=HERE/'v171'
    out.mkdir(exist_ok=True)
    previous=image_pixels(HERE/'03-cue-offset-corrected.png')
    with TemporaryDirectory(prefix='iroban-original-cue-') as temp:
        safe=Path(temp)/'kit.blend'
        copyfile(source,safe)
        cue=receive(safe)
        raw_points=test_motion(cue,bpy.context.scene)
    report=dict(result='PASS',blender=bpy.app.version_string,file=source.name,
                source_sha256=sha256(source.read_bytes()).hexdigest(),unmodified_raw_spot=CUE,
                raw_footprints=raw_points, **check_target(source,out,previous))
    proof(out)
    (out/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PLACED TARGET PASS',report)


if __name__=='__main__':
    main()
