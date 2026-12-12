"""Build an editable broadcast ident from two appended IROBAN Object assets."""
import math
import shutil
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from film_accent import OBJECT_NAME
from film_light import CUE
from materials import rgba


def material(name, color, emission=0, metal=0, roughness=.48):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba(color)
    mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF']
    for socket, value in [('Base Color', mat.diffuse_color), ('Emission Color', mat.diffuse_color),
                          ('Emission Strength', emission), ('Metallic', metal), ('Roughness', roughness)]:
        shader.inputs[socket].default_value = value
    return mat


def plate(name, x, y, z, width, height, depth, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = (width, height, depth)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new('面取り', 'BEVEL')
        mod.width = bevel
        mod.segments = 6
        obj.modifiers.new('平面の法線', 'WEIGHTED_NORMAL')
    return obj


def disc(name, x, y, z, radius, depth, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=depth, location=(x,y,z))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    mod = obj.modifiers.new('縁', 'BEVEL')
    mod.width, mod.segments = min(depth*.22, radius*.16), 4
    obj.modifiers.new('平面の法線', 'WEIGHTED_NORMAL')
    return obj


def text_on_panel(name, value, x, y, z, size, mat, spacing=1.0):
    curve = bpy.data.curves.new(name, 'FONT')
    curve.body, curve.size, curve.space_character = value, size, spacing
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = (x, y, z)
    curve.materials.append(mat)
    return obj


def area_light(name, pos, energy, size):
    light = bpy.data.lights.new(name, 'AREA')
    light.energy, light.size = energy, size
    obj = bpy.data.objects.new(name, light)
    bpy.context.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (-obj.location).to_track_quat('-Z', 'Y').to_euler()


def panel():
    dark = material('底板・深緑', '102E34', .10, .05)
    teal = material('焼付塗装・青緑', '235258', .17, .12)
    nickel = material('縁・くすんだ銀', '88ACA0', .12, .6)
    ink = material('文字・生成', 'FAEDD0', .62)
    fine = material('目盛・薄緑', 'ADCABB', .56)
    orange = material('朱の印刷', 'F3874C', .65)
    glass = material('信号灯・乳白アンバー', 'F77032', .45, .04, .30)
    ridges = material('レンズ溝・焦茶', '722F21', .22, .15)
    graphite = material('ベゼル・墨', '16292D', .08, .52)
    plate('撮影台',0,0,-.47,30,20,.35,dark)
    plate('信号盤・縁',0,0,-.16,9.29,4.96,.25,graphite,.12)
    plate('信号盤・表板',0,0,-.034,9.21,4.88,.15,teal,.09)
    for x in (-4.36,4.36):
        for y in (-2.19,2.19):
            disc('平ねじ',x,y,.048,.073,.027,nickel)
            slot=plate('ねじ溝',x,y,.065,.077,.011,.004,graphite)
            slot.rotation_euler.z = .63 if x*y<0 else -.43
    for y in (1.58,-1.45):
        plate('印刷罫',0,y,.046,8.03,.015,.005,fine)
    text_on_panel('局名','IROBAN   /   BROADCAST',-4.0,1.78,.049,.234,ink,1.16)
    text_on_panel('盤名','STUDIO SIGNAL    /    01',1.55,1.79,.049,.175,fine,1.09)
    text_on_panel('種別','TRANSMISSION',-3.97,.80,.049,.205,fine,1.33)
    title=text_on_panel('タイトル ｜ ON AIR','ON AIR',-4.04,-.42,.057,1.39,ink,.98)
    title.data.extrude=.009
    title.data.bevel_depth=.003
    text_on_panel('下段','MASTER CONTROL',-3.96,-.99,.049,.211,ink,1.22)
    plate('局色ライン',-1.39,-.905,.048,.4,.060,.006,orange)
    for i in range(55):
        h=.182 if i%9==0 else (.126 if i%3==0 else .067)
        plate('校正目盛',-3.96+i*.114,-1.73-h/2,.046,.015,h,.004,fine)
    text_on_panel('目盛名','CARRIER LEVEL',-3.98,-2.11,.049,.12,fine,1.22)
    text_on_panel('機番','TX  /  24',2.94,-2.08,.049,.19,ink,1.16)
    x,y=2.36,.02
    disc('信号灯・スリーブ',x,y,.13,1.04,.17,graphite)
    disc('信号灯・金属リング',x,y,.215,.95,.06,nickel)
    disc('信号灯・パッキン',x,y,.25,.88,.045,ridges)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=40, location=(x,y,.255))
    lens=bpy.context.object
    lens.name='信号灯・凸レンズ'
    lens.scale=(.835,.835,.205)
    for face in lens.data.polygons: face.use_smooth=True
    lens.data.materials.append(glass)
    for radius in (.59,.65,.708,.762):
        z=.255+.205*math.sqrt(1-(radius/.835)**2)
        bpy.ops.mesh.primitive_torus_add(major_segments=96,minor_segments=8,location=(x,y,z),
                                        major_radius=radius,minor_radius=.009)
        bpy.context.object.name='信号灯・同心リブ'
        bpy.context.object.data.materials.append(ridges)
    label=text_on_panel('レンズ印字','LIVE',x,y-.15,.472,.49,ink,1.05)
    label.data.align_x='CENTER'
    return x,y,ink


