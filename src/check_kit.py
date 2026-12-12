"""Run with blender -b --factory-startup KIT.blend --python-exit-code 1 -P check_kit.py -- OUTPUT_DIR.

Reads the kit, then appends the preset into a fresh in-memory scene. Only the
report and diagnostic PNGs are written. The original .blend is never saved.
"""

import hashlib
import json
import os
import platform
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


MATERIAL = "IROBAN • 01 翡翠"
GROUP = "IROBAN • 二色刷り"
INPUTS = ("明部の色", "影の色", "影の広さ", "境界のにじみ", "紙目の強さ", "紙目の細かさ")
OUTPUT = "シェーダー"


def inspect_kit(source, report):
    with source.open("rb") as handle:
        header = handle.read(12)
    report["file_header_hex"] = header.hex()
    report["blend_data_version"] = list(bpy.data.version)
    if header.startswith(b"BLENDER"):
        report["raw_header_version"] = header[9:12].decode("ascii")
    report["scene_engine"] = bpy.context.scene.render.engine
    assert report["scene_engine"].startswith("BLENDER_EEVEE")
    assert bpy.context.scene.camera is not None, "Demo camera missing"
    assert any(obj.type == "LIGHT" for obj in bpy.context.scene.objects), "Demo light missing"
    group = bpy.data.node_groups[GROUP]
    inputs = [sock.name for sock in group.interface.items_tree
              if sock.item_type == "SOCKET" and sock.in_out == "INPUT"]
    outputs = [sock.name for sock in group.interface.items_tree
               if sock.item_type == "SOCKET" and sock.in_out == "OUTPUT"]
    report["group_inputs"], report["group_outputs"] = inputs, outputs
    assert inputs == list(INPUTS) and OUTPUT in outputs
    report["unpacked_external_paths"] = bpy.utils.blend_paths(packed=True)
    assert not report["unpacked_external_paths"], "External file referenced"
    assert not bpy.data.libraries, "Linked library referenced"
    presets = (MATERIAL, "IROBAN • 02 山吹", "IROBAN • 03 薄暮", "IROBAN • 04 網点")
    assert all(bpy.data.materials[name].asset_data is not None for name in presets)
    assert group.asset_data is not None
    report["material_assets"] = list(presets)
    material = bpy.data.materials[MATERIAL]
    assert any(n.type == "GROUP" and n.node_tree == group for n in material.node_tree.nodes)
    report["source_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()


def open_test_scene(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.data.materials.get(MATERIAL) is None
    directory = os.path.join(str(source), "Material") + os.sep
    result = bpy.ops.wm.append(directory=directory, filename=MATERIAL, link=False)
    assert result == {"FINISHED"}
    mat = bpy.data.materials[MATERIAL]
    assert mat.library is None and bpy.data.node_groups[GROUP].library is None

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 8
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"

    bpy.ops.mesh.primitive_uv_sphere_add(segments=80, ring_count=48)
    sphere = bpy.context.object
    sphere.name = "QA • マテリアルを割り当てた新規球"
    sphere.data.materials.append(mat)
    for polygon in sphere.data.polygons:
        polygon.use_smooth = True

    bpy.ops.object.camera_add(location=(0, -5.0, 0.0))
    scene.camera = bpy.context.object
    scene.camera.rotation_euler = Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 2.4

    bpy.ops.object.light_add(type="SUN", location=(-4, -4, 6))
    light = bpy.context.object
    light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
    light.data.energy = 3.0
    light.data.use_shadow = False

    output = next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    assert output.inputs["Surface"].is_linked
    return scene, next(n for n in mat.node_tree.nodes if n.type == "GROUP" and n.node_tree.name == GROUP)


def render_pixels(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    width, height = image.size[:]
    try:
        pixels = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        return pixels.reshape((height, width, 4))
    finally:
        bpy.data.images.remove(image)


def changed_value(name, value):
    if name == "明部の色":
        return (0.95, 0.04, 0.17, 1.0)
    if name == "影の色":
        return (0.36, 0.03, 0.76, 1.0)
    if name == "影の広さ":
        return 0.75 if value < 0.6 else 0.25
    if name == "境界のにじみ":
        return 0.45 if value < 0.25 else 0.02
    if name == "紙目の強さ":
        return 1.0 if value < 0.6 else 0.0
    return max(4.0, value * 0.18) if value > 10 else max(60.0, value * 5)


def run(out_dir, report):
    source = Path(bpy.data.filepath).resolve()
    assert source.is_file(), "Load the shipped .blend as the Blender CLI input"
    report.update(blend_file=source.name, blender=bpy.app.version_string, os=platform.system())
    inspect_kit(source, report)
    scene, node = open_test_scene(source)
    report["appended_local_material"] = MATERIAL
    baseline = render_pixels(scene, out_dir / "00-baseline.png")
    covered = baseline[:, :, 3] >= 0.99
    assert 0.2 < covered.mean() < 0.85, "Camera test framing failed"
    assert np.ptp(baseline[covered, :3]) > 0.03, "Baseline has no tone range"
    tests = report["pixel_comparisons"] = []
    tags = ("light", "shadow", "threshold", "softness", "grain", "scale")
    for index, (name, tag) in enumerate(zip(INPUTS, tags), start=1):
        sock = node.inputs[name]
        old = tuple(sock.default_value) if sock.type == "RGBA" else sock.default_value
        reference, reference_name = baseline, "00-baseline.png"
        # Scale is meaningful only when grain is visible. Compare against a
        # second reference with the same grain strength, so scale acts alone.
        if tag == "scale":
            grain = node.inputs["紙目の強さ"]
            original_grain = grain.default_value
            grain.default_value = 1.0
            reference_name = "06-scale-reference.png"
            reference = render_pixels(scene, out_dir / reference_name)
        sock.default_value = changed_value(name, old)
        actual = tuple(sock.default_value) if sock.type == "RGBA" else sock.default_value
        filename = f"{index:02d}-{tag}.png"
        candidate = render_pixels(scene, out_dir / filename)
        delta = np.abs(reference[covered, :3] - candidate[covered, :3])
        changed = np.max(delta, axis=1) > 0.0001
        result = dict(input=name, before=old, after=actual, image=filename,
                      reference=reference_name, subject_pixels=int(covered.sum()),
                      changed_pixels=int(changed.sum()), changed_fraction=float(changed.mean()),
                      rgb_mean_abs_delta_srgb=float(delta.mean()))
        tests.append(result)
        assert changed.mean() > 0.002, f"{name} did not change enough subject pixels: {result}"
        sock.default_value = old
        if tag == "scale":
            grain.default_value = original_grain
    report["result"] = "PASS"


if __name__ == "__main__":
    out_dir = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"result": "FAIL"}
    try:
        run(out_dir, report)
    except Exception:
        report["error"] = traceback.format_exc()
        raise
    finally:
        summary = json.dumps(report, ensure_ascii=False, indent=2)
        (out_dir / "verification.json").write_text(summary + "\n", encoding="utf-8")
        print(summary, flush=True)
