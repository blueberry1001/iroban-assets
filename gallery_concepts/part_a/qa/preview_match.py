"""Render representative saved scenes and compare RGB with their submitted photographs.

blender -b --factory-startup -t 2 --python-exit-code 1 -P qa/preview_match.py -- proof.json 001 037
"""
import json
from pathlib import Path
import tempfile
import sys
import bpy
import numpy as np
from PIL import Image

PART=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index("--")+1:]
results=[]
with tempfile.TemporaryDirectory() as tmp:
    for key in args[1:]:
        bpy.ops.wm.open_mainfile(filepath=str(PART/"assets"/(key+".blend")))
        scene=bpy.context.scene
        assert scene.render.engine == "BLENDER_EEVEE_NEXT"
        target=Path(tmp)/(key+".png")
        scene.render.filepath=str(target)
        assert bpy.ops.render.render(write_still=True)=={"FINISHED"}
        source=PART/"previews"/(key+".png")
        original=np.asarray(Image.open(source).convert("RGB"),dtype=np.int16)
        rendered=np.asarray(Image.open(target).convert("RGB"),dtype=np.int16)
        assert original.shape==rendered.shape==(360,480,3)
        diff=np.abs(original-rendered)
        corr=float(np.corrcoef(original.ravel(),rendered.ravel())[0,1])
        result={"id":key,"mae_8bit":float(diff.mean()),"p95_8bit":float(np.percentile(diff,95)),
                "max_8bit":int(diff.max()),"rgb_correlation":corr}
        print("REFERENCE",json.dumps(result),flush=True)
        assert corr>.97 and diff.mean()<7, result
        results.append(result)
Path(args[0]).resolve().write_text(json.dumps({"result":"PASS","runtime":bpy.app.version_string,
                    "sample_count":12,"render_size":[480,360],"casewise":results},indent=2)+"\n")