def configure_accent(obj, ink):
    mod, = obj.modifiers
    inputs = {item.name: item.identifier for item in mod.node_group.interface.items_tree
              if item.item_type == 'SOCKET' and item.in_out == 'INPUT'}
    settings = {'本数': 17, '扇の角度': 143.0, '向き': 89.0, '内半径': 1.055,
                '線の長さ': .47, '線の幅': .085, '抑揚': .52, 'インク': ink}
    for name, value in settings.items():
        mod[inputs[name]] = value
    opening = inputs['開き']
    for frame, value in ((1, 0.), (20, 0.), (28, .38), (36, 1.), (41, 1.), (49, 0.)):
        mod[opening] = value
        mod.keyframe_insert(data_path=f'["{opening}"]', frame=frame, group='開き')
    obj.update_tag()


def build(library, target):
    if not bpy.app.background or bpy.data.filepath or target.exists() or target.suffix.lower()!='.blend':
        raise ValueError('Use a new background session and an unused .blend output path.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='局名板 ｜ ON AIR'
    scene.render.engine='BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples=16
    scene.render.resolution_x,scene.render.resolution_y=1920,1080
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.frame_start,scene.frame_end=1,49
    scene.view_settings.view_transform='Standard'
    scene.world=bpy.data.worlds.new('撮影室')
    scene.world.color=(.18,.18,.18)
    cam=bpy.data.cameras.new('正面・平行投影')
    cam.type,cam.ortho_scale='ORTHO',9.72
    camera=bpy.data.objects.new('正面・平行投影',cam)
    scene.collection.objects.link(camera)
    camera.location=(0,0,12)
    scene.camera=camera
    x,y,ink=panel()
    area_light('常設ソフトボックス',(-4,3,6),340,5.5)
    area_light('常設フィル',(4,1,4),70,4)
    with tempfile.TemporaryDirectory() as temp:
        source=Path(temp)/library.name
        shutil.copyfile(library,source)
        for name in (CUE,OBJECT_NAME):
            result=bpy.ops.wm.append(directory=str(source/'Object')+'/',filename=name,do_reuse_local_id=True)
            if result!={'FINISHED'}: raise RuntimeError(name)
    # Strip optional append origins from this portable, editable example.
    for pool in (bpy.data.materials, bpy.data.meshes, bpy.data.lights, bpy.data.node_groups):
        for original in list(pool):
            if original.library_weak_reference:
                name = original.name
                local = original.copy()
                original.user_remap(local)
                pool.remove(original)
                local.name = name
    for origin in list(bpy.data.libraries):
        assert not origin.users_id and not bpy.data.user_map(subset={origin})[origin]
        bpy.data.libraries.remove(origin)
    assert not bpy.utils.blend_paths(packed=True), bpy.utils.blend_paths(packed=True)
    cue=bpy.data.objects[CUE]
    cue.location=(0,-4.7,4.7)
    cue.rotation_euler=(Vector((0,.48,.04))-cue.location).to_track_quat('-Z','Y').to_euler()
    rays=bpy.data.objects[OBJECT_NAME]
    rays.location=(x,y,.54)
    configure_accent(rays,ink)
    for frame,name in ((1,'待機'),(13,'入光'),(25,'中央'),(37,'点灯サイン'),(49,'消印')):
        scene.timeline_markers.new(name,frame=frame)
    groups = {}
    for name in ('01 ｜ 動かす素材', '02 ｜ 文字と印刷', '03 ｜ 盤とレンズ', '04 ｜ 撮影'):
        groups[name[:2]] = bpy.data.collections.new(name)
        scene.collection.children.link(groups[name[:2]])
    for obj in list(scene.objects):
        if obj in (rays, cue):
            key = '01'
        elif obj.type == 'FONT' or obj.name.startswith(('印刷罫','校正目盛','局色ライン')):
            key = '02'
        elif obj.type in ('LIGHT', 'CAMERA') or obj.name == '撮影台':
            key = '04'
        else:
            key = '03'
        parents = list(obj.users_collection)
        groups[key].objects.link(obj)
        for parent in parents:
            parent.objects.unlink(obj)
    scene.frame_set(37)
    bpy.ops.object.select_all(action='DESELECT')
    rays.select_set(True)
    bpy.context.view_layer.objects.active=rays
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_perspective='CAMERA'
            space.overlay.show_overlays=False
            space.shading.type='MATERIAL'
            space.shading.use_scene_world=True
            space.shading.use_scene_lights=True
        elif area.type=='PROPERTIES':
            area.spaces.active.context='MODIFIER'
    scene.render.filepath='//frames/ident_'
    target.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)


if __name__=='__main__':
    library,target=(Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:])
    build(library,target)
