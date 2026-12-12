"""Check the saved light animation and encode its 72 real EEVEE frames.

blender -b --factory-startup KIT.blend --python-exit-code 1 -P src/check_motion.py -- report.json preview.mp4
For compatibility checks on a later file, add the full-run reference JSON as the
third argument after the existing preview path. The video is only read in this mode.
Requires ffmpeg and ffprobe on PATH. The .blend is read-only throughout.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from light_rigs import DAWN
from motion_study import INSTANCE_NAME, SCENE_NAME


def inspect_motion(report):
    radio = bpy.context.scene
    motion = bpy.data.scenes[SCENE_NAME]
    rig = bpy.data.collections[DAWN]
    turn = motion.objects[INSTANCE_NAME]
    assert motion != radio and motion.camera == radio.camera and motion.world == radio.world
    assert set(motion.collection.children) == set(radio.collection.children) - {rig}
    assert turn.instance_type == "COLLECTION" and turn.instance_collection == rig
    assert set(motion.collection.objects) == {turn}
    assert radio.objects.get(turn.name) is None
    assert set(o for o in motion.objects if o.animation_data) == {turn}
    assert not any(o.animation_data or (o.data and o.data.animation_data) for o in rig.objects)
    assert (motion.frame_start, motion.frame_end, motion.render.fps, motion.render.fps_base) == (1, 72, 24, 1.0)
    report["shared_camera"] = motion.camera.name
    report["shared_collections"] = sorted(c.name for c in motion.collection.children)
    report["frame_range"] = [1, 72]
    report["fps"] = 24

    # Independent source-scene evaluation also catches unintended datablock animation.
    original = {}
    for frame in (1, 19, 37, 72, 73):
        radio.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        for obj in radio.objects:
            matrix = np.array(obj.evaluated_get(graph).matrix_world)
            if frame == 1:
                original[obj.name] = matrix
            else:
                assert np.allclose(matrix, original[obj.name], atol=1e-7, rtol=0), obj.name
    report["static_radio_objects"] = len(original)
    bpy.context.window.scene = motion
    transforms = {}
    poses = {}
    for frame in range(1, 75):
        motion.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        transforms[frame] = np.array(turn.evaluated_get(graph).matrix_world)
        poses[frame] = float(math.degrees(turn.evaluated_get(graph).rotation_euler.z))
    assert np.allclose(transforms[1], transforms[73], atol=1e-6)
    assert np.allclose(transforms[2], transforms[74], atol=1e-6)
    assert max(poses.values()) - min(poses.values()) > 75
    assert abs(poses[72] - poses[73]) < 1 and abs(poses[1] - poses[2]) < 1
    expected = {frame: 36 - 108 * math.sin(math.pi * (frame - 1) / 72) ** 2 for frame in poses}
    max_error = max(abs(poses[frame] - expected[frame]) for frame in poses)
    assert max_error < .0001, max_error
    report["full_action_max_error_degrees"] = max_error
    report["key_poses_degrees"] = {frame: poses[frame] for frame in (1, 2, 19, 37, 72, 73, 74)}
    report["seam_matrix_max_delta"] = float(np.abs(transforms[1] - transforms[73]).max())
    return motion


def check_scene_append(source, report):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.wm.append(directory=str(source / "Scene") + os.sep, filename=SCENE_NAME, link=False) == {"FINISHED"}
    motion = bpy.data.scenes[SCENE_NAME]
    turn = motion.objects[INSTANCE_NAME]
    # Blender retains weak references identifying the source of appended IDs.
    # Only actual linked datablocks create a runtime dependency on the library.
    assert motion.library is None and turn.instance_collection.library is None
    assert not any(data.library is not None for data in bpy.data.user_map())
    assert motion.camera and motion.world and turn.animation_data.action
    report["append_into_empty"] = {"scene": motion.name, "lights": len(turn.instance_collection.objects),
                                    "action": turn.animation_data.action.name, "local": True}


def pixels(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size[:]
        p = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(p)
        # Blender pixels are bottom-first; report crop in ordinary top-left coordinates.
        return np.flipud(p.reshape(height, width, 4)[:, :, :3]).copy()
    finally:
        bpy.data.images.remove(image)


CHECK_FRAMES = (1, 13, 25, 37, 72, 73)


def frame_hashes(frames):
    """Fingerprint the uncompressed RGB bytes so later builds can compare frames."""
    hashes = {}
    for frame in CHECK_FRAMES:
        rgb8 = np.rint(pixels(frames / f"light-{frame:04d}.png") * 255).astype(np.uint8)
        hashes[str(frame)] = hashlib.sha256(rgb8.tobytes()).hexdigest()
    return hashes


def image_checks(report, first, middle, following, last):
    a, b, c, end = (pixels(p) for p in (first, middle, following, last))
    assert np.array_equal(a, c), "The next cycle's first rendered image must equal frame 1."
    height, width = a.shape[:2]
    x0, x1 = int(.48 * width), int(.74 * width)
    y0, y1 = int(.325 * height), int(.375 * height)
    # A painted panel on the front of the radio, away from moving ground shadows.
    face_a, face_b = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
    linear_luminance = np.array([.2126, .7152, .0722])
    # Byte-backed PNG image.pixels returns normalized display-encoded samples.
    def luminance(rgb):
        linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        return linear @ linear_luminance

    start_y, middle_y = luminance(face_a), luminance(face_b)
    assert start_y.mean() - middle_y.mean() > .07, "Front did not visibly switch to shadow ink."
    delta = np.max(np.abs(a - b), axis=2)
    assert np.mean(delta > .01) > .12, "Too few pixels moved to distinguish the lighting."
    seam_mae = float(np.abs(end - a).mean())
    assert seam_mae < .012, seam_mae
    report["pixels"] = {
        "size": [width, height], "frame1_equals_frame73": True, "front_crop_xyxy": [x0, y0, x1, y1],
        "mean_linear_luminance_front_frame1": float(start_y.mean()),
        "mean_linear_luminance_front_frame37": float(middle_y.mean()),
        "changed_fraction_frame1_to_37_at_0.01": float((delta > .01).mean()),
        "rgb_mae_frame72_to_1": seam_mae,
    }


def encode_video(frame_dir, video):
    encode = [
        "ffmpeg", "-v", "error", "-nostdin", "-y", "-framerate", "24", "-start_number", "1",
        "-i", str(frame_dir / "light-%04d.png"), "-frames:v", "72", "-an", "-c:v", "libx264",
        "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-threads", "2",
        "-movflags", "+faststart", str(video),
    ]
    subprocess.run(encode, check=True)


def verify_video(video, report):
    fields = "codec_name,width,height,r_frame_rate,avg_frame_rate,duration,nb_read_frames,pix_fmt"
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
        "-show_entries", f"stream={fields}", "-of", "json", str(video),
    ], text=True)
    stream = json.loads(probe)["streams"][0]
    assert int(stream["nb_read_frames"]) == 72
    assert stream["avg_frame_rate"] == "24/1" and float(stream["duration"]) == 3.0
    assert (stream["codec_name"], stream["width"], stream["height"]) == ("h264", 512, 342)
    subprocess.run([
        "ffmpeg", "-v", "error", "-xerror", "-threads", "2", "-i", str(video),
        "-map", "0:v", "-f", "null", "-",
    ], check=True)
    report["encoded_video"] = {**stream, "file": video.name, "decoded": True,
                               "sha256": hashlib.sha256(video.read_bytes()).hexdigest()}


def run(report, video, reference_path=None):
    source = Path(bpy.data.filepath).resolve()
    report.update(blend_file=source.name, blender=bpy.app.version_string,
                  source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    inspect_motion(report)
    check_scene_append(source, report)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.data.scenes[SCENE_NAME]
    bpy.context.window.scene = scene
    scene.render.resolution_x, scene.render.resolution_y = 512, 342
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 2
    scene.render.use_persistent_data = True
    with tempfile.TemporaryDirectory(prefix="iroban-motion-", dir=video.parent) as working:
        frames = Path(working)
        scene.render.filepath = str(frames / "light-")
        if reference_path is None:
            # The first frame of the next cycle is an extra proof frame.
            scene.frame_end = 73
            bpy.ops.render.render(animation=True, scene=scene.name)
            assert len(list(frames.glob("light-*.png"))) == 73
            staged = frames / video.name
            encode_video(frames, staged)
            verify_video(staged, report)
            staged.replace(video)
        else:
            reference = json.loads(reference_path.read_text(encoding="utf-8"))
            assert reference["result"] == "PASS"
            for frame in CHECK_FRAMES:
                scene.frame_set(frame)
                scene.render.filepath = str(frames / f"light-{frame:04d}.png")
                bpy.ops.render.render(write_still=True, scene=scene.name)
            verify_video(video, report)
            assert report["encoded_video"]["sha256"] == reference["encoded_video"]["sha256"]
            report["reference_source_sha256"] = reference["source_sha256"]
            report["compared_frame_numbers"] = list(CHECK_FRAMES)
            for field in ("static_radio_objects", "shared_camera", "shared_collections",
                          "frame_range", "fps", "append_into_empty"):
                assert report[field] == reference[field], field
        image_checks(report, *(frames / f"light-{frame:04d}.png" for frame in (1,37,73,72)))
        report["frame_rgb8_sha256"] = frame_hashes(frames)
        if reference_path:
            assert report["frame_rgb8_sha256"] == reference["frame_rgb8_sha256"]
    assert report["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    report["result"] = "PASS"


if __name__ == "__main__":
    args = [Path(p).resolve() for p in sys.argv[sys.argv.index("--") + 1:]]
    if len(args) not in (2, 3):
        raise ValueError("Supply report.json preview.mp4 [reference-report.json]")
    output, video = args[:2]
    reference_path = args[2] if len(args) == 3 else None
    for directory in (output.parent, video.parent):
        directory.mkdir(parents=True, exist_ok=True)
    report = {"result": "FAIL"}
    try:
        run(report, video, reference_path)
    except Exception:
        report["error"] = traceback.format_exc()
        raise
    finally:
        log = json.dumps(report, ensure_ascii=False, indent=2)
        output.write_text(log + "\n", encoding="utf-8")
        print(log, flush=True)
