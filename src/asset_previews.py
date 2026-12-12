"""Embed real EEVEE thumbnails in Blender's asset browser."""
from pathlib import Path

import bpy

from materials import MAIN, OCHRE, DUSK, GROUP
from knob_nodes import GROUP_NAME
from knob_array import NAME as ARRAY
from halftone import GROUP_NAME as SCREEN, MATERIAL_NAME as SCREEN_MAT
from light_rigs import DAWN, DUSK as DUSK_RIG


def embed_previews():
    root = Path(__file__).resolve().parents[1] / 'assets'
    items = [(bpy.data.materials[MAIN], 'jade'), (bpy.data.materials[OCHRE], 'yamabuki'),
             (bpy.data.materials[DUSK], 'twilight'), (bpy.data.node_groups[GROUP], 'jade'),
             (bpy.data.node_groups[GROUP_NAME], 'knob'), (bpy.data.collections[DAWN], 'dawn'),
             (bpy.data.collections[DUSK_RIG], 'dusk'), (bpy.data.node_groups[SCREEN], 'halftone'),
             (bpy.data.materials[SCREEN_MAT], 'halftone'), (bpy.data.node_groups[ARRAY], 'array')]
    for asset, slug in items:
        path = root / (slug + '.png')
        if not path.is_file():
            raise FileNotFoundError(path)
        with bpy.context.temp_override(id=asset):
            result = bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))
        if result != {'FINISHED'} or min(asset.preview.image_size) < 1:
            raise RuntimeError(f'Could not embed the asset preview for {asset.name}')
