"""Verify embedded asset icons and two composable shader outputs on real pixels."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_kit import open_test_scene, render_pixels
from materials import MAIN
from asset_catalogs import catalogs, entries


def run(target):
    source = Path(bpy.data.filepath).resolve()
    thumbs = {}
    for pool in [bpy.data.materials, bpy.data.collections, bpy.data.node_groups]:
        for block in pool:
            if block.asset_data:
                assert block.preview is not None, block.name
                size = tuple(block.preview.image_size)
                assert min(size) >= 64, (block.name, size)
                thumbs[block.name] = size
    expected_ids = catalogs(Path(__file__).resolve().parents[1] / 'blender_assets.cats.txt')
    groups = {}
    for block, category in entries():
        assert block.asset_data.catalog_id == expected_ids[category], block.name
        groups[block.name] = category
    assert len(thumbs) == len(groups) and len(thumbs) >= 9
    scene, node = open_test_scene(source)
    material = bpy.data.materials[MAIN]
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    base = render_pixels(scene, target / '01-shader.png')
    interior = base[:, :, 3] > .99
    emission = nodes.new('ShaderNodeEmission')
    link(emission.outputs[0], output.inputs['Surface'])
    link(node.outputs['刷り色'], emission.inputs['Color'])
    color = render_pixels(scene, target / '02-color.png')
    delta = float(np.abs(base[interior] - color[interior]).max())
    assert delta < .012, f'Color socket differs from material: {delta}'
    link(node.outputs['明部マスク'], emission.inputs['Color'])
    mask = render_pixels(scene, target / '03-mask.png')[interior, :3]
    assert np.max(np.ptp(mask, axis=1)) < .003, 'Mask is tinted'
    assert np.mean(mask[:, 0] < .01) > .1
    assert np.mean(mask[:, 0] > .99) > .1
    initial = float(mask[:, 0].mean())
    node.inputs['影の広さ'].default_value = .72
    mask_wide = render_pixels(scene, target / '04-mask-wide-shadow.png')[interior, 0]
    assert float(mask_wide.mean()) < initial - .1
    return dict(result='PASS', blender=bpy.app.version_string,
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                asset_preview_dimensions=thumbs, asset_catalogs=groups, color_max_abs_delta=delta,
                mask_mean_default=initial, mask_mean_wide_shadow=float(mask_wide.mean()))


if __name__ == '__main__':
    target = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    target.mkdir(parents=True, exist_ok=True)
    report = run(target)
    (target / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(report)
