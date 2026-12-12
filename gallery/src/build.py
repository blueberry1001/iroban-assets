"""Build numbered native Blender assets and the render used on each gallery card.

blender -b --factory-startup -t 2 --python-exit-code 1 -P gallery/src/build.py -- 1 25
"""
import argparse
import json
import math
import sys
import tempfile
import uuid
from importlib import import_module
from pathlib import Path

import bpy
from mathutils import Vector
from PIL import Image

HERE = Path(__file__).resolve().parent
GALLERY = HERE.parent
sys.path.insert(0, str(HERE))
FAMILIES = [
    ("surfaces", "素材", "Material"), ("lights", "照明", "Collection"),
    ("forms", "造形部品", "Object"), ("panels", "面材・構造", "Object"),
]
DIRECTION = Vector((4, -6.8, 3.1)).normalized()


def family(number):
    index = (number-1)//25
    module, category, kind = FAMILIES[index]
    return import_module(module), category, kind


def catalog_id(category):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "iroban.gallery/catalog/" + category))


def entry(number):
    module, category, kind = family(number)
    title, description, controls = module.SPECS[(number-1)%25]
    key = f"{number:03}"
    return dict(id=key, title=title, category=category, description=description,
                controls=controls, kind=kind, asset=f"{key} {title}",
                image=f"images/{key}.webp", file=f"assets/{key}.blend")


