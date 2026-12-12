"""Run in a foreground Blender 4.3.2 on a disposable virtual display.

blender --factory-startup --offline-mode -t 2 -P editor.py -- ASSETS.blend report.json
The two native clipboard operators are the operators bound to Ctrl+C and Ctrl+V
in Blender's node editor. The viewport selection operator uses actual screen hits.
"""
import hashlib
import json
from pathlib import Path
import sys
import traceback

import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Quaternion, Vector


source, report = (Path(arg).resolve() for arg in sys.argv[sys.argv.index("--")+1:])
result = {"version":bpy.app.version_string, "library_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
          "display":"isolated Xvfb, foreground Blender Japanese UI", "steps":[]}
assert result["library_sha256"] == "8480d8bcfd12cd343b6a950e912ef89aed405a67623d9ec0cb7ff3f001eb2058"
assert not bpy.app.background
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.language = "ja_JP"
window = bpy.context.window
stage = bpy.context.scene
receiver = bpy.data.objects["Cube"]
receiver.name = "Receiver"
receiver.location = (-3,0,0)
for obj in list(stage.objects):
    if obj != receiver:
        bpy.data.objects.remove(obj, do_unlink=True)
target = bpy.data.node_groups.new("Receiver deformation", "GeometryNodeTree")
for direction in ("INPUT","OUTPUT"):
    target.interface.new_socket(name="Geometry",in_out=direction,socket_type="NodeSocketGeometry")
a = target.nodes.new("NodeGroupInput")
b = target.nodes.new("NodeGroupOutput")
target.links.new(a.outputs[0], b.inputs[0])
mod = receiver.modifiers.new("Existing modifier","NODES")
mod.node_group = target
original = set(target.nodes)
area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
with bpy.context.temp_override(window=window, area=area):
    bpy.ops.screen.area_split(direction="VERTICAL",factor=.46)
view, editor = sorted((a for a in window.screen.areas if a.type=="VIEW_3D"),key=lambda a:a.x)
editor.type = "NODE_EDITOR"
editor.ui_type = "GeometryNodeTree"
space = editor.spaces.active
assert not space.pin
rv = view.spaces.active.region_3d
rv.view_rotation = Quaternion((1,0,0,0))
rv.view_perspective = "ORTHO"
rv.view_location = (0,0,0)
rv.view_distance = 14
leaf_name = "IROBAN • 配置用 06 葉のパッチ"
assert bpy.ops.wm.append(directory=str(source/"Object")+"/",filename=leaf_name,link=False)=={"FINISHED"}
leaf = bpy.data.objects[leaf_name]
leaf.location = (3,0,0)
donor = leaf.modifiers[0].node_group
bpy.context.view_layer.update()
result["steps"].append({"append_object_active_after_append":bpy.context.view_layer.objects.active.name})


def region(area):
    return next(r for r in area.regions if r.type=="WINDOW")


def click(obj, xyz):
    reg = region(view)
    uv = location_3d_to_region_2d(reg, rv, Vector(xyz))
    hit = (round(uv.x),round(uv.y))
    with bpy.context.temp_override(window=window,area=view,region=reg):
        op_result = bpy.ops.view3d.select(location=hit)
        result["steps"].append({"hit_operator":list(sorted(op_result)), "pixel":hit, "region_size":[reg.width,reg.height],"desired":obj.name})
        assert "FINISHED" in op_result, op_result
    selected = bpy.context.view_layer.objects.active
    assert selected == obj, (selected, obj, hit)
    result["steps"].append({"native_viewport_select":selected.name, "region_pixel":list(hit)})
    editor.tag_redraw()


def trace(label, expected):
    context = {"stage":label, "active_object":bpy.context.view_layer.objects.active.name,
               "editor_tree":space.edit_tree.name if space.edit_tree else None, "pinned":space.pin}
    result["steps"].append(context)
    assert space.edit_tree == expected, context


def exercise():
    yield
    click(leaf,(3,.35,0))
    yield
    trace("selected leaf",donor)
    selected = [n for n in donor.nodes if n.label in ("IDに固定した輪郭の値","ばらつき0で標準形")]
    assert len(selected)==2
    assert selected[0].parent == selected[1].parent
    result["source_frame_label"] = selected[0].parent.label
    for node in donor.nodes:
        node.select = node in selected
    with bpy.context.temp_override(window=window,area=editor,region=region(editor)):
        assert bpy.ops.node.clipboard_copy() == {"FINISHED"}
    donor_size = len(donor.nodes)
    click(receiver,(-3,0,0))
    yield
    trace("selected receiver before paste",target)
    with bpy.context.temp_override(window=window,area=editor,region=region(editor)):
        assert bpy.ops.node.clipboard_paste() == {"FINISHED"}
    pasted = set(target.nodes)-original
    assert len(pasted)==2 and len(donor.nodes)==donor_size
    links = [l for l in target.links if l.from_node in pasted and l.to_node in pasted]
    assert len(links)==1
    result["paste"] = {"node_labels":sorted(n.label for n in pasted),
                       "internal_edge":[links[0].from_node.label,links[0].to_node.label],
                       "source_node_count_unchanged":donor_size}
    # Test the frequent recovery case separately after verifying the normal route.
    click(leaf,(3,.35,0))
    yield
    trace("before pin",donor)
    space.pin = True
    editor.tag_redraw()
    yield
    click(receiver,(-3,0,0))
    yield
    trace("pinned donor after selecting receiver",donor)
    space.pin = False
    editor.tag_redraw()
    yield
    trace("unpin while receiver stays active",target)


routine = exercise()


def tick():
    try:
        next(routine)
        return .9
    except StopIteration:
        result["result"] = "PASS"
    except Exception:
        result["result"] = "FAIL"
        result["traceback"] = traceback.format_exc()
    report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False),flush=True)
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick,first_interval=2.)
