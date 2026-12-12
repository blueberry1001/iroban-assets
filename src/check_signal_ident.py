"""Reopen the ident away from its library, render all frames, and decode the proof."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy
from PIL import Image, ImageChops, ImageStat


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(shot, movie, proof, report):
    if not bpy.app.background or bpy.data.filepath or not shot.is_file():
        raise ValueError('Run in a new background Blender process with an existing ident.')
    for path in (movie,proof,report):
        path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='iroban-ident-') as tmp:
        folder=Path(tmp)
        moved=folder/shot.name
        shutil.copyfile(shot,moved)
        bpy.ops.wm.open_mainfile(filepath=str(moved))
        scene=bpy.context.scene
        assert not bpy.data.libraries and not bpy.utils.blend_paths(packed=True)
        assert scene.camera and scene.render.fps==24 and (scene.frame_start,scene.frame_end)==(1,49)
        assert scene.objects['タイトル ｜ ON AIR'].type=='FONT'
        accent=next(obj for obj in scene.objects if obj.name.startswith('IROBAN • 配置用') and obj.animation_data)
        cue=next(obj for obj in scene.objects if obj.type=='LIGHT' and obj.data.type=='SPOT')
        assert cue.animation_data.nla_tracks and not cue.animation_data.drivers
        mod,=accent.modifiers
        opening=next(s.identifier for s in mod.node_group.interface.items_tree if s.name=='開き')
        states={}
        for f in (1,25,37,49):
            scene.frame_set(f)
            states[f]={'opening':round(mod[opening],4),'delta_rotation':list(cue.delta_rotation_euler)}
        assert states[1]['opening']==states[49]['opening']==0 and states[37]['opening']>.95
        assert states[1]['delta_rotation']!=states[25]['delta_rotation']!=states[49]['delta_rotation']
        scene.render.resolution_percentage=40
        scene.eevee.taa_render_samples=6
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_mode='RGB'
        scene.render.filepath=str(folder/'id_')
        bpy.ops.render.render(animation=True)
        frames=sorted(folder.glob('id_*.png'))
        assert len(frames)==49
        with Image.open(frames[36]) as im: im.save(proof)
        diffs={}
        for before,after in [(1,25),(25,37),(37,49)]:
            with Image.open(frames[before-1]) as a, Image.open(frames[after-1]) as b:
                diffs[f'{before}-{after}']=[round(n,2) for n in ImageStat.Stat(ImageChops.difference(a,b)).mean]
                assert max(diffs[f'{before}-{after}'])>1
        subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-framerate','24','-start_number','1',
                        '-i',str(folder/'id_%04d.png'),'-c:v','libx264','-threads','2','-crf','17',
                        '-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames',
                    '-show_entries','stream=codec_name,width,height,r_frame_rate,nb_read_frames','-of','json',str(movie)]))['streams'][0]
    assert (probe['width'],probe['height'],probe['r_frame_rate'],probe['nb_read_frames'])==(768,432,'24/1','49')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(movie),'-f','null','-'],check=True)
    result={'result':'PASS','blender':bpy.app.version_string,'scene_sha256':sha(shot),'external_paths':[],
            'native_size':[1920,1080],'phase_and_light':states,'frame_pair_mean_absolute_rgb_difference_8bit':diffs,
            'movie':probe,'movie_sha256':sha(movie),'preview_sha256':sha(proof)}
    report.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(result)


if __name__=='__main__':
    verify(*(Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]))
