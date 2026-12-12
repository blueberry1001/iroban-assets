"""Run with the official bpy module: python qa/cross_version/v160-botanical/check.py"""
import hashlib
import importlib.metadata
import json
import platform
import re
import tempfile
import traceback
from pathlib import Path

import bpy
import numpy as np

OUTPUT = Path(__file__).resolve().parent
ROOT = OUTPUT.parents[2]
SOURCE = ROOT / "examples" / "Botanical.blend"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(report):
    with tempfile.TemporaryDirectory(prefix="iroban-botanical-check-") as folder:
        isolated = Path(folder) / SOURCE.name
        isolated.write_bytes(SOURCE.read_bytes())
        assert digest(isolated) == digest(SOURCE)
        assert bpy.ops.wm.open_mainfile(filepath=str(isolated)) == {"FINISHED"}
        scene = bpy.context.scene
        assert scene.name == "静物 ｜ レモン"
        assert scene.render.engine.startswith("BLENDER_EEVEE")
        assert not bpy.utils.blend_paths(packed=True) and not bpy.data.libraries
        assert all(not block.library for block in bpy.data.user_map())
        assert scene.camera and scene.camera.name in scene.objects and scene.camera.type == "CAMERA"
        assert sum(obj.type == "LIGHT" for obj in scene.objects) >= 1
        leaves = [obj.name for obj in scene.objects if re.fullmatch(r"葉 \d{2}", obj.name)]
        fruits = ["レモン・上", "レモン・左", "レモン・右"]
        assert len(leaves) == 20 and "落葉" in scene.objects
        geometry = {}
        graph = bpy.context.evaluated_depsgraph_get()
        for name in fruits + sorted(leaves) + ["落葉", "白釉・鉢"]:
            obj = scene.objects[name].evaluated_get(graph)
            mesh = obj.to_mesh()
            try:
                assert len(mesh.vertices) >= 6 and mesh.polygons and mesh.materials
                assert all(np.isfinite(obj.dimensions)) and min(obj.dimensions) > 0
                geometry[name] = {"vertices": len(mesh.vertices), "faces": len(mesh.polygons),
                                  "material": mesh.materials[0].name}
            finally:
                obj.to_mesh_clear()
        assert geometry["レモン・上"]["material"] == "IROBAN • 02 山吹"
        report.update(scene=scene.name, camera=scene.camera.name, engine=scene.render.engine,
                      saved_version=list(bpy.data.version), total_objects=len(scene.objects),
                      external_paths=[], linked_libraries=0, relocated_source=True,
                      fruits=3, attached_leaves=20, fallen_leaves=1, geometry=geometry)
        scene.render.resolution_x, scene.render.resolution_y = 392, 448
        scene.render.resolution_percentage = 100
        scene.eevee.taa_render_samples = 6
        scene.render.threads_mode = "FIXED"
        scene.render.threads = 2
        preview = OUTPUT / "botanical.png"
        scene.render.filepath = str(preview)
        assert bpy.ops.render.render(write_still=True, scene=scene.name) == {"FINISHED"}
        image = bpy.data.images.load(str(preview), check_existing=False)
        try:
            width, height = image.size[:]
            assert (width, height) == (392, 448)
            rgba = np.empty(width * height * 4, dtype=np.float32)
            image.pixels.foreach_get(rgba)
            rgb = rgba.reshape((-1, 4))[:, :3]
            assert np.mean(np.std(rgb, axis=0)) > .03
            assert np.mean(np.all(np.abs(rgb - (1, 0, 1)) < .08, axis=1)) < .005
        finally:
            bpy.data.images.remove(image)
        assert report["source_sha256"] == digest(SOURCE)
        report.update(preview=preview.name, size=[width, height], preview_sha256=digest(preview),
                      result="PASS")


if __name__ == "__main__":
    report = {"result": "FAIL", "runtime": bpy.app.version_string,
              "package": "bpy==" + importlib.metadata.version("bpy"), "platform": platform.system(),
              "module_background": bpy.app.background, "build_hash": bpy.app.build_hash.decode(),
              "source": SOURCE.name, "source_sha256": digest(SOURCE)}
    try:
        verify(report)
    except Exception:
        report["error"] = traceback.format_exc()
        raise
    finally:
        output = json.dumps(report, ensure_ascii=False, indent=2)
        (OUTPUT / "report.json").write_text(output + "\n", encoding="utf-8")
        print(output, flush=True)
