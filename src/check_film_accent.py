"""Test portable geometry, animation and source-free renders in Blender 4.3.
blender -b --factory-startup --python-exit-code 1 -P src/check_film_accent.py -- LIBRARY.blend QA_DIR PREVIEW.png THUMB.png
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from film_accent import GROUP_NAME, OBJECT_NAME


def append_id(source, section, name):
    result = bpy.ops.wm.append(filename=name, directory=str(source) + "/" + section + "/",
                               link=False, use_recursive=True, do_reuse_local_id=True)
    assert result == {"FINISHED"}


def settings(obj, values):
    mod = obj.modifiers[0]
    ids = {sk.name: sk.identifier for sk in mod.node_group.interface.items_tree}
    for key, value in values.items():
        mod[ids[key]] = value
    obj.update_tag()
    bpy.context.view_layer.update()
    return ids


def mesh_stats(obj):
    graph = bpy.context.evaluated_depsgraph_get()
    current = obj.evaluated_get(graph)
    mesh = current.to_mesh()
    try:
        bearings, starts, lengths = [], [], []
        for face in mesh.polygons:
            coords = [mesh.vertices[i].co.copy() for i in face.vertices]
            assert len(coords) == 6
            assert max(abs(p.z) for p in coords) < .00001
            inner, outer = min(coords, key=lambda p:p.length), max(coords, key=lambda p:p.length)
            assert face.area > 0 and face.normal.z > .99
            bearings.append(math.degrees(math.atan2(inner.y, inner.x)))
            starts.append(inner.length)
            lengths.append((outer - inner).length)
        return dict(faces=len(mesh.polygons), vertices=len(mesh.vertices),
                    bearings=sorted(bearings), starts=starts, lengths=lengths)
    finally:
        current.to_mesh_clear()


def test_geometry(obj):
    defaults = mesh_stats(obj)
    assert defaults["faces"] == 29 and defaults["vertices"] == 29*6
    angles = np.sort(np.mod(defaults["bearings"],360.0))
    gaps = np.diff(np.r_[angles, angles[0]+360.0])
    assert np.allclose(gaps, 360/29, atol=.002)
    settings(obj, {"本数":7,"扇の角度":100.0,"向き":10.0,"内半径":1.0,
                   "線の長さ":.8,"線の幅":.1,"抑揚":0.0,"開き":1.0})
    fan = mesh_stats(obj)
    assert fan["faces"] == 7 and np.allclose(fan["bearings"], np.linspace(-40,60,7), atol=.002)
    assert np.allclose(fan["starts"],1.0) and np.allclose(fan["lengths"],.8)
    settings(obj, {"開き":.25})
    quarter = mesh_stats(obj)
    assert np.allclose(quarter["starts"], .715) and np.allclose(quarter["lengths"], .2)
    settings(obj, {"本数":1,"向き":90.0,"開き":1.0})
    one = mesh_stats(obj)
    assert one["faces"]==1 and abs(one["bearings"][0]-90) < .002
    settings(obj, {"本数":160,"扇の角度":360.0,"抑揚":1.0})
    maximum = mesh_stats(obj)
    assert maximum["faces"] == 160 and max(maximum["lengths"]) > 2*min(maximum["lengths"])
    ids = settings(obj, {"本数":11,"開き":0.0})
    mod = obj.modifiers[0]
    prop = '["' + ids["開き"] + '"]'
    mod.keyframe_insert(data_path=prop, frame=1)
    settings(obj, {"開き":1.0})
    mod.keyframe_insert(data_path=prop, frame=9)
    scene = bpy.context.scene
    animation_counts = []
    for frame in (1,5,9):
        scene.frame_set(frame)
        data = mesh_stats(obj)
        animation_counts.append(data["faces"])
        if frame == 1:
            assert data["vertices"] == 0
    assert animation_counts == [0,11,11]
    mid = scene.frame_set(5)
    mid_length = max(mesh_stats(obj)["lengths"])
    scene.frame_set(9)
    final_length = max(mesh_stats(obj)["lengths"])
    assert 0 < mid_length < final_length
    obj.animation_data_clear()
    return dict(default_count=29,full_circle_distinct_angles=29,fan_count=fan["faces"],
                fan_min_max_degrees=[fan["bearings"][0],fan["bearings"][-1]],
                quarter_phase_length=quarter["lengths"][0],max_count=maximum["faces"],
                keyframed_counts=animation_counts,keyframed_lengths_mid_end=[mid_length,final_length])


def flat_ink(name, color):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    nodes.clear()
    ink=nodes.new("ShaderNodeEmission")
    ink.inputs["Color"].default_value=(*color,1)
    out=nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(ink.outputs[0],out.inputs[0])
    return mat


def face(name, points, material):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],[tuple(range(len(points)))])
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def rect(name, x1, y1, x2, y2, z, mat):
    return face(name, [(x1,y1,z),(x2,y1,z),(x2,y2,z),(x1,y2,z)], mat)


def text_label(words,x,y,material):
    txt=bpy.data.curves.new(words,"FONT")
    txt.body, txt.size, txt.space_character=words,.215,1.18
    txt.align_x,txt.align_y="CENTER","CENTER"
    ob=bpy.data.objects.new(words,txt)
    bpy.context.scene.collection.objects.link(ob)
    ob.location=(x,y,.035)
    txt.materials.append(material)


def render(scene, path, width, height):
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(str(path),check_existing=False)
    assert list(image.size)==[width,height]
    buf=np.empty(width*height*4,dtype=np.float32)
    image.pixels.foreach_get(buf)
    bpy.data.images.remove(image)
    return buf.reshape(height,width,4)[:,:,:3]


def graphic_scene(scene):
    scene.render.engine="BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples=5
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    camera=bpy.data.cameras.new("印刷面・正投影")
    camera.type="ORTHO"
    camera.ortho_scale=3.85
    ob=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(ob)
    ob.location=(0,0,6)
    scene.camera=ob
    paper=flat_ink("撮影紙",(.92,.815,.635))
    dark=flat_ink("濃い撮影紙",(.023,.054,.076))
    red=flat_ink("朱",(.90,.22,.075))
    rect("背景",-50,-50,50,50,-.15,paper)
    return paper,dark,red


def test_images(obj, qa, preview, thumbnail):
    scene=bpy.context.scene
    paper,dark,red=graphic_scene(scene)
    base={"本数":29,"扇の角度":360.0,"向き":90.0,"内半径":.86,"線の長さ":.88,
          "線の幅":.095,"抑揚":.68}
    settings(obj,{**base,"開き":1.0})
    full=render(scene,qa/"01-full.png",256,256)
    settings(obj,{"開き":.25})
    quarter=render(scene,qa/"02-opening.png",256,256)
    settings(obj,{"開き":0.0})
    empty=render(scene,qa/"03-hidden.png",256,256)
    settings(obj,{"開き":1.0,"本数":11,"扇の角度":120.0})
    sector=render(scene,qa/"04-fan.png",256,256)
    coverage=[float((a.mean(axis=2)<.28).mean()) for a in (full,quarter,empty,sector)]
    assert coverage[0]>.02 and 0<coverage[1]<coverage[0]*.55 and coverage[2]==0
    assert 0<coverage[3]<coverage[0] and np.abs(sector-full).mean()>.01
    settings(obj,{**base,"開き":1.0})
    render(scene,thumbnail,256,256)
    scene.camera.data.ortho_scale=9.55
    rect("濃色見本",1.59,-3,7,3,-.11,dark)
    states=[(-3.15,.25,360,29,"OPEN   0.25"),(0,1.,360,29,"OPEN   1.00"),
            (3.15,1.,120,11,"ARC   120 deg")]
    for i,(x,phase,arc,n,title) in enumerate(states):
        ob=obj if i==0 else obj.copy()
        if i:
            ob.data=obj.data.copy()
            scene.collection.objects.link(ob)
        ob.location=(x,0.13,0)
        values={**base,"開き":phase,"本数":n,"扇の角度":float(arc),"内半径":.70,"線の長さ":.68}
        if i==2:
            values["インク"]=paper
        settings(ob,values)
        circle=[(x+.43*math.cos(k*math.tau/96),.13+.43*math.sin(k*math.tau/96),.005)
                for k in range(96)]
        face("被写体｜信号灯",circle,red)
        # A simple white glint identifies the direction of the lens highlight.
        face("灯りの反射",[(x-.08,.43,.025),(x-.045,.33,.025),(x+.055,.30,.025),
                         (x-.045,.268,.025),(x-.08,.17,.025),(x-.11,.268,.025),
                         (x-.21,.30,.025),(x-.11,.33,.025)],paper)
        text_label(title,x,-1.48,paper if i==2 else dark)
    render(scene,preview,1200,480)
    return dict(dark_pixel_fractions_full_quarter_hidden_fan=coverage,
                render_dimensions=[1200,480],thumbnail_dimensions=[256,256])


def main():
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=4 or bpy.data.filepath or not bpy.app.background:
        raise ValueError("Start a fresh background Blender with library, QA dir, preview, thumb paths.")
    source,qa,preview,thumbnail=[Path(x).resolve() for x in args]
    qa.mkdir(parents=True,exist_ok=True)
    for path in (preview,thumbnail):
        path.parent.mkdir(parents=True,exist_ok=True)
    initial=hashlib.sha256(source.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix="iroban-accent-") as tmp:
        tmp=Path(tmp)
        lib=tmp/"source"/source.name
        lib.parent.mkdir()
        shutil.copyfile(source,lib)
        assert initial==hashlib.sha256(lib.read_bytes()).hexdigest()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        append_id(lib,"NodeTree",GROUP_NAME)
        grp=bpy.data.node_groups[GROUP_NAME]
        assert grp.asset_data and not bpy.data.objects
        sample=bpy.data.objects.new("単独グループ",bpy.data.meshes.new("空のメッシュ"))
        bpy.context.scene.collection.objects.link(sample)
        sample.modifiers.new("新規","NODES").node_group=grp
        bpy.context.view_layer.update()
        assert mesh_stats(sample)["faces"]==29
        bpy.ops.wm.read_factory_settings(use_empty=True)
        append_id(lib,"Object",OBJECT_NAME)
        obj=bpy.data.objects[OBJECT_NAME]
        if not obj.users_collection:
            bpy.context.scene.collection.objects.link(obj)
        assert obj.modifiers[0].node_group.name==GROUP_NAME
        source_socket=next(s for s in obj.modifiers[0].node_group.interface.items_tree if s.name=="インク")
        assert source_socket.default_value is not None
        check=test_geometry(obj)
        destination=tmp/"shot.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(destination))
        relocated=tmp/"relocated"/"accent-shot.blend"
        relocated.parent.mkdir()
        shutil.copyfile(destination,relocated)
        lib.unlink()
        destination.unlink()
        bpy.ops.wm.open_mainfile(filepath=str(relocated))
        assert not lib.exists() and not bpy.data.libraries
        rendered=test_images(bpy.data.objects[OBJECT_NAME],qa,preview,thumbnail)
    assert hashlib.sha256(source.read_bytes()).hexdigest()==initial
    result=dict(result="PASS",blender=bpy.app.version_string,source_sha256=initial,
                group_only_append=True,placed_object_append=True,reopen_without_source=True,
                geometry=check,images=rendered,preview_sha256=hashlib.sha256(preview.read_bytes()).hexdigest(),
                thumbnail_sha256=hashlib.sha256(thumbnail.read_bytes()).hexdigest())
    (qa/"verification.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("PASS",GROUP_NAME,qa)


if __name__=="__main__":
    main()
