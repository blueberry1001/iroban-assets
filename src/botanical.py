"""Build an original printed citrus study by appending materials from a .blend library.

blender -b --factory-startup --python-exit-code 1 -P src/botanical.py -- \
    IROBAN-Library.blend examples/Botanical.blend previews/09_botanical.png qa/botanical.json
An optional fifth argument sets the render percentage for a quick proof.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

import bpy
from mathutils import Vector

BASE_NAME = "IROBAN • 二色刷り"
JADE = "IROBAN • 01 翡翠"
YELLOW = "IROBAN • 02 山吹"
TONE = "IROBAN • 04 網点"
TONE_GROUP = "IROBAN • 影の網点"


def rgb(hex_color):
    values = []
    for i in (0, 2, 4):
        s = int(hex_color[i:i+2], 16) / 255
        values.append(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4)
    return (*values, 1.0)


def append_materials(library):
    for name in (JADE, YELLOW, TONE):
        result = bpy.ops.wm.append(filename=name, directory=str(library) + "/Material/",
                                   link=False, use_recursive=True, do_reuse_local_id=True)
        assert result == {"FINISHED"}, (name, result)
        assert bpy.data.materials[name].library is None
    assert not bpy.data.objects
    # Blender normally keeps an append-origin filepath for potential future reuse.
    # This is a standalone study. Local ID copies retain the shader data without
    # that provenance path. Keep the exact names so recipes remain easy to find.
    ids = [(m, m.copy(), m.name) for m in list(bpy.data.materials)]
    groups = [(g, g.copy(), g.name) for g in list(bpy.data.node_groups)]
    replacements = {old: local for old, local, _ in groups}
    for tree in [local.node_tree for _,local,_ in ids] + [local for _,local,_ in groups]:
        for node in tree.nodes:
            if node.type == "GROUP" and node.node_tree in replacements:
                node.node_tree = replacements[node.node_tree]
    for original,local,name in ids:
        bpy.data.materials.remove(original)
        local.name=name
    for original,local,name in groups:
        bpy.data.node_groups.remove(original)
        local.name=name
    for library_id in list(bpy.data.libraries):
        assert not bpy.data.user_map(subset={library_id})[library_id]
        assert not library_id.users_id
        bpy.data.libraries.remove(library_id)
    assert not bpy.utils.blend_paths(packed=True)
    return {name: bpy.data.materials[name] for name in (JADE, YELLOW, TONE)}


def palette(imported):
    def edition(name, source, light, shade, boundary, softness, grain, scale):
        mat = imported[source].copy()
        mat.name = "柑橘 ｜ " + name
        mat.asset_clear()
        mat.diffuse_color = rgb(light)
        shader = mat.node_tree.nodes[BASE_NAME]
        for label, value in (("明部の色", rgb(light)), ("影の色", rgb(shade)),
                             ("影の広さ", boundary), ("境界のにじみ", softness),
                             ("紙目の強さ", grain), ("紙目の細かさ", scale)):
            shader.inputs[label].default_value = value
        return mat

    glaze = imported[TONE].copy()
    glaze.name = "柑橘 ｜ 白釉の網点"
    glaze.asset_clear()
    screen = glaze.node_tree.nodes[TONE_GROUP]
    for label, value in (("地色", rgb("EEDBB7")), ("インク色", rgb("72615D")),
                         ("線数", 19), ("網角度", 35), ("網点の濃さ", 0.54)):
        screen.inputs[label].default_value = value
    glaze.diffuse_color = rgb("EEDBB7")
    return {
        "glaze": glaze,
        "fruit": edition("レモン黄", YELLOW, "FFCF45", "CC7737", .40, .035, .19, 78),
        "leaf": edition("青磁葉", JADE, "408A72", "194F51", .38, .053, .17, 90),
        "young": edition("若葉", JADE, "83AD70", "457558", .40, .045, .15, 94),
        "dark": edition("深葉", JADE, "347568", "193F46", .40, .040, .18, 95),
        "vein": edition("葉脈", JADE, "AEC189", "62916E", .32, .030, .12, 120),
        "wood": edition("枝褐", JADE, "88734A", "4A4940", .42, .070, .10, 65),
        "soil": edition("土", JADE, "58493D", "3D3832", .33, .055, .38, 160),
        "blue": edition("呉須", JADE, "355967", "223748", .36, .055, .13, 115),
        "label": edition("墨文字", JADE, "363E3A", "2F3735", .25, .025, 0, 10),
        "card": edition("標本カード", JADE, "F4E8CA", "C9BA9C", .28, .05, .07, 110),
    }


def collect(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def mesh_object(name, vertices, faces, material, col, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    mesh.materials.append(material)
    if smooth:
        for face in mesh.polygons:
            face.use_smooth = True
    return obj


def surface_of_revolution(name, rings, material, col, segments=96, organic=0):
    """Ascending (z,radius) profile. A radius of zero gives a welded pole."""
    vertices, sections, faces = [], [], []
    for z, radius in rings:
        ids = []
        for i in range(1 if radius == 0 else segments):
            t = i * math.tau / segments
            r = radius*(1 + organic*(math.sin(5*t + 2*z) + .37*math.cos(3*t-z)))
            ids.append(len(vertices))
            vertices.append((r*math.cos(t), r*math.sin(t), z))
        sections.append(ids)
    for lower, upper in zip(sections, sections[1:]):
        for i in range(segments):
            j = (i+1) % segments
            if len(lower) == 1:
                faces.append((lower[0], upper[j], upper[i]))
            elif len(upper) == 1:
                faces.append((lower[i], lower[j], upper[0]))
            else:
                faces.append((lower[i], lower[j], upper[j], upper[i]))
    return mesh_object(name, vertices, faces, material, col)


def stroke(name, coords, radii, material, col, smooth=True):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 12
    data.bevel_depth = 1
    data.bevel_resolution = 3
    data.use_fill_caps = True
    if smooth:
        line = data.splines.new("BEZIER")
        line.bezier_points.add(len(coords)-1)
        for knot, p, r in zip(line.bezier_points, coords, radii):
            knot.co = p
            knot.handle_left_type = knot.handle_right_type = "AUTO"
            knot.radius = r
    else:
        line = data.splines.new("POLY")
        line.points.add(len(coords)-1)
        for knot, p, r in zip(line.points, coords, radii):
            knot.co, knot.radius = (*p,1), r
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    data.materials.append(material)
    return obj


def blade(name, root, tip, half_width, facing, bow, material, veins, col, detailed=True):
    """A pointed leaf with two folded sides, a bowed centerline and tapered veins."""
    a,b = Vector(root), Vector(tip)
    direction = (b-a).normalized()
    facing = Vector(facing).normalized()
    side = facing.cross(direction).normalized()
    normal = direction.cross(side).normalized()
    def point(t, across):
        bell = max(0, math.sin(math.pi*t))
        center = a.lerp(b,t) + normal*(bow*bell)
        width = half_width * (bell**0.86) * (1+.15*(1-2*t))
        cup = -0.24*width*abs(across) + .035*width*math.sin(5*t+across)
        return center + side*(width*across) + normal*cup

    vertices = [tuple(a)]
    rows = [[0]]
    for i in range(1,12):
        row=[]
        for across in (-1, -.48, 0, .48, 1):
            row.append(len(vertices))
            vertices.append(tuple(point(i/12, across)))
        rows.append(row)
    rows.append([len(vertices)])
    vertices.append(tuple(b))
    faces=[]
    for low, high in zip(rows, rows[1:]):
        for j in range(4):
            if len(low)==1:
                faces.append((low[0], high[j], high[j+1]))
            elif len(high)==1:
                faces.append((low[j], high[0], low[j+1]))
            else:
                faces.append((low[j], high[j], high[j+1], low[j+1]))
    obj = mesh_object(name, vertices, faces, material, col)
    if detailed:
        pts = [point(t,0) + normal*.007 for t in (0,.16,.32,.48,.64,.80,.94)]
        stroke(name+"・主脈", pts, [.015,.013,.010,.008,.006,.004,.0015], veins, col)
        for sign in (-1, 1):
            for start in (.29,.49,.67):
                path = [point(start+dt,ac*sign)+normal*.005 for dt,ac in
                        ((0,0),(.063,.33),(.115,.62))]
                stroke(name+"・支脈", path, [.0045,.0032,.0008], veins, col)
    return obj


def create_citrus(m, col, leaves, fruits):
    branches = [
        ("主幹", [(0,0,1.09),(-.12,0,1.58),(-.07,.03,1.98),(.04,.06,2.46),
                 (-.16,.09,2.89),(-.47,.08,3.24),(-.82,.10,3.58),(-1.19,.12,3.84)],
         [.102,.088,.072,.060,.048,.035,.025,.012]),
        ("右枝", [(-.01,.05,2.26),(.32,.04,2.60),(.63,.08,2.86),(.96,.05,3.08),
                 (1.20,.12,3.28),(1.43,.13,3.40)], [.055,.047,.036,.029,.019,.009]),
        ("上枝", [(-.18,.08,2.89),(.08,.20,3.25),(.37,.27,3.57),(.45,.26,3.94),
                 (.58,.27,4.23)], [.037,.032,.025,.016,.007]),
        ("左脇枝", [(-.45,.08,3.23),(-.80,-.02,3.11),(-1.07,-.09,3.11),
                  (-1.29,-.09,3.26)], [.028,.021,.014,.007]),
        ("下枝", [(-.11,.01,1.71),(-.35,.01,1.96),(-.68,.08,2.12),
                 (-.92,.11,2.13)], [.034,.027,.019,.009]),
    ]
    for name, points, radii in branches:
        stroke(name, points, radii, m["wood"], col)

    leaf_specs = [
        # root, tip, half width, local face orientation, ink
        ((-.91,.11,2.13),(-1.55,-.13,1.89),.205,(-.18,-.80,.65),"leaf"),
        ((-.69,.08,2.12),(-.99,.38,2.62),.17,(.35,-.89,.30),"young"),
        ((-.36,.00,1.96),(-.56,-.52,1.69),.14,(.40,-.4,.8),"dark"),
        ((-.79,-.01,3.11),(-1.53,-.26,2.83),.21,(-.10,-.75,.7),"leaf"),
        ((-1.28,-.09,3.25),(-1.89,-.04,3.42),.185,(-.12,-.9,.4),"young"),
        ((-1.06,-.09,3.11),(-1.38,-.42,3.40),.16,(.35,-.75,.53),"dark"),
        ((-.81,.10,3.57),(-1.46,.28,3.67),.19,(-.05,-.9,.65),"dark"),
        ((-1.17,.12,3.84),(-1.70,.19,4.13),.195,(.04,-.72,.70),"leaf"),
        ((-1.15,.12,3.82),(-.93,.18,4.42),.155,(.42,-.80,.5),"young"),
        ((-.46,.08,3.24),(-.53,.45,3.89),.19,(.3,-.9,.4),"young"),
        ((.14,.22,3.31),(-.12,.38,3.99),.20,(-.5,-.75,.55),"leaf"),
        ((.46,.26,3.90),(.99,.34,4.24),.20,(-.1,-.83,.54),"leaf"),
        ((.57,.27,4.23),(.41,.29,4.74),.132,(.42,-.81,.4),"young"),
        ((.37,.26,3.56),(.70,.55,3.81),.13,(.25,-.91,.61),"dark"),
        ((.33,.04,2.61),(.76,-.40,2.31),.18,(.2,-.72,.7),"dark"),
        ((.63,.08,2.86),(1.30,.30,2.82),.15,(.16,-.8,.60),"young"),
        ((.96,.05,3.08),(1.46,-.04,3.47),.17,(.2,-.8,.65),"dark"),
        ((1.19,.12,3.28),(1.88,.18,3.04),.225,(.02,-.9,.46),"leaf"),
        ((1.42,.13,3.40),(1.88,.12,3.68),.146,(.10,-.73,.72),"young"),
        ((.06,.20,3.24),(.30,-.24,2.86),.14,(.45,-.62,.60),"leaf"),
    ]
    for i,(a,b,w,f,c) in enumerate(leaf_specs):
        blade("葉 %02d"%(i+1), a,b,w,f,.065,m[c],m["vein"],leaves)
    return branches


def lemon(name, height, width, tip, attachment, tilt, m, col):
    profile = [(-.50,0),(-.487,.075),(-.453,.105),(-.414,.14),(-.373,.26),(-.30,.38),
               (-.20,.455),(-.08,.493),(.06,.50),(.19,.462),(.30,.391),(.39,.272),
               (.44,.16),(.468,.11),(.483,.065),(.487,0)]
    fruit = surface_of_revolution(name, [(z*height,r*width) for z,r in profile], m["fruit"],
                                  col, segments=72, organic=.012)
    fruit.location = Vector(tip)
    fruit.rotation_euler = tilt
    orientation = fruit.rotation_euler.to_matrix()
    top = fruit.location + orientation @ Vector((0,0,.485*height))
    if attachment:
        join = Vector(attachment)
        mid = join.lerp(top,.53) + Vector((-.027,-.012,.018))
        stroke(name+"・果梗", (join,mid,top),(.021,.016,.014),m["wood"],col)
    for k in range(5):
        a = k * math.tau / 5
        outward = orientation @ Vector((math.cos(a),math.sin(a),0))
        end = top + outward*(.088*width) - (orientation @ Vector((0,0,.033*height)))
        blade(name+"・がく",top,end,.028*width,(.14,-.35,.94),.009,
              m["dark"],m["dark"],col,False)
    return fruit


def ceramics(m,col):
    saucer = [(0,0),(.003,.68),(.036,.76),(.083,.83),(.102,.83),
              (.129,.807),(.116,.708),(.073,.60),(.073,0)]
    surface_of_revolution("受け皿",saucer,m["blue"],col)
    pot = [(.085,0),(.085,.44),(.095,.53),(.13,.57),(.22,.59),(.50,.72),
           (.72,.80),(.88,.813),(1.00,.775),(1.09,.694),(1.13,.687),
           (1.146,.666),(1.136,.628),(1.09,.625),(.97,.692),(.32,.48),(.285,0)]
    obj=surface_of_revolution("白釉・鉢",pot,m["glaze"],col)
    lip=[(1.079,.671),(1.095,.705),(1.127,.704),(1.148,.684),(1.15,.639),
         (1.135,.622),(1.113,.622)]
    surface_of_revolution("口縁・呉須",lip,m["blue"],col)
    surface_of_revolution("培養土",[(1.072,0),(1.072,.624),(1.099,.57),(1.108,.39),
                                  (1.112,0)],m["soil"],col)
    for z,r,w in ((.231,.600,.011),(.269,.618,.008),(.899,.815,.014),(.939,.803,.006)):
        ring = [(z-w,r-.003),(z-w*.7,r+.003),(z+w*.7,r+.003),(z+w,r-.003)]
        surface_of_revolution("絵付け・細線",ring,m["blue"],col)
    # Hand-drawn slip decoration fitted to the pot's changing radius.
    def radius(z):
        outer = pot[4:10]
        for (za,ra),(zb,rb) in zip(outer,outer[1:]):
            if za <= z <= zb:
                return ra+(rb-ra)*(z-za)/(zb-za)
        return .79
    for i in range(25):
        angle=i*math.tau/25
        coords=[]
        for t in (-1,-.7,-.35,0,.35,.7,1):
            z=.56+.177*t
            r=radius(z)+.006
            a=angle+.053*t+.025*math.sin(math.pi*t)
            coords.append((r*math.cos(a),r*math.sin(a),z))
        stroke("絵付け・柳葉",coords,[.002,.010,.023,.031,.024,.011,.002],m["blue"],col)
    return obj


def card(m,col):
    # An actual folded specimen label on the table, with three ink samples.
    root=Vector((1.09,-.34,.015))
    angle=math.radians(-9)
    ex=Vector((math.cos(angle),math.sin(angle),0))
    ey=Vector((-math.sin(angle)*.59,math.cos(angle)*.59,.807))
    normal=ex.cross(ey).normalized()
    def pos(u,v,d=0):
        return root+u*ex+v*ey+d*normal
    def patch(name,u,v,w,h,mat,d):
        return mesh_object(name,[tuple(pos(u,v,d)),tuple(pos(u+w,v,d)),
                               tuple(pos(u+w,v+h,d)),tuple(pos(u,v+h,d))],[(0,1,2,3)],mat,col,False)
    patch("植物名札",0,0,1.12,.53,m["card"],0)
    corners=[tuple(pos(0,.53)),tuple(pos(1.12,.53)),tuple(pos(1.12,0)+Vector((0,.64,0))),
             tuple(pos(0,0)+Vector((0,.64,0)))]
    mesh_object("名札・折り返し",corners,[(0,1,2,3)],m["card"],col,False)
    from mathutils import Matrix
    axes=Matrix((ex,ey,normal)).transposed().to_euler()
    def text_obj(name,body,x,y,size,tracking=1):
        data=bpy.data.curves.new(name,"FONT")
        data.body, data.size, data.space_character=body,size,tracking
        obj=bpy.data.objects.new(name,data)
        col.objects.link(obj)
        obj.location=pos(x,y,.002)
        obj.rotation_euler=axes
        data.materials.append(m["label"])
    text_obj("学名","Citrus limon",.08,.32,.15)
    text_obj("標本番号","PLATE  09",.08,.225,.062,1.25)
    for i,key in enumerate(("fruit","leaf","blue")):
        patch("見本色",.084+.155*i,.10,.133,.061,m[key],.002)


def studio(m,col):
    scene=bpy.context.scene
    bg=bpy.data.materials.new("背景紙・霞")
    bg.diffuse_color=rgb("D8CEBA")
    bg.use_nodes=True
    matte=bg.node_tree.nodes["Principled BSDF"]
    matte.inputs["Base Color"].default_value=rgb("D9CCAE")
    matte.inputs["Roughness"].default_value=1
    matte.inputs["Emission Color"].default_value=rgb("B8B59D")
    matte.inputs["Emission Strength"].default_value=.29
    mesh_object("背景紙",[(-100,-100,0),(100,-100,0),(100,100,0),(-100,100,0)],
                [(0,1,2,3)],bg,col,False)
    def place(data,location,target):
        obj=bpy.data.objects.new(data.name,data)
        col.objects.link(obj)
        obj.location=location
        obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
        return obj
    sun=bpy.data.lights.new("左上の斜光","SUN")
    sun.energy=2.65
    sun.angle=math.radians(9)
    sun.use_shadow_jitter=True
    place(sun,(-4.3,-4.3,7),(0,0,0))
    fill=bpy.data.lights.new("葉の補助光","AREA")
    fill.energy=150
    fill.shape="DISK"
    fill.size=5.5
    place(fill,(2,-4.3,4.3),(0,0,2))
    world=bpy.data.worlds.new("静物のスタジオ")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.22,.24,.25,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.28
    scene.world=world
    lens=bpy.data.cameras.new("植物標本")
    lens.type="ORTHO"
    lens.ortho_scale=5.78
    scene.camera=place(lens,(3.1,-13.4,6.15),(.12,0,2.22))
    scene.render.engine="BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples=16
    scene.render.resolution_x,scene.render.resolution_y=1120,1280
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"


def main():
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args) not in (4,5) or not bpy.app.background or bpy.data.filepath:
        raise ValueError("Start a fresh background Blender with library, blend, PNG, JSON paths.")
    source,out,preview,report_file=map(lambda name:Path(name).resolve(),args[:4])
    if source==out or out.exists():
        raise ValueError("Choose an unused output .blend path.")
    for target in (out,preview,report_file):
        target.parent.mkdir(parents=True,exist_ok=True)
    original_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Remove this byte-identical source copy before saving or reloading. A live
    # dependency on the append source would break the independent scene test.
    with tempfile.TemporaryDirectory(prefix="citrus-source-") as directory:
        transient=Path(directory)/source.name
        shutil.copyfile(source, transient)
        assert hashlib.sha256(transient.read_bytes()).hexdigest()==original_hash
        imported=append_materials(transient)
    assert not transient.exists()
    m=palette(imported)
    scene=bpy.context.scene
    scene.name="静物 ｜ レモン"
    spec=collect("01｜鉢と磁器")
    wood=collect("02｜枝")
    foliage=collect("03｜葉と葉脈")
    fruits=collect("04｜果実")
    paper=collect("05｜植物名札")
    stage=collect("06｜スタジオ")
    ceramics(m,spec)
    create_citrus(m,wood,foliage,fruits)
    lemon("レモン・左",.84,.58,(-1.01,-.16,2.67),(-1.05,-.08,3.12),
          (.05,-.14,-.05),m,fruits)
    lemon("レモン・右",.91,.62,(1.02,-.04,2.53),(.95,.04,3.09),
          (.07,.19,-.03),m,fruits)
    active=lemon("レモン・上",.71,.49,(.23,-.16,3.30),(.35,.26,3.56),
                 (.09,-.19,.22),m,fruits)
    active.data.materials[0]=imported[YELLOW]
    # A fallen leaf at the base gives the foreground its own scale.
    blade("落葉",(-.67,-.37,.032),(-1.40,-.52,.028),.15,
          (.05,-.07,1),.085,m["young"],m["vein"],foliage)
    card(m,paper)
    studio(m,stage)
    scene.render.resolution_percentage=int(args[4]) if len(args)==5 else 100
    scene.render.filepath="//"
    scene["素材ライブラリ"]=source.name
    scene["素材ライブラリSHA256"]=original_hash
    active.select_set(True)
    bpy.context.view_layer.objects.active=active
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.region_3d.view_perspective="CAMERA"
            space.overlay.show_overlays=False
            space.shading.color_type="MATERIAL"
            space.shading.type="MATERIAL"
            space.shading.use_scene_world=True
            space.shading.use_scene_lights=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    output_hash=hashlib.sha256(out.read_bytes()).hexdigest()
    # Render a relocated copy in an otherwise empty directory.
    with tempfile.TemporaryDirectory(prefix="citrus-reload-") as directory:
        relocated=Path(directory)/out.name
        shutil.copyfile(out, relocated)
        bpy.ops.wm.open_mainfile(filepath=str(relocated))
    assert not bpy.utils.blend_paths(packed=True)
    scene=bpy.context.scene
    assert scene.name=="静物 ｜ レモン" and not list(bpy.data.libraries)
    assert all(material.library is None for material in bpy.data.materials)
    assert scene.objects["レモン・上"].data.materials[0].name == YELLOW
    assert scene.objects["白釉・鉢"].data.materials[0].node_tree.nodes[TONE_GROUP]
    assert scene.objects["葉 01"].data.materials[0].node_tree.nodes[BASE_NAME]
    assert all(scene.objects[n].data.materials for n in ("白釉・鉢","葉 01","レモン・上"))
    scene.render.filepath=str(preview)
    bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(str(preview),check_existing=False)
    assert min(image.size)>100 and image.has_data
    sizes=list(image.size)
    bpy.data.images.remove(image)
    assert output_hash==hashlib.sha256(out.read_bytes()).hexdigest()
    assert original_hash==hashlib.sha256(source.read_bytes()).hexdigest()
    report=dict(result="PASS",blender=bpy.app.version_string,source_sha256=original_hash,
                library=source.name,appended_materials=[JADE,YELLOW,TONE],
                operation="bpy.ops.wm.append Material/ (local)",example_sha256=output_hash,
                relocated_reopen=True,append_source_removed=True,external_paths=[],
                reopened_scene=scene.name,external_libraries=len(bpy.data.libraries),
                render_engine=scene.render.engine,preview_dimensions=sizes,
                preview_sha256=hashlib.sha256(preview.read_bytes()).hexdigest(),
                fruits=3,leaves=21,object_count=len(scene.objects))
    report_file.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("PASS",out,preview,report_file)


if __name__=="__main__":
    main()
