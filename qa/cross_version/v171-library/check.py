"""Official bpy 5.2.5 regression for a v1.7 customer ZIP and v1.7.1 candidate.

Run with official bpy on the Python path. The previous release's sibling QA
module supplies identical scene generation, native append and snapshot code.
  python check.py baseline IROBAN-Assets-v1.7.0.zip OUTPUT
  python check.py compare IROBAN-Assets-v1.7.0.zip PATCH.blend OUTPUT
"""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import sys
import tempfile
import traceback
import zipfile

import bpy
import numpy as np
from mathutils import Vector


basecheck = Path(__file__).resolve().parents[1]/"v170-library"/"check.py"
spec=importlib.util.spec_from_file_location("v170_qa_methods",basecheck)
qa=importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)
TONE="IROBAN • 04 網点"
HALF="IROBAN • 影の網点"
KNOB="IROBAN • 配置用 01 花形ノブ"
NEW_SOCKET="実寸で揃える"
REFERENCE_SHA="8fbc8bb1e583b19754ed21bfee15f83617c272a81de9250846cb59e30fdcbb58"


def serial(value):
    if isinstance(value,bpy.types.ID):
        return [value.bl_rna.identifier,value.name]
    if value is None or isinstance(value,(int,float,str,bool)):
        return value
    return [serial(x) for x in value] if hasattr(value,"__iter__") else str(value)


def graph_parts(tree, skip_new_socket=False):
    nodes={}
    for n in tree.nodes:
        props={key:serial(getattr(n,key)) for key in
               ("operation","data_type","domain","mode","fill_type","interpolation_type",
                "clamp","clamp_type","blend_type","factor_mode","vector_type","convert_from",
                "convert_to","rotation_type","noise_dimensions","noise_type","normalize",
                "node_tree","use_clamp","clamp_factor","clamp_result","distribution","space")
               if hasattr(n,key)}
        ports=[(s.identifier,s.bl_idname,serial(getattr(s,"default_value",None))) for s in n.inputs
               if not (skip_new_socket and s.name==NEW_SOCKET)]
        nodes[n.name]=(n.bl_idname,props,ports)
    wiring=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)
                  for l in tree.links)
    return nodes,wiring


