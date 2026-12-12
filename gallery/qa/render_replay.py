"""Reopen the distributed studio, simulate F12, compare its actual pixels with the card.

blender -b --factory-startup -t 2 --python-exit-code 1 -P gallery/qa/render_replay.py -- gallery /tmp/measure.json 001 026 051 076
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from PIL import Image


def run(root, numbers):
    records = []
    with tempfile.TemporaryDirectory() as folder:
        for n in numbers:
            name=f"{n:03}"
            source=root/"assets"/(name+".blend")
            image=root/"images"/(name+".webp")
            bpy.ops.wm.open_mainfile(filepath=str(source))
            scene=bpy.context.scene
            assert scene.camera and scene.render.engine=="CYCLES"
            assert scene.cycles.samples==24
            out=Path(folder)/(name+".png")
            scene.render.filepath=str(out)
            bpy.ops.render.render(write_still=True)
            with Image.open(out) as fresh, Image.open(image) as saved:
                assert fresh.size==saved.size==(560,448)
                a=np.asarray(fresh.convert("RGB")).astype(np.int16)
                b=np.asarray(saved.convert("RGB")).astype(np.int16)
            mae=float(np.abs(a-b).mean())
            assert mae<6.0,(name,mae)
            records.append(dict(id=name,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                card_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),mean_abs_error_8bit=round(mae,4)))
    return {"result":"PASS","runtime":bpy.app.version_string,"samples":24,"size":[560,448],
            "method":"Open each shipping file. Render with its saved camera, seed, engine and resolution. Compare all RGB pixels against its WebP card before thumbnail scaling.", "cases":records}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gallery",type=Path)
    p.add_argument("report",type=Path)
    p.add_argument("numbers",nargs="+",type=int)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    args.report.write_text(json.dumps(run(args.gallery.resolve(),args.numbers),indent=2)+"\n")
