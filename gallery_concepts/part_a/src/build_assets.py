"""Rebuild the 50 editable EEVEE studies from their original rendering recipes.

blender -b --factory-startup -t 1 --python-exit-code 1 -P src/build_assets.py
An optional list after -- selects individual three-digit numbers.
"""
import hashlib
import json
from pathlib import Path
import sys
import uuid

import bpy

HERE = Path(__file__).resolve().parent
PART = HERE.parent
sys.path.insert(0, str(HERE))
import render


def include_piece(number, spec, index):
    shape, _, _, _, material, _ = spec
    if number <= 10:
        # The window, table-lamp fixture and perforated lid cast their own shadows.
        return ((number == 3 and material == "wood")
                or (number == 8 and 1 <= index <= 4)
                or (number == 9 and material != "floor"))
    if number == 31:
        return shape == "sweep"
    return material != "floor"


def category_id(category):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "iroban.studies/" + category))


def entry(row):
    key, detail = row["number"], row["detail"]
    return {"id": key, "title": detail["title"], "category": detail["category"],
            "description": detail["use"], "controls": detail["adjustment"],
            "kind": "Collection", "asset": key + " " + detail["title"],
            "image": "images/" + key + ".webp", "file": "assets/" + key + ".blend"}


def collect(scene, data, row, meshes):
    detail = row["detail"]
    asset = bpy.data.collections.new(data["asset"])
    scene.collection.children.link(asset)
    selected = [obj for i, (obj,spec) in enumerate(zip(meshes,detail["geometry"],strict=True))
                if include_piece(int(row["number"]),spec,i)]
    if detail["category"] == "照明":
        selected.extend(obj for obj in scene.objects if obj.type == "LIGHT")
    assert selected, data["id"]
    for obj in selected:
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        asset.objects.link(obj)
    # Unmoved stage objects, the reference camera and original world stay in
    # the current scene. Ordinary collection append brings in the selected set.
    asset.asset_mark()
    asset.asset_data.author = "色版"
    asset.asset_data.catalog_id = category_id(data["category"])
    asset.asset_data.description = data["description"]
    asset.asset_data.tags.new(data["category"])
    image = PART / row["image"]
    assert hashlib.sha256(image.read_bytes()).hexdigest() == detail["verification"]["png_sha256"]
    with bpy.context.temp_override(id=asset):
        assert bpy.ops.ed.lib_id_load_custom_preview(filepath=str(image)) == {"FINISHED"}
    assert asset.preview and all(asset.preview.image_size)
    return asset


def build(row):
    data, detail = entry(row), row["detail"]
    scene, meshes = render.build(detail, detail["default_palette"], Path(data["id"] + ".png"), render_image=False)
    asset = collect(scene, data, row, meshes)
    scene.render.filepath = "//" + data["id"] + "-render"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.object.select_all(action="DESELECT")
    active = next((o for o in asset.objects if o.type == "LIGHT"), next(iter(asset.objects)))
    active.select_set(True)
    bpy.context.view_layer.objects.active = active
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
        if area.type == "PROPERTIES":
            area.spaces.active.context = "DATA" if active.type == "LIGHT" else "OBJECT"
    assert not bpy.data.libraries and not bpy.utils.blend_paths(absolute=True, packed=True)
    output = PART / data["file"]
    output.parent.mkdir(parents=True, exist_ok=True)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True) == {"FINISHED"}
    print("SAVED", data["id"],data["asset"],len(asset.objects), flush=True)


def main():
    keys = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else set()
    rows = render.catalog["items"]
    assert not keys - {row["number"] for row in rows}
    entries = [entry(row) for row in rows]
    (PART/"entries.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    (PART/"assets").mkdir(exist_ok=True)
    (PART/"assets/blender_assets.cats.txt").write_text("VERSION 1\n" + "".join(
        category_id(c) + ":色版 展示編/" + c + ":" + c + "\n"
        for c in sorted({item["category"] for item in entries})), encoding="utf8")
    for row in rows:
        if not keys or row["number"] in keys:
            build(row)


if __name__ == "__main__":
    main()
