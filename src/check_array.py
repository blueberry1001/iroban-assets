"""Use Blender -b KIT.blend -P src/check_array.py -- qa/array previews/08_variations.png"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_knob import frequency, radius_profile
from knob_array import NAME


def append_data(source, directory, name):
    assert bpy.ops.wm.append(directory=str(source / directory) + '/', filename=name, link=False) == {'FINISHED'}


def coordinates(host, count, spacing):
    host.update_tag()
    dg = bpy.context.evaluated_depsgraph_get()
    obj = host.evaluated_get(dg)
    mesh = obj.to_mesh()
    try:
        data = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get('co', data)
        data = data.reshape(-1, 3)
        polygon_count = len(mesh.polygons)
    finally:
        obj.to_mesh_clear()
    assert np.isfinite(data).all() and len(data)
    cells = np.rint(data[:, 0] / spacing).astype(int)
    assert np.array_equal(np.unique(cells), np.arange(count))
    parts = []
    for i in range(count):
        coords = data[cells == i].copy()
        coords[:, 0] -= i*spacing
        assert np.isclose(coords[:, 2].min(), 0) and np.isclose(coords[:, 2].max(), .82)
        assert abs(coords[:, 0]).max() < spacing/2
        parts.append(coords)
    return parts, polygon_count


def profiles(parts):
    rows = []
    for coords in parts:
        mid = radius_profile(coords, .5)
        low, high = (radius_profile(coords, h) for h in (.2, .8))
        rows.append(dict(lobes=frequency(mid), relative_depth=float(np.ptp(mid) / mid.max()),
                         lower_to_upper_radius=float(low.max() / high.max())))
    return rows


def inspect(host, modifier, ids):
    def evaluate(n, seed, variation, spacing=2.25, expected=None):
        for name, value in [('個数', n), ('シード', seed), ('形のばらつき', variation), ('間隔', spacing)]:
            modifier[ids[name]] = value
        return coordinates(host, n if expected is None else expected, spacing)

    first, faces = evaluate(5, 7, 1.)
    expanded, max_faces = evaluate(8, 7, 1.)
    for a, b in zip(first, expanded):
        np.testing.assert_array_equal(a, b)
    other, _ = evaluate(5, 19, 1.)
    assert all(np.abs(a-b).max() > .02 for a,b in zip(first, other))
    again, _ = evaluate(5, 7, 1.)
    for a,b in zip(first, again):
        np.testing.assert_array_equal(a, b)
    shifted, _ = evaluate(5, 7, 1., spacing=3.1)
    for a,b in zip(first, shifted):
        np.testing.assert_allclose(a, b, atol=2e-6)
    zero, _ = evaluate(5, 111, 0.)
    zero_again, _ = evaluate(5, 0, 0.)
    for a,b in zip(zero, zero_again):
        np.testing.assert_allclose(a, zero[0], atol=2e-6)
        np.testing.assert_array_equal(a, b)
    # Try linked/out-of-UI bounds through modifier ID properties.
    _, capped = evaluate(24, 7, 1., expected=8)
    assert capped == max_faces
    _, single = evaluate(0, 7, 1., expected=1)
    assert single == faces // 5 == max_faces // 8
    one = profiles(first)
    two = profiles(other)
    for rows in (one, two):
        assert len(set(r['lobes'] for r in rows)) >= 2
        assert np.ptp([r['relative_depth'] for r in rows]) > .05
        assert np.ptp([r['lower_to_upper_radius'] for r in rows]) > .05
    return dict(seed_7=one, seed_19=two, variation_zero=profiles(zero),
                prefix_preserved_exactly=True, same_seed_reproduced_exactly=True,
                same_shape_at_zero=True, unchanged_local_shape_when_spacing_changes=True,
                cap_count=8, vertices_per_knob=len(first[0]), polygons_per_knob=single,
                polygons_at_limit=max_faces)


def studio(scene):
    """An orthographic camera with a neutral paper backdrop for profile comparison."""
    bpy.ops.mesh.primitive_plane_add(size=200, location=(4.5,0,-.004))
    floor = bpy.data.materials.new('配列試写｜砂色')
    floor.use_nodes = True
    bsdf = floor.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (.65,.61,.51,1)
    bsdf.inputs['Roughness'].default_value = .96
    bsdf.inputs['Emission Color'].default_value = (.56,.49,.39,1)
    bsdf.inputs['Emission Strength'].default_value = .26
    bpy.context.object.data.materials.append(floor)

    def aim(obj, target):
        obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z', 'Y').to_euler()

    bpy.ops.object.light_add(type='SUN', location=(-2, 2, 6))
    key = bpy.context.object
    key.data.energy, key.data.angle, key.data.use_shadow_jitter = 3.0, .16, True
    aim(key, (4.5, 0, .2))
    bpy.ops.object.light_add(type='AREA', location=(5,-3,7))
    fill = bpy.context.object
    fill.data.energy, fill.data.shape, fill.data.size = 85, 'DISK', 7
    aim(fill, (4.5,0,.1))
    bpy.ops.object.camera_add(location=(4.5,-12,9.8))
    scene.camera = bpy.context.object
    scene.camera.data.type, scene.camera.data.ortho_scale = 'ORTHO', 11.3
    aim(scene.camera, (4.5,0,.38))
    world = bpy.data.worlds.new('配列｜環境')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.18,.21,.23,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = .4
    scene.view_settings.view_transform = 'Standard'
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 12
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 960, 200, 100


def make_proof(paths, target):
    from PIL import Image, ImageDraw, ImageFont
    canvas = Image.new('RGB', (1240, 818), '#F8F5EC')
    draw = ImageDraw.Draw(canvas)
    base = Path('/usr/share/fonts/opentype/noto')
    japanese = (base/'NotoSansCJK-Regular.ttc').is_file()
    def label(x, y, text, size, style='Sans', weight='Regular', fill='#1C3337', anchor='lt'):
        if japanese:
            font = ImageFont.truetype(str(base/f'Noto{style}CJK-{weight}.ttc'), size)
        else:
            try:
                font=ImageFont.truetype('DejaVuSans.ttf',size)
            except OSError:
                font=ImageFont.load_default()
        draw.text((x,y),text,font=font,fill=fill,anchor=anchor)
    label(35, 35, '色版   形の配列' if japanese else 'IROBAN   Shape variations', 48, 'Serif', 'Bold')
    label(1205, 53, 'IROBAN   /   GEOMETRY STUDIES', 19, weight='Bold', fill='#B64837', anchor='rt')
    draw.line((35, 109, 1205, 109), fill='#AEB7AE')
    conditions = [('同一形状', 'Same shape', '0', '7'),('配列 A', 'Series A', '1', '7'),('配列 B', 'Series B', '1', '19')]
    for i, (path, (jp,en,variation,seed)) in enumerate(zip(paths,conditions)):
        y = 127 + 221*i
        with Image.open(path) as im:
            assert im.size == (960,200)
            canvas.paste(im.convert('RGB'), (245,y))
        label(36,y+33,jp if japanese else en,30,weight='Bold')
        label(36,y+95,('ばらつき  ' if japanese else 'Variation  ')+variation,19)
        label(36,y+128,('シード  ' if japanese else 'Seed  ')+seed,19)
    target.parent.mkdir(exist_ok=True, parents=True)
    canvas.save(target)


def main():
    args = sys.argv[sys.argv.index('--')+1:]
    out, preview = (Path(arg).resolve() for arg in args)
    out.mkdir(parents=True, exist_ok=True)
    source = Path(bpy.data.filepath).resolve()
    assert bpy.context.scene.name.startswith('色版')
    assert bpy.data.node_groups[NAME].asset_data
    bpy.ops.wm.read_factory_settings(use_empty=True)
    append_data(source,'NodeTree',NAME)
    tree = bpy.data.node_groups[NAME]
    assert tree.library is None and {n.node_tree.name for n in tree.nodes if n.type=='GROUP'} == {'IROBAN • 成形ノブ'}
    assert not bpy.context.scene.objects
    bpy.ops.mesh.primitive_cube_add()
    host = bpy.context.object
    modifier = host.modifiers.new('ノブ配列','NODES')
    modifier.node_group = tree
    ids = {s.name: s.identifier for s in tree.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT'}
    report = inspect(host, modifier, ids)
    report.update(result='PASS', blender=bpy.app.version_string, source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  independently_appended=NAME, exposed_inputs=list(ids))
    # The geometry was checked before importing a material for the illustration.
    material = 'IROBAN • 01 翡翠'
    append_data(source, 'Material', material)
    modifier[ids['マテリアル']] = bpy.data.materials[material]
    modifier[ids['個数']], modifier[ids['間隔']] = 5, 2.25
    scene = bpy.context.scene
    studio(scene)
    paths = []
    for name, seed, variation in [('uniform',7,0.), ('seed-7',7,1.), ('seed-19',19,1.)]:
        modifier[ids['シード']], modifier[ids['形のばらつき']] = seed, variation
        host.update_tag()
        if not paths:
            evaluated = host.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            try:
                used_slots = {face.material_index for face in mesh.polygons}
                assert {mesh.materials[i].name for i in used_slots} == {material}
            finally:
                evaluated.to_mesh_clear()
            report['assigned_material'] = material
        path = out / f'{name}.png'
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    make_proof(paths, preview)
    (out/'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    print('ARRAY PASS', report['polygons_at_limit'], report['seed_7'], report['seed_19'])


if __name__ == '__main__':
    main()