def write_catalog():
    entries = [entry(n) for n in range(1, 101)]
    assert len({e["title"] for e in entries}) == 100
    for e in entries:
        for key in ("file", "image"):
            assert (GALLERY/e[key]).is_file(), e
    (GALLERY/"catalog.js").write_text(
        "window.IROBAN_CATALOG = " + json.dumps(entries, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")
    (GALLERY/"assets/blender_assets.cats.txt").write_text(
        "VERSION 1\n" + "".join(f"{catalog_id(c)}:色版百景/{c}:{c}\n" for _,c,_ in FAMILIES),
        encoding="utf-8")


def pigment(name, col, roughness=.45):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = roughness
    return m


def lathe(name, profile, mat, location, steps=112, hollow=False):
    vs = [(r*math.cos(i*math.tau/steps),r*math.sin(i*math.tau/steps),z)
          for r,z in profile for i in range(steps)]
    faces = [(j*steps+i,j*steps+(i+1)%steps,(j+1)*steps+(i+1)%steps,(j+1)*steps+i)
             for j in range(len(profile)-1) for i in range(steps)]
    side_faces=len(faces)
    if hollow:
        k=(len(profile)-1)*steps
        faces.extend((k+i,k+(i+1)%steps,(i+1)%steps,i) for i in range(steps))
    else:
        faces.extend([tuple(reversed(range(steps))),tuple(range((len(profile)-1)*steps,len(profile)*steps))])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vs, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.data.materials.append(mat)
    for polygon in mesh.polygons:
        polygon.use_smooth = polygon.index < side_faces
    return obj


def vessel(mat):
    return lathe("撮影見本・鉢",[(.38,0),(.42,.02),(.44,.05),(.46,.12),(.53,.19),
                 (.65,.31),(.74,.48),(.78,.65),(.776,.77),(.76,.81),(.731,.821),
                 (.707,.80),(.711,.73),(.70,.60),(.64,.42),(.52,.27),(.37,.205),(.08,.20)],
                 mat,(.30,-.22,.004))


def study(mat):
    # A broad continuous shoulder, a shallow neck and a visible rolled lip reveal roughness.
    return lathe("撮影見本・瓶",[(.32,.0),(.41,.012),(.445,.05),(.48,.18),(.52,.46),
                 (.545,.83),(.54,1.07),(.523,1.20),(.475,1.31),(.39,1.38),
                 (.285,1.43),(.225,1.49),(.208,1.59),(.208,1.76),(.225,1.79),
                 (.225,1.83),(.21,1.85),(.178,1.85),(.161,1.83),(.161,1.74),
                 (.166,1.5),(.18,1.42),(.25,1.33),(.30,1.29)],mat,(-.58,.22,.004))


def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()


def area(name, xyz, power, color, size, point):
    data = bpy.data.lights.new(name,"AREA")
    data.energy, data.color, data.shape, data.size = power, color, "DISK", size
    obj = bpy.data.objects.new(name,data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = xyz
    aim(obj,point)


def camera(scene, point, width, direction=DIRECTION):
    data = bpy.data.cameras.new("撮影カメラ")
    cam = bpy.data.objects.new("撮影カメラ", data)
    scene.collection.objects.link(cam)
    cam.location = Vector(point)+direction*max(width*3,6)
    aim(cam,point)
    data.type = "ORTHO"
    data.ortho_scale = width
    data.clip_end = max(500,width*20)
    scene.camera = cam
    return cam


def corners(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    return [ev.matrix_world @ Vector(v) for v in ev.bound_box]


def fit(objs, direction):
    pts = [p for ob in objs for p in corners(ob)]
    rot = (-direction).to_track_quat("-Z","Y")
    inv = rot.inverted()
    local = [inv @ p for p in pts]
    lows = Vector([min(p[i] for p in local) for i in range(3)])
    highs = Vector([max(p[i] for p in local) for i in range(3)])
    center = rot @ ((lows+highs)*.5)
    width = max(highs.x-lows.x, (highs.y-lows.y)*1.25)*1.16
    return center, max(width,.001), min(p.z for p in pts)


def arrange(scene, number, block):
    category = (number-1)//25
    direction = DIRECTION
    if category in (0,1):
        base = block if category==0 else pigment("撮影用・石膏",(.48,.43,.34))
        if category==0:
            import specimens
            subjects=specimens.samples(number,base,lathe,vessel,pigment)
        else:
            subjects=[]
        if not subjects:
            subjects = [study(base),vessel(base)]
        if category==1:
            # Same receiver for every rig, to make penumbra and bounce comparable.
            subjects[0].location.x -= .14
    else:
        subjects = [block]
        if category==3:
            direction = Vector((.26,-1,.22)).normalized()
    bpy.context.view_layer.update()
    point,width,floor_z = fit(subjects,direction)
    if category==1:
        point = Vector((0,0,.77))
        width = 3.95
    cam = camera(scene,point,width,direction)
    bpy.ops.mesh.primitive_plane_add(size=max(width*220,500),location=(0,0,floor_z-.005))
    ground = bpy.context.object
    ground.name="撮影用・背景"
    ground.data.materials.append(pigment("撮影用・台紙",(.34,.309,.265),.83))
    world = bpy.data.worlds.new("撮影用・環境")
    scene.world=world
    world.use_nodes=True
    bg=world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value=(.76,.80,.88,1)
    bg.inputs["Strength"].default_value=.075 if category==1 else .28
    if category!=1:
        size=max(width*.8,.12)
        for name, offset, energy, color, span in [
            ("撮影用・主光",(-.85,-.95,1.4),155,(1,.91,.79),.90),
            ("撮影用・補助光",(.8,-.3,.6),55,(.74,.84,1),.95),
            ("撮影用・輪郭",(.1,1.05,1.20),160,(1,.93,.84),.66)]:
            area(name,point+Vector(offset)*size,energy*size*size,color,span*size,point)
    return cam, subjects


def build(number,args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=args.samples
    scene.cycles.use_denoising=False
    scene.cycles.seed=7301
    scene.cycles.max_bounces=5
    scene.render.resolution_x=args.width
    scene.render.resolution_y=round(args.width*.80)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    scene.view_settings.view_transform="AgX"
    bpy.context.preferences.filepaths.save_version=0
    module,category,kind=family(number)
    info=entry(number)
    made=module.build(number)
    if kind=="Collection":
        block=bpy.data.collections.new(info["asset"])
        scene.collection.children.link(block)
        for obj in made:
            if block not in obj.users_collection:
                block.objects.link(obj)
            for coll in list(obj.users_collection):
                if coll!=block:
                    coll.objects.unlink(obj)
    else:
        block=made
        if kind=="Object" and not block.users_collection:
            scene.collection.objects.link(block)
    block.name=info["asset"]
    assert block.name==info["asset"], (block.name,info["asset"])
    block.asset_mark()
    block.asset_data.description=info["description"]
    block.asset_data.author="IROBAN"
    block.asset_data.catalog_id=catalog_id(category)
    block.asset_data.tags.new(category)
    cam,subjects=arrange(scene,number,block)
    # An opened individual file lands on the scene and properties used for the photograph.
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    focus=next((o for o in made if o.type=="LIGHT"),None) if kind=="Collection" else subjects[0]
    if focus is not None:
        focus.select_set(True)
        bpy.context.view_layer.objects.active=focus
    for screen in bpy.data.screens:
        for area_ui in screen.areas:
            if area_ui.type=="VIEW_3D":
                area_ui.spaces.active.region_3d.view_perspective="CAMERA"
            if area_ui.type=="PROPERTIES" and kind=="Material":
                area_ui.spaces.active.context="MATERIAL"
    asset_dir=args.out/"assets"
    image_dir=args.out/"images"
    asset_dir.mkdir(parents=True,exist_ok=True)
    image_dir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        png=Path(scratch)/"render.png"
        scene.render.filepath=str(png)
        bpy.ops.render.render(write_still=True)
        with Image.open(png) as image:
            image.convert("RGB").save(image_dir/f"{number:03}.webp",quality=90,method=5)
            image.thumbnail((256,256),Image.Resampling.LANCZOS)
            thumbnail=Path(scratch)/"thumb.png"
            image.save(thumbnail)
        with bpy.context.temp_override(id=block):
            assert bpy.ops.ed.lib_id_load_custom_preview(filepath=str(thumbnail))=={"FINISHED"}
        scene.render.filepath=f"//{number:03}-render"
        bpy.ops.wm.save_as_mainfile(filepath=str(asset_dir/f"{number:03}.blend"),compress=True)
    print("IROBAN READY",info["id"],info["title"],flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("begin",type=int,nargs="?",default=1)
    parser.add_argument("end",type=int,nargs="?",default=100)
    parser.add_argument("--width",type=int,default=560)
    parser.add_argument("--samples",type=int,default=24)
    parser.add_argument("--out",type=Path,default=GALLERY)
    parser.add_argument("--catalog",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.catalog:
        write_catalog()
        return
    for number in range(args.begin,args.end+1):
        build(number,args)


if __name__=="__main__":
    main()
