"""Inspect the saved receiver AFTER native mouse drop. This script never appends assets."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


CUE = "IROBAN • 光キュー 横切るスポット"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(scratch, out):
    state=json.loads((scratch/"telemetry.json").read_text())
    targets=state["world_targets"]
    cue_name=next((entry["active"] for entry in state["history"] if entry["label"]=="cue-drop"),CUE)
    cue=bpy.context.scene.objects[cue_name]
    scene=bpy.context.scene
    result={"bpy":bpy.app.version_string,"receiver_sha256":sha(Path(bpy.data.filepath)),
            "actual_dropped_asset":cue_name,"target_xy":targets["cue"][:2],"cue_placement_world":list(cue.matrix_world.translation),
            "cue_base_rotation_degrees":[math.degrees(x) for x in cue.rotation_euler],"light_frames":{}}
    for frame in (1,25,49):
        scene.frame_set(frame)
        lights=[inst.matrix_world.copy() for inst in bpy.context.evaluated_depsgraph_get().object_instances
                if inst.object.type=='LIGHT' and inst.object.data.type=='SPOT']
        assert len(lights)==1,(len(lights),frame)
        matrix=lights[0]
        origin=matrix.translation
        direction=matrix.to_quaternion() @ Vector((0,0,-1))
        distance=-origin.z/direction.z if abs(direction.z)>1e-8 else None
        hit=origin+direction*distance if distance is not None else None
        result["light_frames"][frame]={"origin":list(origin),"direction":list(direction),
            "floor_xy":list(hit)[:2] if hit is not None else None,"throw_distance":distance}
    hits=[np.array(data["floor_xy"]) for data in result["light_frames"].values()]
    result["floor_travel_x"]=float(hits[-1][0]-hits[0][0])
    result["center_error_from_pointer"]=float(np.linalg.norm(hits[1]-targets["cue"][:2]))
    result["meaningful_sweep_after_gui_drop"]=bool(abs(result["floor_travel_x"])>3
        and result["center_error_from_pointer"]<.15 and result["light_frames"][25]["origin"][2]>1)
    for name in ("Receiver cube","IROBAN • 配置用 01 花形ノブ","IROBAN • 配置用 05 扇の集中線","IROBAN • 照明ハンドル 01 朝刷り"):
        obj=scene.objects.get(name)
        if obj:
            result.setdefault("other_dropped_objects",{})[name]=list(obj.matrix_world.translation)
    cube=scene.objects.get("Receiver cube")
    if cube and cube.data.materials:
        mat=cube.data.materials[0]
        node=next(n for n in mat.node_tree.nodes if n.type=="GROUP")
        result["ordinary_mesh_material"]={"name":mat.name,"paper_grain":node.inputs["紙目の強さ"].default_value}
    name="IROBAN • 配置用 01 花形ノブ"
    if name in scene.objects:
        obj=scene.objects[name]
        mod=obj.modifiers[0]
        sock=next(s.identifier for s in mod.node_group.interface.items_tree if s.name=="溝の数")
        result["edited_groove_count"]=mod[sock]
    library_files = list((scratch/"library").glob("*.blend"))
    if len(library_files)==1:
        result["library_sha256"]=sha(library_files[0])
    result["verification_method"]="Native Blender 4.3.2 Japanese Asset Browser, XTest press/move/release; saved receiver reopened headless."
    result["receiver_runtime_linked_ids"]=sorted(o.name for o in bpy.data.user_map() if o.library)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__=="__main__":
    run(*(Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:]))
