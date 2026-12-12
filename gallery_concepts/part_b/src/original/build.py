"""blender -b -t 4 -P build.py -- 051 067 083
A and B in catalog.json are generation-time defaults. Select IDs to rebuild.
"""
import bpy
import sys
from pathlib import Path
import json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import studio,cel,motion,forms

def aim(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

def corners():
    dg=bpy.context.evaluated_depsgraph_get()
    pts=[]
    # Depsgraph entries include visible geometry-node instances.
    for item in dg.object_instances:
        ob=item.object
        if ob.type=='MESH':
            pts.extend(item.matrix_world@v.co for v in ob.data.vertices)
    return pts

def make_scene(row):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    studio.materials()
    num=row['list']['number'];i=int(num);d=row['detail']
    a,b=[x['default'] for x in d['parameters']]
    mod=cel if i<=66 else motion if i<=82 else forms
    mod.make(i,a,b)
    sc=bpy.context.scene
    sc.name=f"{num} {d['title']}"
    sc.render.engine='BLENDER_EEVEE_NEXT'
    sc.eevee.taa_render_samples=8
    sc.render.resolution_x=480;sc.render.resolution_y=380;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8';sc.render.image_settings.compression=55
    sc.view_settings.view_transform='Standard'
    sc.frame_start=1;sc.frame_end=49 if mod==motion else 1
    sc.render.fps=24
    sc.frame_set(d['frame'])
    # Keep moving subjects inside the frame for the entire clip.
    all_pts=[]
    for f in ([1,8,16,24,32,40,49] if mod==motion else [1]):
        sc.frame_set(f);bpy.context.view_layer.update();all_pts+=corners()
    sc.frame_set(d['frame']);bpy.context.view_layer.update()
    mi=Vector([min(p[k] for p in all_pts) for k in range(3)])
    ma=Vector([max(p[k] for p in all_pts) for k in range(3)])
    center=(mi+ma)*.5
    # Each family is photographed from a direction that explains its construction.
    vec=(2.9,-7.4,3.2)
    if i in [53,55,58,63,64,76,79,84,89,90,92,97,100]:vec=(2.4,-5.5,6.4)
    if i in [52,57,59,61,63,65,66,67,68,69,70,71,72,73,75,77,78,81,82,87,93,96]:vec=(.9,-8,2)
    if i in [86,88,94,95,98]:vec=(3.8,-7.1,3.2)
    if i==89:vec=(3,-7.4,2.7)
    direction=Vector(vec).normalized()
    bpy.ops.object.camera_add(location=center+direction*9)
    cam=bpy.context.object;cam.name='Preview camera';cam.data.type='ORTHO';sc.camera=cam;aim(cam,center)
    bpy.context.view_layer.update()
    M=cam.matrix_world.to_quaternion().inverted()
    ps=[M@(p-center) for p in all_pts]; xs=[p.x for p in ps];ys=[p.y for p in ps]
    dx=max(xs)-min(xs);dy=max(ys)-min(ys)
    cam.data.ortho_scale=max(dx,dy*480/380)*1.18
    cam.location+=cam.matrix_world.to_quaternion()@Vector(((max(xs)+min(xs))/2,(max(ys)+min(ys))/2,0))
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,mi.z-.008))
    floor=bpy.context.object;floor.name='Studio ground'
    ground=bpy.data.materials.new('Ground')
    tone=[(.65,.59,.47),(.49,.59,.55),(.61,.51,.44),(.53,.56,.61)][i%4]
    if i in [87,93,96]:tone=(.30,.41,.43)
    ground.diffuse_color=(*tone,1);ground.use_nodes=True
    bs=ground.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*tone,1);bs.inputs['Roughness'].default_value=1
    floor.data.materials.append(ground)
    sc.world=bpy.data.worlds.new('Studio world');sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.28,.28,.28,1)
    def light(name,loc,energy,size):
        bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;aim(o,center)
    light('Window',(-3.4,-4.6,7),680,2.5);light('Bounce',(3.8,1.6,5),150,5)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
    bpy.ops.object.select_all(action='DESELECT')
    sc['番号']=num;sc['作り方']=d['construction']
    sc.render.filepath=f"//../previews/{num}.png"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/d['scene']),compress=True)
    bpy.ops.render.render(write_still=True)
    print('RENDERED',num,flush=True)

catalog=json.loads((ROOT/'catalog.json').read_text())['items']
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for row in catalog:
    if not args or row['list']['number'] in args:make_scene(row)

