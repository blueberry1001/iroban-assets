"""Recreate material thumbnails using the shipped EEVEE shader on the QA sphere."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_kit import open_test_scene
from materials import DUSK, MAIN, OCHRE
from halftone import MATERIAL_NAME


def main():
    source = Path(bpy.data.filepath)
    args = sys.argv[sys.argv.index('--') + 1:]
    target = Path(args[0]).resolve()
    selected = args[1:]
    target.mkdir(parents=True, exist_ok=True)
    scene, _node = open_test_scene(source)
    obj = next(o for o in scene.objects if o.type == 'MESH')
    with bpy.data.libraries.load(str(source)) as (_, dest):
        dest.materials = [OCHRE, DUSK, MATERIAL_NAME]
    for name, slug in [(MAIN, 'jade'), (OCHRE, 'yamabuki'), (DUSK, 'twilight'),
                       (MATERIAL_NAME, 'halftone')]:
        if selected and slug not in selected:
            continue
        obj.data.materials[0] = bpy.data.materials[name]
        scene.render.filepath = str(target / (slug + '.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
