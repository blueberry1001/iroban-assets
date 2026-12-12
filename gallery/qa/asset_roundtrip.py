"""Verify every gallery asset in a separate receiving project, then reopen it offline.

blender -b --factory-startup -t 2 --python-exit-code 1 -P asset_roundtrip.py -- GALLERY REPORT.json [--exhibition] [ID ...]
python asset_roundtrip.py GALLERY REPORT.json [--exhibition] [ID ...]   # official bpy wheel
"""
from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

import bpy


POOLS = {"Material": "materials", "Collection": "collections", "Object": "objects"}


def catalog(folder, exhibition=False):
    source = (folder / "catalog.js").read_text(encoding="utf8")
    rows = json.loads(source.split("=", 1)[1].strip().rstrip(";"))
    assert [str(r["id"]) for r in rows] == [f"{n:03d}" for n in range(1, 101)]
    assert len({r["asset"] for r in rows}) == len(rows)
    for row in rows:
        number = int(row["id"])
        expected = "Material" if number <= 25 else "Collection" if number <= 50 else "Object"
        assert row["kind"] in POOLS, row
        if not exhibition:
            assert row["kind"] == expected, row
        assert row["id"] in row["asset"], row
        assert row["file"] == f'assets/{row["id"]}.blend', row
    return rows


def write_report(path, items, outcome):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "status": outcome,
        "runtime": bpy.app.version_string,
        "platform": sys.platform,
        "cases": len(items),
        "method": "Native Append in a fresh existing project for each asset. Material assigned on receiver mesh; collection placed as an instance; object evaluated in the scene. Source copy removed before reopen from another directory. Snapshot includes local geometry, light transforms/energy, or material shader graph, as applicable.",
        "verified": items,
    }
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def seed_receiver():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Gallery existing project"
    scene.world = bpy.data.worlds.new("Existing world")
    scene.world.color = (.11, .22, .33)
    bpy.ops.mesh.primitive_cube_add(size=1.4, location=(2.7, -1.2, 3.3))
    fixed = bpy.context.object
    fixed.name = "Existing sculpture"
    fixed["production_id"] = 9854
    fixed.data.materials.append(bpy.data.materials.new("Receiver patina"))
    fixed.modifiers.new("Receiver bevel", "BEVEL").width = .084
    camera = bpy.data.objects.new("Receiver lens", bpy.data.cameras.new("Lens data"))
    scene.collection.objects.link(camera)
    camera.location = (6, -8, 5)
    scene.camera = camera
    bpy.ops.mesh.primitive_cube_add(size=.6)
    bpy.context.object.name = "Swatch target"
    return sentinel()


def sentinel():
    fixed = bpy.data.objects["Existing sculpture"]
    scene = bpy.context.scene
    return (
        fixed["production_id"], tuple(fixed.location), len(fixed.data.vertices),
        fixed.data.materials[0].name, fixed.modifiers[0].width,
        scene.name, scene.camera.name, tuple(scene.camera.location),
        scene.world.name, tuple(scene.world.color),
    )


def preview_info(block, webp):
    preview = block.preview
    size = tuple(preview.image_size) if preview else (0, 0)
    assert min(size) >= 64, (block.name, size)
    pixels = array("i", [0]) * (size[0] * size[1])
    preview.image_pixels.foreach_get(pixels)
    assert len(set(pixels)) > 32, (block.name, size)
    result = {"size": size, "sha256": digest(pixels.tobytes())}
    if bpy.app.version[:2] == (4, 3):
        from PIL import Image, ImageChops, ImageStat
        from sys import byteorder
        if byteorder != "little":
            pixels.byteswap()
        embedded = Image.frombytes("RGBA", size, pixels.tobytes()).transpose(Image.Transpose.FLIP_TOP_BOTTOM).convert("RGB")
        with Image.open(webp) as original:
            external = original.convert("RGB").resize(size, Image.Resampling.LANCZOS)
        mae = sum(ImageStat.Stat(ImageChops.difference(embedded, external)).mean) / 3
        assert mae < 8, (block.name, "gallery photograph disagrees with embedded render", mae)
        result["gallery_rgb_mae_8bit"] = round(mae, 4)
    return result


