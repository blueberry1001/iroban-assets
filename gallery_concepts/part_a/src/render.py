"""Upstream EEVEE renderer, with a scene-only entry point for asset packaging.
The exact original source is kept in upstream/render.py.
"""
import json
import math
import os
import sys
import bpy
from mathutils import Vector
from pathlib import Path
root = Path(__file__).resolve().parent
catalog = json.loads((root.parent / 'metadata' / 'eevee-001-050.json').read_text(encoding='utf8'))

def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def material(name, spec, palette):
    col, rough, metal, coat, grain = spec
    col = palette.get(col, col).removeprefix('#')
    rgb = [int(col[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    t = m.node_tree
    p = t.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    if grain:
        n = t.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = grain[0]
        bump = t.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = grain[1]
        bump.inputs['Distance'].default_value = grain[2]
        t.links.new(n.outputs['Fac'], bump.inputs['Height'])
        t.links.new(bump.outputs['Normal'], p.inputs['Normal'])
    return m

def custom_surface(shape):
    from math import pi, sin, cos
    verts = []
    faces = []
    if shape == 'sweep':
        profile = [(-40,0)] + [(sin(i*pi/96),1-cos(i*pi/96)) for i in range(49)] + [(1,7)]
        for y,z in profile:
            for x in (-.5,.5):
                verts.append((x,y,z))
        faces=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(len(profile)-1)]
    elif shape == 'pleated':
        for i in range(201):
            u = i / 200
            for h in (0, 1):
                verts.append((u - 0.5, 0.45 * cos(u * 24 * pi) * (1 - 0.25 * h), h - 0.5))
        faces = [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(200)]
    else:
        if shape == 'bowl':
            profile = [(0.17, 0), (0.24, 0.04), (0.32, 0.16), (0.4, 0.42), (0.49, 0.91), (0.5, 0.98), (0.489, 1), (0.475, 0.98), (0.46, 0.9), (0.37, 0.43), (0.3, 0.22), (0.2, 0.11), (0, 0.11)]
            rings = 73
            for i in range(rings):
                a = i * 2 * pi / (rings - 1)
                for r, z in profile:
                    verts.append((r * cos(a), r * sin(a), z))
            k = len(profile)
        else:
            k = 12
            rings = 65
            for i in range(rings):
                a = i * pi / (rings - 1)
                for j in range(k):
                    b = 2 * pi * j / k
                    r = 0.47 + 0.034 * cos(b)
                    verts.append((r * cos(a), 0.49 * sin(b), r * sin(a)))
        faces = [(i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(rings - 1) for j in range(k if shape == 'arch' else k - 1)]
    mesh = bpy.data.meshes.new(shape)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    o = bpy.data.objects.new(shape, mesh)
    bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    for p in mesh.polygons:
        p.use_smooth = True

def build(item, palette, output, render_image=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 12
    scene.world = bpy.data.worlds.new('Ambient')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = item['world_strength']
    scene.view_settings.view_transform = 'AgX'
    mats = {k: material(k, v, palette) for k, v in item['materials'].items()}
    objects = []
    for shape, pos, dim, rot, key, bevel in item['geometry']:
        if shape == 'box':
            bpy.ops.mesh.primitive_cube_add(size=1)
        elif shape == 'tube':
            bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.5, depth=1)
        elif shape == 'ball':
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.5)
        elif shape == 'ring':
            bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=16, major_radius=0.4, minor_radius=0.1)
        elif shape == 'cone':
            bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.5, radius2=0.18, depth=1)
        elif shape in ('arch', 'bowl', 'pleated', 'sweep'):
            custom_surface(shape)
        else:
            raise ValueError(f'Unknown geometry {shape}')
        o = bpy.context.object
        o.location = pos
        o.scale = dim
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.rotation_euler = tuple((math.radians(x) for x in rot))
        if bevel:
            mod = o.modifiers.new('Edge radius', 'BEVEL')
            mod.width = bevel
            mod.segments = 3
            mod = o.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
        if shape in ('ball', 'ring'):
            for f in o.data.polygons:
                f.use_smooth = True
        if shape in ('tube', 'cone'):
            for f in o.data.polygons:
                f.use_smooth = len(f.vertices) == 4
        o.data.materials.append(mats[key])
        objects.append(o)
    for typ, pos, target, power, sx, sy, color in item['lights']:
        data = bpy.data.lights.new(typ, typ)
        o = bpy.data.objects.new(typ, data)
        scene.collection.objects.link(o)
        o.location = pos
        aim(o, target)
        data.energy = power
        data.color = color
        if typ == 'AREA':
            data.shape = 'RECTANGLE'
            data.size = sx
            data.size_y = sy
        if typ == 'SUN':
            data.angle = math.radians(sx)
        if typ == 'SPOT':
            data.spot_size = math.radians(sx)
            data.spot_blend = sy
            data.shadow_soft_size = 0.06
    pos, target, lens = item['camera']
    bpy.ops.object.camera_add(location=pos)
    cam = bpy.context.object
    aim(cam, target)
    cam.data.lens = lens
    scene.camera = cam
    scene.render.resolution_x = 480
    scene.render.resolution_y = 360
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(output)
    if render_image and os.environ.get('EEVEE_BLEND_DIR'):
        destination = Path(os.environ['EEVEE_BLEND_DIR']).resolve()
        destination.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(destination / (output.stem + '.blend')))
    if render_image:
        bpy.ops.render.render(write_still=True)
    return scene, objects
if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    palette = json.loads(os.environ.get('ASSET_PALETTE', '{}'))
    for row in catalog['items']:
        if not args or row['number'] in args:
            path = Path(os.environ.get('EEVEE_OUTPUT_DIR', root.parent / 'previews')) / (row['number'] + '.png')
            path.parent.mkdir(parents=True, exist_ok=True)
            build(row['detail'], row['detail']['default_palette'] | palette, path)
