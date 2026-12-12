"""Open the two unpacked portable libraries and exercise their assets in Blender.

Official bpy: python check.py V160.blend V170.blend RESULTS_DIRECTORY
Blender CLI: blender -b --factory-startup -P check.py -- V160.blend V170.blend RESULTS_DIRECTORY
Keep each library's blender_assets.cats.txt next to its .blend.
"""
import hashlib
import json
import math
import os
import platform
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


BASELINE_SHA = "62cd569200c6e4fad99aef365f0d0b7fff012d8a24a8e9522222adc3445999ab"
FAN_GROUP = "IROBAN • 扇の集中線"
FAN = "IROBAN • 配置用 05 扇の集中線"
CUE = "IROBAN • 光キュー 横切るスポット"
SECTIONS = {"Material": "materials", "NodeTree": "node_groups", "Collection": "collections", "Object": "objects"}
EXPECTED_NEW = {
    FAN_GROUP: ("NodeTree", "色版/形状"),
    FAN: ("Object", "色版/配置用"),
    CUE: ("Object", "色版/配置用"),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def catalogs(path):
    result = {}
    for line in (path.parent / "blender_assets.cats.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith(("#", "VERSION")):
            uid, breadcrumb, label = line.split(":", 2)
            assert uid not in result
            result[uid] = (breadcrumb, label)
    return result


def value_repr(value):
    if isinstance(value, bpy.types.ID):
        return value.name
    if isinstance(value, (int, float, str, bool)) or value is None:
        return value
    return list(value) if hasattr(value, "__len__") else str(value)


def get_value(modifier, identifier):
    if hasattr(modifier, "properties") and hasattr(modifier.properties, "inputs"):
        return getattr(modifier.properties.inputs, identifier).value
    return modifier[identifier]


def set_value(obj, key, value):
    modifier = next(mod for mod in obj.modifiers if mod.type == "NODES")
    socket = next(s for s in modifier.node_group.interface.items_tree
                  if s.item_type == "SOCKET" and s.in_out == "INPUT" and s.name == key)
    if hasattr(modifier, "properties") and hasattr(modifier.properties, "inputs"):
        getattr(modifier.properties.inputs, socket.identifier).value = value
    else:
        modifier[socket.identifier] = value
    obj.update_tag()
    bpy.context.view_layer.update()


def snapshot(path):
    assert bpy.ops.wm.open_mainfile(filepath=str(path)) == {"FINISHED"}
    assert not list(bpy.data.libraries) and not bpy.utils.blend_paths(packed=True)
    assert not any(block.library for block in bpy.data.user_map())
    mapping = catalogs(path)
    assets = {}
    for kind, pool in SECTIONS.items():
        for block in getattr(bpy.data, pool):
            if not block.asset_data:
                continue
            uid = str(block.asset_data.catalog_id)
            thumb = block.preview
            assert tuple(thumb.image_size) == (256, 256)
            pixels = np.empty(256 * 256, dtype=np.int32)
            thumb.image_pixels.foreach_get(pixels)
            assert len(np.unique(pixels)) > 10
            data = {"type": kind, "catalog_uuid": uid, "catalog_path": mapping[uid][0],
                    "preview_rgb_sha256": hashlib.sha256(pixels.tobytes()).hexdigest()}
            if kind == "NodeTree":
                sockets = [s for s in block.interface.items_tree if s.item_type == "SOCKET"]
                data["sockets"] = [[s.in_out, s.name, s.socket_type, value_repr(getattr(s, "default_value", None))]
                                   for s in sockets]
                data["subgroups"] = sorted(n.node_tree.name for n in block.nodes if n.type == "GROUP")
            if kind == "Material":
                data["shader_groups"] = sorted(n.node_tree.name for n in block.node_tree.nodes if n.type == "GROUP")
                assert any(n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked for n in block.node_tree.nodes)
            if kind == "Object":
                data["object_type"] = block.type
                data["instance_of"] = block.instance_collection.name if block.instance_collection else None
                data["modifiers"] = {}
                for modifier in block.modifiers:
                    if modifier.type == "NODES":
                        tree = modifier.node_group
                        data["modifiers"][tree.name] = {
                            s.name: value_repr(get_value(modifier, s.identifier)) for s in tree.interface.items_tree
                            if s.item_type == "SOCKET" and s.in_out == "INPUT" and s.socket_type != "NodeSocketGeometry"
                        }
            if kind == "Collection":
                data["member_lights"] = sorted((obj.name, obj.data.type, obj.data.energy) for obj in block.objects)
            assets[block.name] = data
    return assets, mapping


def append(path, section, name):
    directory = str(path / section) + os.sep
    assert bpy.ops.wm.append(directory=directory, filename=name, link=False, do_reuse_local_id=True) == {"FINISHED"}
    item = getattr(bpy.data, SECTIONS[section])[name]
    assert item.library is None
    return item


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    assert scene.render.engine.startswith("BLENDER_EEVEE")
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.render.dither_intensity = 0
    scene.eevee.taa_render_samples = 4
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    return scene


def eval_mesh(obj):
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    try:
        coords = np.empty(3 * len(mesh.vertices), np.float32)
        mesh.vertices.foreach_get("co", coords)
        face_sizes = [len(p.vertices) for p in mesh.polygons]
        assert np.isfinite(coords).all()
        return coords.reshape((-1, 3)), face_sizes
    finally:
        evaluated.to_mesh_clear()


def old_smoke(path, assets, swatches):
    scene = new_scene()
    for name, data in sorted(assets.items()):
        block = append(path, data["type"], name)
        if data["type"] == "Object" and block.name not in scene.objects:
            scene.collection.objects.link(block)
    assert not any(block.library for block in bpy.data.user_map())
    counts = {}
    for name, data in assets.items():
        if data["type"] != "Object":
            continue
        obj = bpy.data.objects[name]
        if data["object_type"] == "MESH":
            coords, faces = eval_mesh(obj)
            assert len(coords) and faces
            counts[name] = [len(coords), len(faces), hashlib.sha256(coords.tobytes()).hexdigest()]
        elif data["instance_of"]:
            assert obj.instance_collection and len(obj.instance_collection.objects) == 2
            counts[name] = sorted(light.data.type for light in obj.instance_collection.objects)
    # Render all four original materials from the independently appended IDs,
    # in an empty stage containing only one of the original light collections.
    studio = bpy.data.scenes.new("QA ｜ 既存4素材")
    bpy.context.window.scene = studio
    studio.render.dither_intensity = 0
    studio.view_settings.view_transform = "Standard"
    studio.render.film_transparent = True
    studio.eevee.taa_render_samples = 4
    studio.render.threads_mode, studio.render.threads = "FIXED", 2
    studio.collection.children.link(bpy.data.collections["IROBAN • 光 01 朝刷り"])
    colors = sorted(name for name, entry in assets.items() if entry["type"] == "Material")
    for index, name in enumerate(colors):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=.77,
                                            location=((index - 1.5) * 1.8, 0, .8))
        sphere = bpy.context.object
        sphere.data.materials.append(bpy.data.materials[name])
        for face in sphere.data.polygons:
            face.use_smooth = True
    camera(studio, (0, 0, .8), 7.55)
    rgba = render(studio, swatches, (448, 128))
    for region in np.array_split(rgba, 4, axis=1):
        subject = region[region[:, :, 3] > .99, :3]
        assert len(subject) > 2000 and np.std(subject, axis=0).max() > .03
    return counts, rgba


def camera(scene, target, span):
    data = bpy.data.cameras.new("QA camera")
    data.type, data.ortho_scale = "ORTHO", span
    obj = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(obj)
    obj.location = Vector(target) + Vector((0, 0, 12))
    obj.rotation_euler = (0, 0, 0)
    scene.camera = obj


def render(scene, target, size):
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(target)
    assert bpy.ops.render.render(write_still=True, scene=scene.name) == {"FINISHED"}
    loaded = bpy.data.images.load(str(target), check_existing=False)
    try:
        assert tuple(loaded.size) == size
        pixels = np.empty(4 * size[0] * size[1], np.float32)
        loaded.pixels.foreach_get(pixels)
        return np.flipud(pixels.reshape(size[1], size[0], 4)).copy()
    finally:
        bpy.data.images.remove(loaded)


def standalone_fan(scene, tree):
    host = bpy.data.objects.new("QA isolated fan host", bpy.data.meshes.new("Empty host mesh"))
    scene.collection.objects.link(host)
    modifier = host.modifiers.new("Fan from node group", "NODES")
    modifier.node_group = tree
    set_value(host, "本数", 7)
    _, faces = eval_mesh(host)
    assert len(faces) == 7 and set(faces) == {6}
    bpy.data.objects.remove(host, do_unlink=True)
    return len(faces)


def check_fan(path, folder):
    scene = new_scene()
    tree = append(path, "NodeTree", FAN_GROUP)
    obj = append(path, "Object", FAN)
    assert obj.modifiers[0].node_group == tree
    if obj.name not in scene.objects:
        scene.collection.objects.link(obj)
    # Exercise the node-group-only workflow independently of the marked object.
    standalone_faces = standalone_fan(scene, tree)
    coords, faces = eval_mesh(obj)
    default_faces = len(faces)
    assert default_faces > 1 and set(faces) == {6}
    # Set the controls on the appended object, not the shared tree defaults.
    for name, value in (("本数", 11), ("扇の角度", 100.0), ("向き", 0.0), ("開き", 1.0)):
        set_value(obj, name, value)
    fan, faces = eval_mesh(obj)
    assert len(faces) == 11 and len(fan) == 66 and np.ptp(fan[:, 2]) < 1e-5
    assert fan[:, 0].mean() > 0
    set_value(obj, "向き", 90.0)
    rotated, _ = eval_mesh(obj)
    assert np.allclose(fan[:, 0], rotated[:, 1], atol=1e-4)
    assert np.allclose(-fan[:, 1], rotated[:, 0], atol=1e-4)
    set_value(obj, "開き", 0.0)
    _, empty_faces = eval_mesh(obj)
    assert not empty_faces
    set_value(obj, "開き", 1.0)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -.03))
    paper = bpy.data.materials.new("QA warm paper")
    paper.use_nodes = True
    paper.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.87,.77,.57,1)
    bpy.context.object.data.materials.append(paper)
    light = bpy.data.lights.new("QA sun", "SUN")
    light.energy = 3
    scene.collection.objects.link(bpy.data.objects.new(light.name, light))
    lo, hi = rotated.min(axis=0), rotated.max(axis=0)
    center = (lo + hi) * .5
    camera(scene, center, float(max(hi[0]-lo[0], (hi[1]-lo[1])*1.5)) * 1.25)
    image = render(scene, folder / "fan.png", (384, 256))
    assert image[:, :, :3].std(axis=(0,1)).mean() > .04
    return {"standalone_group_faces": standalone_faces, "default_faces": default_faces, "edited_faces": len(faces), "closed_faces": len(empty_faces),
            "quarter_turn_geometry": True, "thumbnail": "fan.png"}


