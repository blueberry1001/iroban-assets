"""blender -b --factory-startup -t 2 --python-exit-code 1 -P gallery_concepts/qa/edit_receiver.py"""
from pathlib import Path
import shutil
import tempfile
import sys

import bpy
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_forms import compare, snapshot

CASES = [
    ("gallery/assets/007.blend", "Material", "007 青磁の貫入"),
    ("gallery_concepts/part_a/assets/001.blend", "Collection", "001 瓶肩のストリップ反射"),
    ("gallery_concepts/part_b/assets/089.blend", "Collection", "089 螺旋階段の踏板"),
]


def photograph(path):
    scene = bpy.context.scene
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    with Image.open(path) as image:
        return np.array(image.convert("RGB"))


def sockets():
    material = bpy.data.objects["Cube"].active_material
    assert material.name == CASES[0][2]
    node = next(n for n in material.node_tree.nodes if n.label == "ひびの区画")
    lamp = bpy.data.collections[CASES[1][2]].objects["AREA"].data
    return node.inputs["Scale"], lamp


def tread():
    obj = bpy.data.objects["Spiral stair treads"]
    mod = next(m for m in obj.modifiers if m.type == "NODES")
    key = next(s.identifier for s in mod.node_group.interface.items_tree if s.name == "部品倍率")
    return obj, mod, key


with tempfile.TemporaryDirectory() as scratch:
    folder = Path(scratch)
    for path, kind, name in CASES:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / path))
        assert bpy.context.scene.camera
        shutil.copyfile(ROOT / path, folder / Path(path).name)

    bpy.ops.wm.read_factory_settings(use_empty=False)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    scene.render.resolution_percentage = 12
    bpy.data.objects["Light"].data.energy = 0
    for path, kind, name in CASES:
        source = folder / Path(path).name
        result = bpy.ops.wm.append(directory=str(source / kind) + "/", filename=name,
                                   link=False, instance_collections=False)
        assert result == {"FINISHED"}
        if kind == "Material":
            bpy.data.objects["Cube"].active_material = bpy.data.materials[name]
        if name == CASES[1][2]:
            scale, light = sockets()
            initial = photograph(folder / "initial.png")
            assert abs(scale.default_value - 6.2) < .001
            scale.default_value = 12
            textured = photograph(folder / "material.png")
            assert abs(light.size - .4) < .001
            light.size = .2
            lit = photograph(folder / "light.png")
            for a, b in [(initial, textured), (textured, lit)]:
                changed = np.any(a != b, axis=2).sum()
                assert changed > 10
                print("Changed rendered pixels:", changed)
        source.unlink()

    obj, mod, key = tread()
    assert mod[key] == 1
    original = snapshot({obj.name})
    mod[key] = 1.6
    obj.update_tag()
    bpy.context.view_layer.update()
    edited = snapshot({obj.name})
    delta = compare(original, edited)[0]
    assert delta > .01
    destination = folder / "edited.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(destination))
    bpy.ops.wm.open_mainfile(filepath=str(destination))
    scale, light = sockets()
    obj, mod, key = tread()
    assert not bpy.data.libraries and scale.default_value == 12
    assert abs(light.size - .2) < .001 and abs(mod[key] - 1.6) < .001
    assert compare(edited, snapshot({obj.name}))[0] == 0
    print("Tread displacement:", delta)
    print("PASS", bpy.app.version_string, scale.default_value, light.size, mod[key])
