"""Blender 4.3.2 native node clipboard transfer into an unrelated existing mesh.
blender -b --factory-startup --python-exit-code 1 -P qa/leaf_review/transfer.py -- ASSETS.zip report.json
Test files and extracted donor are temporary. No asset data is edited on disk.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import bpy
import numpy as np

SOURCE="IROBAN • 葉のパッチ"
RECEIVER="RX | curved cooling fins"
DEFORM="RX | weighted bend"
PART_IDS=(17,42,76,103,205)
FRAME="個体の形 ｜ 配置と独立した乱数"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def industrial_mesh(order):
    """Five closed, rectangular aluminum fins with stable part keys and a bend mask."""
    positions=[]
    faces=[]
    ids=[]
    local_indices=[]
    weights=[]
    for key in order:
        slot=PART_IDS.index(key)
        x0=1.05*slot
        start=len(positions)
        for j in range(5):
            t=j/4
            hw=.29-.053*t
            depth=.09
            for r,(local_x,local_y) in enumerate(((-hw,-depth),(hw,-depth),(hw,depth),(-hw,depth))):
                positions.append((x0+local_x,local_y,.92*t))
                ids.append(key)
                local_indices.append(4*j+r)
                weights.append(t*t*.20)
            if j:
                off=start+4*j
                for r in range(4):
                    faces.append((off-4+r,off-4+(r+1)%4,off+(r+1)%4,off+r))
        faces.extend(((start+3,start+2,start+1,start),
                      (start+16,start+17,start+18,start+19)))
    mesh=bpy.data.meshes.new("RX | tapered extrusions")
    mesh.from_pydata(positions,[],faces)
    mesh.update()
    for name,kind,values in (("rx_part","INT",ids),("rx_corner","INT",local_indices),("rx_flex","FLOAT",weights)):
        attr=mesh.attributes.new(name,kind,"POINT")
        attr.data.foreach_set("value",values)
    return mesh


def receiver():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj=bpy.data.objects.new(RECEIVER,industrial_mesh(PART_IDS))
    bpy.context.scene.collection.objects.link(obj)
    tree=bpy.data.node_groups.new(DEFORM,"GeometryNodeTree")
    for direction in ("INPUT","OUTPUT"):
        tree.interface.new_socket(name="Geometry",in_out=direction,socket_type="NodeSocketGeometry")
    for name,kind,v in (("Pattern seed","NodeSocketInt",7),("Bend amount","NodeSocketFloat",1.0)):
        tree.interface.new_socket(name=name,in_out="INPUT",socket_type=kind).default_value=v
    g=tree.nodes.new("NodeGroupInput")
    out=tree.nodes.new("NodeGroupOutput")
    attr=tree.nodes.new("GeometryNodeInputNamedAttribute")
    attr.name="Existing part key"
    attr.data_type="INT"
    attr.inputs["Name"].default_value="rx_part"
    w=tree.nodes.new("GeometryNodeInputNamedAttribute")
    w.data_type="FLOAT"
    w.inputs["Name"].default_value="rx_flex"
    influence=tree.nodes.new("ShaderNodeVectorMath")
    influence.name="Existing bend vector"
    influence.operation="SCALE"
    influence.inputs[0].default_value=(0,0,0)
    tree.links.new(w.outputs["Attribute"],influence.inputs["Scale"])
    paint=tree.nodes.new("GeometryNodeSetPosition")
    tree.links.new(g.outputs["Geometry"],paint.inputs["Geometry"])
    tree.links.new(influence.outputs["Vector"],paint.inputs["Offset"])
    tree.links.new(paint.outputs[0],out.inputs["Geometry"])
    obj.modifiers.new("Existing weighted bend","NODES").node_group=tree


def set_controls(obj, seed, amount):
    mod=obj.modifiers[0]
    interface={s.name:s.identifier for s in mod.node_group.interface.items_tree}
    for name,value in (("Pattern seed",seed),("Bend amount",amount)):
        identifier=interface[name]
        if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
            getattr(mod.properties.inputs, identifier).value=value
        else:
            mod[identifier]=value
    obj.update_tag()
    bpy.context.view_layer.update()


def sample(obj):
    bpy.context.view_layer.update()
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        assert len(mesh.polygons)==18*len(PART_IDS)
        assert "iroban_leaf_id" not in mesh.attributes
        coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get("co",coords)
        coords=coords.reshape(-1,3)
        part=np.empty(len(coords),dtype=np.int32)
        corner=part.copy()
        mesh.attributes["rx_part"].data.foreach_get("value",part)
        mesh.attributes["rx_corner"].data.foreach_get("value",corner)
        return {int(k):coords[part==k][np.argsort(corner[part==k])].copy() for k in np.unique(part)}
    finally:
        ev.to_mesh_clear()


def donor_fingerprint(tree):
    nodes=[]
    for n in tree.nodes:
        props=[n.name,n.bl_idname,n.label,getattr(n,"operation",None),getattr(n,"data_type",None)]
        for s in n.inputs:
            v=getattr(s,"default_value",None)
            if isinstance(v,bpy.types.ID):v=v.name
            elif hasattr(v,"__len__") and not isinstance(v,str):v=list(v)
            props.append((s.identifier,v))
        nodes.append(props)
    links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in tree.links)
    return hashlib.sha256(json.dumps([nodes,links],ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def paste_pair(donor,target):
    frame=next(n for n in donor.nodes if n.type=="FRAME" and n.label==FRAME)
    inside=[n for n in donor.nodes if n.parent==frame]
    random=next(n for n in inside if n.bl_idname=="FunctionNodeRandomValue")
    amp=next(n for n in inside if n.bl_idname=="ShaderNodeVectorMath" and n.operation=="SCALE")
    assert random.data_type=="FLOAT_VECTOR" and len(inside)==5
    semantic={s.name:s.links[0].from_node.label for s in random.inputs if s.is_linked}
    assert random.inputs["ID"].is_linked and random.inputs["Seed"].is_linked
    assert random.inputs["ID"].links[0].from_node.inputs["Name"].default_value=="iroban_leaf_id"
    assert amp.inputs[0].links[0].from_node==random
    assert amp.inputs["Scale"].links[0].from_socket.name=="形のばらつき"
    area=next(a for a in bpy.context.screen.areas if a.type=="VIEW_3D")
    area.type="NODE_EDITOR"
    area.ui_type="GeometryNodeTree"
    space=area.spaces.active
    reg=next(r for r in area.regions if r.type=="WINDOW")
    previous=set(target.nodes)
    with bpy.context.temp_override(area=area,region=reg):
        space.pin=True
        space.path.start(donor)
        for n in donor.nodes:
            n.select=n in (random,amp)
        assert bpy.ops.node.clipboard_copy()=={"FINISHED"}
        space.path.start(target)
        assert bpy.ops.node.clipboard_paste()=={"FINISHED"}
    pasted=set(target.nodes)-previous
    assert len(pasted)==2
    random=next(n for n in pasted if n.bl_idname=="FunctionNodeRandomValue")
    amp=next(n for n in pasted if n.bl_idname=="ShaderNodeVectorMath")
    assert amp.inputs[0].links[0].from_node==random
    assert not random.inputs["ID"].is_linked and not random.inputs["Seed"].is_linked
    settings=next(n for n in target.nodes if n.type=="GROUP_INPUT")
    ids=target.nodes["Existing part key"]
    wires=[(ids.outputs["Attribute"],random.inputs["ID"]),
           (settings.outputs["Pattern seed"],random.inputs["Seed"]),
           (settings.outputs["Bend amount"],amp.inputs["Scale"]),
           (amp.outputs["Vector"],target.nodes["Existing bend vector"].inputs[0])]
    for left,right in wires:
        target.links.new(left,right)
    return random,semantic


def verify_field(base, transformed):
    """Within each ID, every nonzero masked point gets the same pre-mask vector."""
    each={}
    max_error=0.0
    for k in PART_IDS:
        before,after=base[k],transformed[k]
        assert np.array_equal(before[:4],after[:4])
        d=(after-before).reshape(5,4,3)
        # Normalize 4 independent corners at each of four nonzero heights.
        weights=.20*(np.arange(1,5)/4)**2
        field=d[1:]/weights[:,None,None]
        avg=field.mean(axis=(0,1))
        max_error=max(max_error,float(np.abs(field-avg).max()))
        each[k]=avg
        # The original tapered edges are straight; their displacement is quadratic.
        assert np.linalg.norm(d[2,0]-.5*d[4,0])>.002
    assert max_error<.0001
    assert len({tuple(x.round(3)) for x in each.values()})==len(PART_IDS)
    return max_error


def run(zip_path, report_path):
    with tempfile.TemporaryDirectory(prefix="iroban-transfer-") as tmp:
        tmp=Path(tmp)
        with zipfile.ZipFile(zip_path) as z:
            assert z.testzip() is None
            src=Path(z.extract("IROBAN-Assets/IROBAN-Assets.blend",tmp))
        original_hash=digest(src)
        receiver()
        file=tmp/"existing.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(file))
        bpy.ops.wm.open_mainfile(filepath=str(file))
        obj=bpy.data.objects[RECEIVER]
        target=obj.modifiers[0].node_group
        base=sample(obj)
        assert bpy.ops.wm.append(directory=str(src)+"/NodeTree/",filename=SOURCE,
                                 link=False,use_recursive=True)=={"FINISHED"}
        donor=bpy.data.node_groups[SOURCE]
        donor_hash=donor_fingerprint(donor)
        random,semantic=paste_pair(donor,target)
        set_controls(obj,7,0.0)
        zero=sample(obj)
        assert all(np.array_equal(base[k],zero[k]) for k in PART_IDS)
        set_controls(obj,7,1.0)
        altered=sample(obj)
        residual=verify_field(base,altered)
        set_controls(obj,29,1.0)
        alternate=sample(obj)
        assert all(np.max(np.abs(alternate[k]-altered[k]))>.005 for k in PART_IDS)
        set_controls(obj,7,1.0)
        replay=sample(obj)
        assert all(np.array_equal(replay[k],altered[k]) for k in PART_IDS)
        obj.data=industrial_mesh(tuple(reversed(PART_IDS)))
        reordered=sample(obj)
        assert all(np.array_equal(reordered[k],altered[k]) for k in PART_IDS)
        # Disconnecting just the semantic key demonstrates what an accidental
        # implicit index fallback does on a disconnected multi-part mesh.
        wire=random.inputs["ID"].links[0]
        first=wire.from_socket
        target.links.remove(wire)
        no_key=sample(obj)
        within=float(max(np.ptp((no_key[k]-base[k])[-4:],axis=0).max() for k in PART_IDS))
        assert within>.025
        target.links.new(first,random.inputs["ID"])
        # Change the PASTED node's range. The source graph cannot be touched by this.
        upper=next(s for s in random.inputs if s.name=="Max" and s.type=="VECTOR")
        upper.default_value=(.16,.32,.54)
        edited=sample(obj)
        assert all(np.max(np.abs(edited[k]-altered[k]))>.003 for k in PART_IDS)
        assert donor_fingerprint(donor)==donor_hash and digest(src)==original_hash
        assert not any(n.type=="GROUP" for n in target.nodes)
        # Even the local donor asset is unnecessary once the pair has been copied.
        bpy.data.node_groups.remove(donor)
        src.unlink()
        saved=tmp/"receiver.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(saved))
        moved=tmp/"moved"/"part-study.blend"
        moved.parent.mkdir()
        shutil.copyfile(saved,moved)
        bpy.ops.wm.open_mainfile(filepath=str(moved))
        assert bpy.data.node_groups.get(SOURCE) is None and not bpy.data.libraries
        after=sample(bpy.data.objects[RECEIVER])
        assert all(np.array_equal(edited[k],after[k]) for k in PART_IDS)
        result=dict(result="PASS",runtime=bpy.app.version_string,
                    source_archive=zip_path.name,zip_sha256=digest(zip_path),library_sha256=original_hash,
                    source_group=SOURCE,source_frame=FRAME,source_graph_sha256=donor_hash,
                    original_key_wiring=semantic,
                    entered_native_nodes=["FunctionNodeRandomValue: FLOAT_VECTOR","ShaderNodeVectorMath: SCALE"],
                    native_clipboard_paste_count=1,nodes_pasted=2,internal_links_preserved=1,
                    external_links_reconnected=4,optional_scalar_breakout="Separate XYZ",
                    receiver="5 pre-existing closed tapered cooling fins in one mesh with planted feet",
                    receiver_part_ids=list(PART_IDS),receiver_id_attribute="rx_part",receiver_mask="rx_flex",
                    density_or_orientation_feature_imported=False,
                    seed_replay_bit_exact=True,point_order_reversed_bit_exact=True,
                    strength_zero_native_mesh_bit_exact=True,
                    max_within_part_field_error=residual,
                    missing_ID_top_corner_displacement_spread_BU=within,
                    max_vertex_displacement_BU=float(max(np.abs(altered[k]-base[k]).max() for k in PART_IDS)),
                    altered_pasted_range_local_only=True,
                    local_donor_removed_and_source_deleted=True,reopen_relocated_bit_exact=True,
                    original_library_unchanged=True)
        report_path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("PASS",json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    run(*(Path(s).resolve() for s in args))
