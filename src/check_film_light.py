"""Append a sweep, remove its source, check motion and retiming, and render a proof.

blender -b LIBRARY.blend -P src/check_film_light.py -- qa/film_light previews/12_light_cue.png
For thumbnail generation an optional third argument writes a square crop of frame 25.
"""
import hashlib
import json
from math import degrees, radians
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_lights import render
from film_light import CUE


def receive(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with TemporaryDirectory(prefix='iroban-cue-') as temp:
        donor = Path(temp) / 'incoming.blend'
        shot = Path(temp) / 'shot.blend'
        copyfile(source, donor)
        assert bpy.ops.wm.append(directory=str(donor / 'Object')+'/', filename=CUE, link=False) == {'FINISHED'}
        bpy.ops.wm.save_as_mainfile(filepath=str(shot))
        donor.unlink()
        bpy.ops.wm.open_mainfile(filepath=str(shot))
    obj = bpy.data.objects[CUE]
    assert list(bpy.context.scene.objects) == [obj]
    assert len(bpy.data.objects) == 1 and not bpy.data.cameras and not bpy.data.meshes
    assert obj.type == 'LIGHT' and obj.data.type == 'SPOT'
    assert obj.library is None and obj.data.library is None and obj.asset_data
    assert not obj.constraints and not obj.animation_data.drivers
    return obj


def footprint(obj):
    axis = obj.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    assert axis.z < 0
    hit = obj.matrix_world.translation - axis*(obj.matrix_world.translation.z/axis.z)
    return np.array(hit[:])


def test_motion(obj, scene):
    track = obj.animation_data.nla_tracks[0]
    strip = track.strips[0]
    assert strip.action.library is None and strip.frame_start == 1 and strip.frame_end == 49
    positions = {}
    for frame, expected in ((1,70), (13,35), (25,0), (37,-35), (49,-70)):
        scene.frame_set(frame)
        assert abs(degrees(obj.delta_rotation_euler.z)-expected) < .002
        positions[frame] = footprint(obj)
    assert positions[1][0] < positions[13][0] < -.5 < positions[37][0] < positions[49][0]
    np.testing.assert_allclose(positions[25], (0,0,0), atol=1e-5)
    # Doubling strip time should reproduce the original middle pose at frame 49.
    strip.scale = 2
    scene.frame_set(49)
    np.testing.assert_allclose(footprint(obj), positions[25], atol=1e-5)
    assert strip.frame_end == 97
    strip.scale = 1
    strip.frame_start_ui = 11
    scene.frame_set(35)
    np.testing.assert_allclose(footprint(obj), positions[25], atol=1e-5)
    strip.frame_start_ui = 1
    strip.use_reverse = True
    scene.frame_set(13)
    np.testing.assert_allclose(footprint(obj), positions[37], atol=1e-5)
    strip.use_reverse = False
    base_pos = obj.location.copy()
    obj.location.x += 1.25
    scene.frame_set(13)
    np.testing.assert_allclose(footprint(obj), positions[13]+[1.25,0,0], atol=1e-5)
    obj.location = base_pos
    obj.rotation_euler.z += radians(20)
    scene.frame_set(25)
    expected = base_pos + Matrix.Rotation(radians(20), 3, 'Z') @ (Vector(positions[25])-base_pos)
    np.testing.assert_allclose(footprint(obj), expected[:], atol=1e-5)
    obj.rotation_euler.z -= radians(20)
    for frame, endpoint in ((0,1), (73,49)):
        scene.frame_set(frame)
        np.testing.assert_allclose(footprint(obj), positions[endpoint], atol=1e-5)
    return {str(f): pos.tolist() for f,pos in positions.items()}


def studio(scene):
    def paint(name, rgb, roughness):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value = (*rgb,1)
        bsdf.inputs['Roughness'].default_value = roughness
        return mat

    slate = paint('キュー試写｜青墨', (.06,.13,.14), .78)
    ivory = paint('キュー試写｜素焼', (.72,.69,.52), .60)
    copper = paint('キュー試写｜朱', (.60,.25,.13), .66)
    bpy.ops.mesh.primitive_plane_add(size=120)
    bpy.context.object.data.materials.append(slate)
    # A row of matte, stepped discs gives the travelling beam readable shadows.
    for index, x in enumerate((-3.,-1.5,0.,1.5,3.)):
        for radius, depth, z, mat in ((.66,.23,.115,ivory),(.46,.15,.305,copper),(.30,.15,.455,ivory)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=radius,depth=depth,location=(x,-.35,z))
            mesh = bpy.context.object
            for face in mesh.data.polygons:
                face.use_smooth = len(face.vertices) == 4
            mesh.data.materials.append(mat)
            mod = mesh.modifiers.new('丸い縁','BEVEL')
            mod.width, mod.segments, mod.harden_normals = .035, 3, True
            normal = mesh.modifiers.new('面の法線','WEIGHTED_NORMAL')
            normal.keep_sharp = True
        # Fine physical scale marks show which portion of the board receives the spill.
        for offset in (-.3, 0, .3):
            bpy.ops.mesh.primitive_cube_add(size=1,location=(x+offset, .72, .012))
            mark = bpy.context.object
            mark.dimensions = (.026, .24 if offset == 0 else .13, .025)
            mark.data.materials.append(ivory)
    bpy.ops.object.light_add(type='SUN',location=(0,-6,7))
    fill = bpy.context.object
    fill.rotation_euler = (-fill.location).to_track_quat('-Z','Y').to_euler()
    fill.data.energy = .34
    fill.data.angle = radians(12)
    scene.world = bpy.data.worlds.new('キュー試写｜環境')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .35
    bpy.ops.object.camera_add(location=(0,0,12), rotation=(0,0,0))
    scene.camera = bpy.context.object
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = 9.3
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.view_settings.view_transform = 'Standard'
    scene.eevee.taa_render_samples = 8
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 576,324,100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'


def make_proof(out, target):
    from PIL import Image, ImageDraw, ImageFont
    base = Path('/usr/share/fonts/opentype/noto')
    jp = (base/'NotoSansCJK-Regular.ttc').exists()
    canvas = Image.new('RGB', (1848, 565), '#F8F5EC')
    draw = ImageDraw.Draw(canvas)

    def text(x, y, value, size, family='Sans', weight='Regular', color='#1C3337', anchor='lt'):
        if jp:
            font = ImageFont.truetype(str(base/f'Noto{family}CJK-{weight}.ttc'), size)
        else:
            try:
                font = ImageFont.truetype('DejaVuSans.ttf', size)
            except OSError:
                font = ImageFont.load_default()
        draw.text((x,y), value, font=font, fill=color, anchor=anchor)

    text(34,30,'色版   横切る光' if jp else 'IROBAN   Sweep cue',48,'Serif','Bold')
    text(1813,48,'IROBAN   /   ANIMATED LIGHT',20,weight='Bold',color='#B64837',anchor='rt')
    draw.line((34,101,1813,101),fill='#ADB7B0')
    for i, (frame, label) in enumerate(((13,'左'),(25,'中央'),(37,'右'))):
        x = 34+602*i
        with Image.open(out/f'f{frame:02d}.png') as im:
            assert im.size==(576,324)
            canvas.paste(im.convert('RGB'),(x,125))
        text(x,476,f'{frame} f',31,weight='Bold')
        text(x+100,485,label if jp else ('Left','Centre','Right')[i],23)
    target.parent.mkdir(exist_ok=True,parents=True)
    canvas.save(target)


def main():
    args = sys.argv[sys.argv.index('--')+1:]
    out, target = (Path(p).resolve() for p in args[:2])
    out.mkdir(exist_ok=True, parents=True)
    source = Path(bpy.data.filepath).resolve()
    saved = bpy.data.objects[CUE]
    assert not saved.users_scene and saved.asset_data
    cue = receive(source)
    scene = bpy.context.scene
    hits = test_motion(cue, scene)
    studio(scene)
    cue.hide_render = True
    base = render(scene, out/'cue-off.png')
    cue.hide_render = False
    centres = {}
    for frame in (25,13,37):
        scene.frame_set(frame)
        output = out/f'f{frame:02d}.png'
        image = render(scene, output)
        if len(args)>2 and frame==25:
            from PIL import Image
            thumbpath = Path(args[2]).resolve()
            thumbpath.parent.mkdir(exist_ok=True, parents=True)
            with Image.open(output) as pic:
                pic.crop((151,25,425,299)).resize((256,256),Image.Resampling.LANCZOS).save(thumbpath)
        delta = np.maximum(image-base,0).mean(axis=2)
        weights = delta.sum(axis=0)
        assert delta.max() > .18 and delta.sum() > 150
        centres[frame] = float(np.dot(weights,np.arange(len(weights))) / weights.sum() / len(weights))
    assert centres[13]+.17 < centres[25] < centres[37]-.17, centres
    make_proof(out, target)
    report = dict(result='PASS', blender=bpy.app.version_string, source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  appended_single_spot=True, reloaded_after_donor_removed=True, native_nla=True, shifted_start=True,
                  doubled_duration=True, reversed=True, normal_translation_preserved=True,
                  normal_z_rotation_preserved=True, endpoints_held=True,
                  footprint_xy_plane=hits, added_light_centroid_normalized_x=centres, cue=CUE)
    (out/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('FILM CUE PASS', centres)


if __name__=='__main__':
    main()
