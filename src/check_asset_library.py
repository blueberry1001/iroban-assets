"""Check catalog registration, editable Object assets, and receiver independence."""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from asset_catalogs import catalogs
from build_asset_library import ARRAY_OBJECT, KNOB_OBJECT, PLACEABLE_ID
from film_accent import OBJECT_NAME as ACCENT_OBJECT
from film_light import CUE, TARGET
from materials import MAIN
from rig_handles import DAWN_HANDLE, DUSK_HANDLE


def shape(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(deps)
    mesh = evaluated.to_mesh()
    try:
        vertices = [vert.co for vert in mesh.vertices]
        return (len(vertices), len(mesh.polygons), max(v.x for v in vertices)-min(v.x for v in vertices),
                max(v.z for v in vertices)-min(v.z for v in vertices))
    finally:
        evaluated.to_mesh_clear()


def change(obj, socket_name, value):
    mod, = obj.modifiers
    interface = mod.node_group.interface.items_tree
    identifier = next(item.identifier for item in interface if item.name == socket_name)
    mod[identifier] = value
    obj.update_tag()
    bpy.context.view_layer.update()


def check(library):
    bpy.ops.wm.open_mainfile(filepath=str(library))
    scene = bpy.context.scene
    assert scene['IROBAN_version'] == '1.8.0'
    assert not scene.objects and not bpy.data.cameras and len(bpy.data.scenes) == 1
    assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
    labels = catalogs(library.with_name('blender_assets.cats.txt'))
    assets = {}
    for pool in (bpy.data.objects, bpy.data.materials, bpy.data.collections, bpy.data.node_groups):
        for block in pool:
            if block.asset_data:
                assert block.asset_data.catalog_id in labels.values()
                assert tuple(block.preview.image_size) == (256, 256)
                assets[block.name] = next(k for k, v in labels.items() if v == block.asset_data.catalog_id)
    assert len(assets) == 20 and labels['配置用'] == PLACEABLE_ID
    assert {k for k,v in assets.items() if v=='配置用'} == {KNOB_OBJECT, ARRAY_OBJECT, DAWN_HANDLE, DUSK_HANDLE, TARGET, ACCENT_OBJECT, "IROBAN • 配置用 06 葉のパッチ"}
    assert assets[CUE] == '照明'
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        location = root / 'MoveableLibrary'
        location.mkdir()
        staged = location / library.name
        shutil.copyfile(library, staged)
        shutil.copyfile(library.with_name('blender_assets.cats.txt'), location/'blender_assets.cats.txt')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        # Preferences are changed only in this disposable process and never saved.
        assert bpy.ops.preferences.asset_library_add(directory=str(location)) == {'FINISHED'}
        registered = next(a for a in bpy.context.preferences.filepaths.asset_libraries if Path(a.path)==location)
        registered.name = 'IROBAN'
        registered.import_method = 'APPEND_REUSE'
        with bpy.data.libraries.load(str(staged), assets_only=True) as (content, _):
            assert {n for kind in ('objects','materials','collections','node_groups')
                    for n in getattr(content, kind)} == set(assets)

        bpy.ops.mesh.primitive_cube_add(location=(9, 7, 3))
        receiver = bpy.context.object
        receiver.name = 'Receiver existing mesh'
        for asset in (KNOB_OBJECT, ARRAY_OBJECT):
            res = bpy.ops.wm.append(directory=str(staged/'Object')+'/', filename=asset,
                                    link=False, do_reuse_local_id=True)
            assert res == {'FINISHED'}
        flower, series = (bpy.data.objects[name] for name in (KNOB_OBJECT, ARRAY_OBJECT))
        assert set(bpy.context.scene.objects)=={receiver,flower,series}
        assert not bpy.data.cameras and not bpy.data.lights
        assert all(block.library is None for block in bpy.data.user_map())
        assert len(bpy.data.materials)==1 and bpy.data.materials[0].name==MAIN
        for obj in (flower,series):
            mod, = obj.modifiers
            mat = next(i for i in mod.node_group.interface.items_tree if i.name=='マテリアル')
            assert mod[mat.identifier] == bpy.data.materials[MAIN]
        first = shape(flower)
        change(flower, '高さ', 1.37)
        altered = shape(flower)
        assert abs(altered[3]-1.37)<1e-5 and abs(first[3]-.65)<1e-5
        five = shape(series)
        change(series, '個数', 2)
        two = shape(series)
        assert five[1]*2 == two[1]*5 and two[2] < five[2]
        save_path = root/'Independent.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(save_path), compress=True)
        staged.unlink()
        bpy.ops.wm.open_mainfile(filepath=str(save_path))
        assert not bpy.data.libraries
        assert shape(bpy.data.objects[ARRAY_OBJECT])==two and shape(bpy.data.objects[KNOB_OBJECT])==altered
        assert tuple(bpy.data.objects['Receiver existing mesh'].location)==(9,7,3)
    return {'result':'PASS','blender':bpy.app.version_string,
            'source_sha256':hashlib.sha256(library.read_bytes()).hexdigest(),
            'master_origin_paths':0,'assets':assets,'asset_library_added_in_disposable_session':True,
            'source_removed_before_receiver_reopen':True,'shared_materials_after_two_appends':1,
            'flower_heights':[first[3],altered[3]],'series_faces_five_and_two':[five[1],two[1]]}


if __name__ == '__main__':
    src, target = (Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:])
    result = check(src)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(result)
