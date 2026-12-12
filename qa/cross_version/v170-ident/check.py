"""Run with the Linux official bpy module: python qa/cross_version/v170-ident/check.py"""
import hashlib
import importlib.metadata
import json
import math
import platform
import shutil
import tempfile
import traceback
from pathlib import Path

import bpy
import numpy as np


OUTPUT = Path(__file__).resolve().parent
SOURCE = OUTPUT.parents[2] / "examples" / "Signal-ID.blend"
CUE = "IROBAN • 光キュー 横切るスポット"
FAN = "IROBAN • 配置用 05 扇の集中線"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(report):
    with tempfile.TemporaryDirectory(prefix="iroban-ident-cross-") as folder:
        copy = Path(folder) / SOURCE.name
        shutil.copyfile(SOURCE, copy)
        assert list(copy.parent.iterdir()) == [copy] and sha(copy) == report["source_sha256"]
        assert bpy.ops.wm.open_mainfile(filepath=str(copy)) == {"FINISHED"}
        assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
        assert not any(data.library for data in bpy.data.user_map())
        scene = bpy.context.scene
        assert (scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base) == (1, 49, 24, 1)
        assert scene.camera and scene.name == "局名板 ｜ ON AIR" and scene.render.engine.startswith("BLENDER_EEVEE")
        cue, fan = scene.objects[CUE], scene.objects[FAN]
        assert cue.type == "LIGHT" and cue.data.type == "SPOT"
        strips = [strip for track in cue.animation_data.nla_tracks for strip in track.strips]
        assert len(strips) == 1 and strips[0].action and (strips[0].frame_start, strips[0].frame_end) == (1,49)
        assert fan.animation_data and fan.animation_data.action
        modifier = next(mod for mod in fan.modifiers if mod.type == "NODES")
        identifier = next(s.identifier for s in modifier.node_group.interface.items_tree if s.name == "開き")
        report.update(scene=scene.name, eevee=scene.render.engine, camera=scene.camera.name, fps=24,
                      range=[1,49], relocated_alone=True, external_paths=[], linked_datablocks=0,
                      light_action=strips[0].action.name, accent_action=fan.animation_data.action.name)
        states = report["evaluated_frames"] = {}
        for frame in (1, 25, 28, 37, 49):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            evaluated = fan.evaluated_get(graph)
            current = evaluated.modifiers[modifier.name]
            value = getattr(current.properties.inputs, identifier).value
            mesh = evaluated.to_mesh()
            try:
                states[frame] = {"opening":value, "faces":len(mesh.polygons),
                                 "spot_delta_degrees":math.degrees(cue.evaluated_get(graph).delta_rotation_euler.z)}
            finally:
                evaluated.to_mesh_clear()
        assert states[1]["opening"] == states[49]["opening"] == 0
        assert states[1]["faces"] == states[49]["faces"] == 0
        assert 0 < states[25]["opening"] < states[28]["opening"] < states[37]["opening"]
        assert np.isclose(states[28]["opening"], .38, atol=.001) and np.isclose(states[37]["opening"], 1)
        assert states[28]["faces"] > 0 and states[37]["faces"] > 0
        assert (states[1]["spot_delta_degrees"] > 65 and abs(states[25]["spot_delta_degrees"]) < .1
                and states[49]["spot_delta_degrees"] < -65)
        assert abs(states[28]["spot_delta_degrees"]) > 1
        scene.frame_set(28)
        scene.render.resolution_x, scene.render.resolution_y = 448, 252
        scene.render.resolution_percentage = 100
        scene.eevee.taa_render_samples = 4
        scene.render.threads_mode, scene.render.threads = "FIXED", 2
        preview = OUTPUT / "signal-f28.png"
        scene.render.filepath = str(preview)
        assert bpy.ops.render.render(write_still=True, scene=scene.name) == {"FINISHED"}
        image = bpy.data.images.load(str(preview), check_existing=False)
        try:
            assert tuple(image.size) == (448,252)
            pixels = np.empty(448*252*4, np.float32)
            image.pixels.foreach_get(pixels)
            rgb = pixels.reshape(-1,4)[:,:3]
            assert np.mean(np.std(rgb,axis=0)) > .05
            assert np.mean(np.all(np.abs(rgb-(1,0,1)) < .07, axis=1)) < .005
        finally:
            bpy.data.images.remove(image)
        assert sha(SOURCE) == report["source_sha256"]
        report.update(preview={"file":preview.name, "frame":28, "size":[448,252],"sha256":sha(preview)},
                      result="PASS")


if __name__ == "__main__":
    report = {"result":"FAIL", "runtime":bpy.app.version_string,"platform":platform.system(),
              "package":"bpy==" + importlib.metadata.version("bpy"), "source":SOURCE.name,
              "build_hash":bpy.app.build_hash.decode(),"source_sha256":sha(SOURCE)}
    try:
        verify(report)
    except Exception:
        report["error"] = traceback.format_exc()
        raise
    finally:
        message = json.dumps(report, ensure_ascii=False, indent=2)
        (OUTPUT / "report.json").write_text(message + "\n", encoding="utf-8")
        print(message, flush=True)