def graph_signature(tree):
    content=json.dumps(graph_parts(tree),ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return hashlib.sha256(content.encode()).hexdigest()


def light_settings(light):
    return {key:serial(getattr(light,key)) for key in
            ("type","energy","color","spot_size","spot_blend","shadow_soft_size","use_shadow")}


def inventory(library):
    assets,cats=qa.snapshot(library)
    for name,record in assets.items():
        if record["type"]=="Material":
            m=bpy.data.materials[name]
            record["diffuse_color"]=list(m.diffuse_color)
            record["graph_sha256"]=graph_signature(m.node_tree)
        elif record["type"]=="NodeTree":
            record["graph_sha256"]=graph_signature(bpy.data.node_groups[name])
        elif record["type"]=="Collection":
            col=bpy.data.collections[name]
            record["lighting"]={o.name:{"matrix":[list(row) for row in o.matrix_world],
                                        "data":{p:serial(getattr(o.data,p)) for p in
                                                ("type","energy","color","size","angle","use_shadow")
                                                if hasattr(o.data,p)}} for o in col.objects}
    cue=bpy.data.objects[qa.CUE]
    assert cue.type=="LIGHT" and cue.data.type=="SPOT"
    half=bpy.data.materials[TONE].node_tree.nodes[HALF]
    return dict(assets=assets,catalogs=cats,
                preset_physical=bool(half.inputs[NEW_SOCKET].default_value) if half.inputs.get(NEW_SOCKET) else None,
                cue_light=light_settings(cue.data))


def optics(library, moved=False):
    scene=qa.new_scene()
    obj=qa.append(library,"Object",qa.CUE)
    if obj.name not in scene.objects:
        scene.collection.objects.link(obj)
    if moved:
        obj.location=(12,-7,2)
        obj.update_tag()
    samples=[]
    for frame in (1,13,25,37,49):
        scene.frame_set(frame)
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        matrix=evaluated.matrix_world
        axis=(matrix.to_quaternion() @ Vector((0,0,-1))).normalized()
        samples.append({"frame":frame,"lens_origin":list(matrix.translation),"direction":list(axis)})
    return samples


def stripped_set(records):
    full=deepcopy(records)
    # Fields intentionally replaced by the patch. Compare every other field.
    full[HALF].pop("graph_sha256")
    full[TONE].pop("graph_sha256")
    full[HALF]["sockets"]=[s for s in full[HALF]["sockets"] if s[1]!=NEW_SOCKET]
    return full


def old_stats(library, names, image_path):
    # The changed cue receives a dedicated optical-trajectory test.
    return qa.old_smoke(library,{k:v for k,v in names.items() if k!=qa.CUE},image_path)


def read_pixels(path):
    im=bpy.data.images.load(str(path),check_existing=False)
    try:
        w,h=im.size
        value=np.empty(w*h*4,dtype=np.float32)
        im.pixels.foreach_get(value)
        return np.flipud(value.reshape(h,w,4)).copy()
    finally:
        bpy.data.images.remove(im)


def legacy_mode_and_scale(library, output):
    scene=qa.new_scene()
    sample=qa.append(library,"Material",TONE)
    group=sample.node_tree.nodes[HALF]
    mat_scale=group.inputs.get(NEW_SOCKET)
    bpy.ops.mesh.primitive_plane_add(size=3)
    board=bpy.context.object
    board.scale=(1.65,.75,1)
    board.data.materials.append(sample)
    qa.camera(scene,(0,0,0),3.0)
    bpy.context.view_layer.update()
    if mat_scale:
        assert mat_scale.default_value is True
        mat_scale.default_value=False
    old=qa.render(scene,output/"coordinate-legacy.png",(224,192))
    if mat_scale is None:
        return old,None,None
    mat_scale.default_value=True
    physical=qa.render(scene,output/"coordinate-physical.png",(224,192))
    # Bake scale into the actual local mesh, then reset transform. Unit scale's
    # default then gives the same physical target as unbaked physical mode.
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    baked=qa.render(scene,output/"coordinate-applied.png",(224,192))
    a=float(np.abs(physical-old).mean())
    b=float(np.abs(physical-baked).mean())
    assert a>.015 and b<.012, (a,b)
    return old,a,b


def baseline(zip_path, output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="iroban-170-package-") as tmp:
        with zipfile.ZipFile(zip_path) as archive:
            assert archive.testzip() is None
            for member in ("IROBAN-Assets/IROBAN-Assets.blend","IROBAN-Assets/blender_assets.cats.txt"):
                archive.extract(member,tmp)
        lib=Path(tmp)/"IROBAN-Assets"/"IROBAN-Assets.blend"
        assert qa.sha256(lib)==REFERENCE_SHA
        records=inventory(lib)
        assert len(records["assets"])==17 and records["preset_physical"] is None
        records["optics"]=optics(lib)
        counts,image=old_stats(lib,records["assets"],output/"v170-swatches.png")
        records["counts"]=counts
        folder=output/"reference"
        folder.mkdir(exist_ok=True)
        legacy_mode_and_scale(lib,folder)
        records["source_sha256"]=REFERENCE_SHA
        records["zip_sha256"]=qa.sha256(zip_path)
        records["runtime"]=bpy.app.version_string
        (output/"reference.json").write_text(json.dumps(records,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


def check_only_physical_branch_changed(zipped, library):
    def samples(file):
        assert bpy.ops.wm.open_mainfile(filepath=str(file))=={"FINISHED"}
        return (graph_parts(bpy.data.materials[TONE].node_tree,skip_new_socket=True),
                graph_parts(bpy.data.node_groups[HALF]))
    with tempfile.TemporaryDirectory(prefix="iroban-graph-") as tmp:
        with zipfile.ZipFile(zipped) as z:
            baseline_path=Path(z.extract("IROBAN-Assets/IROBAN-Assets.blend",tmp))
        oldmat,(oldnodes,oldwires)=samples(baseline_path)
    newmat,(newnodes,newwires)=samples(library)
    assert oldmat==newmat
    assert all(newnodes.get(k)==value for k,value in oldnodes.items())
    added=set(newnodes)-set(oldnodes)
    kinds=sorted(newnodes[k][0] for k in added)
    expected=["ShaderNodeCombineXYZ","NodeGroupInput","ShaderNodeMix"]+["ShaderNodeVectorMath"]*4+["ShaderNodeVectorTransform"]*3
    assert kinds==sorted(expected),kinds
    removed=set(oldwires)-set(newwires)
    replaced=("Texture Coordinate","Object","Separate XYZ.001","Vector")
    assert removed=={replaced},removed
    fresh=set(newwires)-set(oldwires)
    assert len(fresh)==12 and all(a in added or b in added for a,_,b,_ in fresh)
    assert {a for a,_,_,_ in fresh if a not in added}=={replaced[0]}
    assert {b for _,_,b,_ in fresh if b not in added}=={replaced[2]}
    return dict(unaltered_original_nodes=len(oldnodes),added_coordinate_nodes=len(added),
                original_connections_replaced=len(removed),new_connections=len(fresh),
                material_graph_unchanged_except_new_input=True)


def wrapper_verification(library, wrapper_name, original, output):
    scene=qa.new_scene()
    target=np.array([12.,-7.,2.])
    wrapper=qa.append(library,"Object",wrapper_name)
    if wrapper.name not in scene.objects:
        scene.collection.objects.link(wrapper)
    assert wrapper.type=="EMPTY" and wrapper.instance_type=="COLLECTION"
    bank=wrapper.instance_collection
    assert bank and not bank.asset_data
    source_name=bank.name
    sources=[o for o in bank.objects if o.type=="LIGHT"]
    assert len(sources)==1 and sources[0].data.type=="SPOT"
    assert sources[0].parent and sources[0].parent.type=="EMPTY"
    wrapper.location=target
    bpy.ops.mesh.primitive_plane_add(size=35,location=target)
    paper=bpy.data.materials.new("Receiver board")
    paper.use_nodes=True
    paper.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.8,.8,.8,1)
    bpy.context.object.data.materials.append(paper)
    qa.camera(scene,target+np.array([0,-1.65,0]),14)
    samples=[]
    centroids=[]
    for index,frame in enumerate((1,13,25,37,49)):
        scene.frame_set(frame)
        matrices=[instance.matrix_world.copy() for instance in bpy.context.evaluated_depsgraph_get().object_instances
                  if instance.is_instance and instance.object.type=="LIGHT"]
        assert len(matrices)==1
        origin=np.array(matrices[0].translation)
        direction=np.array(matrices[0].to_quaternion() @ Vector((0,0,-1)))
        assert np.allclose(origin-target,original[index]["lens_origin"],atol=.0005)
        assert np.allclose(direction,original[index]["direction"],atol=.0005)
        hit=origin+direction*((target[2]-origin[2])/direction[2])
        samples.append(hit.tolist())
        if frame in (1,25,49):
            im=qa.render(scene,output/f"placed-cue-{frame:02d}.png",(320,192))
            lum=im[:,:,:3]@np.array([.2126,.7152,.0722])
            ys,xs=np.nonzero(lum>max(.03,.55*lum.max()))
            assert len(xs)>25
            centroids.append([float(xs.mean()),float(ys.mean())])
    assert np.linalg.norm(target-np.array(samples[2]))<.001
    assert centroids[0][0]+35<centroids[1][0]<centroids[2][0]-35

    # File > Append (as opposed to Append/Reuse) a second copy of the editable
    # collection, then move just its NLA strip and check the first still plays.
    scene=qa.new_scene()
    pairs=[]
    for i in range(2):
        old=set(bpy.data.collections)
        result=bpy.ops.wm.append(directory=str(library)+"/Collection/",filename=source_name,
                                 do_reuse_local_id=False,link=False,use_recursive=True)
        assert result=={"FINISHED"}
        matches=[c for c in set(bpy.data.collections)-old if c.name.startswith(source_name)]
        assert len(matches)==1
        bank=matches[0]
        if bank.name not in scene.collection.children:
            scene.collection.children.link(bank)
        lights=[o for o in bank.objects if o.type=="LIGHT"]
        assert len(lights)==1 and lights[0].parent and lights[0].parent.type=="EMPTY"
        light=lights[0]
        strip=light.animation_data.nla_tracks[0].strips[0]
        assert strip.action and strip.frame_start==1 and strip.frame_end==49
        pairs.append((light,strip))
    (one,first),(two,second)=pairs
    assert one!=two and one.parent!=two.parent
    second.frame_start_ui=65
    assert (first.frame_start,first.frame_end)==(1,49) and (second.frame_start,second.frame_end)==(65,113)
    def axis(light):
        ob=light.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return np.array(ob.matrix_world.to_quaternion() @ Vector((0,0,-1)))
    for frame,i,j in ((25,2,0),(89,4,2)):
        scene.frame_set(frame)
        assert np.allclose(axis(one),original[i]["direction"],atol=.0005)
        assert np.allclose(axis(two),original[j]["direction"],atol=.0005)
    return dict(name=wrapper_name,editable_local_collection=source_name,
                placed_target=target.tolist(),optical_intersections=samples,rendered_centroids=centroids,
                collection_append_two_separate_lights=True,independent_strips=[[1,49],[65,113]])


def compare(zipped, library, output, report):
    ref=json.loads((output/"reference.json").read_text(encoding="utf-8"))
    assert ref["zip_sha256"]==qa.sha256(zipped)
    assert ref["runtime"]==bpy.app.version_string
    source_sha=qa.sha256(library)
    current=inventory(library)
    # JSON normalizes tuples used by the reference snapshot.
    current=json.loads(json.dumps(current,ensure_ascii=False))
    old_assets,new_assets=ref["assets"],current["assets"]
    assert len(old_assets)==17 and len(new_assets)==18 and set(old_assets)<=set(new_assets)
    wrapper_name,=set(new_assets)-set(old_assets)
    assert wrapper_name.startswith("IROBAN • 照射ターゲット") and new_assets[wrapper_name]["type"]=="Object"
    assert new_assets[wrapper_name]["catalog_path"]=="色版/配置用"
    assert new_assets[wrapper_name]["object_type"]=="EMPTY"
    assert ref["catalogs"]==current["catalogs"]
    branch_delta=check_only_physical_branch_changed(zipped,library)
    before,after=stripped_set(old_assets),stripped_set(new_assets)
    after.pop(wrapper_name)
    assert before[qa.CUE]["catalog_path"]=="色版/配置用" and after[qa.CUE]["catalog_path"]=="色版/照明"
    expected_uid=next(uid for uid,val in ref["catalogs"].items() if val[0]=="色版/照明")
    assert after[qa.CUE]["catalog_uuid"]==expected_uid
    for key in ("catalog_uuid","catalog_path"):
        after[qa.CUE][key]=before[qa.CUE][key]
    diffs={k:[p for p in set(before[k])|set(after[k]) if before[k].get(p)!=after[k].get(p)]
           for k in before if before[k]!=after[k]}
    assert not diffs,diffs
    new_interface=[s for s in new_assets[HALF]["sockets"] if s[1]==NEW_SOCKET]
    assert new_interface==[["INPUT",NEW_SOCKET,"NodeSocketBool",False]]
    assert current["preset_physical"] is True and ref["preset_physical"] is None
    assert current["cue_light"]==ref["cue_light"]
    counts,image=old_stats(library,{k:new_assets[k] for k in old_assets},output/"v171-swatches.png")
    assert counts==ref["counts"]
    prior=read_pixels(output/"v170-swatches.png")
    delta=np.abs(prior-image)
    # An occasional subpixel EEVEE difference should not conceal a changed swatch.
    stats=[{"mean":float(r.mean()),"max":float(r.max())} for r in np.array_split(delta,4,axis=1)]
    assert all(r["mean"]<.001 for r in stats) and np.quantile(delta,.999)<.02
    legacy,mode_delta,baked_delta=legacy_mode_and_scale(library,output)
    base=read_pixels(output/"reference"/"coordinate-legacy.png")
    assert np.abs(legacy-base).mean()<.001
    spot=optics(library)
    original=ref["optics"]
    fields=("lens_origin","direction")
    assert all(np.allclose(a[k],b[k],atol=.0005) for a,b in zip(original,spot) for k in fields)
    wrapper=wrapper_verification(library,wrapper_name,original,output)
    fan=qa.check_fan(library,output)
    scene=qa.new_scene()
    knob=qa.append(library,"Object",KNOB)
    if knob.name not in scene.objects:
        scene.collection.objects.link(knob)
    x,_=qa.eval_mesh(knob)
    qa.set_value(knob,"高さ",1.27)
    qa.set_value(knob,"溝の数",5)
    y,_=qa.eval_mesh(knob)
    assert np.ptp(y[:,2])>np.ptp(x[:,2])+.1 and np.max(np.abs(y-x))>.1
    assert qa.sha256(library)==source_sha
    report.update(result="PASS",runtime=bpy.app.version_string,build_hash=bpy.app.build_hash.decode(),
                  os=platform.system(),reference_package_sha256=ref["zip_sha256"],
                  reference_sha256=REFERENCE_SHA,source_sha256=source_sha,
                  preserved_existing_names_and_previews=sorted(old_assets),
                  catalog_move={qa.CUE:["色版/配置用","色版/照明"]},final_asset_count=len(new_assets),
                  other_snapshot_differences=diffs,unchanged_graphs=
                  sorted(k for k in old_assets if "graph_sha256" in old_assets[k] and k not in {TONE,HALF}),
                  scale_one_swatches=stats,scale_one_pixel_identical=bool(np.array_equal(image,prior)),
                  legacy_mode_mean_delta=float(np.abs(legacy-base).mean()),
                  scaled_physical_vs_legacy_mean_delta=mode_delta,physical_vs_applied_mean_delta=baked_delta,
                  new_input=new_interface[0],material_opt_in=current["preset_physical"],
                  halftone_internal_changes=branch_delta,
                  native_placeables_mesh_counts_and_hashes=counts,
                  original_cue_optical_trajectory_preserved=True,placed_cue=wrapper,
                  fan_edit=fan,knob_edited_height=float(np.ptp(y[:,2])))


if __name__=="__main__":
    assert bpy.app.version==(5,2,5),bpy.app.version
    mode=sys.argv[1]
    if mode=="baseline":
        baseline(*(Path(p).resolve() for p in sys.argv[2:]))
    elif mode=="compare":
        zipped,library,output=map(lambda p:Path(p).resolve(),sys.argv[2:])
        report={"result":"FAIL"}
        try:
            compare(zipped,library,output,report)
        except Exception:
            report["error"]=traceback.format_exc()
            raise
        finally:
            (output/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    else:
        raise ValueError("Expected baseline or compare.")
