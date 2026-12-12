"""Build the four comparison labs using Blender 4.3. Run from a fresh background process."""
import bpy,sys,math,itertools
import numpy as np
from pathlib import Path
from mathutils import Vector
from math import pi,sin,cos
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'materials'))
from studio import rgb,paint,aim,shape,rigs,mesh
for folder in ['images','assets']:(D/folder).mkdir(exist_ok=True)

def new(t,x,y,label=''):
 n=tree.nodes.new('ShaderNode'+t);n.location=(x,y);n.label=label;n.width=190
 return n
def wire(a,b):tree.links.new(a,b)
def surface(name,c,r,m=0):
 global tree,p,end
 mat=paint(name,c,r,m);tree=mat.node_tree
 p=tree.nodes.get('Principled BSDF');end=tree.nodes.get('Material Output')
 p.location=(260,200);end.location=(630,200)
 return mat
def start(bg):
 global s
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.context.preferences.filepaths.save_version=0
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=6
 s.cycles.device='CPU';s.cycles.use_denoising=True;s.cycles.max_bounces=4
 s.cycles.denoiser='OPENIMAGEDENOISE'
 if hasattr(s.cycles,'denoising_use_gpu'):s.cycles.denoising_use_gpu=False
 s.render.resolution_x=720;s.render.resolution_y=540;s.render.resolution_percentage=100
 s.render.use_stamp=False;s.render.filepath='//render/'
 s.render.image_settings.file_format='WEBP';s.render.image_settings.quality=95
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True
 s.world.node_tree.nodes.get('Background').inputs[1].default_value=.32
 bpy.ops.mesh.primitive_plane_add(size=200)
 bpy.context.object.data.materials.append(paint('床',bg,.83))
def stage(obj,z,width,height,rig,strip=None):
 bpy.ops.object.camera_add(location=(1.45,-6,height+z));cam=bpy.context.object;s.camera=cam
 aim(cam,z);cam.data.lens=36*(cam.location-Vector((0,0,z))).length/width
 for i,(pos,power,w,h,col) in enumerate(rigs[rig]):
  bpy.ops.object.light_add(type='AREA',location=pos)
  l=bpy.context.object;aim(l,z);l.name=['主光','副光','補助光'][i]
  l.data.shape='RECTANGLE';l.data.size=strip if i==0 and strip else w
  l.data.size_y=h;l.data.energy=power;l.data.color=rgb(col)
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
def strip_metadata(path):
 b=path.read_bytes()
 assert b[:4]==b'\x89PNG'
 i=8;parts=[b[:8]]
 while i<len(b):
  length=int.from_bytes(b[i:i+4],'big')+12
  chunk=b[i:i+length]
  if chunk[4:8] not in (b'tEXt',b'zTXt',b'iTXt'):parts.append(chunk)
  i+=length
 path.write_bytes(b''.join(parts))

def save(name,blend=True):
 bpy.ops.render.render()
 bpy.data.images['Render Result'].save_render(str(D/'images'/(name+('.webp' if blend else '.png'))))
 if not blend:strip_metadata(D/'images'/(name+'.png'))
 if blend:
  s.render.image_settings.file_format='PNG';s.cycles.samples=24
  bpy.ops.wm.save_as_mainfile(filepath=str(D/'assets'/(name+'.blend')),compress=True)
 print('DONE',name,flush=True)
