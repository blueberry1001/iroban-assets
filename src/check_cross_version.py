"""Run the delivered file in a second Blender runtime, without saving it.

Official bpy module: python src/check_cross_version.py kit FILE.blend OUTPUT_DIR
Portable assets:     python src/check_cross_version.py library FILE_OR_DIR OUTPUT_DIR
Blender executable:  blender -b --factory-startup -P src/check_cross_version.py -- kit FILE.blend OUTPUT_DIR
"""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


JADE = "IROBAN • 01 翡翠"
HALFTONE = "IROBAN • 04 網点"
ARRAY = "IROBAN • ノブ配列"
DAWN = "IROBAN • 光 01 朝刷り"
ASSETS = {
    "materials": [JADE, "IROBAN • 02 山吹", "IROBAN • 03 薄暮", HALFTONE],
    "node_groups": ["IROBAN • 二色刷り", "IROBAN • 影の網点", "IROBAN • 成形ノブ", ARRAY],
    "collections": [DAWN, "IROBAN • 光 02 夕刷り"],
}
PLACEABLES = (
    "IROBAN • 配置用 01 花形ノブ", "IROBAN • 配置用 02 ノブ列",
    "IROBAN • 照明ハンドル 01 朝刷り", "IROBAN • 照明ハンドル 02 夕刷り",
)
BROWSER_SECTIONS = {"materials": "Material", "node_groups": "NodeTree", "collections": "Collection", "objects": "Object"}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalog(source, library):
    files = sorted(source.rglob("*.blend")) if source.is_dir() else [source]
    assert files and all(path.is_file() for path in files)
    required = dict(ASSETS)
    if library:
        required["objects"] = PLACEABLES
    available = {}
    for path in files:
        with bpy.data.libraries.load(str(path), link=False, assets_only=True) as (items, _):
            for kind, names in required.items():
                for name in names:
                    if name in getattr(items, kind):
                        available.setdefault((kind, name), path)
    missing = [name for kind, names in required.items() for name in names if (kind, name) not in available]
    assert not missing, f"Missing marked assets: {missing}"
    return files, available


def append_asset(group, name, catalog_paths):
    directory = catalog_paths[(group, name)] / BROWSER_SECTIONS[group]
    result = bpy.ops.wm.append(directory=str(directory) + os.sep, filename=name, link=False, do_reuse_local_id=True)
    assert result == {"FINISHED"} and getattr(bpy.data, group)[name].library is None
    return getattr(bpy.data, group)[name]


def render(scene, path, size):
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.eevee.taa_render_samples = 4
    scene.render.filepath = str(path)
    assert bpy.ops.render.render(write_still=True, scene=scene.name) == {"FINISHED"}
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        assert tuple(image.size) == size
        pixels = np.empty(4 * size[0] * size[1], dtype=np.float32)
        image.pixels.foreach_get(pixels)
        pixels = pixels.reshape((-1, 4))
        subject = pixels[pixels[:, 3] >= .98, :3]
        assert len(subject) > len(pixels) * .05, "Empty render"
        assert np.mean(np.std(subject, axis=0)) > .035, "Insufficient rendered variation"
        magenta = np.all(np.abs(subject - (1, 0, 1)) < .09, axis=1).mean()
        assert magenta < .005, "Missing-material color found"
        return {"file": path.name, "size": size, "sha256": sha256(path),
                "opaque_pixels": len(subject), "magenta_fraction": float(magenta)}
    finally:
        bpy.data.images.remove(image)


def check_saved_kit(path, report, output):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    radio = bpy.context.scene
    report["saved_version"] = list(bpy.data.version)
    report["saved_header"] = path.read_bytes()[:12].decode("ascii", errors="replace")
    report["scene_names"] = sorted(scene.name for scene in bpy.data.scenes)
    report["eevee_engine"] = radio.render.engine
    assert radio.camera and radio.render.engine.startswith("BLENDER_EEVEE")
    assert {"形見本 ｜ ノブ", "動く見本 ｜ 光の往復"} <= set(report["scene_names"])
    broken_nodes = [node.name for tree in bpy.data.node_groups for node in tree.nodes
                    if node.bl_idname == "NodeUndefined"]
    assert not broken_nodes, broken_nodes
    assert not any(item.library for item in bpy.data.user_map())
    report["hero_render"] = render(radio, output / "radio.png", (512, 342))
    motion = bpy.data.scenes["動く見本 ｜ 光の往復"]
    bpy.context.window.scene = motion
    source = motion.objects["光の往復 ｜ 朝刷りの回転"]
    angles = {}
    for frame in (1, 37, 73):
        motion.frame_set(frame)
        angles[frame] = source.evaluated_get(bpy.context.evaluated_depsgraph_get()).rotation_euler.z
    assert np.isclose(angles[1], angles[73]) and abs(angles[37] - angles[1]) > 1.2
    report["animation_rotation_rad"] = angles
    return radio.render.engine


def set_input(modifier, identifier, value):
    # Blender 5.2 exposes modifier inputs as typed RNA values; Blender 4.3
    # exposes the same interface sockets as modifier ID properties.
    if hasattr(modifier, "properties") and hasattr(modifier.properties, "inputs"):
        getattr(modifier.properties.inputs, identifier).value = value
    else:
        modifier[identifier] = value


