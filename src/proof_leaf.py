"""Render the editable leaf patch and isolated native specimens into a proof sheet.

From the repository root, use Blender 4.3.2 to render the six views and save an
independent editable scene. Choose an unused path for the example.

    blender -b --factory-startup --python-exit-code 1 -P src/proof_leaf.py -- \
        --library AssetLibrary/IROBAN-Assets.blend --proof /tmp/leaf-proof.png \
        --example /tmp/Leaf-Patch.blend

Pillow composes the sheet from native renders. Installing the Noto CJK fonts
enables Japanese captions. Without them the script prints English captions.
"""
from math import radians
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector


def srgb(hexcode):
    vals = [int(hexcode[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in vals) + (1.,)


def material(name, color, roughness):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shade = result.node_tree.nodes.get('Principled BSDF')
    shade.inputs['Base Color'].default_value = srgb(color)
    shade.inputs['Roughness'].default_value = roughness
    return result


def light_studio(scene):
    """Neutral specimen paper and warm grazing key; no image textures."""
    paper = material('試写用｜標本紙', 'E2D9BB', .92)
    shader = paper.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Emission Color'].default_value = srgb('DBD3B8')
    shader.inputs['Emission Strength'].default_value = .18
    bpy.ops.mesh.primitive_plane_add(size=100)
    ground = bpy.context.object
    ground.name = '試写用｜標本紙'
    ground.data.materials.append(paper)
    world = bpy.data.worlds.new('試写用｜空')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.64,.74,.80,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = .27
    bpy.ops.object.light_add(type='SUN', location=(-5,-2,4))
    key = bpy.context.object
    key.rotation_euler = (-key.location).to_track_quat('-Z','Y').to_euler()
    key.data.energy = 3.2
    key.data.angle = radians(12)
    key.data.use_shadow_jitter = True
    bpy.ops.object.light_add(type='AREA',location=(2.5,1.6,5.3))
    fill = bpy.context.object
    fill.rotation_euler = (-fill.location).to_track_quat('-Z','Y').to_euler()
    fill.data.energy, fill.data.shape, fill.data.size = 135, 'DISK', 6
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.type = 'ORTHO'
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 12
    scene.view_settings.view_transform = 'Standard'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage = 550,350,100
    return ground


def frame(scene, centre, width, normal):
    """Set an orthographic camera; width is identical across a comparison row."""
    focus = Vector(centre)
    cam = scene.camera
    cam.location = focus + Vector(normal).normalized()*12
    cam.rotation_euler = (focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale = width


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def compose(paths, rows, target):
    from PIL import Image,ImageDraw,ImageFont
    root = Path('/usr/share/fonts/opentype/noto')
    jp = (root/'NotoSansCJK-Regular.ttc').exists() and (root/'NotoSerifCJK-Bold.ttc').exists()
    sheet = Image.new('RGB',(1770,1165),'#F8F5EC')
    draw = ImageDraw.Draw(sheet)
    def text(x,y,japanese,english,size,bold=False,serif=False,color='#19332D',anchor='lt'):
        if jp:
            family='Serif' if serif else 'Sans'
            weight='Bold' if bold else 'Regular'
            font=ImageFont.truetype(str(root/f'Noto{family}CJK-{weight}.ttc'),size)
        else:
            try:
                font=ImageFont.truetype('DejaVuSans.ttf',size)
            except OSError:
                font=ImageFont.load_default()
        draw.text((x,y),japanese if jp else english,font=font,fill=color,anchor=anchor)
    text(40,33,'色版   葉形の標本','IROBAN   Leaf morphology',59,True,True)
    text(1730,50,'IROBAN   /   GEOMETRY STUDIES','IROBAN   /   GEOMETRY STUDIES',22,True,color='#A34837',anchor='rt')
    draw.line((40,122,1730,122), fill='#ADB7AC')
    for r,row in enumerate(rows):
        top=152+r*490
        text(40,top,row['ja'],row['en'],30,True)
        text(1730,top+5,row['note_ja'],row['note_en'],19,color='#53645B',anchor='rt')
        for col,(label_ja,label_en) in enumerate(row['labels']):
            x=40+570*col
            with Image.open(paths[r*3+col]) as im:
                assert im.size==(550,350)
                sheet.paste(im.convert('RGB'),(x,top+53))
            text(x,top+425,label_ja,label_en,24)
    draw.line((40,1128,1730,1128), fill='#ADB7AC')
    target.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(target)


OBJECT='IROBAN • 配置用 06 葉のパッチ'
GROUP='IROBAN • 葉のパッチ'


def setup(library, green):
    if library is None:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from leaf_patch import build_leaf_patch
        tree, plant=build_leaf_patch(green)
        bpy.context.scene.collection.objects.link(plant)
    else:
        with TemporaryDirectory(prefix='iroban-leaf-append-') as temp:
            donor=Path(temp)/'assets.blend'
            copyfile(library,donor)
            assert bpy.ops.wm.append(directory=str(donor/'Object')+'/',filename=OBJECT,link=False)=={'FINISHED'}
        for blocks in (bpy.data.objects,bpy.data.meshes,bpy.data.materials,bpy.data.node_groups):
            for original in list(blocks):
                if original.library_weak_reference:
                    name=original.name
                    local=original.copy()
                    original.user_remap(local)
                    blocks.remove(original)
                    local.name=name
        for bank in list(bpy.data.libraries):
            assert not bpy.data.user_map(subset={bank})[bank] and not bank.users_id
            bpy.data.libraries.remove(bank)
        plant=bpy.data.objects[OBJECT]
        tree=bpy.data.node_groups[GROUP]
    mod=next(m for m in plant.modifiers if m.type=='NODES' and m.node_group==tree)
    ids={s.name:s.identifier for s in tree.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT'}
    mod[ids['マテリアル']]=green
    plant.update_tag()
    return plant,mod,ids


def settings(plant,mod,ids,density,strength,seed):
    for k,v in [('密度',float(density)),('形のばらつき',float(strength)),('シード',int(seed))]:
        mod[ids[k]]=v
    plant.update_tag()
    ob=plant.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ob.to_mesh()
    try:
        coords=np.empty(3*len(mesh.vertices),dtype=np.float32)
        mesh.vertices.foreach_get('co',coords)
        assert len(coords)>0 and np.isfinite(coords).all()
        return coords.reshape(-1,3).copy()
    finally:
        ob.to_mesh_clear()


def fit(scene,clouds,normal,padding):
    """Fit the projected union once, preserving magnification across each row."""
    coords=np.concatenate(clouds)
    view=Vector(normal).normalized()
    rot=(-view).to_track_quat('-Z','Y').to_matrix()
    projection=coords @ np.asarray(rot)
    low,high=projection.min(axis=0),projection.max(axis=0)
    focus=rot @ Vector(.5*(low+high))
    aspect=scene.render.resolution_x/scene.render.resolution_y
    width=float(max(high[0]-low[0],(high[1]-low[1])*aspect)*padding)
    frame(scene,focus,width,normal)
    return width


def world_coords(plant,coords):
    m=np.asarray(plant.matrix_world)
    return coords @ m[:3,:3].T + m[:3,3]


def choose_seeds(plant,mod,ids):
    shapes=[settings(plant,mod,ids,.04,1,i) for i in range(28)]
    distances=np.zeros((len(shapes),len(shapes)))
    for i,a in enumerate(shapes):
        for j in range(i):
            distances[i,j]=distances[j,i]=np.linalg.norm(a[:,:2]-shapes[j][:,:2],axis=1).mean()
    i,j=(int(k) for k in np.unravel_index(distances.argmax(),distances.shape))
    k=int(np.minimum(distances[i],distances[j]).argmax())
    assert len({i,j,k})==3 and min(distances[i,j],distances[i,k],distances[j,k])>.001
    chosen=sorted((i,j,k),key=lambda n:float(np.ptp(shapes[n][:,0])))
    return chosen,[shapes[n] for n in chosen]


def thumb(scene, plant, mod, ids, seed, ground, path):
    scene.render.resolution_x=scene.render.resolution_y=256
    sample=settings(plant,mod,ids,.04,1,seed)
    plant.rotation_euler.z=radians(-40)
    bpy.context.view_layer.update()
    points=world_coords(plant,sample)
    fit(scene,[points],(0,-.35,1),1.18)
    ground.location.z=float(points[:,2].min())-.009
    path.parent.mkdir(parents=True,exist_ok=True)
    render(scene,path.resolve())


def save_receiver(path,scene,plant):
    if path.suffix.lower()!='.blend' or path.exists():
        raise ValueError('Choose an unused .blend output name')
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    plant.select_set(True)
    bpy.context.view_layer.objects.active=plant
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=10
            sp.overlay.show_overlays=False
            sp.shading.type='MATERIAL'
            sp.shading.use_scene_lights=True
            sp.shading.use_scene_world=True
        elif area.type=='PROPERTIES':
            area.spaces.active.context='MODIFIER'
    scene.name='色版 ｜ 葉のパッチ'
    scene.render.filepath='//'
    assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert bpy.context.object.name==OBJECT and bpy.context.object.select_get()
    assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
    for area in bpy.context.screen.areas:
        if area.type=='PROPERTIES':
            assert area.spaces.active.context=='MODIFIER'
        elif area.type=='VIEW_3D':
            assert area.spaces.active.region_3d.view_perspective=='CAMERA'


def main():
    import argparse
    from PIL import Image
    parser=argparse.ArgumentParser()
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--library',type=Path)
    source.add_argument('--prototype',action='store_true')
    parser.add_argument('--proof',type=Path)
    parser.add_argument('--thumb',type=Path)
    parser.add_argument('--example',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not args.proof and not args.thumb and not args.example:
        parser.error('Supply --proof, --thumb or --example')
    if args.example and args.example.exists():
        raise FileExistsError(args.example)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    plant,mod,ids=setup(args.library,material('標本用｜葉緑','568144',.49))
    ground=light_studio(scene)
    camera=scene.camera
    camera.name='カメラ｜標本の全景'
    chosen,leaves=choose_seeds(plant,mod,ids)
    if args.thumb:
        thumb(scene,plant,mod,ids,chosen[1],ground,args.thumb)
        if not args.proof and not args.example:
            print('LEAF THUMB PASS',chosen)
            return
    scene.render.resolution_x,scene.render.resolution_y=550,350
    layouts=[(.28,0,7),(.80,0,7),(.80,1,7)]
    plant.rotation_euler.z=0
    bpy.context.view_layer.update()
    patches=[settings(plant,mod,ids,*recipe) for recipe in layouts]
    top_scale=fit(scene,patches,(0,-.92,1),1.12)
    cam_location,camera_rotation=camera.location.copy(),camera.rotation_euler.copy()
    floor_z=min(float(p[:,2].min()) for p in patches)-.012
    ground.location.z=floor_z
    with TemporaryDirectory(prefix='iroban-leaf-proof-') as temp:
        scratch=Path(temp)
        patches_png=[scratch/f'patch-{i}.png' for i in range(3)]
        leaves_png=[scratch/f'leaf-{i}.png' for i in range(3)]
        for recipe,path in zip(layouts,patches_png):
            if not args.proof and recipe!=layouts[-1]:
                continue
            settings(plant,mod,ids,*recipe)
            render(scene,path)
        if args.proof:
            plant.rotation_euler.z=radians(-70)
            bpy.context.view_layer.update()
            aligned=[world_coords(plant,p) for p in leaves]
            leaf_scale=fit(scene,aligned,(0,-.32,1),1.15)
            ground.location.z=min(float(p[:,2].min()) for p in aligned)-.009
            for seed,path in zip(chosen,leaves_png):
                settings(plant,mod,ids,.04,1,seed)
                render(scene,path)
            counts=[len(p)//len(leaves[0]) for p in patches]
            assert all(len(p)%len(leaves[0])==0 for p in patches)
            assert counts[0]<counts[1]==counts[2]
            rows=[dict(ja='パッチを同じ位置から見る',en='Patch density and morphology',
                       note_ja='配置・照明・カメラ固定　／　シード 7',note_en='Fixed placement, lighting and camera   /   Seed 7',
                       labels=[(f'密度 {d:.2f}　・　形のばらつき {v}　　{n}枚',f'Density {d:.2f}   /   Variation {v}   /   {n} leaves')
                               for (d,v,_),n in zip(layouts,counts)]),
                  dict(ja='同じ位置の1枚を拡大',en='One site, three silhouettes',
                       note_ja='基部・向き・倍率固定　／　形のばらつき 1',note_en='Fixed base, orientation and magnification   /   Variation 1',
                       labels=[(f'シード {n}',f'Seed {n}') for n in chosen])]
            compose(patches_png+leaves_png,rows,args.proof.resolve())
            print('LEAF PROOF',dict(counts=counts,seeds=chosen,patch_ortho=top_scale,leaf_ortho=leaf_scale,
                                    resolved_widths=[float(np.ptp(p[:,0])) for p in leaves]))
        if args.example:
            plant.rotation_euler.z=0
            settings(plant,mod,ids,*layouts[-1])
            camera.location,camera.rotation_euler,camera.data.ortho_scale=cam_location,camera_rotation,top_scale
            ground.location.z=floor_z
            scene.render.resolution_x,scene.render.resolution_y=1100,700
            scene.eevee.taa_render_samples=24
            save_receiver(args.example.resolve(),scene,plant)
            native=scratch/'reopened.png'
            render(bpy.context.scene,native)
            with Image.open(native) as im,Image.open(patches_png[-1]) as previous:
                assert im.size==(1100,700)
                shrunk=im.resize(previous.size,Image.Resampling.LANCZOS).convert('RGB')
                pixels=np.asarray(shrunk).astype(float)
                delta=np.abs(pixels-np.asarray(previous.convert('RGB')).astype(float))
                assert delta.mean()<3,delta.mean()
                print('LEAF RECEIVER PASS',args.example,float(delta.mean()))


if __name__=='__main__':
    main()
