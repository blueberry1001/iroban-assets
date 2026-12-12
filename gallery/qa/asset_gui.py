"""Drag gallery assets from Blender's Asset Browser in an isolated Linux GUI.

Run: python asset_gui.py GALLERY REPORT.json /path/to/Xvfb [ID ...]
Uses the repository's 4.3.2 receiver GUI fixture and a private display/config.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import tempfile
import time


RUNNER = Path(__file__).resolve().parents[2] / "qa/receiver_gui/run_private.py"


def locate_card(screen, image, browser_rect):
    """Locate the sole matching thumbnail even if the catalog sidebar has moved."""
    import numpy as np
    from PIL import Image
    x, y, width, height = browser_rect
    # First filtered row, excluding the browser header and other editor areas.
    top = y + 24
    region = screen.convert("L").crop((x, top, x + width, min(top + 185, y + height)))
    small = region.resize((region.width // 4, region.height // 4), Image.Resampling.LANCZOS)
    target = np.asarray(small, dtype="f")
    template = image.convert("L")
    best = None
    for w in range(19, 32):
        h = round(w * template.height / template.width)
        reference = np.asarray(template.resize((w, h), Image.Resampling.LANCZOS), dtype="f")
        # The bottom-left of Blender's card may display the asset type badge.
        crop = reference[2:-3, 2:-2]
        ch, cw = crop.shape
        frames = np.lib.stride_tricks.sliding_window_view(target, (ch, cw))
        err = np.mean((frames - crop) ** 2, axis=(-1,-2))
        ey, ex = map(int, np.unravel_index(np.argmin(err), err.shape))
        actual = frames[ey, ex]
        correlation = float(np.corrcoef(actual.ravel(), crop.ravel())[0,1]) if actual.std() > .01 else 0
        match = (float(err[ey,ex]) ** .5, correlation, x+4*(ex-2+w//2), top+4*(ey-2+h//2))
        if correlation > .84 and (not best or match[0] < best[0]):
            best = match
    if best and best[0] < 26:
        return best[2], best[3]
    return None


def inspect_saved(input_path, output_path):
    import bpy
    from mathutils import Vector
    data = json.loads(input_path.read_text(encoding="utf8"))
    assert not bpy.data.libraries
    dg = bpy.context.evaluated_depsgraph_get()
    for row in data:
        obj = bpy.context.scene.objects[row["received_object"]]
        if row["kind"] == "Material":
            assert obj.active_material.name == row["asset"]
        elif row["kind"] == "Collection":
            assert obj.instance_type == "COLLECTION" and obj.instance_collection.name == row["asset"]
            included = list(obj.instance_collection.all_objects)
            lights = [o for o in included if o.type=="LIGHT" and o.data.energy>0]
            meshes = [o for o in included if o.type in {"MESH","CURVE","FONT","SURFACE","META"}]
            assert lights or meshes
            row["saved_collection"] = {"members":len(included),"enabled_lights":len(lights),"geometry_objects":len(meshes)}
        else:
            assert obj.type == "MESH" and obj.name == row["asset"] and not obj.hide_render
            ev = obj.evaluated_get(dg)
            assert len(ev.data.polygons) > 0
            bounds = [ev.matrix_world @ Vector(corner) for corner in ev.bound_box]
            row["saved_geometry_bounds"] = [[min(p[i] for p in bounds) for i in range(3)],
                                             [max(p[i] for p in bounds) for i in range(3)]]
        row["saved_world_location"] = list(obj.matrix_world.translation)
        if row["kind"] != "Material":
            err = math.dist(row["saved_world_location"][:2], row["drop_target_world"][:2])
            assert err < .18, (row["id"],err,row["saved_world_location"],row["drop_target_world"])
    output_path.write_text(json.dumps(data,ensure_ascii=False), encoding="utf8")


def run(folder, output, xvfb, chosen):
    rows = json.loads((folder / "catalog.js").read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))
    with tempfile.TemporaryDirectory(prefix="iroban-gallery-drag-") as working:
        temp = Path(working)
        assets = temp / "assets"
        scratch = temp / "gui"
        assets.mkdir()
        fingerprints = {}
        for n in chosen:
            file = folder / rows[n-1]["file"]
            copied = Path(shutil.copy2(file, assets / file.name))
            fingerprints[n] = hashlib.sha256(copied.read_bytes()).hexdigest()
        cats = folder / "assets/blender_assets.cats.txt"
        if cats.exists():
            shutil.copy2(cats, assets / cats.name)
        logfile = temp / "gui.log"
        with logfile.open("w") as log:
            child = subprocess.Popen([sys.executable, str(RUNNER), str(xvfb), str(assets), str(scratch)],
                                     stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            def state():
                return json.loads((scratch / "telemetry.json").read_text(encoding="utf8"))

            def wait(test, timeout=65):
                end = time.monotonic() + timeout
                while time.monotonic() < end:
                    if (scratch / "failure.json").exists():
                        raise AssertionError((scratch / "failure.json").read_text())
                    if child.poll() is not None:
                        raise AssertionError(logfile.read_text()[-1600:])
                    if test():
                        return
                    time.sleep(.16)
                raise TimeoutError(logfile.read_text()[-1600:])

            def command(channel, **message):
                path = scratch / (channel + ".json")
                seq = json.loads(path.read_text())["seq"] + 1 if path.exists() else 1
                pending = path.with_suffix(".tmp")
                pending.write_text(json.dumps({"seq": seq, **message}, ensure_ascii=False))
                pending.replace(path)
                if channel == "input":
                    ack = scratch / "input-done"
                    wait(lambda: ack.is_file() and ack.read_text() == str(seq))
                elif message.get("action") != "exit":
                    wait(lambda: state()["seq"] == seq)

            def drop(r, destination):
                from PIL import Image
                command("request", action="filter", name=r["asset"])
                wait(lambda: state()["filtered"] == [r["asset"]])
                x, y = state()["screen_targets"][destination]
                def card():
                    command("input", events=[["screen","find-card.png"]])
                    with Image.open(scratch / "find-card.png") as screen, Image.open(folder/r["image"]) as shot:
                        return locate_card(screen,shot,state()["areas"]["FILE_BROWSER"])
                def applied():
                    objects = state()["objects"]
                    if r["kind"] == "Material":
                        return r["asset"] in objects["Receiver cube"]["materials"]
                    if r["kind"] == "Collection":
                        return any(obj["instance"] == r["asset"] for obj in objects.values())
                    return r["asset"] in objects and objects[r["asset"]]["type"] == "MESH"
                for attempt in range(2):
                    source = None
                    for _ in range(10):
                        source = card()
                        if source:
                            break
                        time.sleep(.8)
                    assert source, ("Could not locate the rendered thumbnail",r["id"])
                    sx,sy = source
                    command("input", events=[["click",sx,sy], ["wait",.45],
                                             ["drag",sx,sy,x,y], ["wait",1.3]])
                    try:
                        wait(applied, 12)
                        break
                    except TimeoutError:
                        if attempt:
                            command("input", events=[["screen","after-drop.png"]])
                            shutil.copy2(scratch/"after-drop.png", output.with_suffix(".failure.png"))
                            raise
                objects = state()["objects"]
                if r["kind"] == "Collection":
                    placed = next(name for name, obj in objects.items() if obj["instance"] == r["asset"])
                else:
                    placed = "Receiver cube" if r["kind"] == "Material" else r["asset"]
                return {"id":r["id"], "kind":r["kind"], "asset":r["asset"],
                        "file_sha256":fingerprints[int(r["id"])], "filtered":[r["asset"]],
                        "drop_target_px":[x,y], "drop_target_world":state()["world_targets"][destination],
                        "received_object":placed, "result":objects[placed]}

            try:
                wait(lambda: (scratch/"telemetry.json").is_file(), 180)
                assert 1 <= len(chosen) <= 4
                floor_slots = iter(("handle", "flower", "row", "cue"))
                result = [drop(rows[n-1], "cube" if rows[n-1]["kind"]=="Material" else next(floor_slots))
                          for n in chosen]
                command("request", action="save")
                wait(lambda: (scratch/"receiver.blend").is_file())
                command("request", action="exit")
                assert child.wait(timeout=35) == 0
            finally:
                if child.poll() is None:
                    # Allow the runner to close its private display and app normally.
                    if (scratch/"telemetry.json").is_file():
                        command("request", action="exit")
                    try:
                        child.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGTERM)
                        child.wait(timeout=10)
        selected = temp / "selected.json"
        checked = temp / "saved.json"
        selected.write_text(json.dumps(result,ensure_ascii=False),encoding="utf8")
        # Removing only the temp source copies makes the saved UI import stand alone.
        shutil.rmtree(scratch / "library")
        shutil.rmtree(assets)
        subprocess.run(["blender","-b","--factory-startup","-t","1",str(scratch/"receiver.blend"),
                        "--python-exit-code","1","-P",str(Path(__file__).resolve()),"--","--inspect",
                        str(selected),str(checked)],check=True,capture_output=True,text=True)
        result = json.loads(checked.read_text(encoding="utf8"))
    output.write_text(json.dumps({"status":"PASS","runtime":"Blender 4.3.2 Linux","display":"isolated Xvfb, Japanese UI",
                                  "method":"Native mouse press, drag and release from filtered Asset Browser (Append Reuse).",
                                  "drops":result}, ensure_ascii=False, indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    if "--inspect" in sys.argv:
        inspect_saved(*(Path(p) for p in sys.argv[sys.argv.index("--inspect")+1:]))
    else:
        paths = [Path(arg).resolve() for arg in sys.argv[1:4]]
        run(*paths, [int(i) for i in sys.argv[4:]] or [1,26,51,76])
