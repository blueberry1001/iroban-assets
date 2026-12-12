"""Check lighting collection assets by appending and rendering in Blender 4.3.

blender -b KIT.blend --python-exit-code 1 -P src/check_lights.py -- qa/lighting
With Pillow installed, a second positional argument also writes a labelled PNG.
"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from light_rigs import DAWN, DUSK


def collection_info(col):
    assert col.asset_data is not None
    assert len(col.children) == 0 and len(col.objects) == 2
    assert all(obj.type == 'LIGHT' for obj in col.objects)
    assert set(obj.data.type for obj in col.objects) == {'SUN', 'AREA'}
    return {obj.name: {'type': obj.data.type, 'energy': obj.data.energy,
                       'position': list(obj.location), 'euler': list(obj.rotation_euler)}
            for obj in col.objects}


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        w, h = image.size
        pixels = np.empty(w*h*4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        return pixels.reshape(h, w, 4)[:, :, :3]
    finally:
        bpy.data.images.remove(image)


def check_appended(source, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    directory = str(source) + "/Collection/"
    assert bpy.ops.wm.append(directory=directory, filename=name, link=False) == {'FINISHED'}
    col = bpy.data.collections[name]
    assert col.library is None
    assert {obj.name for obj in bpy.context.scene.objects} == {obj.name for obj in col.objects}
    collection_info(col)
    return len(col.objects)


def make_sheet(paths, target):
    from PIL import Image, ImageDraw, ImageFont
    sheet = Image.new("RGB", (1536, 727), "#F8F5EC")
    draw = ImageDraw.Draw(sheet)
    jp = Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    fonts = {
        "sans": jp, "bold": jp.with_name("NotoSansCJK-Bold.ttc"),
        "serif": jp.with_name("NotoSerifCJK-Bold.ttc")}
    japanese = all(path.is_file() for path in fonts.values())

    def label(x, y, txt, size, style='sans', ink='#1C3337', anchor='lt'):
        if japanese:
            font = ImageFont.truetype(str(fonts[style]), size)
        else:
            try:
                font = ImageFont.truetype("DejaVuSans.ttf", size)
            except OSError:
                font = ImageFont.load_default()
        draw.text((x, y), txt, font=font, fill=ink, anchor=anchor)

    draw.line((36, 99, 1500, 99), fill='#B6BBB0')
    label(36, 28, '色版   光の見本帳' if japanese else 'IROBAN    Light studies', 49, 'serif')
    label(1500, 54, 'IROBAN   /   EEVEE LIGHT STUDIES', 20, 'bold', '#B64837', 'rt')
    captions = [('01    朝刷り', '左前からの柔らかい光。正面のインク色を見せる。'),
                ('02    夕刷り', '右奥からの低い斜光。側面を拾い、正面を影色へ。')]
    if not japanese:
        captions = [('01    Dawn', 'Soft key from the left-front.'),
                    ('02    Dusk', 'Low key from the right-rear.')]
    for i, path in enumerate(paths):
        x = 36 + 744*i
        with Image.open(path) as src:
            assert src.size == (720, 480)
            sheet.paste(src.convert("RGB"), (x, 118))
        label(x, 618, captions[i][0], 31, 'bold')
        label(x, 666, captions[i][1], 21, ink='#53605B')
    target.parent.mkdir(exist_ok=True, parents=True)
    sheet.save(target)


def main():
    source = Path(bpy.data.filepath).resolve()
    args = sys.argv[sys.argv.index('--') + 1:]
    out = Path(args[0]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    dawn, dusk = (bpy.data.collections[name] for name in (DAWN, DUSK))
    assets = {col.name: collection_info(col) for col in (dawn, dusk)}
    assert dawn.name in scene.collection.children and dusk.name not in scene.collection.children
    assert all(dusk.name not in s.collection.children_recursive for s in bpy.data.scenes)
    assert {obj.name for obj in scene.objects if obj.type == 'LIGHT'} == {obj.name for obj in dawn.objects}
    assert scene.camera and scene.render.engine == 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 720, 480, 100
    scene.eevee.taa_render_samples = 12
    paths = [out / '01-dawn.png', out / '02-dusk.png']
    before = render(scene, paths[0])

    # Mirror the two UI actions: exclude the first layer collection, then
    # Shift+A > Collection Instance > dusk at the radio's origin.
    bpy.context.view_layer.layer_collection.children[dawn.name].exclude = True
    assert bpy.ops.object.collection_instance_add(collection=dusk.name, location=(0, 0, 0)) == {'FINISHED'}
    instance = bpy.context.active_object
    assert instance.instance_type == 'COLLECTION' and instance.instance_collection == dusk
    bpy.context.view_layer.update()
    active_lights = {item.object.name for item in bpy.context.evaluated_depsgraph_get().object_instances
                     if item.object.type == 'LIGHT'}
    assert active_lights == {obj.name for obj in dusk.objects}
    after = render(scene, paths[1])
    delta = np.abs(before-after)
    fraction = float((delta.max(axis=2) > .035).mean())
    assert fraction > .20, f"Too little visible difference ({fraction:.3f})"
    # Centre-front cabinet just above tuning glass, normalized camera-space patch.
    # Arrays use Blender's bottom-up origin.
    front = (slice(300, 322), slice(355, 381))
    before_rgb = before[front].mean(axis=(0, 1)).tolist()
    after_rgb = after[front].mean(axis=(0, 1)).tolist()
    assert np.mean(before_rgb) > np.mean(after_rgb) + .025, "Expected darker front under the dusk rig"
    cam_name, world_name = scene.camera.name, scene.world.name
    appends = {name: check_appended(source, name) for name in (DAWN, DUSK)}
    report = dict(result='PASS', blender=bpy.app.version_string, file=source.name,
                  source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  camera=cam_name, world=world_name, collection_assets=assets, independently_appended=appends,
                  dusk_rendered_as_instance=True, dusk_active_lights=sorted(active_lights),
                  width=720, height=480, samples=12, changed_fraction_at_0035=fraction,
                  mean_abs_delta_srgb=float(delta.mean()), front_patch_dawn_srgb=before_rgb,
                  front_patch_dusk_srgb=after_rgb, renders=[p.name for p in paths])
    (out / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    if len(args) > 1:
        make_sheet(paths, Path(args[1]).resolve())
    print('LIGHT RIGS PASS', f'{fraction:.1%}', appends)


if __name__ == '__main__':
    main()
