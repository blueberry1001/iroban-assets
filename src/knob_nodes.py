"""Parametric, closed fluted knobs. All mesh construction lives in Geometry Nodes."""
import math

import bpy
from mathutils import Vector


GROUP_NAME = "IROBAN • 成形ノブ"
SCENE_NAME = "形見本 ｜ ノブ"
PRESETS = (
    ("形見本 • 01 円筒", 0.82, 0.90, 18, 0.075, 0.00),
    ("形見本 • 02 花形", 1.00, 0.65, 6, 0.42, -0.09),
    ("形見本 • 03 裾広", 0.70, 1.20, 10, 0.19, 0.55),
)


def make_knob_group():
    tree = bpy.data.node_groups.new(GROUP_NAME, "GeometryNodeTree")
    tree.description = "軸はZ、底面はZ=0。溝の断面と裾を変えられる閉じた成形ノブを生成します。"
    tree.is_modifier = True
    tree.interface.new_socket(name="ジオメトリ", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    specs = (
        ("基準半径", "NodeSocketFloat", 0.85, 0.1, 3.0, "上側の基準半径。縁はわずかに丸くなります"),
        ("高さ", "NodeSocketFloat", 0.85, 0.1, 3.0, "底をZ=0に保ったまま高さを変更"),
        ("溝の数", "NodeSocketInt", 10, 3, 24, "円周を分ける溝の本数"),
        ("溝の深さ", "NodeSocketFloat", 0.18, 0.0, 0.45, "基準半径に対する凹みの割合。0で滑らかな円形"),
        ("裾の張り", "NodeSocketFloat", 0.06, -0.35, 0.65, "正で裾広、負で底に向かって細くなります"),
    )
    for name, kind, default, low, high, tip in specs:
        socket = tree.interface.new_socket(name=name, in_out="INPUT", socket_type=kind)
        socket.min_value, socket.max_value, socket.default_value = low, high, default
        socket.description = tip
    mat = tree.interface.new_socket(name="マテリアル", in_out="INPUT", socket_type="NodeSocketMaterial")
    mat.description = "ノブ全体に割り当てるマテリアル"

    def node(kind, label, x, y):
        item = tree.nodes.new(kind)
        item.label = label
        item.location = (x, y)
        item.width = 165
        return item

    def assign(value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math_op(operation, label, x, y, *args):
        item = node("ShaderNodeMath", label, x, y)
        item.operation = operation
        for value, socket in zip(args, item.inputs):
            assign(value, socket)
        return item.outputs[0]

    def input_at(name, x, y):
        group = node("NodeGroupInput", "設定", x, y)
        for socket in group.outputs:
            socket.hide = socket.name != name
        return group.outputs[name]

    # The primitive has connected side rings and a single ngon at either end.
    cylinder = node("GeometryNodeMeshCylinder", "閉じた円柱", -760, 960)
    cylinder.fill_type = "NGON"
    cylinder.inputs["Vertices"].default_value = 288
    cylinder.inputs["Side Segments"].default_value = 20
    cylinder.inputs["Fill Segments"].default_value = 1
    cylinder.inputs["Radius"].default_value = 1
    cylinder.inputs["Depth"].default_value = 1

    adjusted = node("GeometryNodeSetPosition", "溝と縁を成形", 1450, 960)
    assign(cylinder.outputs["Mesh"], adjusted.inputs["Geometry"])
    smooth = node("GeometryNodeSetShadeSmooth", "側面を滑らかに", 1660, 960)
    smooth.domain = "FACE"
    assign(adjusted.outputs["Geometry"], smooth.inputs["Geometry"])
    assign(cylinder.outputs["Side"], smooth.inputs["Selection"])
    smooth.inputs["Shade Smooth"].default_value = True
    paint = node("GeometryNodeSetMaterial", "素材を割当", 1870, 960)
    assign(smooth.outputs["Geometry"], paint.inputs["Geometry"])
    assign(input_at("マテリアル", 1650, 685), paint.inputs["Material"])
    output = node("NodeGroupOutput", "成形ノブ", 2080, 960)
    assign(paint.outputs["Geometry"], output.inputs["ジオメトリ"])

    position = node("GeometryNodeInputPosition", "成形前の座標", -1180, 550).outputs[0]
    xyz = node("ShaderNodeSeparateXYZ", "円周と高さ", -970, 550)
    assign(position, xyz.inputs[0])
    x_axis, y_axis, z_axis = xyz.outputs
    phase = math_op("ARCTAN2", "円周上の角度", -750, 550, y_axis, x_axis)
    phase = math_op("MULTIPLY", "溝の位相", -530, 550, phase, input_at("溝の数", -750, 330))
    cosine = math_op("COSINE", "一周の波", -320, 550, phase)
    wave = math_op("MULTIPLY_ADD", "溝の深さ分布", -105, 550, cosine, 0.5, 0.5)
    cut = math_op("MULTIPLY", "溝の凹み", 110, 550, wave, input_at("溝の深さ", -105, 335))
    lobe = math_op("SUBTRACT", "凹凸の倍率", 330, 550, 1.0, cut)

    t = math_op("ADD", "高さを0～1に", -750, 60, z_axis, 0.5)
    from_top = math_op("SUBTRACT", "上端からの位置", -525, 115, 1.0, t)
    flare = math_op("MULTIPLY_ADD", "裾のテーパー", -100, 100, from_top,
                    input_at("裾の張り", -325, -100), 1.0)
    # A smooth shoulder over the first and last 15% of the height.
    nearest_end = math_op("MINIMUM", "縁までの距離", -325, -330, t, from_top)
    shoulder = node("ShaderNodeMapRange", "縁の面取り", -85, -340)
    shoulder.interpolation_type = "SMOOTHSTEP"
    assign(nearest_end, shoulder.inputs["Value"])
    shoulder.inputs["From Max"].default_value = 0.15
    shoulder.inputs["To Min"].default_value = 0.92
    shoulder.inputs["To Max"].default_value = 1.0
    profile = math_op("MULTIPLY", "縦断面", 140, 100, flare, shoulder.outputs["Result"])
    radius = math_op("MULTIPLY", "基準寸法", 365, 100, profile, input_at("基準半径", 135, -160))
    radius = math_op("MULTIPLY", "成形半径", 590, 390, radius, lobe)

    sx = math_op("MULTIPLY", "成形後のX", 805, 510, x_axis, radius)
    sy = math_op("MULTIPLY", "成形後のY", 805, 295, y_axis, radius)
    sz = math_op("MULTIPLY", "成形後のZ", 805, 75, t, input_at("高さ", 565, -140))
    combined = node("ShaderNodeCombineXYZ", "新しい頂点位置", 1050, 510)
    for value, socket in zip((sx, sy, sz), combined.inputs):
        assign(value, socket)
    assign(combined.outputs[0], adjusted.inputs["Position"])
    for item in tree.nodes:
        item.select = False
    tree.use_fake_user = True
    tree.asset_mark()
    tree.asset_data.description = tree.description
    return tree


def add_knob_asset(material):
    """Create isolated comparison scene and GN asset without switching windows or selection."""
    tree = make_knob_group()
    scene = bpy.data.scenes.new(SCENE_NAME)
    samples = bpy.data.collections.new("ノブ｜3つの断面")
    studio = bpy.data.collections.new("ノブ｜撮影")
    scene.collection.children.link(samples)
    scene.collection.children.link(studio)
    sockets = [s for s in tree.interface.items_tree if s.in_out == "INPUT"]
    for index, (name, *values) in enumerate(PRESETS):
        mesh = bpy.data.meshes.new(name)
        obj = bpy.data.objects.new(name, mesh)
        samples.objects.link(obj)
        obj.location.x = (index - 1) * 2.50
        obj.rotation_euler.z = math.radians(15 if index == 1 else 5)
        modifier = obj.modifiers.new("成形ノブ", "NODES")
        modifier.node_group = tree
        for socket, value in zip(sockets, (*values, material)):
            modifier[socket.identifier] = value

    backdrop = bpy.data.materials.new("ノブ撮影用｜砂色")
    backdrop.diffuse_color = (0.70, 0.65, 0.54, 1)
    backdrop.use_nodes = True
    shader = backdrop.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (0.70, 0.65, 0.54, 1)
    shader.inputs["Emission Color"].default_value = (0.40, 0.38, 0.32, 1)
    shader.inputs["Emission Strength"].default_value = 0.42
    shader.inputs["Roughness"].default_value = 1.0
    mesh = bpy.data.meshes.new("ノブ｜背景紙")
    mesh.from_pydata([(-100, -100, 0), (100, -100, 0), (100, 100, 0), (-100, 100, 0)],
                     [], [(0, 1, 2, 3)])
    floor = bpy.data.objects.new(mesh.name, mesh)
    studio.objects.link(floor)
    mesh.materials.append(backdrop)
    floor.location.z = -0.002

    def place(data, position, target):
        obj = bpy.data.objects.new(data.name, data)
        studio.objects.link(obj)
        obj.location = position
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
        return obj

    sun = bpy.data.lights.new("ノブ｜主光", "SUN")
    sun.energy = 2.6
    sun.angle = math.radians(11)
    sun.use_shadow_jitter = True
    place(sun, (-5, -4.6, 7), (0, 0, 0))
    fill = bpy.data.lights.new("ノブ｜補助光", "AREA")
    fill.energy = 120
    fill.shape = "DISK"
    fill.size = 6
    place(fill, (2.5, -5.2, 5.5), (0, 0, 0.5))
    world = bpy.data.worlds.new("ノブ｜スタジオ")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20, 0.21, 0.23, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    scene.world = world
    cam = bpy.data.cameras.new("ノブ｜断面比較")
    cam.type = "ORTHO"
    cam.ortho_scale = 8.1
    scene.camera = place(cam, (1.4, -12, 8.8), (0, 0, 0.48))
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 16
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.filepath = "//"
    return tree