def node_values(tree):
    controls = []
    for node in tree.nodes:
        inputs = []
        for socket in node.inputs:
            value = getattr(socket, "default_value", None)
            if value is None:
                continue
            if isinstance(value, bpy.types.ID):
                value = value.name
            elif hasattr(value, "__len__") and not isinstance(value, str):
                value = list(value)
            inputs.append([socket.identifier, value])
        controls.append([node.bl_idname, node.name, inputs])
    links = [[l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier] for l in tree.links]
    return [sorted(controls), sorted(links)]


def collection_geometry(dg):
    objects = []
    visible_geometry = 0
    lights_on = 0
    for inst in dg.object_instances:
        if not inst.is_instance:
            continue
        obj = inst.object
        matrix = [float(c) for v in inst.matrix_world for c in v]
        descriptor = [obj.name, obj.type, matrix, bool(obj.hide_render)]
        if obj.type == "LIGHT":
            descriptor.extend([obj.data.type, obj.data.energy, list(obj.data.color)])
            if obj.data.energy > 0 and not obj.hide_render:
                lights_on += 1
        elif obj.type in {"MESH","CURVE","FONT","SURFACE","META"}:
            mesh = obj.to_mesh()
            try:
                points = array("f", [0]) * (len(mesh.vertices)*3)
                mesh.vertices.foreach_get("co", points)
                assert all(math.isfinite(x) for x in points), obj.name
                descriptor.extend([len(mesh.vertices), len(mesh.edges), len(mesh.polygons),
                                   digest(points.tobytes()),
                                   [slot.material.name if slot.material else None for slot in obj.material_slots]])
                if len(mesh.polygons) and not obj.hide_render:
                    visible_geometry += 1
            finally:
                obj.to_mesh_clear()
        objects.append(descriptor)
    assert visible_geometry or lights_on, "Collection has no visible surface or active lamp"
    serialized = sorted(json.dumps(obj,ensure_ascii=False) for obj in objects)
    return {"instanced_objects":len(objects), "visible_meshes":visible_geometry,
            "enabled_lights":lights_on, "collection_sha256":digest(json.dumps(serialized).encode("utf8"))}


def snapshot(row, exhibition=False):
    kind = row["kind"]
    block = getattr(bpy.data, POOLS[kind])[row["asset"]]
    assert block.library is None
    # Blender stores a weak source-file hint to implement "Append (Reuse Data)".
    # This bookkeeping can point at a removed source while every datablock is local.
    user_map = bpy.data.user_map()
    assert all(id_block.library is None for id_block in user_map)
    if not exhibition:
        assert not [o.name for o in bpy.data.objects if o.name.startswith("撮影用")], "Preview set leaked into recipient"
        assert len(bpy.data.cameras) == 1 and bpy.data.cameras[0].name == "Lens data"
    if kind == "Material":
        assert {o.name for o in bpy.context.scene.objects} == {"Existing sculpture", "Receiver lens", "Swatch target"}
    weak_paths = set()
    for id_block in user_map:
        weak = getattr(id_block, "library_weak_reference", None)
        if weak:
            weak_paths.add(Path(bpy.path.abspath(weak.filepath)).resolve())
    for lib in bpy.data.libraries:
        assert not user_map[lib], (lib.name, user_map[lib])
        weak_paths.add(Path(bpy.path.abspath(lib.filepath)).resolve())
    external = {Path(p).resolve() for p in bpy.utils.blend_paths(absolute=True, packed=True)}
    assert not external - weak_paths, external - weak_paths
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    if kind == "Material":
        target = bpy.data.objects["Swatch target"]
        assert target.active_material == block
        connected = [n for n in block.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked]
        assert connected, block.name
        graph = json.dumps(node_values(block.node_tree), ensure_ascii=False).encode("utf8")
        return {"nodes": len(block.node_tree.nodes), "links": len(block.node_tree.links), "shader_sha256": digest(graph)}
    if kind == "Collection":
        instances = [o for o in bpy.context.scene.objects if o.instance_collection == block]
        assert len(instances) == 1, (block.name, [o.name for o in bpy.context.scene.objects])
        if exhibition:
            return collection_geometry(dg)
        # DepsgraphObjectInstance is an iterator view; capture values during iteration.
        settings = []
        for instance in dg.object_instances:
            if not instance.is_instance or instance.object.type != "LIGHT":
                continue
            lamp = instance.object
            matrix = [float(x) for axis in instance.matrix_world for x in axis]
            settings.append([lamp.name, lamp.data.type, lamp.data.energy, list(lamp.data.color), matrix])
        assert any(s[2] > 0 for s in settings)
        return {"lights": len(settings), "objects": len(block.all_objects), "rig_sha256": digest(json.dumps(sorted(settings)).encode("utf8"))}
    assert block.name in bpy.context.scene.objects and not block.hide_render
    mesh_object = block.evaluated_get(dg)
    mesh = mesh_object.to_mesh()
    try:
        count = len(mesh.vertices)
        assert count >= 3 and len(mesh.polygons) >= 1, (row, count, len(mesh.polygons))
        positions = array("f", [0]) * (count * 3)
        mesh.vertices.foreach_get("co", positions)
        assert all(math.isfinite(x) for x in positions)
        return {"vertices": count, "faces": len(mesh.polygons), "positions_sha256": digest(positions.tobytes())}
    finally:
        mesh_object.to_mesh_clear()


