"""Blender 4.3.2: -b --factory-startup -t 1 --python-exit-code 1 -P motion_forms.py -- ORIGINAL PART_B REPORT.json

Compare animated subjects with the upstream studies and exercise every live
geometry modifier on appended subjects in independent, relocated receivers.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import traceback

import bpy
import numpy as np


STUDIO = {"Studio ground", "Window", "Bounce", "Preview camera"}
FRAMES = (1, 8, 16, 25, 32, 41, 49)
EPS = 0.00001


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def geometry(obj, transform):
    if obj.type not in ("MESH", "CURVE"):
        return np.empty((0, 3)), ("", 0)
    mesh = obj.data if obj.type == "MESH" else obj.to_mesh()
    try:
        points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", points)
        points = points.reshape((-1, 3)) @ transform[:3, :3].T + transform[:3, 3]
        faces = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", faces)
        sizes = np.empty(len(mesh.polygons), dtype=np.int32)
        mesh.polygons.foreach_get("loop_total", sizes)
        topology = hashlib.sha256(faces.tobytes() + sizes.tobytes()).hexdigest()
        return points, (topology, len(mesh.polygons))
    finally:
        if obj.type != "MESH":
            obj.to_mesh_clear()


def snapshot(names):
    graph = bpy.context.evaluated_depsgraph_get()
    states = {}
    for item in graph.object_instances:
        obj = item.object
        owner = item.parent if item.is_instance else obj
        if owner.original.name not in names:
            continue
        key = (owner.original.name, tuple(item.persistent_id) if item.is_instance else ())
        transform = np.array(item.matrix_world)
        points, topology = geometry(obj, transform)
        visible = (owner.original.visible_get(), not owner.hide_render,
                   not obj.hide_render, bool(item.show_self))
        assert key not in states, key
        states[key] = (points, transform, topology, visible)
    assert set(n for n, _ in states) == set(names), (set(names), set(states))
    return states


def compare(a, b):
    assert a.keys() == b.keys(), (set(a) - set(b), set(b) - set(a))
    moved = {}
    pose = 0.0
    all_vertices = 0.0
    for key, (pa, ma, ta, va) in a.items():
        pb, mb, tb, vb = b[key]
        assert ta == tb and va == vb and pa.shape == pb.shape, key
        pose = max(pose, float(np.max(np.abs(ma-mb))))
        if len(pa):
            distance = float(np.linalg.norm(pa-pb, axis=1).max())
            all_vertices = max(distance, all_vertices)
            if distance > EPS and all(va) and ta[1]:
                moved[key[0]] = max(distance, moved.get(key[0], 0))
    return all_vertices, pose, moved


def timeline(names):
    scenes = {}
    for frame in FRAMES:
        bpy.context.scene.frame_set(frame)
        scenes[frame] = snapshot(names)
    return scenes


def reload_receiver(asset, name, root):
    bpy.ops.wm.read_factory_settings(use_empty=False)
    host = bpy.data.objects["Cube"]
    host.name = "Receiver reference"
    host.location = (-13, 8, 2)
    scene = bpy.context.scene
    scene.name = "Independent receiver"
    scene.frame_start, scene.frame_end = 1, 96
    scene.frame_set(27)
    local_asset = root / asset.name
    shutil.copyfile(asset, local_asset)
    directory = str(local_asset / "Collection") + "/"
    assert bpy.ops.wm.append(directory=directory, filename=name, link=False, instance_collections=False) == {"FINISHED"}
    assert name in {child.name for child in bpy.context.scene.collection.children_recursive}
    destination = root / "receiver.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(destination)) == {"FINISHED"}
    relocated = root / "relocated" / "shot.blend"
    relocated.parent.mkdir()
    destination.rename(relocated)
    local_asset.unlink()
    bpy.ops.wm.open_mainfile(filepath=str(relocated))
    assert not bpy.data.libraries
    assert tuple(bpy.data.objects["Receiver reference"].location) == (-13, 8, 2)
    assert bpy.context.scene.frame_current == 27 and bpy.context.scene.frame_end == 96
    return bpy.data.collections[name]


def check_motion(expected, subjects):
    actual = timeline(subjects)
    errors, poses, visible_changes = [], [], {}
    for frame in FRAMES:
        distance, pose, _ = compare(expected[frame], actual[frame])
        assert max(distance, pose) <= EPS, (frame, distance, pose)
        errors.append(distance)
        poses.append(pose)
        visible_changes[frame] = compare(actual[FRAMES[0]], actual[frame])[2]
    moving = sorted({name for changes in visible_changes.values() for name in changes})
    maximum = max((d for changes in visible_changes.values() for d in changes.values()), default=0)
    assert moving and maximum > 0.01, (moving, maximum)
    return {"frames": list(FRAMES), "max_original_vertex_error": max(errors),
            "max_original_matrix_element_error": max(poses), "visibility_and_face_indices_match": True,
            "moving_renderable_objects": moving, "max_displacement_from_frame_1_by_frame":
                {str(f): round(max(changes.values(), default=0), 7) for f, changes in visible_changes.items()}}


def check_controls(group, detail, entry, upstream):
    live = "線半径" if "線半径" in detail["iroban"] else "部品倍率" if "部品倍率" in detail["iroban"] else "厚み"
    assert live in detail["iroban"] and live in entry["controls"]
    names = set(group.all_objects.keys())
    before = snapshot(names)
    source_error, pose_error, _ = compare(upstream, before)
    assert max(source_error, pose_error) <= EPS
    tested = []
    for obj in group.all_objects:
        for modifier in obj.modifiers:
            if modifier.type != "NODES":
                continue
            sockets = [s for s in modifier.node_group.interface.items_tree
                       if s.item_type == "SOCKET" and s.in_out == "INPUT" and s.socket_type != "NodeSocketGeometry"]
            assert [s.name for s in sockets] == [live], (obj.name, sockets)
            socket = sockets[0]
            key = socket.identifier
            old = modifier[key]
            new = min(socket.max_value, old * 1.6)
            modifier[key] = new
            obj.update_tag()
            bpy.context.view_layer.update()
            _, _, changes = compare(before, snapshot(names))
            assert set(changes) == {obj.name}, (obj.name, changes)
            modifier[key] = old
            obj.update_tag()
            bpy.context.view_layer.update()
            distance, pose, _ = compare(before, snapshot(names))
            assert max(distance, pose) <= EPS
            tested.append({"object": obj.name, "modifier": modifier.name, "input": socket.name,
                           "old": round(old, 7), "edited": round(new, 7),
                           "max_surface_displacement": round(changes[obj.name], 7),
                           "max_restored_error": distance})
    assert detail["iroban_target"]["object"] in {r["object"] for r in tested}
    return {"max_original_vertex_error": source_error, "live_controls": tested}


def main():
    original, part, report = map(lambda s: Path(s).resolve(), sys.argv[sys.argv.index("--")+1:])
    assert bpy.app.version[:3] == (4, 3, 2)
    details = {r["list"]["number"]: r["detail"] for r in json.loads((original/"catalog.json").read_text())["items"]}
    entries = {r["id"]: r for r in json.loads((part/"entries.json").read_text())}
    results = []
    for i in range(67, 101):
        number = f"{i:03}"
        entry, detail = entries[number], details[number]
        original_file = original / detail["scene"]
        asset = part / entry["file"]
        record = {"id": number, "title": detail["title"], "source_sha256": digest(original_file),
                  "asset_sha256": digest(asset)}
        try:
            bpy.ops.wm.open_mainfile(filepath=str(original_file))
            subjects = set(bpy.context.scene.objects.keys()) - STUDIO
            if i <= 82:
                expected = timeline(subjects)
            else:
                expected = snapshot(subjects)
            with tempfile.TemporaryDirectory() as tmp:
                group = reload_receiver(asset, entry["asset"], Path(tmp))
                assert set(group.all_objects.keys()) == subjects
                record.update(check_motion(expected, subjects) if i <= 82 else
                              check_controls(group, detail, entry, expected))
            record["result"] = "PASS"
        except Exception:
            record.update(result="FAIL", error=traceback.format_exc())
        print(number, record["result"], record.get("error", ""), flush=True)
        results.append(record)
    passed = all(r["result"] == "PASS" for r in results)
    output = {"result": "PASS" if passed else "FAIL", "blender": bpy.app.version_string,
              "world_space_tolerance": EPS, "comparison": "Numbered Collection appended with bpy.ops.wm.append into a populated independent shot; temporary donor removed, receiver moved and reopened. Evaluated meshes, including generated instances and curves, are compared in world space. Motion also compares world matrices, polygon connectivity and visibility. Geometry inputs were edited individually and restored; catalog A/B are generation-time parameters.",
              "items": results}
    report.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    assert passed, [r["id"] for r in results if r["result"] != "PASS"]


if __name__ == "__main__":
    main()
