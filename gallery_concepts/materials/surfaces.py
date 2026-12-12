"""Separate the surface and volume contributions for the six absorption studies."""
import bpy,json
from pathlib import Path
D=Path(__file__).resolve().parent
catalog=json.loads((D.parent/'catalog.js').read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
for row in catalog:
 if not any(n['type']=='VOLUME_ABSORPTION' for n in row['graph']['nodes']):continue
 k=row['id']
 bpy.ops.wm.open_mainfile(filepath=str(D/'assets'/(k+'.blend')),use_scripts=False,load_ui=False)
 s=bpy.context.scene
 t=bpy.data.materials[row['asset']].node_tree
 out=t.nodes.get('Material Output')
 t.links.remove(out.inputs['Volume'].links[0])
 s.render.resolution_x=448;s.render.resolution_y=336;s.cycles.samples=5;s.cycles.device='CPU'
 s.render.image_settings.file_format='WEBP';s.render.image_settings.quality=94
 for v in range(1 if row['test']=='吸収' else 2):
  if v and row['test']=='主光の出力':bpy.data.objects['主光'].data.energy=float(row['values'][1])
  if v and row['test']=='スケール':next(n for n in t.nodes if n.type=='TEX_VORONOI').inputs['Scale'].default_value=float(row['values'][1])
  bpy.ops.render.render()
  bpy.data.images['Render Result'].save_render(str(D/'passes'/k/('surface-b.webp' if v else 'surface.webp')))
  print('DONE',k,v,flush=True)
