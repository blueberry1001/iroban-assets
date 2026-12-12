"""Small Blender modelling tools. Dimensions are in metres, Z up."""
import bpy
import math
import random
from math import pi, sin, cos, sqrt, radians, tau
from mathutils import Vector

# Ink, chalk, vermilion, blue-green, ochre, sage, plum, slate.
SWATCHES = ['202d34','f2dfb3','c85136','488689','d4a046','799275','905a65','547384']
def linear(s):
    c = int(s,16)/255
    return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4

def materials():
    global palette
    palette = []
    for i,h in enumerate(SWATCHES):
        c = [linear(h[j:j+2]) for j in (0,2,4)]
        m = bpy.data.materials.new(['Ink','Chalk','Vermilion','Teal','Ochre','Sage','Plum','Slate'][i])
        m.diffuse_color = (*c,1)
        m.use_nodes = True
        tree = m.node_tree
        tree.nodes.clear()
        diff = tree.nodes.new('ShaderNodeBsdfDiffuse')
        rgb = tree.nodes.new('ShaderNodeShaderToRGB')
        band = tree.nodes.new('ShaderNodeValToRGB')
        band.color_ramp.interpolation = 'CONSTANT'
        band.color_ramp.elements.remove(band.color_ramp.elements[1])
        for j,(pos,gain) in enumerate([(0,.50),(.31,.78),(.64,1)]):
            e = band.color_ramp.elements.new(pos) if j else band.color_ramp.elements[0]
            e.color = (*[min(1,v*gain) for v in c],1)
        em = tree.nodes.new('ShaderNodeEmission')
        out = tree.nodes.new('ShaderNodeOutputMaterial')
        for j,n in enumerate([diff,rgb,band,em,out]):
            n.location=(j*220,0)
        for a,b in [(diff,rgb),(rgb,band),(band,em),(em,out)]:
            tree.links.new(a.outputs[0],b.inputs[0])
        palette.append(m)

def paint(o,m):
    if o.data and hasattr(o.data,'materials'):
        o.data.materials.append(palette[m])
    return o

def mesh(name,verts,faces,m):
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts,[],faces)
    d.update()
    o = bpy.data.objects.new(name,d)
    bpy.context.collection.objects.link(o)
    return paint(o,m)

def cube(name,p,size,m,angle=0,bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p)
    o = bpy.context.object
    o.name=name
    for v in o.data.vertices:
        for k in range(3): v.co[k]*=size[k]
    o.rotation_euler.z=angle
    if bevel:
        b=o.modifiers.new('Edge radius','BEVEL'); b.width=bevel; b.segments=2
    return paint(o,m)

def ball(name,p,scale,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=p)
    o=bpy.context.object; o.name=name; o.scale=scale
    for poly in o.data.polygons: poly.use_smooth=True
    return paint(o,m)

def tube(name,pts,r,m,closed=False):
    d=bpy.data.curves.new(name,'CURVE'); d.dimensions='3D'
    d.resolution_u=1; d.bevel_depth=r; d.bevel_resolution=2
    s=d.splines.new('POLY'); s.points.add(len(pts)-1)
    for a,b in zip(s.points,pts): a.co=(*b,1)
    s.use_cyclic_u=closed
    o=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(o)
    return paint(o,m)

def rod(name,a,b,r,m):
    mid=(Vector(a)+Vector(b))*.5
    v=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=v.length,location=mid)
    o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    return paint(o,m)

def lathe(name,p,profile,m,n=40):
    v=[(r*cos(i*tau/n),r*sin(i*tau/n),z) for r,z in profile for i in range(n)]
    f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(profile)-1) for i in range(n)]
    f+=[tuple(reversed(range(n))),tuple(range((len(profile)-1)*n,len(profile)*n))]
    o=mesh(name,v,f,m);o.location=p
    return o

def plate(name,pts,m,y=0,depth=.12):
    # Outline in XZ, extruded along Y.
    n=len(pts); v=[(x,yy,z) for yy in (y-depth/2,y+depth/2) for x,z in pts]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    f += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,v,f,m)

def ring(name,p,r,t,m,axis='Z'):
    x,y,z=p
    if axis=='Y': pts=[(x+r*cos(i*tau/64),y,z+r*sin(i*tau/64)) for i in range(64)]
    else: pts=[(x+r*cos(i*tau/64),y+r*sin(i*tau/64),z) for i in range(64)]
    return tube(name,pts,t,m,True)

def disk(name,p,r,d,m):
    x,y,z=p
    return rod(name,(x,y-d/2,z),(x,y+d/2,z),r,m)

def empty(name,p):
    o=bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(o); o.location=p
    return o

def keys(o,prop,axis,frames):
    for f,v in frames:
        getattr(o,prop)[axis]=v
        o.keyframe_insert(data_path=prop,index=axis,frame=f)
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation='BEZIER'

def arc(name,c,r,a,b,m,y=0,width=.025):
    x,z=c
    return tube(name,[(x+r*cos(a+(b-a)*i/48),y,z+r*sin(a+(b-a)*i/48)) for i in range(49)],width,m)

def link_shape(obj,pivot):
    bpy.context.view_layer.update()
    world=obj.matrix_world.copy();obj.parent=pivot;obj.matrix_world=world

def zig(name,coords,m,y=-.1,r=.022):
    return tube(name,[(x,y,z) for x,z in coords],r,m)

def flat(name,pts,m):
    return mesh(name,pts,[tuple(range(len(pts)))],m)

