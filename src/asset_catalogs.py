"""Map IROBAN's marked datablocks to the Blender catalog file beside the .blend."""
from pathlib import Path
from uuid import UUID

import bpy


def catalogs(path):
    result = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line and not line.startswith(('#', 'VERSION')):
            uid, breadcrumb, label = line.split(':', 2)
            if breadcrumb != f'色版/{label}':
                raise ValueError(f'Unexpected catalog path: {breadcrumb}')
            result[label] = str(UUID(uid))
    return result


def entries():
    for block in bpy.data.materials:
        if block.asset_data:
            yield block, 'マテリアル'
    for block in bpy.data.collections:
        if block.asset_data:
            yield block, '照明'
    for block in bpy.data.node_groups:
        if block.asset_data:
            yield block, '形状' if block.bl_idname == 'GeometryNodeTree' else 'シェーダー'


def assign_catalogs(path):
    ids = catalogs(path)
    for block, label in entries():
        block.asset_data.catalog_id = ids[label]
