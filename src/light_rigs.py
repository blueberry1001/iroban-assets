"""Two studio lighting collections for EEVEE. Each collection contains only lights."""
from math import radians

import bpy
from mathutils import Vector


DAWN = "IROBAN • 光 01 朝刷り"
DUSK = "IROBAN • 光 02 夕刷り"


def mark_rig(collection, description):
    collection.use_fake_user = True
    collection.asset_mark()
    collection.asset_data.description = description
    collection.asset_data.tags.new("照明")


def build_light_rigs(scene):
    """Move the existing key/fill unchanged and build an unlinked second rig.

    Both rigs face a product centred near (0, 0, 1.3). The camera looks along
    +Y. Collection instances can be positioned and rotated around their origin.
    """
    if DAWN in bpy.data.collections or DUSK in bpy.data.collections:
        raise ValueError("Build the light rigs only once in a fresh kit.")
    day = bpy.data.collections.new(DAWN)
    scene.collection.children.link(day)
    for name in ("主光｜左上", "補助光｜右手前"):
        lamp = scene.objects[name]
        previous = tuple(lamp.users_collection)
        day.objects.link(lamp)
        for collection in previous:
            collection.objects.unlink(lamp)
    stage = bpy.data.collections.get("撮影｜カメラ・照明・背景")
    if stage:
        stage.name = "撮影｜カメラ・背景"
    mark_rig(day, "左前の太陽光と広い補助光。正面のインク色を明るく見せる、柔らかい商品撮影用。")

    dusk = bpy.data.collections.new(DUSK)
    mark_rig(dusk, "右後方から差す低い光。正面を影色に落とし、曲面や右端を拾います。")

    def lamp(name, kind, position, target, energy, color):
        data = bpy.data.lights.new(name, kind)
        obj = bpy.data.objects.new(name, data)
        dusk.objects.link(obj)
        obj.location = position
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
        data.energy = energy
        data.color = color
        return data

    sun = lamp("夕刷り｜右奥の斜光", 'SUN', (5.8, 2.8, 4.4), (0, 0, 1.1),
               3.5, (1.0, .88, .72))
    sun.angle = radians(6)
    sun.use_shadow_jitter = True
    fill = lamp("夕刷り｜手前の補助光", 'AREA', (-2.5, -4.0, 3.4), (0, 0, 1.15),
                75, (.77, .86, 1.0))
    fill.shape = 'DISK'
    fill.size = 4.0
    return day, dusk
