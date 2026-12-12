"""Start a disposable receiver project in a foreground Blender with an isolated config.

The browser is filtered and the test scene instrumented through RNA. All drops
and the modifier edit are performed with real mouse/keyboard events on Xvfb.
"""
import json
import os
import sys
import time
import traceback
from pathlib import Path

import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Quaternion, Vector


folder, scratch = (Path(s).resolve() for s in sys.argv[sys.argv.index("--")+1:])
assert not bpy.app.background and not bpy.data.filepath and os.getenv("BLENDER_USER_CONFIG")
prefs = bpy.context.preferences
prefs.use_preferences_save = False
prefs.view.show_splash = False
prefs.view.language = "ja_JP"
prefs.view.use_translate_interface = True
prefs.view.ui_scale = 1.0
bpy.ops.preferences.asset_library_add(directory=str(folder))
library = next(lib for lib in prefs.filepaths.asset_libraries if Path(lib.path) == folder)
library.name = "IROBAN receiver"
library.import_method = "APPEND_REUSE"
for obj in tuple(bpy.context.scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
bpy.ops.mesh.primitive_plane_add(size=24)
bpy.context.object.name = "Receiver floor"
bpy.ops.mesh.primitive_cube_add(size=1.35, location=(-2.5,2.0,.675))
bpy.context.object.name = "Receiver cube"
bpy.context.object.select_set(False)
bpy.context.view_layer.objects.active = None
scene = bpy.context.scene
scene.name = "Receiver"
window = bpy.context.window
screen = window.screen
initial = next(area for area in screen.areas if area.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=initial):
    bpy.ops.screen.area_split(direction="VERTICAL", factor=.36)
left,right = sorted((a for a in screen.areas if a.type == "VIEW_3D"),key=lambda a:a.x)
left.type="FILE_BROWSER"
left.ui_type="ASSETS"
space=right.spaces.active
space.shading.type="SOLID"
space.shading.color_type="MATERIAL"
space.region_3d.view_rotation=Quaternion((1,0,0,0))
space.region_3d.view_perspective="ORTHO"
space.region_3d.view_distance=14.0
space.region_3d.view_location=(0,0,0)
space.show_region_ui=False
properties=next(area for area in screen.areas if area.type=="PROPERTIES")
properties.spaces.active.context='MODIFIER'
targets={"flower":(2.4,1.6,0), "fan":(-3.3,-2.4,0), "handle":(3.9,-2.4,0),
         "cue":(-2.4,-.3,0), "cube":(-2.5,2.0,1.35), "row":(1.3,-3.7,0)}
state={"seq":0, "filtered":[], "requested":"", "history":[], "configured":False}
deadline=time.monotonic()+900


def dump(name, value):
    tmp=scratch/(name+".tmp")
    tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    tmp.replace(scratch/name)


def capture():
    view = next(r for r in right.regions if r.type=="WINDOW")
    body = {}
    for name,xyz in targets.items():
        p=location_3d_to_region_2d(view,space.region_3d,Vector(xyz))
        body[name]=[round(view.x+p[0]),round(window.height-view.y-p[1])]
    current={}
    for o in scene.objects:
        d={"type":o.type,"location":list(o.matrix_world.translation),
           "rotation_euler":list(o.rotation_euler),"materials":[m.name if m else None for m in o.data.materials] if o.type=="MESH" else [],
           "instance":o.instance_collection.name if o.instance_collection else None}
        if o.type=="MESH" and o.modifiers:
            dg=bpy.context.evaluated_depsgraph_get()
            evaluated=o.evaluated_get(dg)
            mesh=evaluated.to_mesh()
            try:
                verts=[evaluated.matrix_world @ v.co for v in mesh.vertices]
                d["vertices"]=len(verts)
                d["evaluated_materials"]=[m.name if m else None for m in mesh.materials]
                if verts:
                    d["bounds"]=[[min(v[i] for v in verts) for i in range(3)],[max(v[i] for v in verts) for i in range(3)]]
            finally:
                evaluated.to_mesh_clear()
            for m in o.modifiers:
                if m.type=="NODES":
                    d["modifier_inputs"]={}
                    for s in m.node_group.interface.items_tree:
                        if s.item_type=="SOCKET" and s.in_out=="INPUT":
                            v=m.get(s.identifier)
                            d["modifier_inputs"][s.name]=v.name if isinstance(v,bpy.types.ID) else v
        current[o.name]=d
    return {"screen":[window.width,window.height], "screen_targets":body,"world_targets":targets,
            "areas":{a.type:[a.x,window.height-a.y-a.height,a.width,a.height] for a in (left,right,properties)},
            "objects":current,"active":bpy.context.view_layer.objects.active.name if bpy.context.view_layer.objects.active else None,
            "properties":properties.spaces.active.context,
            "scene": scene.name, "active_object_mode":bpy.context.mode,"blend":bpy.data.filepath}


def tick():
    try:
        if time.monotonic()>deadline:
            raise TimeoutError("Receiver GUI session expired")
        params=left.spaces.active.params
        if not params:
            return .3
        if not state["configured"]:
            params.asset_library_reference=library.name
            params.display_size=96
            left.spaces.active.show_region_ui=False
            left.spaces.active.show_region_tool_props=False
            state["configured"]=True
        req=scratch/"request.json"
        if req.is_file():
            msg=json.loads(req.read_text())
            if msg["seq"]>state["seq"]:
                action=msg["action"]
                if action=="filter":
                    params.filter_search=msg["name"]
                    left.tag_redraw()
                    state["requested"]=msg["name"]
                    state["filtered"]=[]
                    state["check_after"]=time.monotonic()+.7
                elif action=="overlays":
                    right.spaces.active.overlay.show_overlays=msg["enabled"]
                    right.tag_redraw()
                elif action=="props":
                    properties.spaces.active.context=msg["page"]
                elif action=="snapshot":
                    state["history"].append({"label":msg["label"],**capture()})
                elif action=="save":
                    bpy.ops.wm.save_as_mainfile(filepath=str(scratch/"receiver.blend"))
                elif action=="exit":
                    bpy.ops.wm.quit_blender()
                    return None
                state["seq"]=msg["seq"]
        if state.get("check_after") and time.monotonic()>state["check_after"]:
            region=next(r for r in left.regions if r.type=="WINDOW")
            with bpy.context.temp_override(window=window,area=left,region=region):
                bpy.ops.file.select_all(action="SELECT")
                state["filtered"]=[a.name for a in bpy.context.selected_assets]
                bpy.ops.file.select_all(action="DESELECT")
            if state["filtered"]:
                state["check_after"]=None
        dump("telemetry.json", {**state,**capture()})
    except Exception:
        dump("failure.json",{"error":traceback.format_exc()})
        return None
    return .5


bpy.app.timers.register(tick, first_interval=.7)
