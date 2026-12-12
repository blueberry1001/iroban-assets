"""A three-second, seamless EEVEE light study using only Blender keyframes."""
from math import radians

import bpy


SCENE_NAME = "動く見本 ｜ 光の往復"
INSTANCE_NAME = "光の往復 ｜ 朝刷りの回転"


def add_motion_study(radio_scene, day_rig):
    """Share the studio and radio, then animate a local instance of the light rig."""
    if SCENE_NAME in bpy.data.scenes:
        raise ValueError(f"Scene already exists: {SCENE_NAME}")
    scene = bpy.data.scenes.new(SCENE_NAME)
    for collection in radio_scene.collection.children:
        if collection != day_rig:
            scene.collection.children.link(collection)
    scene.camera = radio_scene.camera
    scene.world = radio_scene.world

    turn = bpy.data.objects.new(INSTANCE_NAME, None)
    scene.collection.objects.link(turn)
    turn.empty_display_type = "CIRCLE"
    turn.empty_display_size = 1.05
    turn.instance_type = "COLLECTION"
    turn.instance_collection = day_rig
    # A full cycle takes 72 frame intervals. The final matching key is just
    # outside the inclusive playback range, so no frame is shown twice.
    for frame, degrees in ((1, 36.0), (37, -72.0), (73, 36.0)):
        turn.rotation_euler.z = radians(degrees)
        turn.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)
    action = turn.animation_data.action
    action.name = "朝刷り ｜ 3秒で光が往復"
    curve = action.fcurves.find("rotation_euler", index=2)
    for key in curve.keyframe_points:
        key.interpolation = "SINE"
        key.easing = "EASE_IN_OUT"
    curve.modifiers.new("CYCLES")

    scene.frame_start, scene.frame_end = 1, 72
    scene.render.fps = 24
    scene.render.fps_base = 1.0
    scene.frame_set(1)
    for frame, name in ((1, "明部 ｜ 手前から"), (37, "影 ｜ 左奥から"), (73, "次の周期")):
        scene.timeline_markers.new(name, frame=frame)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 16
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.resolution_x, scene.render.resolution_y = 960, 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.dither_intensity = 0
    scene.render.filepath = "//IROBAN-motion/light-"
    return scene
