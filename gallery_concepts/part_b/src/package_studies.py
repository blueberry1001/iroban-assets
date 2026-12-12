"""Blender 4.3.2. Repackage the unchanged source studies and photographs.

blender -b --factory-startup --python-exit-code 1 -P src/package_studies.py -- ORIGINAL
ORIGINAL is the extracted IROBAN-Studies-051-100.zip, with scenes/ and previews/.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import uuid

import bpy
from PIL import Image


PART = Path(__file__).resolve().parent.parent
STUDIO = {"Preview camera", "Studio ground", "Window", "Bounce"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalog_id(category):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "iroban.studies/" + category))


def metadata(row):
    key = row["list"]["number"]
    n = int(key)
    detail = row["detail"]
    target = detail["iroban_target"]["object"]
    if n >= 83:
        control, effect = (("線半径", "線が太くなります") if n <= 88 else
                           ("部品倍率", "配置を保ったまま部品が大きくなります") if n <= 94 else
                           ("厚み", "面に奥行きが付きます"))
        controls = f"「{target}」を選び、モディファイアーの「{control}」を上げると、{effect}。"
        if n == 89:
            controls = "「Spiral stair treads」を選び、モディファイアーの「部品倍率」を1から1.6へ。17段の配置を保ったまま、踏板が大きくなります。"
    elif 68 <= n <= 71:
        controls = {
            68: "タイムラインを1から16へ送ると、端の駒から順に倒れます。",
            69: "1コマ目と25コマ目を比べてください。中央の振り子は反対側に振れ、両隣とは傾きがずれています。",
            70: "1から25フレームまで送ると羽根が一斉に回り、49で元の角度に戻ります。",
            71: "16フレームで止めると、羽根ごとの傾きの差が見えます。49まで送ると正面にそろいます。",
        }[n]
    elif n >= 67:
        controls = "タイムラインの再生ボタンで1〜49フレームの動きを確認できます。写真と同じ姿は16フレーム目です。"
    else:
        controls = f"「{target}」を選び、マテリアルプロパティで表面の色を替えられます。"
    recipe = "、".join(f"{p['label']} {p['default']}{p['unit']}（{p['min']}〜{p['max']}）"
                       for p in detail["parameters"])
    return {"id": key, "title": detail["title"], "category": detail["category"],
            "description": detail["use"], "controls": controls, "recipe": recipe,
            "materialTip": detail["iroban"].split("。")[0] + "。", "kind": "Collection",
            "asset": key + " " + detail["title"], "image": f"images/{key}.webp",
            "file": f"assets/{key}.blend"}


def build(row, source):
    record = metadata(row)
    number = record["id"]
    donor = source / "scenes" / (number + ".blend")
    photo = source / row["list"]["image"]
    bpy.ops.wm.open_mainfile(filepath=str(donor))
    assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
    assert not any(block.asset_data for block in bpy.data.user_map())
    assert not bpy.data.collections
    scene = bpy.context.scene
    assert scene.camera.name == "Preview camera"
    assert scene.frame_current == row["detail"]["frame"]
    assert STUDIO <= set(scene.objects.keys())
    assert scene.render.resolution_x == 480 and scene.render.resolution_y == 380
    group = bpy.data.collections.new(record["asset"])
    scene.collection.children.link(group)
    for obj in list(scene.collection.objects):
        if obj.name not in STUDIO:
            group.objects.link(obj)
            scene.collection.objects.unlink(obj)
    assert len(group.objects) and set(scene.collection.objects.keys()) == STUDIO
    assert row["detail"]["iroban_target"]["object"] in group.objects
    for obj in group.objects:
        assert obj.type not in ("CAMERA", "LIGHT")
        assert obj.parent is None or obj.parent.name in group.objects
    group.asset_mark()
    group.asset_data.author = "色版"
    group.asset_data.description = record["description"]
    group.asset_data.catalog_id = catalog_id(record["category"])
    group.asset_data.tags.new(record["category"])
    preview = PART / "previews" / f"{number}.png"
    shutil.copyfile(photo, preview)
    with Image.open(preview) as im:
        assert im.size == (480, 380)
        im.verify()
    with bpy.context.temp_override(id=group):
        assert bpy.ops.ed.lib_id_load_custom_preview(filepath=str(preview)) == {"FINISHED"}
    # A background frame export should not overwrite the original photograph.
    scene.render.filepath = f"//renders/{number}-"
    bpy.context.preferences.filepaths.save_version = 0
    output = PART / record["file"]
    assert bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True) == {"FINISHED"}
    return {"id": number, "source_scene_sha256": digest(donor), "scene_sha256": digest(output),
            "original_png_sha256": digest(preview), "asset": group.name,
            "subjects": len(group.objects), "frame": scene.frame_current}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def main():
    if bpy.app.version[:3] != (4, 3, 2):
        raise ValueError("Use Blender 4.3.2 to preserve the source file version")
    source = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    rows = json.loads((source / "catalog.json").read_text(encoding="utf8"))["items"]
    assert [r["list"]["number"] for r in rows] == [f"{i:03}" for i in range(51, 101)]
    for folder in ("assets", "previews", "metadata"):
        (PART / folder).mkdir(parents=True, exist_ok=True)
    entries = [metadata(row) for row in rows]
    write(PART / "entries.json", entries)
    cats = sorted(set(e["category"] for e in entries))
    lines = ["VERSION 1", *(f"{catalog_id(c)}:色版 展示編/{c}:{c}" for c in cats)]
    (PART / "assets/blender_assets.cats.txt").write_text("\n".join(lines)+"\n", encoding="utf8")
    evidence = []
    for row in rows:
        evidence.append(build(row,source))
        print("STUDY PACKAGED",row["list"]["number"],flush=True)
    write(PART / "metadata/scene-hashes.json", evidence)


if __name__ == "__main__":
    main()
