"""Build in a new Blender process. Example commands are in DEVELOPMENT.md."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from materials import GROUP, build_materials
from radio_scene import build_scene
from knob_nodes import add_knob_asset
from knob_array import build_knob_array
from light_rigs import build_light_rigs
from halftone import add_halftone_preset
from asset_previews import embed_previews
from asset_catalogs import assign_catalogs
from motion_study import add_motion_study


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start a new background Blender process with --factory-startup.")
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) != 1:
        raise ValueError("Supply a new .blend output path after --")
    path = Path(args[0]).resolve()
    if path.suffix.lower() != ".blend" or path.exists():
        raise ValueError("Choose an unused .blend output path")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "色版 ｜ ポータブルラジオ"
    palette = build_materials()
    build_scene(palette)
    knob = add_knob_asset(palette["body"])
    build_knob_array(knob)
    day_rig, _ = build_light_rigs(scene)
    add_motion_study(scene, day_rig)
    add_halftone_preset(bpy.data.node_groups[GROUP])
    embed_previews()
    assign_catalogs(Path(__file__).resolve().parents[1] / "blender_assets.cats.txt")
    scene["IROBAN_version"] = "1.5.0"
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.render.filepath = '//'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'PROPERTIES':
                area.spaces.active.context = 'MATERIAL'
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.shading.use_scene_world = True
                space.shading.use_scene_lights = True
                space.region_3d.view_camera_zoom = 9
                if screen == bpy.context.screen:
                    space.shading.type = 'MATERIAL'
    card = bpy.data.texts.new("はじめに ｜ 色版")
    card.write("""色版 ｜ IROBAN 1.5

F12でラジオを試写。選択済み本体の「マテリアルプロパティ → サーフェス」で調整できます。
「紙目の強さ」を0にするとベタ塗り。「影の広さ」を上げると影色の面積が増えます。

素材は翡翠・山吹・薄暮・網点。ファイル → アペンド → このファイル → Materialから持ち出せます。
「網点」の線数と濃さはシェーダーエディター上の「影の網点」で調整できます。
朝刷り・夕刷りの照明はCollection、シェーダーと形状のグループはNodeTreeにあります。

画面上部のシーンを「形見本 ｜ ノブ」に替えると、3つの断面を比較できます。
複数のノブを並べるには、新しいメッシュのジオメトリノードモディファイアーで
「IROBAN • ノブ配列」を選び、個数・形のばらつき・シードを調整します。
「動く見本 ｜ 光の往復」では、同じ筐体の上で光が1〜72フレームの周期で移動します。
""")
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=False)
    print("BUILT", path, bpy.app.version_string)


if __name__ == '__main__':
    main()
