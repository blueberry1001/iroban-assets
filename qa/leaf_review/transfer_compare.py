"""Render the three actual receiver mesh states with one fixed Blender camera.
blender -b --factory-startup -P transfer_compare.py -- IROBAN-Assets-v1.8.0.zip transfer_compare.png
Requires transfer.py alongside this script, Pillow, and Noto Sans CJK JP.
"""
import math
from pathlib import Path
import sys
import tempfile
import zipfile

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parent))
import transfer


def pigment(name, color, emission=False):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    if emission:
        ink=mat.node_tree.nodes.new("ShaderNodeEmission")
        ink.inputs["Color"].default_value=(*color,1)
        mat.node_tree.links.new(ink.outputs[0],mat.node_tree.nodes["Material Output"].inputs[0])
    else:
        bsdf=mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value=(*color,1)
        bsdf.inputs["Roughness"].default_value=.85
    return mat


def stage(obj):
    scene=bpy.context.scene
    scene.render.engine="BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples=8
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.dither_intensity=0
    scene.render.resolution_x,scene.render.resolution_y=920,252
    scene.render.resolution_percentage=100
    obj.data.materials.append(pigment("Metal",(.20,.52,.48)))
    obj.data.materials.append(pigment("Crown",(.98,.70,.28)))
    for face in obj.data.polygons:
        face.material_index=int(all(obj.data.vertices[i].co.z>.91 for i in face.vertices))
    target=Vector((2.10,0,.47))
    camera=bpy.data.cameras.new("Same orthographic view")
    camera.type,camera.ortho_scale="ORTHO",5.58
    scene.camera=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(scene.camera)
    scene.camera.location=target+Vector((1.20,-9,3.65))
    scene.camera.rotation_euler=(target-scene.camera.location).to_track_quat("-Z","Y").to_euler()
    world=bpy.data.worlds.new("Paper")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(.93,.916,.862,1)
    scene.world=world
    lamp=bpy.data.lights.new("Upper left","SUN")
    lamp.energy,lamp.angle=2.75,math.radians(8)
    light=bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(light)
    light.rotation_euler=Vector((3,4,-6)).to_track_quat("-Z","Y").to_euler()
    return scene,pigment("Edge",(.031,.083,.087),True)


def edge_trace(obj, ink):
    # Polylines use actual evaluated corner positions. Occluded edges stay hidden.
    parts=transfer.sample(obj)
    curve=bpy.data.curves.new("Evaluated edges","CURVE")
    curve.dimensions="3D"
    curve.bevel_depth,curve.bevel_resolution=.0046,1
    for verts in parts.values():
        for indices in ([0,1,2,3,0],[16,17,18,19,16],*(list(range(i,20,4)) for i in range(4))):
            line=curve.splines.new("POLY")
            line.points.add(len(indices)-1)
            for p,i in zip(line.points,indices): p.co=(*verts[i],1)
    drawing=bpy.data.objects.new(curve.name,curve)
    bpy.context.scene.collection.objects.link(drawing)
    curve.materials.append(ink)
    return drawing


def assemble(images, output):
    paper="#f7f6ef"; ink="#183735"
    canvas=Image.new("RGB",(1190,820),paper)
    d=ImageDraw.Draw(canvas)
    fontdir=Path("/usr/share/fonts/opentype/noto")
    def font(size,bold=False):
        return ImageFont.truetype(str(fontdir/("NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc")),size,index=0)
    labels=[("強さ 0","変形前の形"),("個体ID 接続","フィンごとに反る"),("ID 未接続","先端の四隅がずれる")]
    for i,(image,(title,detail)) in enumerate(zip(images,labels)):
        y=18+i*267
        canvas.paste(image,(250,y))
        d.text((30,y+79),title,font=font(31,True),fill=ink)
        d.text((31,y+129),detail,font=font(20),fill="#446563")
        if i: d.line([(26,y-8),(1168,y-8)],fill="#c9cfc8",width=2)
    canvas.save(output)


def run(package, output):
    with tempfile.TemporaryDirectory(prefix="leaf-transfer-picture-") as tmp:
        tmp=Path(tmp)
        with zipfile.ZipFile(package) as z: donor=Path(z.extract("IROBAN-Assets/IROBAN-Assets.blend",tmp))
        transfer.receiver()
        obj=bpy.data.objects[transfer.RECEIVER]
        tree=obj.modifiers[0].node_group
        bpy.ops.wm.append(filename=transfer.SOURCE,directory=str(donor)+"/NodeTree/",link=False)
        random,_=transfer.paste_pair(bpy.data.node_groups[transfer.SOURCE],tree)
        scene,ink=stage(obj)
        images=[]
        for index,strength in enumerate((0.,1.,1.)):
            transfer.set_controls(obj,7,strength)
            if index==2: tree.links.remove(random.inputs["ID"].links[0])
            draw=edge_trace(obj,ink)
            scene.render.filepath=str(tmp/f"state-{index}.png")
            bpy.ops.render.render(write_still=True)
            with Image.open(scene.render.filepath) as im: images.append(im.convert("RGB"))
            bpy.data.objects.remove(draw,do_unlink=True)
        assemble(images,output)


if __name__=="__main__":
    run(*(Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:]))