def check_cue(path, folder):
    scene = new_scene()
    spot = append(path, "Object", CUE)
    if spot.name not in scene.objects:
        scene.collection.objects.link(spot)
    assert spot.type == "LIGHT" and spot.data.type == "SPOT" and spot.animation_data
    strips = [s for track in spot.animation_data.nla_tracks for s in track.strips]
    assert len(strips) == 1 and strips[0].action
    assert strips[0].frame_start == 1 and strips[0].frame_end == 49
    bpy.ops.mesh.primitive_plane_add(size=30)
    floor = bpy.data.materials.new("QA white projection surface")
    floor.use_nodes = True
    floor.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.8,.8,.8,1)
    bpy.context.object.data.materials.append(floor)
    camera(scene, (0,-1.65,0), 14)
    origins, spots = [], []
    for frame in (1,25,49):
        scene.frame_set(frame)
        evaluated = spot.evaluated_get(bpy.context.evaluated_depsgraph_get())
        origins.append(np.array(evaluated.matrix_world.translation))
        image = render(scene, folder / f"spot-{frame:02d}.png", (392, 224))
        luminance = image[:, :, :3] @ np.array([.2126,.7152,.0722])
        threshold = max(.03, float(luminance.max() * .55))
        mask = luminance > threshold
        y, x = np.nonzero(mask)
        assert len(x) > 20
        spots.append([float(x.mean()), float(y.mean())])
    assert np.allclose(origins, origins[0])
    assert spots[0][0] + 50 < spots[1][0] < spots[2][0] - 50
    assert all(0 < c[0] < 392 and 0 < c[1] < 224 for c in spots)
    return {"strip_range": [1,49], "frames": [1,25,49], "projected_centroids_xy": spots,
            "fixed_source_origin": origins[0].tolist()}


