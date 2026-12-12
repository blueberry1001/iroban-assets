"""Render the same saved camera with three cabinet recipes. Never saves the scene."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from materials import MAIN, OCHRE, DUSK, GROUP


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    target = Path(args[0]).resolve()
    target.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.resolution_percentage = int(args[1]) if len(args) > 1 else 100
    node = bpy.data.materials[MAIN].node_tree.nodes[GROUP]
    for name, filename in [(MAIN, '01_jade'), (OCHRE, '02_yamabuki'), (DUSK, '03_twilight')]:
        if name != MAIN:
            preset = bpy.data.materials[name].node_tree.nodes[GROUP]
            for slot in node.inputs:
                value = preset.inputs[slot.name].default_value
                slot.default_value = value
        scene.render.filepath = str(target / (filename + '.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
