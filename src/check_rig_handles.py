"""Append each lighting Empty to a new scene; check matrix transforms and real EEVEE images.

blender -b ASSETS.blend --python-exit-code 1 -P src/check_rig_handles.py -- qa/rig_handles
"""
import hashlib
import json
from shutil import copyfile
from tempfile import TemporaryDirectory
from math import radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_lights import render
from rig_handles import RIGS


def light_matrices():
    dg = bpy.context.evaluated_depsgraph_get()
    instances = {}
    for item in dg.object_instances:
        if item.object.type == 'LIGHT':
            assert item.is_instance
            instances[item.object.name] = np.asarray(item.matrix_world.copy())
    assert len(instances) == 2
    return instances


def make_subject(scene):
    """A freestanding material sample with both round and flat lit faces."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .78))
    block = bpy.context.object
    block.name = '試写用ブロック'
    block.dimensions = (1.9, 1.2, 1.5)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    edges = block.modifiers.new('縁の丸み', 'BEVEL')
    edges.width, edges.segments, edges.harden_normals = .15, 5, True
    normals = block.modifiers.new('平面の法線', 'WEIGHTED_NORMAL')
    normals.keep_sharp = True
    mat = bpy.data.materials.new('試写用｜青磁')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (.14, .48, .40, 1)
    bsdf.inputs['Roughness'].default_value = .5
    block.data.materials.append(mat)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=.58, location=(-.13, 0, 1.85))
    sphere = bpy.context.object
    for face in sphere.data.polygons:
        face.use_smooth = True
    sphere.data.materials.append(mat)
    bpy.ops.mesh.primitive_plane_add(size=200)
    floor = bpy.data.materials.new('試写用｜背景')
    floor.use_nodes = True
    f = floor.node_tree.nodes.get('Principled BSDF')
    f.inputs['Base Color'].default_value = (.68, .62, .52, 1)
    f.inputs['Roughness'].default_value = 1.
    f.inputs['Emission Color'].default_value = (.43, .40, .35, 1)
    f.inputs['Emission Strength'].default_value = .23
    bpy.context.object.data.materials.append(floor)
    bpy.ops.object.camera_add(location=(3.3, -8, 4.2))
    scene.camera = bpy.context.object
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = 4.5
    scene.camera.rotation_euler = (Vector((0,0,1.12)) - scene.camera.location).to_track_quat('-Z','Y').to_euler()
    scene.world = bpy.data.worlds.new('試写用｜環境')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .35
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 8
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 480, 320, 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'


def test_one(source, out, index, name, rig):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert not bpy.context.scene.objects
    # Append from a byte-identical disposable library. Remove it and reopen the
    # receiving project, proving that rendering no longer needs the source file.
    with TemporaryDirectory(prefix='iroban-rig-append-') as temp:
        standalone = Path(temp) / 'incoming.blend'
        receiving = Path(temp) / 'receiving.blend'
        copyfile(source, standalone)
        assert bpy.ops.wm.append(directory=str(standalone/'Object')+'/', filename=name, link=False) == {'FINISHED'}
        bpy.ops.wm.save_as_mainfile(filepath=str(receiving))
        standalone.unlink()
        bpy.ops.wm.open_mainfile(filepath=str(receiving))
    obj = bpy.data.objects[name]
    assert obj.type == 'EMPTY' and obj.instance_type == 'COLLECTION'
    assert obj.instance_collection.name == rig and obj.asset_data
    assert obj.library is None and obj.instance_collection.library is None
    objects = list(bpy.context.scene.objects)
    assert objects == [obj] and len(bpy.data.objects) == 3
    assert not bpy.data.meshes and not bpy.data.cameras
    lights = obj.instance_collection.objects
    assert all(light.library is None and light.data.library is None for light in lights)
    assert {light.data.type for light in lights} == {'AREA','SUN'}
    initial = light_matrices()
    assert set(initial) == {light.name for light in lights}
    # Verify a placement and yaw as one rigid transform before introducing any camera/mesh.
    obj.location = (1.25,-.5,.75)
    obj.rotation_euler.z = radians(125)
    bpy.context.view_layer.update()
    after = light_matrices()
    for light in initial:
        np.testing.assert_allclose(after[light], np.asarray(obj.matrix_world) @ initial[light], atol=2e-5)
    obj.location = (0,0,0)
    obj.rotation_euler.z = 0.
    make_subject(bpy.context.scene)
    original = render(bpy.context.scene, out/f'{index:02d}-zero.png')
    obj.rotation_euler.z = radians(125)
    bpy.context.view_layer.update()
    changed = render(bpy.context.scene, out/f'{index:02d}-turned.png')
    delta = np.abs(original-changed)
    frac = float((delta.max(axis=2) > .035).mean())
    subject = delta[75:220, 180:290]
    subject_frac = float((subject.max(axis=2) > .035).mean())
    assert frac > .10 and subject_frac > .18, (frac, subject_frac)
    return dict(object_asset=name, collection=rig, appended_object_count=3,
                scene_objects_after_append=[obj.name], evaluated_lights=sorted(initial),
                reloaded_without_source=True, rigid_move_and_spin=True, spin_degrees=125, changed_fraction=frac,
                centre_patch_changed_fraction=subject_frac)


def make_proof(out, target):
    from PIL import Image, ImageDraw, ImageFont
    canvas = Image.new('RGB', (1200, 866), '#F8F5EC')
    draw = ImageDraw.Draw(canvas)
    base = Path('/usr/share/fonts/opentype/noto')
    jp = (base/'NotoSansCJK-Regular.ttc').is_file()

    def label(x, y, string, size, family='Sans', weight='Regular', color='#1C3337', anchor='lt'):
        if jp:
            font = ImageFont.truetype(str(base/f'Noto{family}CJK-{weight}.ttc'), size)
        else:
            try:
                font = ImageFont.truetype('DejaVuSans.ttf', size)
            except OSError:
                font = ImageFont.load_default()
        draw.text((x,y), string, font=font, fill=color, anchor=anchor)

    label(32, 30, '色版   光を回す' if jp else 'IROBAN   Turn the light', 46, 'Serif','Bold')
    label(1168, 47, 'IROBAN   /   LIGHT HANDLES', 20, weight='Bold',color='#B64837',anchor='rt')
    draw.line((32,97,1168,97), fill='#ADB7B0')
    label(185, 120, '元の向き' if jp else 'Original angle', 24, weight='Bold')
    label(688, 120, 'Z軸で125°回転' if jp else '125° around Z', 24, weight='Bold')
    for i, (japan, english) in enumerate([('朝刷り','Dawn'),('夕刷り','Dusk')], 1):
        y = 166 + (i-1)*338
        label(32, y+29, japan if jp else english, 29, weight='Bold')
        label(32, y+79, '2灯' if jp else '2 lights', 20, color='#53605B')
        for x, filename in ((185,'zero'),(688,'turned')):
            with Image.open(out/f'{i:02d}-{filename}.png') as im:
                assert im.size == (480,320)
                canvas.paste(im.convert('RGB'), (x,y))
    target.parent.mkdir(exist_ok=True, parents=True)
    canvas.save(target)


def main():
    source = Path(bpy.data.filepath).resolve()
    args = sys.argv[sys.argv.index('--')+1:]
    out = Path(args[0]).resolve()
    out.mkdir(exist_ok=True, parents=True)
    # Asset handles must not illuminate or add selectable geometry to the demo.
    for object_name, collection in RIGS:
        handle = bpy.data.objects[object_name]
        assert handle.use_fake_user and handle.asset_data
        assert handle.instance_collection.name == collection
        assert not handle.users_collection and not handle.users_scene
    report = dict(result='PASS', blender=bpy.app.version_string, file=source.name,
                  source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    report['handles'] = [test_one(source, out, index, name, rig) for index,(name,rig) in enumerate(RIGS, 1)]
    (out/'verification.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    if len(args) > 1:
        make_proof(out, Path(args[1]).resolve())
    print('RIG HANDLES PASS', [(r['object_asset'], r['centre_patch_changed_fraction']) for r in report['handles']])


if __name__ == '__main__':
    main()
