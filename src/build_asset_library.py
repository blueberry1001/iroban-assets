"""Extract a portable asset library from the verified radio master in Blender 4.3."""
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from asset_catalogs import catalogs
from asset_previews import embed_previews
from film_accent import build_film_accent
from film_light import build_film_light, build_cue_target
from leaf_patch import build_leaf_patch
from knob_array import NAME as ARRAY
from knob_nodes import GROUP_NAME as KNOB
from materials import MAIN
from rig_handles import build_light_handles
from print_scale import compensate_print_scale


KNOB_OBJECT = "IROBAN • 配置用 01 花形ノブ"
ARRAY_OBJECT = "IROBAN • 配置用 02 ノブ列"
CATALOG_FILE = 'blender_assets.cats.txt'
PLACEABLE_ID = '46dcce10-2ce5-5922-bb28-2cf443fd984c'
ROOT = Path(__file__).resolve().parents[1]


def new_shape(name, group_name, description, settings):
    # A mesh object is required to host a Geometry Nodes modifier. The group
    # produces the entire mesh, including its material, when the asset is placed.
    obj = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    mod = obj.modifiers.new('形を調整', 'NODES')
    mod.node_group = bpy.data.node_groups[group_name]
    for socket in mod.node_group.interface.items_tree:
        if socket.name in settings:
            mod[socket.identifier] = settings[socket.name]
    obj.asset_mark()
    obj.use_fake_user = True
    obj.asset_data.description = description
    obj.asset_data.tags.new('配置用')
    return obj


def build(master, out):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Start a fresh Blender process with -b --factory-startup.')
    if not master.is_file() or out.exists() or out.suffix.lower() != '.blend':
        raise ValueError('Specify an existing master and a new .blend output path.')
    out.parent.mkdir(parents=True, exist_ok=True)
    catalog_path = out.parent / CATALOG_FILE
    catalog_text = (ROOT / CATALOG_FILE).read_text(encoding='utf-8').rstrip() + f'\n{PLACEABLE_ID}:色版/配置用:配置用\n'
    if catalog_path.exists() and catalog_path.read_text(encoding='utf-8') != catalog_text:
        raise FileExistsError(f'An unrelated catalog is already present: {catalog_path}')
    # Writing original IDs avoids the append-origin paths Blender tracks for
    # reuse. The portable file must be independent of the development master.
    bpy.ops.wm.open_mainfile(filepath=str(master))
    exported = {block for pool in (bpy.data.materials, bpy.data.collections, bpy.data.node_groups)
                for block in pool if block.asset_data}
    jade = bpy.data.materials[MAIN]
    flower = new_shape(KNOB_OBJECT, KNOB, '花形のノブをそのまま配置。溝数と裾をモディファイアーで調整。', {
        '基準半径': 1.0, '高さ': .65, '溝の数': 6, '溝の深さ': .42, '裾の張り': -.09, 'マテリアル': jade})
    series = new_shape(ARRAY_OBJECT, ARRAY, '五つのノブをまとめて配置。個数・間隔・シードをモディファイアーで調整。', {
        '個数': 5, 'シード': 7, '形のばらつき': 1.0, 'マテリアル': jade})
    dawn, dusk = build_light_handles()
    cue = build_film_light()
    target = build_cue_target(cue)
    accent_group, accent = build_film_accent()
    leaf_group, leaves = build_leaf_patch(jade)
    placeables = [(flower, 'knob'), (series, 'array'), (dawn, 'dawn'), (dusk, 'dusk'),
                  (target, 'cue'), (accent, 'accent'), (leaves, 'leaf')]
    for obj, _ in placeables:
        obj.asset_data.catalog_id = PLACEABLE_ID
    catalog_ids = catalogs(ROOT / CATALOG_FILE)
    cue.asset_data.catalog_id = catalog_ids['照明']
    for group in (accent_group, leaf_group):
        group.asset_data.catalog_id = catalog_ids['形状']
    for obj, thumbnail in placeables + [(cue, 'cue'), (accent_group, 'accent'), (leaf_group, 'leaf')]:
        with bpy.context.temp_override(id=obj):
            result = bpy.ops.ed.lib_id_load_custom_preview(filepath=str(ROOT/'assets'/f'{thumbnail}.png'))
        if result != {'FINISHED'}:
            raise RuntimeError(f'Could not set preview for {obj.name}')

    # The library file has no example geometry or active lights. It is intended
    # for registration or append into another project.
    scene = bpy.data.scenes.new('色版 ｜ アセットライブラリ')
    scene['IROBAN_version'] = '1.8.0'
    exported.update(obj for obj, _ in placeables)
    exported.update((cue, accent_group, leaf_group, scene))
    with tempfile.TemporaryDirectory() as tmp:
        subset = str(Path(tmp) / 'library.blend')
        bpy.data.libraries.write(subset, exported, fake_user=True)
        bpy.ops.wm.open_mainfile(filepath=subset)
    if bpy.data.libraries or bpy.utils.blend_paths(packed=True):
        raise RuntimeError('External paths found in the portable asset library')
    # Blender's subset writer drops custom collection thumbnails. Restore the
    # thumbnails after reopening the subset, before the normal .blend save.
    embed_previews()
    compensate_print_scale()
    guide = bpy.data.texts.new("はじめに ｜ 色版アセット")
    guide.write("""色版 ｜ 持ち出し用アセットライブラリ 1.8

自分の作品を開き、「編集 → プリファレンス → ファイルパス → アセットライブラリ」
へ、このファイルが入っているフォルダーを追加します。
アセットブラウザーのライブラリを切り替え、「色版」のカタログを開きます。

マテリアル　　色見本を対象メッシュへドラッグして適用
配置用　　　　葉のパッチ、ノブ、照明、扇の集中線を3Dビューへドラッグして配置
葉のパッチ　　密度で枚数、形のばらつきとシードで輪郭を編集
照射ターゲット　照らしたい床へ配置。1～49フレームを再生、25で光が中央へ
扇の集中線　　モディファイアーで本数と扇の幅を調整
形状　　　　　元のジオメトリノードグループ
シェーダー　　二色刷り・網点のノードグループ
照明　　　　　朝刷り・夕刷りの2灯コレクション、直接編集用の光キュー

EEVEEの「レンダー」表示で仕上がりを確認してください。
一度だけ使う場合は「ファイル → アペンド」でも読み込めます。
""")
    guide.cursor_set(0)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.type = 'TEXT_EDITOR'
            area.spaces.active.text = guide
            area.spaces.active.show_word_wrap = True
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=False)
    if not catalog_path.exists():
        catalog_path.write_text(catalog_text, encoding='utf-8')


if __name__ == '__main__':
    paths = sys.argv[sys.argv.index('--')+1:]
    if len(paths) != 2:
        raise SystemExit('Expected: MASTER.blend OUTPUT.blend')
    build(*(Path(p).resolve() for p in paths))
