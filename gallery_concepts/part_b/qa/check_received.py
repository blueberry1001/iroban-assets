"""Append every numbered Collection into a new receiver, save, remove its donor and reopen.

Optional -- ORIGINAL adds a comparison to the source files in the received ZIP.
Run with Blender 4.3.2, using --python-exit-code 1. The output JSON is placed
alongside this script. A real 480x380 render is also checked for each family.
"""
from array import array
import hashlib
import json
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from PIL import Image


PART = Path(__file__).resolve().parent.parent
STAGE = {"Preview camera", "Window", "Bounce", "Studio ground"}


def signature(scene, names, frames):
    """Physical shape, complete instance transforms, materials and native controls."""
    output = []
    for frame in frames:
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        pieces = []
        for inst in graph.object_instances:
            obj = inst.object
            if obj.name not in names and not (inst.is_instance and inst.parent.name in names):
                continue
            matrix = tuple(round(v, 5) for row in inst.matrix_world for v in row)
            shape = "-"
            if obj.type in ("MESH", "CURVE", "FONT", "SURFACE"):
                mesh = obj.to_mesh()
                try:
                    verts = np.empty(3 * len(mesh.vertices), dtype=np.float32)
                    mesh.vertices.foreach_get("co", verts)
                    assert np.isfinite(verts).all()
                    shape = (len(mesh.polygons),len(mesh.vertices),
                             hashlib.sha256(verts.round(5).tobytes()).hexdigest())
                finally:
                    obj.to_mesh_clear()
            parts = [m.name if m else "" for m in obj.data.materials] if hasattr(obj.data, "materials") else []
            pieces.append((obj.name, obj.type, str(matrix), str(shape), str(parts)))
        assert pieces and any(x[3] != "-" for x in pieces)
        output.append(hashlib.sha256(repr(sorted(pieces)).encode()).hexdigest())
    return output


def original_thumb(asset, png):
    size = tuple(asset.preview.image_size)
    data = array("i", [0]) * (size[0]*size[1])
    asset.preview.image_pixels.foreach_get(data)
    if sys.byteorder != "little":
        data.byteswap()
    embedded = Image.frombytes("RGBA", size, data.tobytes()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    with Image.open(png) as reference:
        assert reference.size == (480,380)
        original = reference.convert("RGB").resize(size, Image.Resampling.LANCZOS)
        error = np.abs(np.asarray(embedded.convert("RGB"),dtype=float) - np.asarray(original,dtype=float)).mean()
    assert min(size) >= 170 and error < 4, (size, error)
    return {"size":list(size),"mean_abs_rgb_8bit":round(float(error),5)}


def render_match(scene, reference, tmp):
    scene.render.filepath = str(tmp/"from-file.png")
    bpy.ops.render.render(write_still=True)
    with Image.open(scene.render.filepath) as out, Image.open(reference) as original:
        assert out.size == original.size == (480,380)
        error = np.abs(np.asarray(out.convert("RGB"),dtype=float) - np.asarray(original.convert("RGB"),dtype=float))
        assert error.mean() < 6, error.mean()
        return round(float(error.mean()),5)


def check(row, source):
    key = row["id"]
    output = PART/row["file"]
    image = PART/"previews"/f"{key}.png"
    n = int(key)
    frames = [1,16,49] if 67 <= n <= 82 else [1]
    if source:
        bpy.ops.wm.open_mainfile(filepath=str(source/"scenes"/f"{key}.blend"))
        expected_names = set(bpy.context.scene.objects.keys())-STAGE
        original_signature = signature(bpy.context.scene,expected_names,frames)
    bpy.ops.wm.open_mainfile(filepath=str(output))
    scene = bpy.context.scene
    asset = bpy.data.collections[row["asset"]]
    assert [b.name for b in bpy.data.user_map() if b.asset_data] == [asset.name]
    assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
    assert scene.camera.name == "Preview camera" and scene.frame_current == frames[1 if len(frames)>1 else 0]
    names = set(asset.objects.keys())
    assert names and set(scene.objects.keys()) == names|STAGE and not names&STAGE
    thumbnail = original_thumb(asset,image)
    initial_frame=scene.frame_current
    packed_signature = signature(scene,names,frames)
    if source:
        assert expected_names == names and original_signature == packed_signature
    if len(frames)>1:
        assert len(set(packed_signature)) > 1
    scene.frame_set(initial_frame)
    with TemporaryDirectory(prefix="iroban-study-receiver-") as td:
        tmp=Path(td)
        result = {"id":key,"subjects":len(names),"verified_frames":frames,
                  "mesh_and_transform_hashes":packed_signature,"custom_preview":thumbnail}
        if n in (52,67,95):
            result["rerender_vs_original_png_mean_abs_rgb_8bit"] = render_match(scene,image,tmp)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        receiver = bpy.context.scene
        sentinel = bpy.data.objects.new("Existing receiver anchor", None)
        receiver.collection.objects.link(sentinel)
        sentinel.location = (3,-4,2)
        copyfile(output,tmp/"donor.blend")
        assert bpy.ops.wm.append(directory=str(tmp/"donor.blend"/"Collection")+"/",
                                 filename=row["asset"],link=False,instance_collections=False)=={"FINISHED"}
        assert set(receiver.objects.keys())==names|{sentinel.name}
        assert signature(receiver,names,frames)==packed_signature
        save = tmp/"receiver.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(save))
        (tmp/"donor.blend").unlink()
        moved=tmp/"relocated"
        moved.mkdir()
        save.rename(moved/"receiver.blend")
        bpy.ops.wm.open_mainfile(filepath=str(moved/"receiver.blend"))
        assert not bpy.data.libraries and all(b.library is None for b in bpy.data.user_map())
        assert tuple(bpy.data.objects["Existing receiver anchor"].location)==(3,-4,2)
        assert signature(bpy.context.scene,names,frames)==packed_signature
    return result


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    source=Path(args[0]).resolve() if args else None
    rows=json.loads((PART/"entries.json").read_text())
    checked=[]
    for row in rows:
        checked.append(check(row,source))
        print("APPEND / REOPEN PASS",row["id"],flush=True)
    report={"result":"PASS","blender":bpy.app.version_string,"source_geometry_checked":bool(source),
            "removed_donor_before_reopen":True,"entries":checked}
    (PART/"qa"/"receiver-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
