"""Validate source scenes and place every collection in a new, movable user project.

blender -b --factory-startup -t 1 --python-exit-code 1 -P qa/check.py -- results.json
Optional numbers after results.json select a subset. Official bpy: python qa/check.py -- results.json
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import shutil
import tempfile

import bpy
from mathutils import Vector


PART = Path(__file__).resolve().parents[1]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def asset_signature(coll):
    return sorted((o.name,o.type,tuple(tuple(v for v in row) for row in o.matrix_world),
                   len(o.data.polygons) if o.type=="MESH" else o.data.energy)
                  for o in coll.all_objects)


def validate(row, scratch):
    key, d = row["number"], row["detail"]
    src = PART / "assets" / (key+".blend")
    preview = PART / row["image"]
    assert digest(preview)==d["verification"]["png_sha256"]
    assert bpy.ops.wm.open_mainfile(filepath=str(src)) == {"FINISHED"}
    scene = bpy.context.scene
    assert scene.render.engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE")
    assert scene.view_settings.view_transform=="AgX"
    assert [scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage] == [480,360,100]
    assert not bpy.data.libraries
    cam=scene.camera
    assert (cam.location-Vector(d["camera"][0])).length < 1e-5
    assert abs(cam.data.lens-d["camera"][2])<1e-5
    look=Vector(d["camera"][1])-cam.location
    scheduled=look.to_track_quat("-Z","Y")
    assert abs(scheduled.dot(cam.rotation_euler.to_quaternion()))>0.999999, key
    assert abs(scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value - d["world_strength"]) < 1e-5
    expected_meshes=Counter((tuple(round(v,3) for v in Vector(pos)),mat)
                             for _,pos,_,_,mat,_ in d["geometry"])
    live_meshes=Counter((tuple(round(v,3) for v in ob.location),ob.data.materials[0].name)
                        for ob in scene.objects if ob.type=="MESH")
    assert expected_meshes==live_meshes,key
    expected_lights=Counter((kind,tuple(round(v,3) for v in Vector(pos)),round(float(w),2))
                             for kind,pos,_,w,*_ in d["lights"])
    real_lights=Counter((ob.data.type,tuple(round(v,3) for v in ob.location),round(ob.data.energy,2))
                         for ob in scene.objects if ob.type=="LIGHT")
    assert real_lights==expected_lights
    coll_name=key+" "+d["title"]
    marked=[c for c in bpy.data.collections if c.asset_data]
    assert len(marked)==1 and marked[0].name==coll_name
    coll=marked[0]
    assert len(coll.objects)>0 and min(coll.preview.image_size)>=128
    assert not any(o.type=="CAMERA" for o in coll.all_objects)
    if d["category"]=="照明":
        assert sum(o.type=="LIGHT" for o in coll.all_objects)==len(d["lights"])
    before=asset_signature(coll)
    imgsize=list(coll.preview.image_size)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    donor = scratch / ("source-" + key + ".blend")
    shutil.copyfile(src, donor)
    assert bpy.ops.wm.append(directory=str(donor/"Collection")+"/",filename=coll_name,
                             link=False,use_recursive=True,instance_collections=True)=={"FINISHED"}
    coll=bpy.data.collections[coll_name]
    placer=next(o for o in bpy.context.scene.objects if o.instance_type=="COLLECTION" and o.instance_collection==coll)
    placer.location=(2,-3,1)
    local=scratch/(key+".blend")
    assert bpy.ops.wm.save_as_mainfile(filepath=str(local),compress=True)=={"FINISHED"}
    moved=scratch/("moved-"+key+".blend")
    local.rename(moved)
    donor.unlink()
    assert bpy.ops.wm.open_mainfile(filepath=str(moved))=={"FINISHED"}
    coll=bpy.data.collections[coll_name]
    assert before==asset_signature(coll)
    # A weak Append-Reuse hint may retain the absent donor filename.
    # No actual datablock or file dependency may point to it.
    users = bpy.data.user_map()
    assert all(o.library is None for o in users)
    assert all(not users[lib] for lib in bpy.data.libraries)
    external = {Path(p).resolve() for p in bpy.utils.blend_paths(absolute=True,packed=True)}
    assert external <= {donor.resolve()}, external
    assert any(o.instance_collection==coll and tuple(o.location)==(2,-3,1) for o in bpy.context.scene.objects)
    return dict(id=key,title=d["title"],scene_meshes=sum(live_meshes.values()),scene_lights=sum(real_lights.values()),
                asset_objects=len(before),preview_size=imgsize,original_photo_sha256=digest(preview),
                blend_sha256=digest(src),append_move_reopen="PASS")


def main():
    cli=sys.argv[sys.argv.index("--")+1:]
    output=Path(cli[0]).resolve()
    keys=set(cli[1:])
    catalog=json.loads((PART/"metadata/eevee-001-050.json").read_text())["items"]
    rows=[r for r in catalog if not keys or r["number"] in keys]
    with tempfile.TemporaryDirectory() as tmp:
        checked=[]
        for row in rows:
            checked.append(validate(row,Path(tmp)))
            print("CHECKED",row["number"],flush=True)
    output.write_text(json.dumps(dict(result="PASS",version=bpy.app.version_string,checked=checked),ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    main()
