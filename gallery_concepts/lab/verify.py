"""Verify cameras, links, packed maps and each setting in all 75 independent files."""
import bpy,itertools
from pathlib import Path
D=Path(__file__).resolve().parent
def close(a,b):return abs(a-b)<.0001
for key,sizes in {'coords':(3,3,2),'mask':(3,3,2),'relief':(3,2,2),'light':(3,3,3)}.items():
 for a,b,c in itertools.product(*(range(n) for n in sizes)):
  name=f'{key}-{a}{b}{c}'
  assert (D/'images'/(name+'.webp')).stat().st_size>1000
  bpy.ops.wm.open_mainfile(filepath=str(D/'assets'/(name+'.blend')),use_scripts=False,load_ui=False)
  assert not bpy.data.libraries and not bpy.data.texts and bpy.context.scene.camera
  assert not [i for i in bpy.data.images if i.source=='FILE' and i.filepath and not i.packed_file]
  ob=bpy.context.active_object
  mat=ob.active_material
  t=mat.node_tree
  assert all(l.is_valid for l in t.links)
  nodes=t.nodes
  get=lambda k:next(n for n in nodes if n.type==k)
  assert get('OUTPUT_MATERIAL').inputs['Surface'].is_linked
  if key=='coords':
   n=get('TEX_CHECKER')
   assert n.inputs[0].links[0].from_socket.name==['Generated','Object','UV'][b]
   assert n.inputs['Scale'].default_value==[5,10][c]
   assert ob.data.uv_layers.active
  if key=='mask':
   assert (D/'images'/(name+'-mask.png')).stat().st_size>1000
   r=get('VALTORGB').color_ramp.elements
   assert close(r[0].position,[.41,.5,.59][b]-.0225) and close(r[0].color[0],c)
   assert get('MIX_SHADER').inputs[0].is_linked
  if key=='light':
   assert close(get('BSDF_PRINCIPLED').inputs['Roughness'].default_value,[.085,.285,.58][b])
   assert close(bpy.data.objects['主光'].data.size,[.24,1.15,3.6][c])
  if key=='relief':
   img=get('TEX_IMAGE').image
   assert img.packed_file and img.colorspace_settings.name=='Non-Color' and img.size[0]==512
   assert get(['BUMP','NORMAL_MAP','DISPLACEMENT'][a])
   if a==2:assert mat.displacement_method=='DISPLACEMENT'
  print('VALID',name,flush=True)
