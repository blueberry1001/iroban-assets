"""A source-independent, placeable spotlight with a native NLA sweep."""
from math import radians

import bpy
from mathutils import Vector


CUE = 'IROBAN • 光キュー 横切るスポット'
ACTION = '色版｜横切り光 49f'


def build_film_light():
    """Build an unlinked SPOT asset, leaving the scene's lights and selection untouched."""
    if CUE in bpy.data.objects:
        raise ValueError(f'Object already exists: {CUE}')
    lamp = bpy.data.lights.new('色版｜横切りスポット', 'SPOT')
    lamp.energy = 1500
    lamp.color = (1.0, .82, .60)
    lamp.spot_size = radians(17)
    lamp.spot_blend = .48
    lamp.shadow_soft_size = .18
    obj = bpy.data.objects.new(CUE, lamp)
    obj.location = (0, -5.2, 4.7)
    obj.rotation_euler = (-Vector(obj.location)).to_track_quat('-Z', 'Y').to_euler()
    for frame, degrees in ((1, 70), (49, -70)):
        obj.delta_rotation_euler.z = radians(degrees)
        obj.keyframe_insert(data_path='delta_rotation_euler', index=2, frame=frame)
    animation = obj.animation_data
    action = animation.action
    action.name = ACTION
    for key in action.fcurves[0].keyframe_points:
        key.interpolation = 'LINEAR'
    animation.action = None
    obj.delta_rotation_euler.z = 0
    track = animation.nla_tracks.new()
    track.name = '横切り光｜開始と速度'
    strip = track.strips.new('横切り光｜1～49f', 1, action)
    strip.extrapolation = 'HOLD'
    strip.blend_type = 'REPLACE'
    obj.use_fake_user = True
    obj.asset_mark()
    obj.asset_data.description = ('原点を狙った細いスポットが、1～49フレームで左から右へ横切ります。'
                                  'G/Rで配置、NLAストリップで開始・長さを調整できます。')
    obj.asset_data.tags.new('照明')
    obj.asset_data.tags.new('アニメーション')
    return obj


TARGET = 'IROBAN • 照射ターゲット 横切るスポット'
EDITABLE_RIG = 'IROBAN • 照射ターゲット 編集用リグ'


def build_cue_target(cue):
    """A drop target at the intended frame-25 hit point and a real-object append route."""
    if TARGET in bpy.data.objects or EDITABLE_RIG in bpy.data.collections:
        raise ValueError('The target asset already exists')
    if cue.type != 'LIGHT' or cue.data.type != 'SPOT' or not cue.animation_data:
        raise ValueError('Expected the animated IROBAN spotlight')
    rig = bpy.data.collections.new(EDITABLE_RIG)
    centre = bpy.data.objects.new('照射先｜位置と向き', None)
    centre.empty_display_type = 'ARROWS'
    centre.empty_display_size = .85
    rig.objects.link(centre)

    lamp = cue.copy()
    if lamp.asset_data:
        lamp.asset_clear()
    lamp.use_fake_user = False
    lamp.name = '照射先｜スポットとNLA'
    lamp.data = cue.data.copy()
    lamp.data.name = '照射先｜光学設定'
    lamp.parent = centre
    rig.objects.link(lamp)

    target = bpy.data.objects.new(TARGET, None)
    target.empty_display_type = 'ARROWS'
    target.empty_display_size = .85
    target.instance_type = 'COLLECTION'
    target.instance_collection = rig
    target.use_fake_user = True
    target.asset_mark()
    target.asset_data.description = (
        '照らす床面にドラッグ。25fでこの原点に光が当たります。'
        'ショットごとに時刻を編集するには「Collection」から編集用リグをアペンドします。')
    target.asset_data.tags.new('照明')
    target.asset_data.tags.new('アニメーション')
    return target
