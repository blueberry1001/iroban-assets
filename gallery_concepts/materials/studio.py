"""Blender 4.3: blender -b --factory-startup -P studio.py -- 051 052"""
from pathlib import Path
from math import sin,cos,pi,exp
import bpy,sys,json
from mathutils import Vector
D=Path(__file__).resolve().parent
for sub in ['assets','previews','compare','lessons']:(D/sub).mkdir(exist_ok=True)
pref=bpy.context.preferences.addons['cycles'].preferences
try:
 pref.compute_device_type='OPTIX'
 pref.refresh_devices()
 for d in pref.devices:d.use=d.type=='OPTIX'
 gpu=any(d.use for d in pref.devices)
except TypeError:gpu=False

def rgb(h):
 return tuple(((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in (int(h[i:i+2],16)/255 for i in (0,2,4)))
def paint(name,h,r=.6,m=0):
 mat=bpy.data.materials.new(name);mat.use_nodes=True
 p=mat.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*rgb(h),1)
 p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
 return mat
def aim(o,z):
 o.rotation_euler=(Vector((0,0,z))-o.location).to_track_quat('-Z','Y').to_euler()
def mesh(name,v,f,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
 obj=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(obj)
 me.materials.append(mat)
 for face in me.polygons:face.use_smooth=True
 return obj
def lathe(profile,mat):
 v=[];f=[];N=128
 for j,(r,z) in enumerate(profile):
  for i in range(N):
   a=2*pi*i/N;v.append((r*cos(a),r*sin(a),z))
   k=j*N+i;l=j*N+(i+1)%N
   if j:f.append((k-N,l-N,l,k))
 o=mesh('器',v,f,mat)
 mod=o.modifiers.new('曲面','SUBSURF');mod.levels=1;mod.render_levels=2
 return o
def card(mat,z,w,h,depth,angle=0):
 bpy.ops.mesh.primitive_cube_add(location=(0,0,z))
 o=bpy.context.object;o.dimensions=(w,h,depth)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.rotation_euler.z=angle;o.data.materials.append(mat)
 mod=o.modifiers.new('面取り','BEVEL');mod.width=min(.055,depth*.25);mod.segments=6
 o.modifiers.new('面の法線','WEIGHTED_NORMAL')
 return o
def shape(style,mat):
 if style=='drop':
  return lathe([(.001,0),(.7,0),(.86,.03),(.98,.19),(1.04,.43),(.97,.7),(.76,.89),(.42,1.02),(.001,1.065)],mat),.5,3.08,3.1
 if style=='flask':
  return lathe([(.001,0),(.68,0),(.74,.04),(.75,.12),(.75,1.32),(.73,1.47),(.58,1.59),(.24,1.68),(.23,1.77),(.23,2.04),(.26,2.05),(.26,2.14),(.17,2.14),(.17,1.66),(.59,1.5),(.68,1.38),(.68,.18),(.001,.18)],mat),1,3.5,1.96
 if style=='cloth':
  n=110;v=[];f=[]
  for j in range(n):
   for i in range(n):
    x=i/(n-1)*3.5-1.75;y=j/(n-1)*2.7-1.35
    v.append((x,y,.32+.155*sin(6*x+1.4*sin(y*1.5)+y)+.09*cos(4*x-3*y)+.035*sin(11*x+y*2)))
    k=j*n+i
    if i*j:f.append((k-n-1,k-n,k,k-1))
  o=mesh('布',v,f,mat);o.modifiers.new('厚さ','SOLIDIFY').thickness=.015
  return o,.31,3.85,4.9
 if style=='tile':
  return card(mat,.18,2.95,2.05,.36,-.12),.2,3.92,5.3
 if style=='orb':
  bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=80,radius=1,location=(0,0,1))
  o=bpy.context.object;o.data.materials.append(mat);bpy.ops.object.shade_smooth()
  return o,1,3.25,2
 if style=='tin':
  o=lathe([(.001,0),(.85,0),(.96,.02),(1,.08),(1,1.12),(.99,1.16),(.96,1.18),(.96,1.2),(1,1.21),(1,1.46),(.98,1.52),(.91,1.54),(.001,1.54)],mat)
  return o,.77,3.35,2.45
 if style=='vase':
  a=[(.001,0),(.52,0),(.56,.02),(.57,.1),(.89,.45),(.97,.94),(.82,1.38),(.36,1.74),(.33,1.88),(.33,2.14),(.34,2.16),(.32,2.18),(.28,2.18),(.27,2.14),(.27,1.85),(.31,1.71),(.76,1.32),(.90,.95),(.8,.46),(.48,.13),(.001,.13)]
  return lathe(a,mat),1.05,3.62,1.94
 if style=='bowl':
  a=[(.001,0),(.46,0),(.49,.02),(.49,.12),(.51,.15),(.95,.24),(1.21,.58),(1.31,1.02),(1.32,1.13),(1.31,1.15),(1.26,1.15),(1.25,1.12),(1.2,.78),(.97,.39),(.59,.25),(.001,.25)]
  return lathe(a,mat),.62,3.68,3.15
 a=[(.001,0),(.72,0),(.78,.04),(.78,.15),(.84,1.75),(.84,1.8),(.82,1.81),(.78,1.81),(.77,1.78),(.71,.24),(.68,.18),(.001,.18)]
 return lathe(a,mat),.89,3.1,2.65

# World coordinates, target at centre of study. Width and height in metres.
rigs={
 'strip':[((-3,-2,3),420,.48,4,'fff1db'),((2,1.8,2.6),480,.36,3,'d5ecff'),((0,-4,4),135,4,3,'ffffff')],
 'soft':[((-2,-2,4),530,3,3,'fff1df'),((2,2,3),370,2,2,'fff7e8')],
 'rake':[((-3,-.7,1.1),340,.55,2,'ffe4c6'),((2,1,4),285,3,2,'d6eeff')],
 'rim':[((-1,2.6,3.1),620,3,2,'fff4da'),((2,-2,3),185,1,3,'ddeaff'),((-3,-1,2),150,.35,3,'ffffff')],
 'duo':[((-2,-1,2),340,1,3,'ff925e'),((2,1,2),475,1.3,3,'62bdff'),((0,-3,4),130,3,3,'fff0ee')],
 'sky':[((0,1,4),550,4,.58,'f4fbff'),((-3,-1,2),280,.6,3,'fff0de'),((3,-1,2),150,1,2,'fffaff')]}
intent={'strip':'細長い面光源を左右でずらす。反射の縦線がどこまで鋭く続くかで粗さを読む。','soft':'広い面で照らし、ハイライトを大きくぼかす。陰の色まで見える明るさを保つ。','rake':'低い位置から面をかすめる。微細な法線の傾きを明暗の差に変え、上の面光源で影を起こす。','rim':'奥の広い光を輪郭に回し、手前は弱くする。透過光と表面反射を別々に読む。','duo':'左右から暖色と寒色を当てる。色が重なる正面と、片側だけが映る端を見比べる。','sky':'横長の天井光を上面に映し、縦の光で側面を切り分ける。'}
def node(kind,x,y,label):
 n=tree.nodes.new('ShaderNode'+kind);n.location=(x,y);n.label=label;n.width=190
 return n
def link(a,b):tree.links.new(a,b)
def ramp(src,colors,x,y,label):
 n=node('ValToRGB',x,y,label);n.width=245;link(src,n.inputs[0])
 r=n.color_ramp;r.elements.remove(r.elements[1])
 for j,(value,h) in enumerate(colors):
  e=r.elements.new(value) if j else r.elements[0];e.position=value;e.color=(*rgb(h),1)
 return n.outputs[0]
def tex(kind,vec,x,y,sz,label):
 n=node(kind,x,y,label);link(vec,n.inputs['Vector']);n.inputs['Scale'].default_value=sz
 return n
def build(idx,line):
 global tree
 key=f'{idx:03}'
 title,style,rig,bg,mode,scale,stretch,palette,rough,metal,coat,bump,extra,change,desc=line.split('|')
 scale,rough,metal,coat,bump=map(float,(scale,rough,metal,coat,bump))
 colors=[(float(a),b) for a,b in (p.split(':') for p in palette.split())]
 bpy.ops.wm.read_factory_settings(use_empty=True)
 if gpu:
  devices=bpy.context.preferences.addons['cycles'].preferences
  devices.compute_device_type='OPTIX';devices.refresh_devices()
  for device in devices.devices:device.use=device.type=='OPTIX'
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=6 if idx<=50 else 8 if idx in (53,74,77) else 6 if idx>=71 else (20 if idx<=60 else 10);s.cycles.use_denoising=True
 s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.max_bounces=10;s.cycles.transmission_bounces=8;s.cycles.sample_clamp_indirect=5
 s.render.resolution_x=640 if idx<=50 or idx>=71 or idx==53 else 800;s.render.resolution_y=s.render.resolution_x*3//4;s.render.resolution_percentage=100;s.render.use_stamp=False
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 world=bpy.data.worlds.new('Studio');s.world=world;world.use_nodes=True
 world.node_tree.nodes.get('Background').inputs[1].default_value=.32
 material=paint(key+' '+title,colors[0][1],rough,metal)
 material.asset_mark();material.asset_data.description=desc
 o,z,width,height=shape(style,material);o.name=title
 bpy.ops.mesh.primitive_plane_add(size=200)
 bpy.context.object.data.materials.append(paint('背景',bg,.79))
 bpy.ops.object.camera_add(location=(1.45,-6,height+z));cam=bpy.context.object;s.camera=cam
 aim(cam,z);cam.data.lens=36*(cam.location-Vector((0,0,z))).length/width
 for j,(pos,power,w,h,col) in enumerate(rigs[rig]):
  bpy.ops.object.light_add(type='AREA',location=pos)
  l=bpy.context.object;aim(l,z);l.name=['主光','副光','補助光'][j]
  l.data.shape='RECTANGLE';l.data.size=w;l.data.size_y=h;l.data.energy=power;l.data.color=rgb(col)
 tree=material.node_tree;p=tree.nodes.get('Principled BSDF');p.location=(320,330);p.width=260
 tree.nodes.get('Material Output').location=(680,330)
 P=p.inputs;P['Coat Weight'].default_value=coat
 info=[f'プリンシプルBSDF の粗さ {rough:g}、メタリック {metal:g}、コートのウェイト {coat:g}。']
 uv=node('TexCoord',-1510,320,'模様の基準')
 mapping=node('Mapping',-1260,320,'模様の比率')
 link(uv.outputs['Generated'],mapping.inputs[0]);vec=mapping.outputs[0]
 mapping.inputs['Scale'].default_value=tuple(map(float,stretch.split()))
 info.append('テクスチャ座標の「生成」→ マッピング（ポイント、スケール XYZ = '+stretch+'）。')
 kinds={'noise':'ノイズ','vein':'ノイズ','edge':'ボロノイ','cell':'ボロノイ','spot':'ボロノイ','wave':'波','ring':'波','weave':'波','band':'波','height':'分離 XYZ','facing':'レイヤーウェイト'}
 if mode=='height':
  f=node('SeparateXYZ',-970,320,'高さ');link(vec,f.inputs[0]);src=f.outputs['Z']
  info.append('マッピング → XYZ分離の Z。底を 0、上端を 1 として高さで塗り分ける。')
 elif mode=='facing':
  f=node('LayerWeight',-970,320,'視線との角度');f.inputs[0].default_value=scale;src=f.outputs['Facing']
  info.append(f'色にはレイヤーウェイトの「向き」を使う（ブレンド {scale:g}）。マッピングは細部用。')
 elif mode in ('edge','cell','spot'):
  f=tex('TexVoronoi',vec,-970,320,scale,'模様の単位')
  f.feature='DISTANCE_TO_EDGE' if mode=='edge' else 'F1'
  src=f.outputs['Color' if mode=='cell' else 'Distance']
  info.append(f'マッピング → ボロノイ（3D、スケール {scale:g}、'+{'edge':'辺との距離の「距離」','cell':'F1 の「カラー」を明度に変換','spot':'F1 の「距離」'}[mode]+'）。')
 elif mode in ('ring','wave','band','weave'):
  f=tex('TexWave',vec,-970,320,scale,'繰り返し')
  f.wave_type='RINGS' if mode=='ring' else 'BANDS';f.bands_direction='Z' if mode=='band' else 'X';f.rings_direction='Z'
  dist=0 if mode=='weave' else 2.4 if mode=='band' else 6
  f.inputs['Distortion'].default_value=dist;src=f.outputs['Fac']
  info.append(f'マッピング → 波テクスチャ（'+{'ring':'リング Z','wave':'帯 X','band':'帯 Z','weave':'帯 X'}[mode]+f'、スケール {scale:g}、歪み {dist:g}）の係数。')
  if mode=='weave':
   other=tex('TexWave',vec,-970,-160,scale,'緯糸');other.bands_direction='Y'
   mix=node('Math',-700,250,'交点');mix.operation='MULTIPLY'
   link(src,mix.inputs[0]);link(other.outputs['Fac'],mix.inputs[1]);src=mix.outputs[0]
   info.append('同じ波を複製して方向を Y に変更。二つの係数を数式の「乗算」で重ねる。')
 else:
  f=tex('TexNoise',vec,-970,320,scale,'色の揺らぎ');src=f.outputs['Fac']
  dist=2.8 if mode=='vein' else .28
  f.inputs['Detail'].default_value=5;f.inputs['Distortion'].default_value=dist
  info.append(f'マッピング → ノイズテクスチャ（3D、スケール {scale:g}、細かさ 5、歪み {dist:g}）の係数。')
 if idx in (1,3,5,7,9,13,15,18,23,25,32,35,38,42,44,47,50):
  layers=node('Math',-685,270,'層の間隔');layers.operation='MULTIPLY'
  layers.inputs[1].default_value=23;link(src,layers.inputs[0])
  bands=node('Math',-685,40,'濃淡の反復');bands.operation='PINGPONG';bands.inputs[1].default_value=1
  link(layers.outputs[0],bands.inputs[0]);src=bands.outputs[0]
  info.append('数式の「乗算」で係数を 23 倍し、別の数式「ピンポン」（スケール 1）で 0〜1 に折り返す。')
 color=ramp(src,colors,-410,350,'色の境界');link(color,P['Base Color'])
 info.append('この出力 → カラーランプの係数 → カラーをベースカラーへ。補間はリニア。左から位置と sRGB を入力。')
 params={'透過':'Transmission Weight','シーン':'Sheen Weight','異方性':'Anisotropic','薄膜':'Thin Film Thickness','IOR':'IOR','散乱':'Subsurface Weight','発光':'Emission Strength','コート粗さ':'Coat Roughness','回転':'Anisotropic Rotation'}
 sockets={'粗さ':P['Roughness'],'コート':P['Coat Weight'],'メタリック':P['Metallic']}
 if '層の間隔' in [n.label for n in tree.nodes]:sockets['層の倍率']=layers.inputs[1]
 if 'Scale' in f.inputs:sockets['スケール']=f.inputs['Scale']
 if mode=='facing':sockets['ブレンド']=f.inputs[0]
 if 'Distortion' in f.inputs:sockets['歪み']=f.inputs['Distortion']
 for opt in extra.split():
  keyname,val=opt.split('=')
  if keyname=='金属境界':
   threshold=node('Math',-375,-400,'地金の露出');threshold.operation='GREATER_THAN'
   link(src,threshold.inputs[0]);threshold.inputs[1].default_value=float(val);link(threshold.outputs[0],P['Metallic'])
   sockets['金属境界']=threshold.inputs[1]
   info.append(f'色分け前の出力 → 数式「大きい」（しきい値 {val}）→ メタリック。しきい値を超えた部分だけ金属になる。')
  elif keyname=='艶':
   a,b=map(float,val.split(','))
   remap=node('MapRange',-400,-10,'粗さの幅')
   link(src,remap.inputs[0]);remap.inputs[3].default_value=a;remap.inputs[4].default_value=b
   link(remap.outputs[0],P['Roughness']);sockets['粗さ上限']=remap.inputs[4]
   info[0]=f'プリンシプルBSDF のメタリック {metal:g}、コートのウェイト {coat:g}。'
   info.append(f'ランプに入る信号を分岐 → 範囲マッピング（0〜1 を {a:g}〜{b:g} に変換）→ 粗さ。')
  elif keyname=='吸収':
   vol=node('VolumeAbsorption',330,-600,'厚みの色');vol.inputs[0].default_value=(*rgb(colors[-1][1]),1);vol.inputs[1].default_value=float(val)
   link(vol.outputs[0],tree.nodes.get('Material Output').inputs['Volume']);sockets[keyname]=vol.inputs[1]
   info.append(f'ボリューム吸収（色 #{colors[-1][1]}、密度 {val}）→ マテリアル出力のボリューム。閉じた厚みのある形に使う。')
  else:
   socket=P[params[keyname]];socket.default_value=float(val);sockets[keyname]=socket
   if keyname=='散乱' and idx in (53,74,77):
    P['Subsurface Scale'].default_value=.42
    info.append('サブサーフェスのスケールを 0.42 m に設定。小さなモデルなら、厚みに比例して距離も短くする。')
   if keyname=='発光':link(color,P['Emission Color'])
   info.append('BSDF の '+params[keyname]+' を '+val+(' nm' if keyname=='薄膜' else '')+' に設定。'+('ランプの色を放射カラーにも接続。' if keyname=='発光' else ''))
 if bump:
  fine=tex('TexNoise',vec,-700,-690,95,'微細な肌')
  normal=node('Bump',-120,-470,'肌の凹凸');normal.inputs['Strength'].default_value=bump;normal.inputs['Distance'].default_value=.012
  link(fine.outputs['Fac'],normal.inputs['Height']);link(normal.outputs[0],P['Normal']);sockets['バンプ']=normal.inputs['Strength']
  info.append(f'マッピング → 別のノイズ（スケール 95）の係数 → バンプの高さ（強さ {bump:g}、距離 0.012 m）→ BSDF のノーマル。')
  if mode in ['edge','weave','spot','ring','wave','band']:
   macro=node('Bump',-120,-140,'模様の凹凸');macro.inputs['Strength'].default_value=.32;macro.inputs['Distance'].default_value=.009
   link(src,macro.inputs['Height']);link(normal.outputs[0],macro.inputs['Normal']);link(macro.outputs[0],P['Normal'])
   info.append('さらにバンプを挟む。前のノーマルをノーマル入力へ、色分け前の係数を高さへ。強さ 0.32、距離 0.009 m。')
 test,value=change.split('=')
 lamp=bpy.data.objects['主光'].data
 attr={'主光の幅':'size','主光の出力':'energy'}.get(test)
 if attr:original=getattr(lamp,attr)
 else:target=sockets[test];original=target.default_value
 def vary(v):
  if attr:setattr(lamp,attr,v)
  else:target.default_value=v
 assert abs(original-float(value))>.0001
 row=dict(id=key,title=title,asset=material.name,category='質感と光',description=desc,kind='Material',controls=f'{test}を {original:.4g} から {value} に変えて比べる。',steps=info,stops=colors,lights=rigs[rig],lighting=intent[rig],target=round(z,3),floor=bg,compare='compare/'+key+'.png',test=test,values=[f'{original:.4g}',value],camera=[list(round(c,3) for c in cam.location),round(cam.data.lens,2)])
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    area.spaces.active.region_3d.view_perspective='CAMERA'
    area.spaces.active.overlay.show_overlays=False
 s.render.filepath='//render/';s.cycles.device='GPU' if gpu and 61<=idx<71 else 'CPU'
 if hasattr(s.cycles,'denoising_use_gpu'):s.cycles.denoising_use_gpu=False
 for folder in ['previews','compare']:
  if folder=='compare':vary(float(value))
  bpy.ops.render.render()
  bpy.data.images['Render Result'].save_render(str(D/folder/(key+'.png')))
 vary(original);s.cycles.device='CPU'
 with bpy.context.temp_override(id=material):
  bpy.ops.ed.lib_id_load_custom_preview(filepath=str(D/'previews'/(key+'.png')))
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'assets'/(key+'.blend')),compress=True)
 (D/'lessons'/(key+'.json')).write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf8')
 print('DONE',key,flush=True)

if __name__=='__main__':
 lines=(D/'studies.txt').read_text(encoding='utf8').splitlines()
 for num in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else range(1,101)):
  build(int(num),lines[int(num)-1])