def coords(name,a,b,c):
 start('928875')
 mat=surface('座標の比較','fff3d8',.38)
 if a==0:
  bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=1,location=(0,0,1))
  ob=bpy.context.object;bpy.ops.object.shade_smooth();z,w,h=1,3.2,1.9
 elif a==1:
  bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.61,depth=2.35,location=(0,0,1.175))
  ob=bpy.context.object;z,w,h=1.175,3.95,2.35
  mod=ob.modifiers.new('面取り','BEVEL');mod.width=.06;mod.segments=5
  ob.modifiers.new('法線','WEIGHTED_NORMAL')
 else:
  nu=96
  v=[(x, .37*sin(3*x),z) for i in range(nu+1) for x in [(i/nu-.5)*3] for z in (0,1.76)]
  ob=mesh('波板',v,[(i,i+2,i+3,i+1) for i in range(0,nu*2,2)],mat)
  uv=ob.data.uv_layers.new()
  for j,loop in enumerate(ob.data.loops):
   i=loop.vertex_index;uv.data[j].uv=((i//2)/nu,i%2)
  ob.modifiers.new('厚み','SOLIDIFY').thickness=.035;z,w,h=.88,3.9,1.7
 if not ob.data.materials:ob.data.materials.append(mat)
 ob.name=['球','円柱','波板'][a]
 tex=new('TexCoord',-550,230);check=new('TexChecker',-210,220,'市松の間隔')
 check.inputs[1].default_value=(*rgb('123f40'),1);check.inputs[2].default_value=(*rgb('f8cf91'),1)
 check.inputs['Scale'].default_value=[5,10][c]
 wire(tex.outputs[['Generated','Object','UV'][b]],check.inputs[0]);wire(check.outputs[0],p.inputs['Base Color'])
 stage(ob,z,w,h,'soft');save(name)
def mask(name,a,b,c):
 start(['8f8271','85745e','807971'][a])
 base=['17455a','9a6746','ba764d'][a];top=['cd8a4d','37572d','623423'][a]
 mat=surface(['塗装と銅','砂岩と苔','乾いた土と濡れた土'][a],base,[.27,.68,.81][a])
 obj,z,w,h=shape(['tin','drop','tile'][a],mat)
 obj.name='表面';p.location=(15,460);p.width=220;end.location=(720,200)
 other=new('BsdfPrincipled',15,-180,'白の材質' if not c else '黒の材質')
 other.inputs['Base Color'].default_value=(*rgb(top),1);other.inputs['Metallic'].default_value=1 if a==0 else 0
 other.inputs['Roughness'].default_value=[.22,.92,.105][a]
 if a==2:other.inputs['Coat Weight'].default_value=.56
 tex=new('TexCoord',-1030,350);noise=new('TexNoise',-770,350,'分布')
 wire(tex.outputs['Generated'],noise.inputs[0]);noise.inputs['Scale'].default_value=4.8;noise.inputs['Detail'].default_value=5
 r=new('ValToRGB',-490,360,'境界');r.width=262
 threshold=[.41,.5,.59][b];stops=r.color_ramp.elements
 for j,e in enumerate(stops):
  e.position=threshold+(j-.5)*.045;e.color=(*([float(j^c)]*3),1)
 wire(noise.outputs['Fac'],r.inputs[0])
 m=new('MixShader',415,270,'白で下の材質')
 wire(p.outputs[0],m.inputs[1]);wire(other.outputs[0],m.inputs[2]);wire(r.outputs[0],m.inputs[0]);wire(m.outputs[0],end.inputs[0])
 if a:
  grain=new('TexNoise',-770,-185);grain.inputs['Scale'].default_value=82;wire(tex.outputs['Generated'],grain.inputs[0])
  bump=new('Bump',-466,-168);bump.inputs['Strength'].default_value=.47;bump.inputs['Distance'].default_value=.016
  wire(grain.outputs['Fac'],bump.inputs['Height']);wire(bump.outputs[0],(other if a==1 else p).inputs['Normal'])
 stage(obj,z,w,h,['strip','rake','sky'][a]);save(name)
 only=new('Emission',460,0);wire(r.outputs[0],only.inputs[0]);wire(only.outputs[0],end.inputs[0])
 s.view_settings.view_transform='Standard';s.view_settings.look='None';s.cycles.samples=2;s.cycles.use_denoising=False
 for o in s.objects:
  if o!=obj and o!=s.camera:o.hide_render=True
 save(name+'-mask',False)
def light(name,a,b,c):
 start('665f59')
 mat=surface(['黄銅','青磁','黒漆'][a],['e2a252','65a999','241521'][a],[.085,.285,.58][b],1 if a==0 else 0)
 obj,z,w,h=shape(['orb','vase','bowl'][a],mat)
 obj.name='反射の見本';stage(obj,z,w,h,'strip',[.24,1.15,3.6][c]);save(name)

def relief(name,a,b,c):
 start('544a40')
 mat=surface('浮き彫り','c88553',.38,.35)
 bpy.ops.mesh.primitive_plane_add(size=2.7,location=(0,0,.21))
 obj=bpy.context.object;obj.name='浮き彫り'
 obj.data.materials.append(mat)
 size=512; y,x=np.mgrid[:size,:size];u=(x+.5)/size;v=(y+.5)/size
 field=(.5+.5*np.cos(2*pi*6*u))*(.5+.5*np.cos(2*pi*6*v))
 field=np.sqrt(field+.003);field=field-field.min()
 amount=[.042,.145][c]
 if a==1:
  dy,dx=np.gradient(field,2.7/size)
  buf=np.stack([-dx*amount,-dy*amount,np.ones_like(dx)],axis=-1)
  buf=.5+.5*buf/np.linalg.norm(buf,axis=-1,keepdims=True)
 else:buf=np.repeat(field[:,:,None],3,axis=2)
 img=bpy.data.images.new('凹凸データ',width=size,height=size,alpha=False)
 img.colorspace_settings.name='Non-Color'
 pixels=np.ones((size,size,4),dtype=np.float32);pixels[:,:,:3]=buf
 img.pixels.foreach_set(pixels.ravel());img.pack()
 uv=new('TexCoord',-840,220);tex=new('TexImage',-555,220);tex.image=img
 wire(uv.outputs['UV'],tex.inputs['Vector'])
 if a==0:
  n=new('Bump',-152,120);n.inputs['Distance'].default_value=amount
  wire(tex.outputs['Color'],n.inputs['Height']);wire(n.outputs[0],p.inputs['Normal'])
 elif a==1:
  n=new('NormalMap',-152,120);wire(tex.outputs['Color'],n.inputs['Color']);wire(n.outputs[0],p.inputs['Normal'])
 else:
  mod=obj.modifiers.new('細分化','SUBSURF');mod.subdivision_type='SIMPLE';mod.levels=6;mod.render_levels=9
  n=new('Displacement',-114,-240);n.inputs['Scale'].default_value=amount;n.inputs['Midlevel'].default_value=0
  mat.displacement_method='DISPLACEMENT'
  wire(tex.outputs['Color'],n.inputs['Height']);wire(n.outputs[0],end.inputs['Displacement'])
 stage(obj,.24,[4.45,4.2][b],[7.3,1.1][b],'rake')
 save(name)
groups={'coords':(coords,3,3,2),'mask':(mask,3,3,2),'relief':(relief,3,2,2),'light':(light,3,3,3)}
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for key,(func,*sizes) in groups.items():
 for a,b,c in itertools.product(*(range(n) for n in sizes)):
  name=f'{key}-{a}{b}{c}'
  if not args or key in args or name in args:func(name,a,b,c)