def run(baseline, candidate, folder, report):
    assert sha256(baseline) == BASELINE_SHA
    report.update(runtime=bpy.app.version_string, platform=platform.system(),
                  build_hash=bpy.app.build_hash.decode(), background=bpy.app.background,
                  reference_sha256=BASELINE_SHA, candidate_sha256=sha256(candidate))
    old, old_cats = snapshot(baseline)
    new, new_cats = snapshot(candidate)
    assert len(old) == 14 and len(new) == 17
    assert all(new_cats.get(uid) == value for uid, value in old_cats.items())
    for name, data in old.items():
        assert new.get(name) == data, (name, data, new.get(name))
    additions = set(new) - set(old)
    assert additions == set(EXPECTED_NEW), additions
    for name in additions:
        assert (new[name]["type"], new[name]["catalog_path"]) == EXPECTED_NEW[name]
    report.update(portable_external_paths=[], preserved_assets=sorted(old),
                  compared_fields=["type", "name", "catalog UUID and path", "preview pixels",
                                   "interface names, types and defaults", "asset dependencies", "modifier values"],
                  added={name:new[name] for name in sorted(additions)})
    before, before_image = old_smoke(baseline, old, folder / "v160-swatches.png")
    after, after_image = old_smoke(candidate, old, folder / "v170-swatches.png")
    assert before == after
    delta = np.abs(before_image - after_image)
    report["old_material_render"] = {"pixel_identical": bool(np.array_equal(before_image, after_image)),
                                     "mean_abs_delta": float(delta.mean()), "max_delta": float(delta.max())}
    assert delta.mean() < .001 and np.quantile(delta, .999) < .02
    report["original_14_appended_into_clean_scenes"] = True
    report["old_placeables_comparison"] = after
    report["fan"] = check_fan(candidate, folder)
    report["cue"] = check_cue(candidate, folder)
    assert sha256(candidate) == report["candidate_sha256"]
    report["result"] = "PASS"


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    baseline, candidate, folder = (Path(p).resolve() for p in argv)
    folder.mkdir(parents=True, exist_ok=True)
    report = {"result": "FAIL"}
    try:
        run(baseline, candidate, folder, report)
    except Exception:
        report["error"] = traceback.format_exc()
        raise
    finally:
        text = json.dumps(report, indent=2, ensure_ascii=False)
        (folder / "report.json").write_text(text + "\n", encoding="utf-8")
        print(text, flush=True)
