"""Measure leaf patch assets after native append, save, source removal and reopen.

Blender CLI: blender -b --factory-startup -t 2 --python-exit-code 1 -P check.py -- BASELINE.blend RELEASE.blend report.json
Official bpy: python check.py BASELINE.blend RELEASE.blend report.json
Pass unpacked v1.7.1 as baseline. Place a catalog text next to each .blend.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import bpy
import numpy as np


OLD_SHA = "21eb0329bf456d8b975c139cb5f07ac9784b91611e661964b2e617022911e579"
POOLS = {"Material": "materials", "NodeTree": "node_groups", "Collection": "collections", "Object": "objects"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(path):
    assert bpy.ops.wm.open_mainfile(filepath=str(path)) == {"FINISHED"}
    assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
    catalog = {}
    for line in (path.parent / "blender_assets.cats.txt").read_text(encoding="utf8").splitlines():
        if line and not line.startswith(("#", "VERSION")):
            uid, category, label = line.split(":", 2)
            catalog[uid] = [category, label]
    result = {}
    for kind, pool in POOLS.items():
        for block in getattr(bpy.data, pool):
            if not block.asset_data:
                continue
            uid = str(block.asset_data.catalog_id)
            thumb = block.preview
            assert tuple(thumb.image_size) == (256, 256), block.name
            pixels = np.empty(256 * 256, np.int32)
            thumb.image_pixels.foreach_get(pixels)
            assert len(np.unique(pixels)) > 10, block.name
            result[block.name] = [kind, uid, catalog[uid], digest(pixels.tobytes())]
    return result


def append(source, kind, name):
    directory = str(source / kind) + os.sep
    result = bpy.ops.wm.append(directory=directory, filename=name, link=False, do_reuse_local_id=True)
    assert result == {"FINISHED"}, (kind, name)
    appended = getattr(bpy.data, POOLS[kind])[name]
    assert appended.library is None
    return appended


def mesh_object(name, coords, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coords, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_receiver():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "受け取り試験"
    obj = mesh_object("Receiver sculpture", [(-1,-1,0),(2,-1,0),(.3,1.4,0),(.5,-.3,2.1)],
                      [(0,2,1),(0,1,3),(1,2,3),(2,0,3)])
    obj.location = (1.2,-2.3,.4)
    obj.rotation_euler = (.08,.15,-.11)
    obj["edition"] = 47
    obj.data.materials.append(bpy.data.materials.new("Receiver clay"))
    modifier = obj.modifiers.new("Receiver bevel", "BEVEL")
    modifier.width = .19
    modifier.segments = 3
    camera = bpy.data.objects.new("Receiver camera", bpy.data.cameras.new("Receiver optics"))
    scene.collection.objects.link(camera)
    camera.location = (0,-7,4)
    scene.camera = camera
    bpy.context.view_layer.update()


def receiver_state():
    obj = bpy.data.objects["Receiver sculpture"]
    cam = bpy.context.scene.camera
    return {
        "coords": [list(v.co) for v in obj.data.vertices],
        "faces": [list(f.vertices) for f in obj.data.polygons],
        "world": [list(row) for row in obj.matrix_world],
        "material": obj.data.materials[0].name,
        "properties": [obj["edition"], obj.modifiers[0].width, obj.modifiers[0].segments],
        "camera": [cam.name, list(cam.location), cam.data.lens],
    }


def mesh_sample(obj):
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        coords = np.empty(3 * len(mesh.vertices), dtype=np.float32)
        mesh.vertices.foreach_get("co", coords)
        coords = coords.reshape(-1, 3)
        assert np.isfinite(coords).all()
        slots = [mat.name if mat else None for mat in mesh.materials]
        faces = [(list(f.vertices), slots[f.material_index] if slots else None) for f in mesh.polygons]
        ids = np.empty(len(coords), dtype=np.int32)
        if len(ids):
            attr = mesh.attributes.get("iroban_leaf_id")
            assert attr and attr.domain == "POINT" and attr.data_type == "INT"
            attr.data.foreach_get("value", ids)
        return coords, faces, ids
    finally:
        evaluated.to_mesh_clear()


def fingerprint(sample):
    coords, faces, ids = sample
    return digest(coords.tobytes() + ids.tobytes() + json.dumps(faces, ensure_ascii=False).encode("utf8"))


def socket(mod, name):
    return next(s for s in mod.node_group.interface.items_tree
                if s.item_type == "SOCKET" and s.in_out == "INPUT" and s.name == name)


def configure(obj, fields):
    mod = obj.modifiers[0]
    for name, value in fields.items():
        field = socket(mod, name)
        if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
            getattr(mod.properties.inputs, field.identifier).value = value
        else:
            mod[field.identifier] = value
    obj.update_tag()
    bpy.context.view_layer.update()
    return mesh_sample(obj)


GROUP = "IROBAN • 葉のパッチ"
OBJECT = "IROBAN • 配置用 06 葉のパッチ"
JADE = "IROBAN • 01 翡翠"
GOLD = "IROBAN • 02 山吹"
ANALYSIS = {"パッチ幅": 5., "葉の長さ": .72, "葉の幅": .36, "ふくらみ": .15,
            "形のばらつき": .8, "シード": 7}


def measure(sample, count, length=.72):
    """Remove translation, fix root-tip length and compare width on homologous cross-sections."""
    coords, faces, ids = sample
    assert np.array_equal(np.unique(ids), np.arange(count))
    if not count:
        assert len(coords) == len(faces) == 0
        return {}, {}
    assert len(coords) <= count * 100 and len(faces) <= count * 90
    # Build components from polygons independently from the supplied ID attribute.
    adjacency = [set() for _ in coords]
    for face, _ in faces:
        assert len(set(int(ids[i]) for i in face)) == 1
        for i,j in zip(face, face[1:] + face[:1]):
            adjacency[i].add(j)
            adjacency[j].add(i)
    positions, shapes = {}, {}
    for k in range(count):
        indices = np.flatnonzero(ids == k)
        visited = set()
        pending = [int(indices[0])]
        while pending:
            point = pending.pop()
            if point not in visited:
                visited.add(point)
                pending.extend(adjacency[point] - visited)
        assert visited == set(indices), (k, "not one independent connected leaf")
        vertices = coords[indices].astype(float)
        root = vertices[np.argmin(vertices[:,1])]
        tip = vertices[np.argmax(vertices[:,1])]
        np.testing.assert_allclose(tip-root, [0,length,0], atol=2e-5)
        if k == 0:
            np.testing.assert_allclose(root, [0,0,0], atol=2e-5)
        relative = (vertices-root)/length
        # Bin by normalized distance along the axial chord, sorting each row left to right.
        levels = np.round(relative[:,1], 5)
        sections = [relative[levels == y] for y in np.unique(levels)]
        assert len(sections) >= 9 and len(sections[0]) == len(sections[-1]) == 1
        aligned = np.concatenate([row[np.argsort(row[:,0], kind="stable")] for row in sections])
        width = np.array([np.ptp(row[:,0]) for row in sections])
        assert max(width) > 0
        positions[k] = vertices
        shapes[k] = (aligned, width / width.max())
    return positions, shapes


def shape_ranges(shapes):
    point_profile = np.stack([value[0] for value in shapes.values()])
    width_profile = np.stack([value[1] for value in shapes.values()])
    return {"largest_point_spread_chord_units": float(np.ptp(point_profile, axis=0).max()),
            "largest_width_ratio_spread": float(np.ptp(width_profile, axis=0).max()),
            "cross_section_count": width_profile.shape[1]}


def original_surface(mat):
    assert mat and mat.library is None and mat.use_nodes
    output = next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    assert output.inputs["Surface"].is_linked
    assert any(n.type == "GROUP" and n.node_tree.name.startswith("IROBAN") for n in mat.node_tree.nodes)
    return mat


def swatches(obj, output_folder):
    """Render both original material IDs on the received geometry with one shared camera."""
    from mathutils import Vector
    scene = bpy.data.scenes.new("Swatch proof")
    scene.collection.objects.link(obj)
    cam_data = bpy.data.cameras.new("Proof orthographic")
    cam_data.type = "ORTHO"
    coords = mesh_sample(obj)[0]
    lo, hi = coords.min(axis=0), coords.max(axis=0)
    cam_data.ortho_scale = float(max((hi-lo)[:2])) * 1.12
    cam = bpy.data.objects.new("Proof view", cam_data)
    cam.location = (float((lo[0]+hi[0])/2), float((lo[1]+hi[1])/2), 8)
    scene.collection.objects.link(cam)
    scene.camera = cam
    light = bpy.data.lights.new("Proof key", "SUN")
    light.energy = 3
    sun = bpy.data.objects.new("Proof light", light)
    sun.rotation_euler = Vector((.38,.48,-1)).to_track_quat("-Z","Y").to_euler()
    scene.collection.objects.link(sun)
    assert scene.render.engine in {"BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"}
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.file_format = "PNG"
    scene.render.dither_intensity = 0
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.eevee.taa_render_samples = 4
    output_folder.mkdir(parents=True, exist_ok=True)
    pixels = []
    for name, suffix in ((JADE, "jade"), (GOLD, "yamabuki")):
        material = original_surface(bpy.data.materials[name])
        configure(obj, {"マテリアル": material})
        path = output_folder / ("leaves-" + suffix + ".png")
        scene.render.filepath = str(path.resolve())
        assert bpy.ops.render.render(scene=scene.name, write_still=True) == {"FINISHED"}
        image = bpy.data.images.load(str(path.resolve()), check_existing=False)
        data = np.empty(256*256*4, np.float32)
        image.pixels.foreach_get(data)
        bpy.data.images.remove(image)
        pixels.append(data.reshape(-1,4))
    mask = np.minimum(pixels[0][:,3], pixels[1][:,3]) > .97
    assert mask.sum() > 1000, int(mask.sum())
    delta = float(np.abs(pixels[0][mask,:3]-pixels[1][mask,:3]).mean())
    assert delta > .04, delta
    return {"resolution": [256,256], "opaque_common_pixels": int(mask.sum()), "mean_abs_linear_rgb_difference":delta}


def run_route(source, tmp, mode, out_dir):
    make_receiver()
    original = receiver_state()
    if mode == "object":
        obj = append(source, "Object", OBJECT)
        if obj.name not in bpy.context.scene.objects:
            bpy.context.scene.collection.objects.link(obj)
        assert obj.modifiers[0].node_group.name == GROUP
        default = mesh_sample(obj)
        assert {name for _, name in default[1]} == {JADE}
        original_surface(bpy.data.materials[JADE])
    else:
        assert GROUP not in bpy.data.node_groups and OBJECT not in bpy.data.objects
        group = append(source, "NodeTree", GROUP)
        assert OBJECT not in bpy.data.objects
        obj = mesh_object("Standalone leaf host", [], [])
        mod = obj.modifiers.new("Leaf QA", "NODES")
        mod.node_group = group
        assert socket(mod, "マテリアル").default_value == original_surface(bpy.data.materials[JADE])
        default = mesh_sample(obj)
        assert {name for _, name in default[1]} == {JADE}

    gold = original_surface(append(source, "Material", GOLD))
    changed = configure(obj, {**ANALYSIS, "密度": .64, "マテリアル": gold})
    assert {name for _, name in changed[1]} == {GOLD}
    unchanged_sentinel = receiver_state() == original
    assert unchanged_sentinel
    changed_hash = fingerprint(changed)
    pos16, varied = measure(changed, 16)
    diverse = shape_ranges(varied)
    assert diverse["largest_width_ratio_spread"] > .04, diverse
    # Independently isolate the dimensional controls using the same 16 IDs.
    measure(configure(obj, {"葉の長さ": 1.05}), 16, length=1.05)
    configure(obj, {"葉の長さ": .72})
    wider, _ = measure(configure(obj, {"葉の幅": .72}), 16)
    for k, original_points in pos16.items():
        new_width = np.ptp(wider[k][:,0])
        assert abs(new_width / np.ptp(original_points[:,0]) - 2.) < 2e-5
    configure(obj, {"葉の幅": .36})
    unfolded = configure(obj, {"ふくらみ": 0.})
    assert np.max(np.abs(unfolded[0][:,2])) < 2e-5
    assert np.max(changed[0][:,2]) > .02
    configure(obj, {"ふくらみ": .15})
    spread, _ = measure(configure(obj, {"パッチ幅": 10.}), 16)
    for k, original_points in pos16.items():
        root0 = original_points[np.argmin(original_points[:,1])]
        root1 = spread[k][np.argmin(spread[k][:,1])]
        np.testing.assert_allclose(root1[:2], 2*root0[:2], atol=2e-5)
        np.testing.assert_allclose(spread[k]-root1, original_points-root0, atol=2e-5)
    configure(obj, {"パッチ幅": 5.})
    flat = configure(obj, {"形のばらつき": 0.})
    _, uniform = measure(flat,16)
    equal = shape_ranges(uniform)
    assert equal["largest_point_spread_chord_units"] < .00002, equal
    assert equal["largest_width_ratio_spread"] < .00002, equal

    configure(obj, {"形のばらつき": .8})
    s0 = configure(obj, {"密度": 0.})
    measure(s0,0)
    previous = {}
    density_log = []
    for density, count in [(.04,1),(.16,4),(.36,9),(.64,16),(1.,25)]:
        sample = configure(obj, {"密度": density})
        positions, _ = measure(sample, count)
        for k, points in previous.items():
            np.testing.assert_array_equal(points, positions[k])
        density_log.append([density, count, len(sample[0]), len(sample[1])])
        previous = positions
    original_sample = configure(obj, {"密度": .64})
    assert fingerprint(original_sample) == changed_hash
    altered = configure(obj, {"シード": 19})
    pos19, shape19 = measure(altered,16)
    different_shapes = sum(not np.allclose(varied[k][1],shape19[k][1],atol=1e-4) for k in varied)
    for k, vertices in pos16.items():
        for select in (np.argmin,np.argmax):
            old_tip = vertices[select(vertices[:,1])]
            new_tip = pos19[k][select(pos19[k][:,1])]
            np.testing.assert_allclose(old_tip, new_tip, atol=1e-6)
    assert different_shapes >= 8
    # Existing layout and shape must reappear exactly when restoring the original seed.
    restored = configure(obj, {"シード": 7})
    assert fingerprint(restored) == changed_hash
    assert receiver_state() == original
    obj_name = obj.name
    saved = tmp/(mode + "-receiver.blend")
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {"FINISHED"}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    offline = tmp/(mode + "-parked")
    source.parent.rename(offline)
    try:
        assert not source.exists()
        assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {"FINISHED"}
        reopened = bpy.data.objects[obj_name]
        assert fingerprint(mesh_sample(reopened)) == changed_hash
        assert not bpy.data.libraries and not any(b.library for b in bpy.data.user_map())
        assert receiver_state() == original
        twice = configure(reopened, {"シード": 19})
        assert fingerprint(twice) == fingerprint(altered)
        assert fingerprint(configure(reopened, {"シード": 7})) == changed_hash
        assert {name for _,name in mesh_sample(reopened)[1]} == {GOLD}
        original_surface(bpy.data.materials[GOLD])
        rendered = swatches(reopened, out_dir) if mode == "object" else None
        assert receiver_state() == original
    finally:
        offline.rename(source.parent)
    return {"asset": obj_name, "materials_applied": [JADE, GOLD], "receiver_preexisting_objects_unchanged": unchanged_sentinel,
            "source_unavailable_on_reopen": True, "linked_ids_after_reopen": 0, "seed7_mesh_sha256": changed_hash,
            "seed19_mesh_sha256": fingerprint(altered), "seed_reproduced_after_reopen": True,
            "different_seed_width_profiles_out_of_16": int(different_shapes), "base_and_tip_fixed_across_seed": True,
            "eevee_material_comparison": rendered, "dimensional_controls": {
                "length_read_from_all_root_to_tip_pairs": 1.05, "width_multiplier_all_16": 2,
                "zero_crown_max_abs_z":float(np.max(np.abs(unfolded[0][:,2]))),
                "patch_width_multiplier_on_base_coordinates": 2},
            "zero_variation": equal, "variation_0_8": diverse, "zero_density_vertices_faces": [0,0],
            "density_count_vertices_faces": density_log, "existing_leaves_exactly_preserved": True}


def main():
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser()
    for arg in ("baseline", "source", "out"):
        parser.add_argument(arg, type=Path)
    opts = parser.parse_args(args)
    baseline, source = opts.baseline.resolve(), opts.source.resolve()
    assert digest(baseline.read_bytes()) == OLD_SHA
    old = inventory(baseline)
    new = inventory(source)
    assert len(old) == 18
    drift = {name for name,data in old.items() if new.get(name) != data}
    assert not drift, ("Legacy asset drift", sorted(drift))
    extra = new.keys()-old.keys()
    assert extra == {GROUP, OBJECT}, extra
    assert new[GROUP][2][0] == "色版/形状" and new[OBJECT][2][0] == "色版/配置用"
    report = {"blender": bpy.app.version_string, "baseline_sha256": OLD_SHA,
              "release_sha256": digest(source.read_bytes()), "unchanged_18_assets": sorted(old),
              "compared": ["ID type", "catalog UUID and path and label", "256x256 preview full pixel hash"],
              "added_assets": {k:new[k] for k in sorted(extra)}, "routes": {}}
    with tempfile.TemporaryDirectory(prefix="iroban-leaf-") as folder:
        tmp = Path(folder)
        copy = tmp / "library" / source.name
        copy.parent.mkdir()
        shutil.copy2(source, copy)
        for mode in ("object", "standalone_group"):
            report["routes"][mode] = run_route(copy,tmp,mode,opts.out.parent)
    report["result"] = "PASS"
    opts.out.parent.mkdir(parents=True,exist_ok=True)
    opts.out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n", encoding="utf8")
    print("Leaf patch QA passed:", opts.out, flush=True)


if __name__ == "__main__":
    main()
