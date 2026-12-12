"""Check the v1.7 non-destructive, operator-based off-origin workflow."""
import json
from shutil import copyfile
from tempfile import TemporaryDirectory
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix
from math import radians

sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import ANCHOR, CUE, CURRENT, LIB, OUT, append_object, impact, metrics, render, snap, studio

bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
studio(s)
s.eevee.taa_render_samples=6
s.render.resolution_x,s.render.resolution_y=480,270
for o in s.objects:o.location+=ANCHOR
s.cursor.location=ANCHOR
s.frame_set(25)
with TemporaryDirectory(prefix='iroban-legacy-parent-') as work:
    donor = Path(work)/'v170.blend'
    copyfile(LIB,donor)
    cue=append_object(donor,CUE)

# Add the Empty where the cursor is; Alt+G returns that active empty to world origin.
bpy.ops.object.empty_add(type='PLAIN_AXES',location=s.cursor.location)
anchor=bpy.context.object
anchor.name='既存カット｜照射先'
assert bpy.ops.object.location_clear() == {'FINISHED'}
bpy.context.view_layer.update()
np.testing.assert_array_equal(anchor.matrix_world.translation,(0,0,0))
initial=cue.matrix_world.copy()
cue.select_set(True)
anchor.select_set(True)
bpy.context.view_layer.objects.active=anchor
assert bpy.ops.object.parent_set(type='OBJECT',keep_transform=True)=={'FINISHED'}
bpy.context.view_layer.update()
assert cue.parent==anchor
np.testing.assert_allclose(cue.matrix_world, initial, atol=1e-6)

# Only the Empty is selected, exactly as for Shift+S > Selection to Cursor.
snap(anchor)
in_place=impact(cue,s)
np.testing.assert_allclose(in_place['hit_world'],ANCHOR,atol=1e-5)
bpy.ops.object.select_all(action='DESELECT')
cue.select_set(True)
bpy.context.view_layer.objects.active=cue
assert bpy.context.object == cue
strip=cue.animation_data.nla_tracks[0].strips[0]
strip.frame_start_ui=85
s.frame_set(CURRENT)
at_cut=impact(cue,s)
np.testing.assert_allclose(at_cut['hit_world'],ANCHOR,atol=1e-5)
frame=render(s,OUT/'11-existing-keep-parent-at-109.png')
ref=bpy.data.images.load(str(OUT/'05-cue-retimed-to-109.png'),check_existing=False)
raw=np.empty(len(ref.pixels),dtype=np.float32)
ref.pixels.foreach_get(raw)
ref_pixels=raw.reshape(ref.size[1],ref.size[0],4)[:,:,:3]
equivalent=metrics(frame,ref_pixels)
assert equivalent['mean_linear']<1e-6
anchor.rotation_euler.z=radians(90)
s.frame_set(CURRENT)
expected=Matrix.Translation(ANCHOR)@Matrix.Rotation(radians(90),4,'Z')@initial
err=float(np.max(np.abs(np.array(cue.matrix_world)-np.array(expected))))
assert err<1e-5
report=dict(result='PASS',blender=bpy.app.version_string,anchor=list(ANCHOR),
            cue_parented_with_keep_transform=True, snapped_with_view3d_operator=True,
            original_cue_selected_for_nla=True, strip_start=strip.frame_start,shot_frame=CURRENT,
            direct_offset_vs_parent=equivalent, yaw90_matrix_max_error=err,
            placed_light_origin_and_hit=in_place, after_retiming_origin_and_hit=at_cut)
(OUT/'parent_workflow.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(report)
