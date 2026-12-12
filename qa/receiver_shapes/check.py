"""Test the customer ZIP in an existing lighting scene, including repeated append and linked duplicates.

blender -b --factory-startup --python-exit-code 1 -P check.py -- IROBAN-Assets-v1.7.0.zip QA_FOLDER
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import bpy
import numpy as np
from mathutils import Vector

KNOB="IROBAN • 配置用 01 花形ノブ"
LINES="IROBAN • 配置用 05 扇の集中線"
JADE="IROBAN • 01 翡翠"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rgb(value):
    out=[]
    for i in (0,2,4):
        s=int(value[i:i+2],16)/255
        out.append(s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4)
    return (*out,1)


def mat(name, hex_value, flat=False):
    color=rgb(hex_value)
    m=bpy.data.materials.new(name)
    m.diffuse_color=color
    m.use_nodes=True
    bsdf=m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value=color
    bsdf.inputs["Roughness"].default_value=.78
    if flat:
        ink=m.node_tree.nodes.new("ShaderNodeEmission")
        ink.inputs["Color"].default_value=color
        m.node_tree.links.new(ink.outputs[0],m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def box(name, at, size, surface, rounding=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at)
    o=bpy.context.object
    o.name=name
    o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(surface)
    if rounding:
        mod=o.modifiers.new("Receiver bevel","BEVEL")
        mod.width,mod.segments=rounding,4
    return o


def orient(o,point):
    o.rotation_euler=(Vector(point)-o.location).to_track_quat("-Z","Y").to_euler()


def existing_project():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="Receiver | two channel controller"
    scene["receiver_project_revision"]="RX-07"
    panel=box("RX | original enclosure",(0,0,-.13),(6.15,3.08,.26),
              mat("RX porcelain","C7CFBF"),.11)
    # Deliberate name collision with the packaged jade. This old lamp must remain pink.
    witness=box("RX | pre-existing indicator",(-2.62,-1.16,.019),(.32,.10,.038),
                mat(JADE,"E65A92",True),.014)
    box("RX | studio floor",(0,0,-.32),(100,100,.08),mat("RX background","7C887D"))
    camdata=bpy.data.cameras.new("RX camera")
    camdata.type="ORTHO"
    camdata.ortho_scale=7
    cam=bpy.data.objects.new("RX camera",camdata)
    scene.collection.objects.link(cam)
    cam.location=(0,-3.30,9.5)
    orient(cam,(0,0,.15))
    scene.camera=cam
    data=bpy.data.lights.new("RX sun","SUN")
    data.energy=2.4
    data.angle=math.radians(12)
    light=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(light)
    light.location=(-4,-3,6)
    orient(light,(0,0,0))
    world=bpy.data.worlds.new("RX world")
    scene.world=world
    world.color=(.15,.15,.15)
    scene.render.engine="BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples=8
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.resolution_x,scene.render.resolution_y=720,384
    scene.render.resolution_percentage=100
    scene.render.image_settings.color_mode="RGB"
    return panel,witness


def append_object(path, name):
    prior=set(bpy.data.objects)
    result=bpy.ops.wm.append(filename=name,directory=str(path)+"/Object/",
                             do_reuse_local_id=True,link=False,use_recursive=True)
    assert result=={"FINISHED"}
    new=set(bpy.data.objects)-prior
    assert len(new)<=1
    return next(iter(new),None)


def second_object(source, asset, left, label):
    other=append_object(source,asset)
    new_top_level=other is not None
    if other is None:
        # Use the standard linked-duplicate UI entry point if top-level append reuses the object.
        bpy.ops.object.select_all(action="DESELECT")
        left.select_set(True)
        bpy.context.view_layer.objects.active=left
        assert bpy.ops.object.duplicate(linked=True)=={"FINISHED"}
        other=bpy.context.active_object
    other.name=label
    assert left is not other
    return other,new_top_level


def set_values(obj, values):
    mod=obj.modifiers[0]
    ids={sk.name:sk.identifier for sk in mod.node_group.interface.items_tree}
    for name,value in values.items():
        mod[ids[name]]=value
    obj.update_tag()
    bpy.context.view_layer.update()


def geom(obj):
    dep=bpy.context.evaluated_depsgraph_get()
    live=obj.evaluated_get(dep)
    mesh=live.to_mesh()
    try:
        raw=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get("co",raw)
        digest=hashlib.sha256(np.round(raw,5).tobytes()).hexdigest()
        slots=set(int(p.material_index) for p in mesh.polygons)
        used=sorted(mesh.materials[i].name for i in slots if mesh.materials[i] is not None)
        return {"faces":len(mesh.polygons),"vertices":len(mesh.vertices),
                "local_mesh_sha256":digest,"evaluated_materials":used}
    finally:
        live.to_mesh_clear()


def render(scene, path):
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(str(path),check_existing=False)
    w,h=image.size
    buf=np.empty(w*h*4,dtype=np.float32)
    image.pixels.foreach_get(buf)
    bpy.data.images.remove(image)
    return buf.reshape(h,w,4)[:,:,:3]


def run(package, out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="receiver-shapes-") as temp:
        work=Path(temp)
        staging=work/"unzipped"
        with zipfile.ZipFile(package) as archive:
            member="IROBAN-Assets/IROBAN-Assets.blend"
            assert archive.testzip() is None and member in archive.namelist()
            library=Path(archive.extract(member,staging))
        library_hash=digest(library)
        panel,lamp=existing_project()
        old_mat=lamp.data.materials[0]
        old_objects={o.name for o in bpy.data.objects}
        base=work/"receiver-existing.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(base))
        bpy.ops.wm.open_mainfile(filepath=str(base))
        old_mat=bpy.data.materials[JADE]
        group_pair={}
        knobs=[]
        accents=[]
        for asset,names,items in [(KNOB,("RX | dial A","RX | dial B"),knobs),
                                  (LINES,("RX | rays A","RX | rays B"),accents)]:
            left=append_object(library,asset)
            assert left is not None
            left.name=names[0]
            right,appended_again=second_object(library,asset,left,names[1])
            shared_mesh=left.data==right.data
            shared_graph=left.modifiers[0].node_group==right.modifiers[0].node_group
            group_pair[asset]={"second_append_created_object":appended_again,
                               "shared_mesh":shared_mesh,"shared_group":shared_graph}
            assert shared_graph
            for i,obj in enumerate((left,right)):
                obj.location=((-1 if i==0 else 1)*1.50,.12,.04 if items is knobs else .012)
                items.append(obj)
        assert old_objects.issubset({o.name for o in bpy.context.scene.objects})
        assert bpy.data.objects["RX | pre-existing indicator"].data.materials[0]==old_mat
        old_outputs=old_mat.node_tree.nodes["Material Output"].inputs["Surface"].links
        assert old_outputs[0].from_node.bl_idname=="ShaderNodeEmission"
        for obj in knobs:
            set_values(obj,{"基準半径":.52,"高さ":.48,"溝の数":8,
                            "溝の深さ":.12,"裾の張り":.05})
        for obj in accents:
            set_values(obj,{"内半径":.78,"線の長さ":.45,"線の幅":.075,
                            "本数":25,"扇の角度":360.0,"向き":90.0,"開き":1.0})
        objects=knobs+accents
        first={o.name:geom(o) for o in objects}
        assert first[knobs[0].name]==first[knobs[1].name]
        assert first[accents[0].name]==first[accents[1].name]
        colors=first[knobs[0].name]["evaluated_materials"]
        assert len(colors)==1 and colors[0]!=JADE and JADE in colors[0]
        assert bpy.data.materials[colors[0]].node_tree.nodes.get("IROBAN • 二色刷り")
        print("EARLY",group_pair,"receiver collision kept",JADE,"asset material",colors,flush=True)
        scene=bpy.context.scene
        before=render(scene,out/"01-before.png")
        orange=mat("RX | amber enamel","EB7C39",True)
        violet=mat("RX | berry ink","9C315E",True)
        set_values(knobs[1],{"高さ":.73,"溝の数":5,"基準半径":.65,
                             "溝の深さ":.41,"裾の張り":.24,"マテリアル":orange})
        set_values(accents[1],{"本数":9,"扇の角度":125.0,"向き":88.0,
                               "内半径":.91,"線の長さ":.53,"線の幅":.13,"インク":violet})
        final={o.name:geom(o) for o in objects}
        assert final[knobs[0].name]==first[knobs[0].name]
        assert final[accents[0].name]==first[accents[0].name]
        assert final[knobs[1].name]["local_mesh_sha256"]!=first[knobs[1].name]["local_mesh_sha256"]
        assert final[accents[1].name]["faces"]==9 and final[accents[0].name]["faces"]==25
        assert final[knobs[1].name]["evaluated_materials"]==[orange.name]
        assert final[accents[1].name]["evaluated_materials"]==[violet.name]
        after=render(scene,out/"02-edited.png")
        # Compare disjoint left and right regions, leaving a central guard strip.
        left_diff=float(np.abs(after[:,:300]-before[:,:300]).mean())
        right_diff=float(np.abs(after[:,420:]-before[:,420:]).mean())
        assert left_diff<.003 and right_diff>.015
        amber=after[:,420:]
        orange_pixels=((amber[:,:,0]-amber[:,:,1]>.35)&(amber[:,:,1]-amber[:,:,2]>.08)).sum()
        assert orange_pixels>800
        saved=work/"working"/"receiver-modified.blend"
        saved.parent.mkdir()
        bpy.ops.wm.save_as_mainfile(filepath=str(saved))
        moved=work/"relocated"/"two-channel.blend"
        moved.parent.mkdir()
        shutil.copyfile(saved,moved)
        shutil.rmtree(staging)
        saved.unlink()
        base.unlink()
        assert not library.exists()
        bpy.ops.wm.open_mainfile(filepath=str(moved))
        scene=bpy.context.scene
        assert scene.name=="Receiver | two channel controller" and scene["receiver_project_revision"]=="RX-07"
        assert not bpy.data.libraries
        assert old_objects.issubset({o.name for o in scene.objects})
        for name,expected in final.items():
            assert geom(scene.objects[name])==expected
        for a,b in [("RX | dial A","RX | dial B"),("RX | rays A","RX | rays B")]:
            assert scene.objects[a].modifiers[0].node_group==scene.objects[b].modifiers[0].node_group
        assert scene.objects["RX | pre-existing indicator"].data.materials[0].name==JADE
        reopened=render(scene,out/"03-relocated.png")
        max_delta=float(np.max(np.abs(reopened-after)))
        assert max_delta==0
        report=dict(result="PASS",blender=bpy.app.version_string,zip=package.name,
                    zip_sha256=digest(package),source_sha256=library_hash,
                    receiver_scene=scene.name,preexisting_objects=sorted(old_objects),
                    preexisting_jade_name_conflict={"receiver_material":JADE,"imported_material":colors[0]},
                    repeated_append=group_pair,left_unchanged=True,per_object_results=final,
                    left_mean_absolute_pixel_delta=left_diff,right_mean_absolute_pixel_delta=right_diff,
                    edited_right_amber_pixels=int(orange_pixels),removed_extracted_source=True,
                    relocated_reopen=True,external_libraries=len(bpy.data.libraries),
                    reopened_max_pixel_delta=max_delta)
        (out/"verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("PASS receiver shapes",flush=True)


if __name__=="__main__":
    paths=sys.argv[sys.argv.index("--")+1:]
    run(*(Path(p).resolve() for p in paths))
