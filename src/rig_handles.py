"""Portable lighting handles: appending one Empty brings in its two lights."""
import bpy

from light_rigs import DAWN, DUSK


DAWN_HANDLE = 'IROBAN • 照明ハンドル 01 朝刷り'
DUSK_HANDLE = 'IROBAN • 照明ハンドル 02 夕刷り'
RIGS = ((DAWN_HANDLE, DAWN), (DUSK_HANDLE, DUSK))


def build_light_handles():
    """Create unlinked Object assets, preserving the active scene and selection."""
    rigs = [(name, bpy.data.collections[rig]) for name, rig in RIGS]
    for name, rig in rigs:
        if name in bpy.data.objects:
            raise ValueError(f'Lighting handle already exists: {name}')
        if len(rig.objects) != 2 or rig.children or any(ob.type != 'LIGHT' for ob in rig.objects):
            raise ValueError(f'Expected a two-light collection: {rig.name}')
    result = []
    for name, rig in rigs:
        handle = bpy.data.objects.new(name, None)
        handle.empty_display_type = 'ARROWS'
        handle.empty_display_size = .85
        handle.instance_type = 'COLLECTION'
        handle.instance_collection = rig
        handle.use_fake_user = True
        handle.asset_mark()
        handle.asset_data.description = (
            f'{rig.name}の2灯をまとめたエンプティ。Gで配置、R → Zで被写体を照らす方角を変更。'
            '原点付近の小物用。')
        handle.asset_data.tags.new('照明')
        result.append(handle)
    return tuple(result)
