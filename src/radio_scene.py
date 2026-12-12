"""Original procedural portable radio and studio for the Ink Radio material kit."""
import math

import bpy
from mathutils import Vector


def build_scene(materials):
    """Populate an empty scene, set its camera and select the editable cabinet."""
    scene = bpy.context.scene

    def collection(name):
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
        return col

    cabinet = collection("ラジオ｜筐体")
    speaker = collection("ラジオ｜スピーカー")
    dial = collection("ラジオ｜選局・操作部")
    hardware = collection("ラジオ｜ハンドル・金具")
    stage = collection("撮影｜カメラ・照明・背景")

    def put(obj, name, col, material=None):
        obj.name = name
        if obj.type in {"MESH", "CURVE", "FONT"}:
            obj.data.name = name
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        col.objects.link(obj)
        if material is not None:
            obj.data.materials.append(material)
        return obj

    def bevel(obj, radius):
        if radius <= 0.0:
            return
        for face in obj.data.polygons:
            face.use_smooth = True
        mod = obj.modifiers.new("角の丸み", "BEVEL")
        mod.width = radius
        mod.segments = 5
        mod.harden_normals = True
        normal = obj.modifiers.new("面の法線", "WEIGHTED_NORMAL")
        normal.keep_sharp = True

    def box(name, pos, size, radius, color, col):
        bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
        obj = put(bpy.context.object, name, col, materials[color])
        obj.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bevel(obj, radius)
        return obj

    def cylinder(name, pos, radius, depth, color, col, direction="Y", edge=0.0):
        rotation = {"Y": (math.pi / 2, 0, 0), "X": (0, math.pi / 2, 0),
                    "Z": (0, 0, 0)}[direction]
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=depth,
                                            location=pos, rotation=rotation)
        obj = put(bpy.context.object, name, col, materials[color])
        for face in obj.data.polygons:
            face.use_smooth = len(face.vertices) == 4
        bevel(obj, edge)
        return obj

    def label(name, letters, x, y, z, size, color, col=dial, align="LEFT", tracking=1):
        curve = bpy.data.curves.new(name, "FONT")
        curve.body = letters
        curve.size = size
        curve.space_character = tracking
        curve.align_x = align
        curve.align_y = "CENTER"
        obj = bpy.data.objects.new(name, curve)
        col.objects.link(obj)
        obj.location = (x, y, z)
        obj.rotation_euler.x = math.pi / 2
        curve.materials.append(materials[color])
        return obj

    def stroke(name, points, radius, color, col):
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = radius
        curve.bevel_resolution = 3
        curve.use_fill_caps = True
        line = curve.splines.new("POLY")
        line.points.add(len(points) - 1)
        for p, coords in zip(line.points, points):
            p.co = (*coords, 1)
        obj = bpy.data.objects.new(name, curve)
        col.objects.link(obj)
        curve.materials.append(materials[color])
        return obj

    # The rear cover, gasket and front shell make a visible three-layer profile.
    body = box("01｜本体・色を編集", (0, -0.09, 1.38), (4.25, 1.0, 2.48),
               0.22, "body", cabinet)
    box("合せ目", (0, 0.265, 1.38), (4.21, 0.30, 2.44), 0.145, "ink", cabinet)
    box("背面カバー", (0, 0.42, 1.38), (4.21, 0.50, 2.44), 0.18, "body", cabinet)

    for x in (-1.48, 1.48):
        for y in (-0.32, 0.38):
            box("脚ゴム", (x, y, 0.116), (0.41, 0.30, 0.20), 0.075, "ink", hardware)

    # A radial bezel and horizontal stamped vanes use a single speaker centre.
    sx, sz = -0.97, 1.38
    cylinder("スピーカー・外枠", (sx, -0.588, sz), 0.982, 0.095, "ink", speaker, edge=0.032)
    cylinder("スピーカー・縁", (sx, -0.639, sz), 0.955, 0.07, "cream", speaker, edge=0.024)
    cylinder("スピーカー・ネット", (sx, -0.680, sz), 0.888, 0.033, "ink", speaker, edge=0.012)
    for row in range(-10, 11):
        offset = row * 0.080
        half_span = math.sqrt(0.868**2 - offset**2)
        box("グリル｜%02d" % (row + 11), (sx, -0.702, sz + offset),
            (2 * half_span, 0.052, 0.043), 0.019, "cream", speaker)

    # Horizontal tuning glass, graphic frequency scale and a contrasting pointer.
    dx, dz = 0.995, 1.71
    box("目盛窓・外枠", (dx, -0.591, dz), (1.67, 0.115, 0.51), 0.055, "cream", dial)
    box("目盛窓・文字盤", (dx, -0.65, dz), (1.56, 0.051, 0.413), 0.023, "ink", dial)
    box("目盛・基線", (dx, -0.682, dz + 0.01), (1.395, 0.008, 0.010), 0,
        "metal", dial)
    for i in range(33):
        x = dx - 0.671 + i * 1.342 / 32
        height = 0.071 if i % 4 == 0 else 0.035
        box("目盛｜%02d" % i, (x, -0.682, dz + 0.01 - height / 2),
            (0.010, 0.008, height), 0, "cream", dial)
    for i, freq in enumerate(("76", "80", "84", "88")):
        label("周波数 " + freq, freq, dx - 0.606 + i * 0.323, -0.683,
              dz + 0.085, 0.088, "cream", align="CENTER")
    label("周波数単位", "MHz", dx + 0.598, -0.683, dz + 0.086, 0.072,
          "metal", align="CENTER")
    box("指針", (dx + 0.138, -0.693, dz), (0.032, 0.012, 0.336), 0.004, "accent", dial)
    label("バンド", "F M", dx - 0.659, -0.683, dz - 0.118, 0.063, "cream")

    # Two stepped, ribbed knobs. Ridge geometry is shared as one mesh per wheel.
    def knob(x, z, radius, angle, title):
        cylinder(title + "・座金", (x, -0.595, z), radius + 0.068, 0.083,
                 "ink", dial, edge=0.023)
        cylinder(title + "・ローレット", (x, -0.678, z), radius, 0.175,
                 "metal", dial, edge=0.03)
        verts, faces = [], []
        for i in range(30):
            t = i * math.tau / 30
            base = len(verts)
            for y in (-0.634, -0.724):
                for dt, r in ((-0.041, radius-0.006), (-0.028, radius+0.006),
                              (0.028, radius+0.006), (0.041, radius-0.006)):
                    verts.append((x + r * math.sin(t+dt), y, z+r*math.cos(t+dt)))
            faces.extend(tuple(base+k for k in f) for f in
                         ((0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)))
        mesh = bpy.data.meshes.new(title + "・溝")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        ridges = bpy.data.objects.new(mesh.name, mesh)
        dial.objects.link(ridges)
        mesh.materials.append(materials["ink"])
        cylinder(title + "・フェイス", (x, -0.761, z), radius*0.86, 0.053,
                 "cream", dial, edge=0.023)
        start = radius * 0.38
        end = radius * 0.72
        stroke(title + "・マーク", [(x+r*math.sin(angle), -0.791, z+r*math.cos(angle))
                                   for r in (start, end)], 0.012, "ink", dial)

    for x, angle, title, print_name in ((0.544, -0.65, "音量", "VOL"),
                                         (1.442, 0.76, "選局", "TUNE")):
        knob(x, 1.02, 0.228, angle, title)
        label(title + "・ラベル", print_name, x, -0.593, 0.609, 0.088, "ink",
              align="CENTER", tracking=1.28)

    # Custom model lettering and a small wave mark.
    label("製品ロゴ", "nami", 0.36, -0.593, 2.19, 0.284, "cream", tracking=0.98)
    label("型式", "R - 0 6", 1.82, -0.593, 2.175, 0.095, "ink", align="RIGHT")
    for i, height in enumerate((0.045, 0.092, 0.153, 0.107)):
        x = 0.162 + 0.038*i
        box("ロゴ・波", (x, -0.598, 2.19), (0.019, 0.010, height), 0.004, "cream", dial)

    for side in (-1, 1):
        for i in range(5):
            box("側面スリット", (side*2.125, -0.025, 1.43+i*0.095),
                (0.012, 0.44, 0.035), 0.005, "ink", cabinet)

    # The handle is an extruded U with true inner and outer radii.
    outline = [(-1.57, 2.67), (-1.57, 3.13)]
    def arc(cx, cz, r, start, end):
        for i in range(1, 13):
            angle = math.radians(start + (end - start) * i / 12)
            outline.append((cx+r*math.cos(angle), cz+r*math.sin(angle)))
    arc(-1.31, 3.13, 0.26, 180, 90)
    outline.append((1.31, 3.39))
    arc(1.31, 3.13, 0.26, 90, 0)
    outline += [(1.57, 2.67), (1.42, 2.67), (1.42, 3.13)]
    arc(1.31, 3.13, 0.11, 0, 90)
    outline.append((-1.31, 3.24))
    arc(-1.31, 3.13, 0.11, 90, 180)
    outline.append((-1.42, 2.67))
    n = len(outline)
    verts = [(x, y, z) for y in (-0.08, 0.15) for x, z in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    mesh = bpy.data.meshes.new("ハンドル")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    handle = bpy.data.objects.new("キャリーハンドル", mesh)
    hardware.objects.link(handle)
    mesh.materials.append(materials["ink"])
    bevel(handle, 0.026)
    box("ハンドル・握り", (0, 0.035, 3.314), (1.83, 0.255, 0.183),
        0.073, "cream", hardware)

    for x in (-1.49, 1.49):
        box("ハンドル・台座", (x, 0.033, 2.637), (0.37, 0.37, 0.12),
            0.044, "metal", hardware)
    for i, color in enumerate(("cream", "cream", "accent")):
        box("プッシュボタン", (0.49+i*0.26, -0.235, 2.639), (0.213, 0.26, 0.09),
            0.035, color, hardware)
    cylinder("アンテナ・収納軸", (-0.17, 0.402, 2.66), 0.037, 2.72, "metal", hardware, "X", 0.012)
    cylinder("アンテナ・先端", (1.2, 0.402, 2.66), 0.056, 0.11, "ink", hardware, "X", 0.014)
    box("アンテナ・台座", (-1.51, 0.402, 2.64), (0.20, 0.2, 0.14), 0.046,
        "metal", hardware)

    ground = bpy.data.materials.new("撮影用｜温灰の背景紙")
    ground.diffuse_color = (0.82, 0.76, 0.66, 1)
    ground.use_nodes = True
    shader = ground.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (0.66, 0.61, 0.51, 1)
    shader.inputs["Roughness"].default_value = 1
    shader.inputs["Emission Color"].default_value = (0.53, 0.49, 0.40, 1)
    shader.inputs["Emission Strength"].default_value = 0.30
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0.016))
    put(bpy.context.object, "無地背景", stage, ground)

    def aim(obj, target):
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

    def light(name, kind, pos, energy, target):
        data = bpy.data.lights.new(name, kind)
        obj = bpy.data.objects.new(name, data)
        stage.objects.link(obj)
        obj.location = pos
        aim(obj, target)
        data.energy = energy
        return data

    key = light("主光｜左上", "SUN", (-4.2, -4.5, 6.5), 2.6, (0, 0, 0))
    key.angle = math.radians(11)
    key.use_shadow_jitter = True
    fill = light("補助光｜右手前", "AREA", (3, -4, 4), 95, (0, 0, 1.1))
    fill.shape = "DISK"
    fill.size = 5
    world = bpy.data.worlds.new("撮影スタジオ")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20, 0.21, 0.23, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

    cam_data = bpy.data.cameras.new("商品撮影")
    camera = bpy.data.objects.new("カメラ｜全景", cam_data)
    stage.objects.link(camera)
    camera.location = (4.55, -12.5, 5.55)
    aim(camera, (0.12, 0, 1.62))
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 6.05
    scene.camera = camera
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
                space.region_3d.view_distance = 7
                space.region_3d.view_location = (0.0, 0.0, 1.6)
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
    return body
