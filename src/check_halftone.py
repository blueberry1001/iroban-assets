"""Render radio proofs and verify a material-only append in a clean EEVEE scene.

blender -b IROBAN.blend --python-exit-code 1 -P src/check_halftone.py -- qa/halftone previews/06_halftone.png [percentage]
"""
from collections import deque
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from halftone import GROUP_NAME, MATERIAL_NAME, MASK
from materials import MAIN


def write_render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    assert path.exists() and path.stat().st_size > 1000


def image_data(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    width, height = image.size
    array = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(array)
    bpy.data.images.remove(image)
    return array.reshape(height, width, 4)[:, :, :3]


def radio_proofs(scene, folder, preview, percent):
    material = bpy.data.materials[MATERIAL_NAME]
    n_changed = 0
    for obj in scene.objects:
        for slot in obj.material_slots:
            if slot.material and slot.material.name == MAIN:
                slot.material = material
                n_changed += 1
    assert n_changed > 0
    scene.render.resolution_percentage = percent
    scene.eevee.taa_render_samples = 12
    write_render(scene, preview)
    # Zoom the actual radio's right front edge, where the paper turns into dots.
    camera = scene.camera
    direction = camera.rotation_euler.to_quaternion() @ Vector((0, 0, -1))
    camera.location = Vector((1.77, -0.18, 1.58)) - 9.0 * direction
    camera.data.ortho_scale = 1.65
    scene.render.resolution_x, scene.render.resolution_y = 896, 672
    write_render(scene, folder / "radio-detail.png")
    return n_changed


def clean_card(kit):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.wm.append(filename=MATERIAL_NAME, directory=str(kit) + "/Material/",
                               link=False, use_recursive=True)
    assert "FINISHED" in result and not bpy.data.objects
    material = bpy.data.materials[MATERIAL_NAME]
    assert material.asset_data and material.library is None
    control = material.node_tree.nodes[GROUP_NAME]
    assert control.inputs[MASK].is_linked and control.node_tree.asset_data
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.eevee.taa_render_samples = 6
    scene.render.resolution_x = scene.render.resolution_y = 192
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    mesh = bpy.data.meshes.new("UVのない試験板")
    mesh.from_pydata([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [], [(0, 1, 2, 3)])
    mesh.update()
    assert not mesh.uv_layers
    card = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(card)
    mesh.materials.append(material)
    camera = bpy.data.cameras.new("正面")
    camera.type = "ORTHO"
    camera.ortho_scale = 2.52
    cam = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(cam)
    cam.location.z = 5
    scene.camera = cam
    sun = bpy.data.lights.new("明部テスト", "SUN")
    sun.energy = 0
    lamp = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(lamp)
    return scene, control, sun


def disc_metrics(binary):
    """Measure isolated dark islands, omitting every island clipped by the frame."""
    pending = binary.copy()
    height, width = pending.shape
    measured = []
    for y, x in np.argwhere(binary):
        if not pending[y, x]:
            continue
        pending[y, x] = False
        pixels = []
        todo = deque([(y, x)])
        while todo:
            py, px = todo.popleft()
            pixels.append((py, px))
            for yy, xx in ((py-1, px), (py+1, px), (py, px-1), (py, px+1)):
                if 0 <= yy < height and 0 <= xx < width and pending[yy, xx]:
                    pending[yy, xx] = False
                    todo.append((yy, xx))
        ys, xs = zip(*pixels)
        if min(ys) == 0 or max(ys) == height-1 or min(xs) == 0 or max(xs) == width-1:
            continue
        w, h = max(xs)-min(xs)+1, max(ys)-min(ys)+1
        if min(w, h) > 2:
            measured.append((float(w/h), float(len(xs)/(w*h))))
    assert measured
    aspect, fill = np.median(measured, axis=0)
    return {"whole_spots": len(measured), "median_width_height": float(aspect),
            "median_area_over_box": float(fill)}


def check_card(kit, folder):
    scene, control, sun = clean_card(kit)
    control.inputs["線数"].default_value = 3.2
    control.inputs["網角度"].default_value = 0
    results = {}
    def sample(name):
        path = folder / (name + ".png")
        write_render(scene, path)
        # Blender reads PNG image colors into scene-linear float values.
        pixels = image_data(path)
        dark = pixels.mean(axis=2) < 0.26
        results[name] = {"dark_fraction": float(dark.mean())}
        return dark, pixels
    initial, _ = sample("01-round")
    results["01-round"].update(disc_metrics(initial))
    assert 0.44 < initial.mean() < 0.78
    assert 0.90 < results["01-round"]["median_width_height"] < 1.11
    assert 0.68 < results["01-round"]["median_area_over_box"] < 0.88
    control.inputs["網角度"].default_value = 28.0
    rotated, _ = sample("02-angle")
    changed = float((rotated != initial).mean())
    results["02-angle"]["changed_fraction_vs_grid"] = changed
    assert changed > 0.14 and abs(rotated.mean() - initial.mean()) < 0.10
    control.inputs["線数"].default_value = 6.1
    fine, _ = sample("03-frequency")
    results["03-frequency"].update(disc_metrics(fine))
    assert results["03-frequency"]["whole_spots"] > 2 * results["01-round"]["whole_spots"]
    control.inputs["網点の濃さ"].default_value = 0.30
    pale, _ = sample("04-strength")
    assert 0.02 < pale.mean() < fine.mean()-0.20
    control.inputs["網点の濃さ"].default_value = 0
    dry, dry_rgb = sample("05-no-ink")
    assert dry.mean() == 0
    control.inputs["網点の濃さ"].default_value = 0.91
    sun.energy = 5.5
    lit, lit_rgb = sample("06-light")
    assert lit.mean() == 0 and np.abs(lit_rgb - dry_rgb).mean() < 0.015
    control.inputs["地色"].default_value = (0.02, 0.35, 0.90, 1)
    _, new_base = sample("07-paper")
    assert np.abs(new_base - lit_rgb).mean() > 0.18
    sun.energy = 0
    control.inputs["地色"].default_value = (1, 1, 1, 1)
    control.inputs["インク色"].default_value = (0.85, 0.02, 0.02, 1)
    _, colored = sample("08-ink")
    red = (colored[:, :, 0] - colored[:, :, 1]) > 0.3
    assert red.mean() > 0.45
    results["08-ink"]["red_fraction"] = float(red.mean())
    return results


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    folder, preview = map(lambda name: Path(name).resolve(), args[:2])
    folder.mkdir(parents=True, exist_ok=True)
    preview.parent.mkdir(parents=True, exist_ok=True)
    percent = int(args[2]) if len(args) > 2 else 100
    kit = Path(bpy.data.filepath)
    assert kit.is_file()
    report = {"blender": bpy.app.version_string, "kit": kit.name, "material": MATERIAL_NAME}
    report["source_sha256"] = hashlib.sha256(kit.read_bytes()).hexdigest()
    report["kit_version"] = bpy.context.scene.get("IROBAN_version", "unversioned")
    report["radio_slots"] = radio_proofs(bpy.context.scene, folder, preview, percent)
    report["uvless_material_append"] = check_card(kit, folder)
    assert report["source_sha256"] == hashlib.sha256(kit.read_bytes()).hexdigest()
    report["result"] = "PASS"
    (folder / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
    print("PASS", MATERIAL_NAME, folder)


if __name__ == "__main__":
    main()
