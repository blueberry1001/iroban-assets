"""Test the same physical plate imported in several common mesh coordinate scales."""
import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import bpy
import numpy as np
from PIL import Image
from mathutils import Matrix

MATERIAL = 'IROBAN • 04 網点'
GROUP = 'IROBAN • 影の網点'
CASES = [('baked', (1, 1)), ('stretched', (3, .45)), ('millimetres', (.001, .001)), ('side-parent', (2.75, .35))]
CENTER = (7.25, -4.5, .2)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def create_receiver(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Foreign product insert'
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if bpy.app.version < (5,0,0) else 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 360, 240
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    if hasattr(scene,'eevee'):
        scene.eevee.taa_render_samples = 8
    # A shipment of one physical 1.8 x 1.2 plate from different authoring workflows.
    existing = bpy.data.materials.new(MATERIAL)
    existing.diffuse_color = (.12, .28, .3, 1)
    for name, (sx, sy) in CASES:
        mesh = bpy.data.meshes.new('original '+name)
        rectangle = [(-.9,-.6),(.9,-.6),(.9,.6),(-.9,.6)]
        coords = [(x/sx,y/sy,0) for x,y in rectangle]
        if name == 'side-parent':
            coords = [(0,x/sx,y/sy) for x,y in rectangle]
        mesh.from_pydata(coords, [], [(0,1,2,3)])
        board = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(board)
        board.scale = (sx,sy,1)
        board.location = CENTER
        if name == 'side-parent':
            # A face authored in local YZ. Its assembly supplies the scale.
            parent = bpy.data.objects.new('Imported assembly',None)
            scene.collection.objects.link(parent)
            parent.location, parent.scale = CENTER, (sx,sy,1)
            board.parent, board.location, board.scale = parent, (0,0,0), (1,1,1)
            board.rotation_euler = Matrix(((0,1,0),(0,0,1),(1,0,0))).to_euler()
        mesh.materials.append(existing)
        board.hide_render = name != 'baked'
    bpy.ops.mesh.primitive_cube_add(size=.16, location=(CENTER[0]-.5,CENTER[1]-.3,CENTER[2]+.09))
    bpy.context.object.name = 'Original fitting'
    bpy.context.object.data.materials.append(existing)
    bpy.ops.object.camera_add(location=(CENTER[0],CENTER[1],CENTER[2]+3))
    cam=bpy.context.object
    cam.data.type,cam.data.ortho_scale = 'ORTHO',2.16
    scene.camera=cam
    bpy.ops.object.light_add(type='AREA',location=(CENTER[0],CENTER[1],CENTER[2]+2))
    bpy.context.object.name='Receiver light'
    bpy.context.object.data.energy=12
    scene.frame_start,scene.frame_end=11,77
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


def run(source,out,mode,reference=None):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        create_receiver(tmp/'before.blend')
        bpy.ops.wm.open_mainfile(filepath=str(tmp/'before.blend'))
        # Use the actual distributed bytes. Preserve a material with the same public name.
        donor=tmp/'Independent Library'/'IROBAN-Assets.blend'
        donor.parent.mkdir()
        if source.suffix.lower()=='.zip':
            with ZipFile(source) as z:
                item,=(f for f in z.namelist() if f.endswith('.blend'))
                donor.write_bytes(z.read(item))
        else:
            shutil.copyfile(source,donor)
        source_hash=sha(donor)
        original=bpy.data.materials[MATERIAL]
        previous=set(bpy.data.materials)
        assert bpy.ops.wm.append(filename=MATERIAL,directory=str(donor)+'/Material/',
                                  link=False,do_reuse_local_id=True)=={'FINISHED'}
        imported,=set(bpy.data.materials)-previous
        assert original != imported and imported.asset_data and imported.library is None
        for name,_ in CASES:
            bpy.data.objects[name].data.materials[0]=imported
        assert bpy.data.objects['Original fitting'].data.materials[0]==original
        controls=imported.node_tree.nodes[GROUP]
        controls.inputs['線数'].default_value=8
        controls.inputs['網角度'].default_value=12
        tmpfile=tmp/'receiver.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(tmpfile),compress=True)
        new_dir=tmp/'moved'
        new_dir.mkdir()
        moved=new_dir/'moved.blend'
        tmpfile.rename(moved)
        donor.unlink()
        bpy.ops.wm.open_mainfile(filepath=str(moved))
        scene=bpy.context.scene
        assert scene.frame_start==11 and scene.frame_end==77 and scene.camera and bpy.data.objects['Receiver light']
        assert not bpy.data.libraries and all(b.library is None for b in bpy.data.user_map())
        old_render = None
        if mode == 'fixed':
            preset = scene.objects['baked'].data.materials[0].node_tree.nodes[GROUP]
            assert preset.inputs['実寸で揃える'].default_value
            assert not preset.node_tree.interface.items_tree['実寸で揃える'].default_value
        values={}
        saved=[]
        for case,_ in CASES:
            for name,_ in CASES:
                scene.objects[name].hide_render=name!=case
            pic=out/(case+'.png')
            scene.render.filepath=str(pic)
            bpy.ops.render.render(write_still=True)
            with Image.open(pic) as img:
                roi=np.asarray(img,dtype=float)[45:182,135:293,:3]
                saved.append(roi)
                diff=np.abs(roi-saved[0])
                values[case]={'mean_absolute_rgb_difference_from_baked':round(float(diff.mean()),3),
                              'pixels_differing_over_12_fraction':round(float((diff.max(axis=2)>12).mean()),4)}
        if mode=='baseline':
            assert all(values[k]['mean_absolute_rgb_difference_from_baked']>15 for k in ('stretched','millimetres','side-parent')),values
        else:
            assert all(values[k]['mean_absolute_rgb_difference_from_baked']<1 for k in ('stretched','millimetres','side-parent')),values
        if mode == 'fixed' and reference is not None:
            preset.inputs['実寸で揃える'].default_value=False
            for name,_ in CASES:
                scene.objects[name].hide_render=name!='stretched'
            old_pic=out/'legacy-spacing.png'
            scene.render.filepath=str(old_pic)
            bpy.ops.render.render(write_still=True)
            with Image.open(old_pic) as img, Image.open(reference/'stretched.png') as ref:
                old_render=float(np.abs(np.asarray(img,dtype=float)-np.asarray(ref,dtype=float)).mean())
            assert old_render<.1,old_render
        data={'result':'PASS','mode':mode,'runtime':bpy.app.version_string,'library_sha256':source_hash,
              'receiver_preexists':True,'name_collision_preserved':True,'library_files_removed_before_reopen':True,
              'linked_libraries':len(bpy.data.libraries),'existing_camera_light_and_timeline_preserved':True,
              'legacy_mode_image_mean_difference':old_render,'physical_size':[1.8,1.2],'object_scale_xy':dict(CASES),'frames':values}
        (out/'report.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
        print(data)


if __name__=='__main__':
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('mode',choices=['baseline','fixed'])
    parser.add_argument('--reference', type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    run(args.source.resolve(),args.output.resolve(),args.mode,args.reference)
