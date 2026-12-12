"""Render the native viewport drops in saved receivers, using a common diagnostic camera.

blender -b --factory-startup -P compare_light.py -- V170-RECEIVER.blend FINAL-RECEIVER.blend OUTPUT.png
Only a temporary in-memory scene is edited, with the receiver floor and dropped
light left at their actual GUI positions.
"""
import json
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def render_row(path, cue_name, folder, label):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene=bpy.context.scene
    cue=scene.objects[cue_name]
    floor=scene.objects["Receiver floor"]
    for obj in scene.objects:
        if obj not in (cue,floor):
            obj.hide_render=True
    scene.world=bpy.data.worlds.new("QA black")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=0
    camera=bpy.data.cameras.new("Diagnostic")
    camera.type="ORTHO"
    camera.ortho_scale=14
    view=bpy.data.objects.new("Diagnostic",camera)
    scene.collection.objects.link(view)
    view.location=(-2.4,-2.0,12)
    scene.camera=view
    scene.render.engine="BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples=2
    scene.render.resolution_x,scene.render.resolution_y=280,156
    scene.render.resolution_percentage=100
    scene.render.threads_mode,scene.render.threads="FIXED",2
    scene.view_settings.view_transform="Standard"
    scene.render.dither_intensity=0
    scene.render.image_settings.color_mode="RGB"
    results=[]
    for f in (1,25,49):
        scene.frame_set(f)
        fn=folder/f"{label}-{f}.png"
        scene.render.filepath=str(fn)
        bpy.ops.render.render(write_still=True,scene=scene.name)
        with Image.open(fn) as im:
            rgb=im.convert("RGB").copy()
        gray=np.asarray(rgb.convert("L"))
        mask=gray>max(12,gray.max()*.5)
        y,x=np.nonzero(mask)
        results.append((rgb,{"bright_pixels":int(len(x)),"centroid_xy":[float(x.mean()),float(y.mean())] if len(x) else None}))
    return results


def run(before,after,out):
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        a=render_row(before,"IROBAN • 光キュー 横切るスポット",Path(tmp),"baseline")
        b=render_row(after,"IROBAN • 照射ターゲット 横切るスポット",Path(tmp),"final")
        positions=[row[1]["centroid_xy"][0] for row in b]
        assert positions[0]+35<positions[1]<positions[2]-35
        assert max(row[1]["bright_pixels"] for row in a) < 20
        board=Image.new("RGB",(888,418),(241,238,226))
        draw=ImageDraw.Draw(board)
        font=ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",16)
        for i,(items,caption) in enumerate(((a,"v1.7 ／ ライト本体を床へドロップ"),(b,"修正版 ／ 照射ターゲットを同じ床へドロップ"))):
            top=12+203*i
            draw.text((12,top),caption,font=font,fill=(30,39,45))
            for j,(image,_) in enumerate(items):
                x=12+292*j
                board.paste(image,(x,top+30))
                draw.text((x+6,top+33),f"F{(1,25,49)[j]}",font=font,fill=(230,230,220))
        board.save(out)
        out.with_suffix(".json").write_text(json.dumps({"frames":[1,25,49],"baseline":[r[1] for r in a],
            "release":[r[1] for r in b],"camera":"Fixed orthographic camera, same plane, other scene objects hidden in memory."},
            ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    run(*(Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:]))
