"""Validate imported materials and extract actual shader connections. Run with Blender -b --factory-startup."""
from pathlib import Path
import bpy,json
D=Path(__file__).resolve().parent
# Export the evaluated socket defaults and links, independent of UI language.
names={'BSDF_PRINCIPLED':'プリンシプルBSDF','OUTPUT_MATERIAL':'マテリアル出力','MAPPING':'マッピング','TEX_COORD':'テクスチャ座標','TEX_NOISE':'ノイズテクスチャ','TEX_WAVE':'波テクスチャ','TEX_VORONOI':'ボロノイ','LAYER_WEIGHT':'レイヤーウェイト','SEPXYZ':'XYZ 分離','BUMP':'バンプ','MAP_RANGE':'範囲マッピング','VALTORGB':'カラーランプ','VOLUME_ABSORPTION':'ボリューム吸収'}
ops={'GREATER_THAN':'大きい','PINGPONG':'ピンポン','MULTIPLY':'乗算'}
ports={'Color':'カラー','Fac':'係数','Normal':'ノーマル','Vector':'ベクトル','Value':'値','Base Color':'ベースカラー','Roughness':'粗さ','Generated':'生成','Surface':'サーフェス','Volume':'ボリューム','Height':'高さ','Distance':'距離','Result':'結果','Facing':'向き','Emission Color':'放射カラー','Metallic':'メタリック'}
props={'Scale':'スケール','Detail':'細かさ','Roughness':'粗さ','Distortion':'歪み','Randomness':'ランダム度','Strength':'強さ','Distance':'距離','Blend':'ブレンド','Density':'密度','Metallic':'メタリック','Coat Weight':'コートのウェイト','Coat Roughness':'コートの粗さ','Anisotropic':'異方性','Anisotropic Rotation':'異方性の回転','IOR':'IOR','Transmission Weight':'伝播のウェイト','Emission Strength':'放射の強さ','Subsurface Weight':'サブサーフェスのウェイト','Subsurface Scale':'散乱スケール','Sheen Weight':'シーンのウェイト','Thin Film Thickness':'薄膜の厚さ (nm)','From Min':'変換元の最小','From Max':'変換元の最大','To Min':'変換先の最小','To Max':'変換先の最大','Detail Scale':'細部のスケール','Detail Roughness':'細部の粗さ','Lacunarity':'ラクナリティ','Thin Film IOR':'薄膜の IOR'}
def fmt(v):
 return ' / '.join(f'{x:.5g}' for x in v) if hasattr(v,'__len__') else f'{v:.5g}'
def hexcode(v):
 return '#'+''.join(f'{round(255*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055)):02X}' for x in v[:3])
def graph(mat):
 t=mat.node_tree
 nodes=[n for n in t.nodes if any(x.is_linked for x in [*n.inputs,*n.outputs])]
 out=[]
 for n in nodes:
  kind=n.type;values={}
  name=names.get(kind)
  if kind=='MATH':
   name='数式・'+ops[n.operation]
   if not n.inputs[1].is_linked:values[{'MULTIPLY':'倍率','GREATER_THAN':'しきい値','PINGPONG':'スケール'}[n.operation]]=fmt(n.inputs[1].default_value)
  elif kind=='TEX_NOISE':values.update({'次元':n.noise_dimensions,'タイプ':'fBM','正規化':'オン' if n.normalize else 'オフ'})
  elif kind=='TEX_VORONOI':values.update({'次元':n.voronoi_dimensions,'特徴':'辺との距離' if n.feature=='DISTANCE_TO_EDGE' else 'F1'})
  elif kind=='TEX_WAVE':values.update({'種類':'リング '+n.rings_direction if n.wave_type=='RINGS' else '帯 '+n.bands_direction,'波形':'サイン'})
  elif kind=='VOLUME_ABSORPTION':values['カラー']=hexcode(n.inputs[0].default_value)
  elif kind=='VALTORGB':values['補間']='リニア'
  elif kind=='MAPPING':values['タイプ']='ポイント'
  elif kind=='MAP_RANGE':values['補間']='リニア'
  elif kind=='BUMP':values['反転']='オン' if n.invert else 'オフ'
  for x in n.inputs:
   if x.is_linked or not x.enabled or x.name not in props or kind=='MATH':continue
   if kind=='BSDF_PRINCIPLED':
    if x.name=='Coat Roughness' and not n.inputs['Coat Weight'].default_value:continue
    if x.name=='Thin Film IOR' and not n.inputs['Thin Film Thickness'].default_value:continue
    if x.name=='Subsurface Scale' and not n.inputs['Subsurface Weight'].default_value:continue
    if x.name not in ('Roughness','Metallic','IOR') and not x.default_value:continue
   values[props[x.name]]=fmt(x.default_value)
  assert name,kind
  out.append(dict(type=kind,name=name,role=n.label,params=values))
 edges=[]
 for l in t.links:
  def port(sock):
   if sock.node.type=='MATH' and not sock.is_output:return '値 '+str(list(sock.node.inputs).index(sock)+1)
   return ports.get(sock.name,sock.name)
  edges.append([nodes.index(l.from_node),port(l.from_socket),nodes.index(l.to_node),port(l.to_socket),l.from_socket.type])
 return dict(nodes=out,edges=edges)

def endpoint(node,socket):
 names={'BSDF_PRINCIPLED':'BSDF','OUTPUT_MATERIAL':'出力','MAPPING':'マッピング','TEX_COORD':'テクスチャ座標','TEX_NOISE':'ノイズ','TEX_WAVE':'波','TEX_VORONOI':'ボロノイ','LAYER_WEIGHT':'レイヤーウェイト','SEPXYZ':'XYZ分離','MATH':'乗算','BUMP':'バンプ','MAP_RANGE':'範囲マッピング','VALTORGB':'カラーランプ','VOLUME_ABSORPTION':'ボリューム吸収'}
 sockets={'Color':'カラー','Fac':'係数','Normal':'ノーマル','Vector':'ベクトル','Value':'値','Base Color':'ベースカラー','Roughness':'粗さ','Generated':'生成','Surface':'サーフェス','Volume':'ボリューム','Height':'高さ','Distance':'距離','Result':'結果','Facing':'向き','Emission Color':'放射カラー'}
 name='数式・'+ops[node.operation] if node.type=='MATH' else names[node.type]
 if node.label in ('微細な肌','緯糸','肌の凹凸','模様の凹凸'):name+='・'+node.label
 return [name,sockets.get(socket.name,socket.name)]
for path in sorted((D/'assets').glob('*.blend')):
 key=path.stem
 if not (D/'lessons'/(key+'.json')).exists():continue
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
 row['graph']=graph(mat)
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