def run_case(root, row, exhibition=False):
    src = root / row["file"]
    source_bytes = src.read_bytes()
    with tempfile.TemporaryDirectory(prefix="iroban-catalog-") as stage:
        stage = Path(stage)
        donor_dir = stage / "donor"
        donor_dir.mkdir()
        donor = donor_dir / src.name
        donor.write_bytes(source_bytes)
        baseline = seed_receiver()
        kind = row["kind"]
        with bpy.data.libraries.load(str(donor), link=False, assets_only=True) as (available, _):
            marked = {k: sorted(getattr(available, v)) for k, v in POOLS.items()}
        assert marked[kind] == [row["asset"]] and sum(len(v) for v in marked.values()) == 1, (row["id"], marked)
        result = bpy.ops.wm.append(directory=str(donor / kind) + os.sep, filename=row["asset"],
                                   link=False, use_recursive=True, instance_collections=(kind == "Collection"))
        assert result == {"FINISHED"}, (row, result)
        block = getattr(bpy.data, POOLS[kind])[row["asset"]]
        # Library append may clear asset metadata; thumbnail must survive transfer.
        thumb = preview_info(block, root / row["image"])
        if kind == "Material":
            bpy.data.objects["Swatch target"].data.materials.append(block)
        before = snapshot(row, exhibition)
        assert sentinel() == baseline
        save = stage / "received.blend"
        move = stage / "new-place" / "project.blend"
        move.parent.mkdir()
        assert bpy.ops.wm.save_as_mainfile(filepath=str(save)) == {"FINISHED"}
        shutil.move(save, move)
        donor.unlink()
        donor_dir.rmdir()
        assert bpy.ops.wm.open_mainfile(filepath=str(move)) == {"FINISHED"}
        assert not bpy.data.libraries
        assert sentinel() == baseline
        assert before == snapshot(row, exhibition), (row, before)
        assert digest(src.read_bytes()) == digest(source_bytes)
        result = {"id": row["id"], "kind": kind, "name": row["asset"], "file_sha256": digest(source_bytes),
                  "gallery_image_sha256": digest((root / row["image"]).read_bytes()),
                  "thumbnail": thumb, **before}
        if not exhibition and bpy.app.version[:2] == (4,3):
            assert bpy.ops.wm.open_mainfile(filepath=str(src)) == {"FINISHED"}
            scene = bpy.context.scene
            assert scene.camera and scene.camera.type == "CAMERA" and scene.world
            assert scene.render.engine == "CYCLES"
            assert scene.render.resolution_x >= 256 and scene.render.resolution_y >= 200
            assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
            result["opened_photo_scene"] = {"engine":scene.render.engine, "camera":scene.camera.name,
                                            "size":[scene.render.resolution_x,scene.render.resolution_y]}
        return result


def main(args):
    root, report = (Path(arg).resolve() for arg in args[:2])
    exhibition = "--exhibition" in args[2:]
    rows = catalog(root, exhibition)
    wanted = {int(x) for x in args[2:] if x != "--exhibition"}
    rows = [r for r in rows if not wanted or int(r["id"]) in wanted]
    assert rows
    done = []
    for row in rows:
        try:
            done.append(run_case(root, row, exhibition))
            print("Verified gallery", row["id"], flush=True)
        except BaseException as problem:
            done.append({"id": row["id"], "error": repr(problem)})
            write_report(report, done, "FAIL")
            raise
    assert len({x["thumbnail"]["sha256"] for x in done}) == len(done)
    write_report(report, done, "PASS")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
