"""Verify the saved Geometry Nodes asset and render its sample scene.

blender -b --factory-startup KIT.blend --python-exit-code 1 -P check_knob.py -- report.json preview.png
"""

import hashlib
import json
import sys
import traceback
from pathlib import Path

import bmesh
import bpy
import numpy as np


GROUP = "IROBAN • 成形ノブ"
SCENE = "形見本 ｜ ノブ"
MODELS = ("形見本 • 01 円筒", "形見本 • 02 花形", "形見本 • 03 裾広")
RADIUS, HEIGHT, COUNT, DEPTH, FLARE, MATERIAL = ("基準半径", "高さ", "溝の数", "溝の深さ", "裾の張り", "マテリアル")


def measure(obj):
    """Inspect evaluated geometry in local units, independent of gallery layout."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        coords = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", coords)
        coords = coords.reshape(-1, 3)
        lo, hi = coords.min(axis=0), coords.max(axis=0)
        radius = np.hypot(coords[:, 0], coords[:, 1])
        summary = dict(vertices=len(mesh.vertices), polygons=len(mesh.polygons),
                       min=lo.tolist(), max=hi.tolist(), radius_max=float(radius.max()),
                       volume=float(bm.calc_volume(signed=True)),
                       nonmanifold_edges=sum(not edge.is_manifold for edge in bm.edges),
                       inconsistent_winding_edges=sum(not edge.is_contiguous for edge in bm.edges),
                       degenerate_faces=sum(face.calc_area() < 1e-10 for face in bm.faces),
                       materials=[m.name if m else None for m in mesh.materials])
        used_slots = sorted({face.material_index for face in mesh.polygons})
        summary["face_materials"] = [mesh.materials[i].name for i in used_slots
                                     if i < len(mesh.materials) and mesh.materials[i]]
        assert np.isfinite(coords).all() and summary["volume"] > 0
        for key in ("nonmanifold_edges", "inconsistent_winding_edges", "degenerate_faces"):
            assert summary[key] == 0, (obj.name, key, summary[key])
    finally:
        bm.free()
        evaluated.to_mesh_clear()
    return coords, summary


def radius_profile(coords, fraction):
    """Recover an azimuthal profile from one of the modeled horizontal rings."""
    z = np.round(coords[:, 2], 5)
    levels, populations = np.unique(z, return_counts=True)
    rings = levels[populations >= 12]
    target = levels.min() + fraction * (levels.max() - levels.min())
    ring = coords[z == rings[np.argmin(np.abs(rings - target))]]
    radius = np.hypot(ring[:, 0], ring[:, 1])
    ring = ring[radius > 1e-5]
    radius = np.hypot(ring[:, 0], ring[:, 1])
    angles = np.mod(np.arctan2(ring[:, 1], ring[:, 0]), 2 * np.pi)
    order = np.argsort(angles)
    # Sample evenly in angle because mesh resolution can vary between settings.
    azimuth = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    return np.interp(azimuth, angles[order], radius[order], period=2*np.pi)


def frequency(profile):
    spectrum = np.abs(np.fft.rfft(profile - profile.mean()))
    return int(np.argmax(spectrum[1:]) + 1)


def inspect_gallery(report):
    assert bpy.context.scene.name != SCENE, "File should open on the radio"
    gallery = bpy.data.scenes[SCENE]
    bpy.context.window.scene = gallery
    assert bpy.context.scene == gallery and gallery.camera is not None
    tree = bpy.data.node_groups[GROUP]
    assert tree.asset_data is not None and tree.bl_idname == "GeometryNodeTree"
    inputs = [s.name for s in tree.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"]
    assert inputs == [RADIUS, HEIGHT, COUNT, DEPTH, FLARE, MATERIAL], inputs
    report["inputs"] = inputs
    report["gallery"] = {}
    profiles = []
    for name in MODELS:
        obj = gallery.objects[name]
        modifier = next(m for m in obj.modifiers if m.type == "NODES" and m.node_group == tree)
        coords, summary = measure(obj)
        profile = radius_profile(coords, .5)
        summary["profile_depth_midring"] = float(np.ptp(profile))
        record = {s.name: modifier.get(s.identifier) for s in tree.interface.items_tree
                  if s.item_type == "SOCKET" and s.in_out == "INPUT" and s.name != MATERIAL}
        summary["controls"] = record
        report["gallery"][name] = summary
        profiles.append(profile)
    assert all(not np.allclose(profiles[a], profiles[b]) for a,b in ((0, 1), (1, 2), (0, 2)))
    return gallery


def check_append(source, report):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert GROUP not in bpy.data.node_groups
    assert bpy.ops.wm.append(directory=str(source / "NodeTree") + "/", filename=GROUP, link=False) == {"FINISHED"}
    group = bpy.data.node_groups[GROUP]
    assert group.library is None
    mesh = bpy.data.meshes.new("独立した空メッシュ")
    host = bpy.data.objects.new("成形ノブの適用先", mesh)
    bpy.context.scene.collection.objects.link(host)
    modifier = host.modifiers.new("成形ノブ", "NODES")
    modifier.node_group = group
    inputs = {s.name: s.identifier for s in group.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}

    def evaluate(changes):
        for name, value in changes.items():
            modifier[inputs[name]] = value
        host.update_tag()
        bpy.context.view_layer.update()
        return measure(host)

    controls = {RADIUS: 1.0, HEIGHT: .8, COUNT: 8, DEPTH: .25, FLARE: .0}
    base, stats = evaluate(controls)
    assert abs(stats["min"][2]) < 1e-5 and abs(stats["max"][2] - .8) < 1e-5
    report["append_baseline"] = stats
    mid = radius_profile(base, .5)
    assert frequency(mid) == 8, "Expected 8 physical ridges on baseline"
    tests = report["control_changes"] = {}

    for name, value in ((RADIUS, 1.4), (HEIGHT, 1.25), (COUNT, 13), (DEPTH, .4), (FLARE, .45)):
        candidate, metrics = evaluate({name: value})
        profile = radius_profile(candidate, .5)
        if name == RADIUS:
            ratio = metrics["radius_max"] / stats["radius_max"]
            assert np.isclose(ratio, 1.4, atol=.005)
            delta = {"radius_ratio": ratio}
        elif name == HEIGHT:
            assert np.isclose(metrics["max"][2], 1.25, atol=.0001) and np.isclose(metrics["min"][2], 0, atol=.0001)
            delta = {"new_z_height": metrics["max"][2]}
        elif name == COUNT:
            measured = frequency(profile)
            assert measured == value, ("ridge count", value, measured)
            delta = {"ridge_count_before": frequency(mid), "ridge_count_after": measured}
        elif name == DEPTH:
            before, after = float(np.ptp(mid)), float(np.ptp(profile))
            assert after > before + .05, (before,after)
            delta = {"radial_contrast_before": before, "radial_contrast_after": after}
        else:
            low = float((radius_profile(candidate,.1) - radius_profile(base,.1)).mean())
            high = float((radius_profile(candidate,.9) - radius_profile(base,.9)).mean())
            assert low > .1 and low > high + .05, (low,high)
            delta = {"lower_ring_mean_growth": low, "upper_ring_mean_growth": high}
        tests[name] = {"before": controls[name], "after": value, **delta}
        evaluate({name: controls[name]})

    # Exercise both ends of the supported numeric range on the appended asset.
    extremes = report["range_limits"] = {}
    for label, bounds in (
        ("minimum", {RADIUS:.1, HEIGHT:.1, COUNT:3, DEPTH:0.0, FLARE:-.35}),
        ("maximum", {RADIUS:3.0, HEIGHT:3.0, COUNT:24, DEPTH:.45, FLARE:.65}),
    ):
        coords, metrics = evaluate(bounds)
        profile = radius_profile(coords, .5)
        assert np.isclose(metrics["max"][2], bounds[HEIGHT], atol=.0001)
        if bounds[DEPTH] == 0:
            assert np.ptp(profile) < 1e-5
        else:
            assert frequency(profile) == bounds[COUNT]
        extremes[label] = {"values": bounds, "bounds": [metrics["min"], metrics["max"]],
                           "nonmanifold_edges": metrics["nonmanifold_edges"], "volume": metrics["volume"]}
    evaluate(controls)
    material = bpy.data.materials.new("検証用インク")
    _, colored = evaluate({MATERIAL: material})
    assert colored["face_materials"] == [material.name]
    tests[MATERIAL] = {"assigned": material.name, "face_materials": colored["face_materials"]}


def run(report, preview):
    path = Path(bpy.data.filepath).resolve()
    assert path.is_file(), "Pass the saved .blend as Blender input."
    report.update(file=path.name, blender=bpy.app.version_string,
                  source_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    inspect_gallery(report)
    check_append(path, report)
    # Render the actual scene from disk with the same settings as F12.
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.data.scenes[SCENE]
    bpy.context.window.scene = scene
    scene.render.filepath = str(preview)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    image = bpy.data.images.load(str(preview), check_existing=False)
    try:
        width, height = image.size[:]
        data = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(data)
        data = data.reshape((-1, 4))
        assert np.ptp(data[:, :3]) > .1
        assert np.std(data[:, :3]) > .03
        report["render"] = {"file": preview.name, "width": width, "height": height}
    finally:
        bpy.data.images.remove(image)
    assert report["source_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    report["result"] = "PASS"


if __name__ == "__main__":
    report_path, preview = (Path(arg).resolve() for arg in sys.argv[sys.argv.index("--")+1:])
    for directory in (report_path.parent, preview.parent):
        directory.mkdir(parents=True, exist_ok=True)
    report = {"result": "FAIL"}
    try:
        run(report, preview)
    except Exception:
        report["error"] = traceback.format_exc()
        raise
    finally:
        output = json.dumps(report, indent=2, ensure_ascii=False)
        report_path.write_text(output + "\n", encoding="utf-8")
        print(output)
