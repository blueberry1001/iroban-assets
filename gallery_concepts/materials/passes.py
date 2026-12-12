"""Render linked intermediate sockets as unlit Cycles passes. Run after lessons.py."""
import bpy,sys,json
from pathlib import Path
D=Path(__file__).resolve().parent
catalog=json.loads((D.parent/'catalog.js').read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
def render(row):
 k=row['id']
 dest=D/'passes'/k
 dest.mkdir(exist_ok=True,parents=True)
 bpy.ops.wm.open_mainfile(filepath=str(D/'assets'/(k+'.blend')),use_scripts=False,load_ui=False)
 s=bpy.context.scene
 t=bpy.data.materials[row['asset']].node_tree
 nodes=[n for n in t.nodes if any(x.is_linked for x in [*n.inputs,*n.outputs])]
 assert [n.type for n in nodes]==[n['type'] for n in row['graph']['nodes']]
 ports={i:next((x for x in n.outputs if x.is_linked),n.outputs[0]) for i,n in enumerate(nodes) if n.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL','VOLUME_ABSORPTION')}
 affected=set()
 if 'focus' in row and row['focus'][0] in ports:
  root=row['focus'][0];affected.add(root)
  for _ in range(len(nodes)):
   affected.update(b for a,_,b,_,_ in row['graph']['edges'] if a in affected and b in ports)
 for obj in s.objects:
  if obj.type!='CAMERA' and obj.active_material!=bpy.data.materials[row['asset']]:obj.hide_render=True
 s.render.resolution_x=448;s.render.resolution_y=336;s.render.resolution_percentage=100
 s.cycles.device='CPU';s.cycles.samples=3;s.cycles.use_denoising=False;s.cycles.max_bounces=0
 s.render.use_persistent_data=True
 s.render.image_settings.file_format='WEBP';s.render.image_settings.quality=94
 s.view_settings.view_transform='Standard';s.view_settings.look='None'
 s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.048,.056,.06,1)
 s.world.node_tree.nodes.get('Background').inputs[1].default_value=1
 out=t.nodes.get('Material Output')
 for l in list(out.inputs['Volume'].links):t.links.remove(l)
 emit=t.nodes.new('ShaderNodeEmission')
 t.links.new(emit.outputs[0],out.inputs[0])
 for alt in [False,True]:
  if alt:
   if not affected:break
   choice={'層の倍率':1,'金属境界':1,'歪み':'Distortion','粗さ上限':4,'スケール':'Scale','バンプ':'Strength','ブレンド':0}
   sock=nodes[root].inputs[choice[row['test']]]
   assert abs(sock.default_value-float(row['values'][0]))<.0001
   sock.default_value=float(row['values'][1])
  for i,port in ports.items():
   if alt and i not in affected:continue
   path=dest/(str(i)+('-b' if alt else '')+'.webp')
   n=nodes[i];src=port
   if n.type=='BUMP':
    v=t.nodes.new('ShaderNodeVectorMath');v.operation='MULTIPLY_ADD'
    v.inputs[1].default_value=(.5,.5,.5);v.inputs[2].default_value=(.5,.5,.5)
    t.links.new(src,v.inputs[0]);src=v.outputs[0]
   elif n.type=='MAPPING':
    v=t.nodes.new('ShaderNodeVectorMath');v.operation='FRACTION'
    t.links.new(src,v.inputs[0]);src=v.outputs[0]
   elif n.label=='層の間隔':
    v=t.nodes.new('ShaderNodeMath');v.operation='DIVIDE';v.inputs[1].default_value=max(map(float,row['values'])) if row['test']=='層の倍率' else 23
    t.links.new(src,v.inputs[0]);src=v.outputs[0]
   t.links.new(src,emit.inputs[0])
   bpy.ops.render.render()
   bpy.data.images['Render Result'].save_render(str(path))
 print('DONE',k,len(ports),len(affected),flush=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for r in catalog:
 if not args or r['id'] in args:render(r)