def check_append(paths, engine, report, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = engine
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    material = append_asset("materials", JADE, paths)
    append_asset("materials", HALFTONE, paths)
    array = append_asset("node_groups", ARRAY, paths)
    rig = append_asset("collections", DAWN, paths)
    if rig not in set(scene.collection.children):
        scene.collection.children.link(rig)
    assert all(light.type == "LIGHT" for light in rig.objects)
    assert not any(item.library for item in bpy.data.user_map())
    host = bpy.data.objects.new("クロスバージョン試験体", bpy.data.meshes.new("空のメッシュ"))
    scene.collection.objects.link(host)
    modifier = host.modifiers.new("生成", "NODES")
    modifier.node_group = array
    controls = {socket.name: socket.identifier for socket in array.interface.items_tree
                if socket.item_type == "SOCKET" and socket.in_out == "INPUT"}
    set_input(modifier, controls["マテリアル"], material)
    counts = {}
    for count in (1, 2):
        set_input(modifier, controls["個数"], count)
        host.update_tag()
        bpy.context.view_layer.update()
        rendered = host.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = rendered.to_mesh()
        try:
            counts[count] = len(mesh.vertices)
            assert material.name in mesh.materials
            assert mesh.polygons and counts[count] > 0
        finally:
            rendered.to_mesh_clear()
    assert counts[2] == counts[1] * 2
    # Collection-append can also create one instance. Only the original lighting
    # collection should contribute to this independent material test.
    for obj in tuple(scene.objects):
        if obj.instance_type == "COLLECTION" and obj.instance_collection == rig:
            bpy.data.objects.remove(obj, do_unlink=True)
    camera_data = bpy.data.cameras.new("試験カメラ")
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    camera.location = (2, -7, 5)
    target = Vector((1.125, 0, .40))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 5.2
    scene.camera = camera
    report["append"] = {"geometry_vertices_by_count": counts, "light_count": len(rig.objects),
                        "local_materials": [JADE, HALFTONE], "local_node_group": ARRAY}
    report["append_render"] = render(scene, output / "append.png", (400, 248))


def check_placeables(paths, engine, report, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = engine
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = True
    flower, series, dawn, dusk = [append_asset("objects", name, paths) for name in PLACEABLES]
    for obj in (flower, series, dawn, dusk):
        if obj.name not in scene.objects:
            scene.collection.objects.link(obj)
    counts = {}
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in (flower, series):
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        try:
            counts[obj.name] = len(mesh.vertices)
            assert JADE in mesh.materials and mesh.polygons
        finally:
            evaluated.to_mesh_clear()
    assert counts[series.name] == counts[flower.name] * 5
    for handle in (dawn, dusk):
        assert handle.type == "EMPTY" and handle.instance_type == "COLLECTION"
        assert len(handle.instance_collection.objects) == 2
        assert all(lamp.type == "LIGHT" for lamp in handle.instance_collection.objects)
    assert dawn.instance_collection != dusk.instance_collection
    # Display a flower and a three-piece row under the placed dawn light.
    dusk.hide_render = True
    flower.location.x = -2.35
    modifier = next(m for m in series.modifiers if m.type == "NODES")
    count_input = next(s for s in modifier.node_group.interface.items_tree if s.name == "個数")
    set_input(modifier, count_input.identifier, 3)
    series.update_tag()
    camera_data = bpy.data.cameras.new("配置見本カメラ")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 9.9
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    camera.location = (2.6, -10, 6.5)
    camera.rotation_euler = (Vector((1.12, 0, .4)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    report["placeable_objects"] = {
        "default_vertices": counts, "lights_per_handle": [2, 2],
        "links": [dawn.instance_collection.name, dusk.instance_collection.name],
        "rendered_series_count": 3,
    }
    report["placed_render"] = render(scene, output / "placeables.png", (512, 240))


def run(args, output, report):
    source = Path(args.source).resolve()
    report.update(kind=args.mode, source=source.name, runtime=bpy.app.version_string,
                  build_hash=bpy.app.build_hash.decode(), platform=platform.system(),
                  python=platform.python_version(), background=bpy.app.background)
    try:
        report["official_bpy_package"] = importlib.metadata.version("bpy")
        report["package_source"] = "https://pypi.org/project/bpy/" + report["official_bpy_package"] + "/"
    except importlib.metadata.PackageNotFoundError:
        report["blender_executable"] = bpy.app.binary_path
    inputs, paths = catalog(source, args.mode == "library")
    hashes = {path.name: sha256(path) for path in inputs}
    report["input_sha256"] = hashes
    report["asset_files"] = {name: path.name for (_, name), path in paths.items()}
    if args.mode == "kit":
        engine = check_saved_kit(source, report, output)
    else:
        # Open the saved library first, before performing any import operation.
        if len(inputs) == 1:
            bpy.ops.wm.open_mainfile(filepath=str(inputs[0]))
            report["library_scene"] = bpy.context.scene.name
            report["saved_version"] = list(bpy.data.version)
            report["unpacked_external_paths"] = bpy.utils.blend_paths(packed=True)
            assert not report["unpacked_external_paths"]
            previews = {name: list(getattr(bpy.data, kind)[name].preview.image_size)
                        for kind, name in paths}
            assert all(size == [256, 256] for size in previews.values())
            report["previews_256px"] = len(previews)
        engine = bpy.context.scene.render.engine
        assert engine.startswith("BLENDER_EEVEE")
    check_append(paths, engine, report, output)
    if args.mode == "library":
        check_placeables(paths, engine, report, output)
    assert hashes == {path.name: sha256(path) for path in inputs}
    report["result"] = "PASS"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("kit", "library"))
    parser.add_argument("source")
    parser.add_argument("output")
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    report = {"result": "FAIL"}
    try:
        run(args, output, report)
    except Exception:
        report["error"] = traceback.format_exc()
        raise
    finally:
        summary = json.dumps(report, ensure_ascii=False, indent=2)
        (output / "report.json").write_text(summary + "\n", encoding="utf-8")
        print(summary, flush=True)
