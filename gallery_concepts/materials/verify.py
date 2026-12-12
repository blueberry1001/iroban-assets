"""Validate imported materials and extract actual shader connections. Run with Blender -b --factory-startup."""
from pathlib import Path
import bpy,json
D=Path(__file__).resolve().parent
def endpoint(node,socket):
 names={'BSDF_PRINCIPLED':'BSDF','OUTPUT_MATERIAL':'出力','MAPPING':'マッピング','TEX_COORD':'テクスチャ座標','TEX_NOISE':'ノイズ','TEX_WAVE':'波','TEX_VORONOI':'ボロノイ','LAYER_WEIGHT':'レイヤーウェイト','SEPXYZ':'XYZ分離','MATH':'乗算','BUMP':'バンプ','MAP_RANGE':'範囲マッピング','VALTORGB':'カラーランプ','VOLUME_ABSORPTION':'ボリューム吸収'}
 sockets={'Color':'カラー','Fac':'係数','Normal':'ノーマル','Vector':'ベクトル','Value':'値','Base Color':'ベースカラー','Roughness':'粗さ','Generated':'生成','Surface':'サーフェス','Volume':'ボリューム','Height':'高さ','Distance':'距離','Result':'結果','Facing':'向き','Emission Color':'放射カラー'}
 name=names[node.type]
 if node.label in ('微細な肌','緯糸','肌の凹凸','模様の凹凸'):name+='・'+node.label
 return [name,sockets.get(socket.name,socket.name)]
for path in sorted((D/'assets').glob('*.blend')):
 key=path.stem
 data=D/'lessons'/(key+'.json')
 row=json.loads(data.read_text(encoding='utf8'))
 bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
 assert not bpy.data.libraries and not bpy.data.texts
 assert not [i for i in bpy.data.images if i.source=='FILE' and i.filepath]
 mat=bpy.data.materials[row['asset']]
 assert mat.asset_data and mat.preview.image_size[0]>0
 assert bpy.context.scene.camera and len(bpy.data.lights)==len(row['lights'])
 assert mat.node_tree.nodes.get('Material Output').inputs['Surface'].is_linked
 links=[[endpoint(l.from_node,l.from_socket),endpoint(l.to_node,l.to_socket)] for l in mat.node_tree.links if l.is_valid]
 assert len(links)==len(mat.node_tree.links)
 row['links']=links
 data.write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf8')
 bpy.ops.wm.read_factory_settings(use_empty=True)
 with bpy.data.libraries.load(str(path),link=False,assets_only=True) as (a,b):
  assert row['asset'] in a.materials
  b.materials=[row['asset']]
 bpy.ops.mesh.primitive_uv_sphere_add()
 obj=bpy.context.object;obj.data.materials.append(b.materials[0])
 assert obj.active_material.library is None and len(obj.active_material.node_tree.links)==len(links)
 print('VALID',key,flush=True)
