"""Local, dominant-axis halftone for the shadow output of the two-ink shader."""
import bpy

from materials import rgba


GROUP_NAME = "IROBAN • 影の網点"
MATERIAL_NAME = "IROBAN • 04 網点"
MASK = "明部マスク"


def halftone_group():
    tree = bpy.data.node_groups.new(GROUP_NAME, "ShaderNodeTree")
    tree.description = "影に丸い網点を刷ります。UV不要の局所座標投影。非均一スケールでは点も伸びます。"
    tree.interface.new_socket(name="シェーダー", in_out="OUTPUT", socket_type="NodeSocketShader")
    specs = (
        (MASK, "NodeSocketFloat", 0.0, 0.0, 1.0, "白が地色、黒が網点。二色刷りの明部マスクに接続"),
        ("地色", "NodeSocketColor", rgba("F2AD9C"), None, None, "明部と網点のすき間に使う紙の色"),
        ("インク色", "NodeSocketColor", rgba("2A3150"), None, None, "網点の色"),
        ("線数", "NodeSocketFloat", 10.0, 0.25, 150.0, "局所座標1単位あたりの網点の列数"),
        ("網角度", "NodeSocketFloat", 28.0, -180.0, 180.0, "投影面の中で網を回す角度（度）"),
        ("網点の濃さ", "NodeSocketFloat", 0.91, 0.0, 1.0, "点の面積で濃さを調整。0で地色のみ"),
    )
    for name, kind, val, low, high, description in specs:
        s = tree.interface.new_socket(name=name, in_out="INPUT", socket_type=kind)
        if low is not None:
            s.min_value, s.max_value = low, high
        s.default_value = val
        s.description = description

    def node(kind, label, x, y):
        item = tree.nodes.new(kind)
        item.label = label
        item.location = (x, y)
        item.width = 160
        return item

    def set_input(value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value

    def source(name, x, y):
        item = node("NodeGroupInput", "刷り設定", x, y)
        for out in item.outputs:
            out.hide = out.name != name
        return item.outputs[name]

    def op(operation, label, x, y, *values):
        item = node("ShaderNodeMath", label, x, y)
        item.operation = operation
        for sock, val in zip(item.inputs, values):
            set_input(val, sock)
        return item.outputs[0]

    def vector_mix(label, x, y, factor, a, b):
        item = node("ShaderNodeMix", label, x, y)
        item.data_type = "VECTOR"
        for name, value in (("A", a), ("B", b)):
            sock = next(s for s in item.inputs if s.name == name and s.type == "VECTOR")
            set_input(value, sock)
        set_input(factor, item.inputs[0])
        return next(s for s in item.outputs if s.type == "VECTOR")

    # Rotate world normals to local space before choosing a projection plane.
    geom = node("ShaderNodeNewGeometry", "面の向き", 0, 260)
    local = node("ShaderNodeVectorTransform", "局所法線", 210, 260)
    local.vector_type = "NORMAL"
    local.convert_from, local.convert_to = "WORLD", "OBJECT"
    set_input(geom.outputs["True Normal"], local.inputs[0])
    absolute = node("ShaderNodeVectorMath", "向きの大きさ", 420, 260)
    absolute.operation = "ABSOLUTE"
    set_input(local.outputs[0], absolute.inputs[0])
    normal = node("ShaderNodeSeparateXYZ", "軸の成分", 630, 260)
    set_input(absolute.outputs[0], normal.inputs[0])
    nx, ny, nz = normal.outputs
    yz_first = op("GREATER_THAN", "XがYより強い", 840, 350, nx, ny)
    yz_second = op("GREATER_THAN", "XがZより強い", 840, 145, nx, nz)
    choose_yz = op("MULTIPLY", "側面の投影", 1050, 300, yz_first, yz_second)
    choose_xz = op("GREATER_THAN", "正面の投影", 840, -50, ny, nz)

    coords = node("ShaderNodeTexCoord", "素材に固定する座標", 0, 780)
    xyz = node("ShaderNodeSeparateXYZ", "局所座標", 210, 780)
    set_input(coords.outputs["Object"], xyz.inputs[0])
    x_pos, y_pos, z_pos = xyz.outputs

    def plane(label, y, u, v):
        item = node("ShaderNodeCombineXYZ", label, 620, y)
        set_input(u, item.inputs["X"])
        set_input(v, item.inputs["Y"])
        return item.outputs[0]

    xy = plane("上面 XY", 980, x_pos, y_pos)
    xz = plane("正面 XZ", 785, x_pos, z_pos)
    yz = plane("側面 YZ", 590, y_pos, z_pos)
    proj = vector_mix("上面・正面を選ぶ", 1070, 900, choose_xz, xy, xz)
    proj = vector_mix("側面を選ぶ", 1280, 900, choose_yz, proj, yz)
    radians = op("RADIANS", "角度を変換", 1280, 450, source("網角度", 1070, 525))
    rot = node("ShaderNodeVectorRotate", "網を回す", 1490, 900)
    rot.rotation_type = "Z_AXIS"
    set_input(proj, rot.inputs["Vector"])
    set_input(radians, rot.inputs["Angle"])
    dense = node("ShaderNodeVectorMath", "線数を合わせる", 1700, 900)
    dense.operation = "SCALE"
    set_input(rot.outputs[0], dense.inputs[0])
    set_input(source("線数", 1490, 535), dense.inputs["Scale"])
    frac = node("ShaderNodeVectorMath", "一つの網目", 1910, 900)
    frac.operation = "FRACTION"
    set_input(dense.outputs[0], frac.inputs[0])
    distance = node("ShaderNodeVectorMath", "点の中心からの距離", 2120, 900)
    distance.operation = "DISTANCE"
    set_input(frac.outputs[0], distance.inputs[0])
    distance.inputs[1].default_value = (0.5, 0.5, 0.0)

    # Coverage is proportional to the desired ink density (disc area ~ radius²).
    shadow = op("SUBTRACT", "影の量", 1490, 190, 1.0, source(MASK, 1280, 210))
    strength = op("MULTIPLY", "影に刷る濃度", 1700, 190, shadow, source("網点の濃さ", 1490, -30))
    radius = op("SQRT", "面積から半径へ", 1910, 190, strength)
    radius = op("MULTIPLY", "丸点の半径", 2120, 190, radius, 0.475)
    edge = op("SUBTRACT", "点の内外", 2330, 600, radius, distance.outputs["Value"])
    soft = node("ShaderNodeMapRange", "細線の縁", 2540, 600)
    soft.interpolation_type = "SMOOTHSTEP"
    set_input(edge, soft.inputs["Value"])
    soft.inputs["From Min"].default_value = 0.0
    soft.inputs["From Max"].default_value = 0.032
    mix = node("ShaderNodeMixRGB", "紙に網点を刷る", 2750, 610)
    set_input(soft.outputs["Result"], mix.inputs[0])
    set_input(source("地色", 2535, 225), mix.inputs[1])
    set_input(source("インク色", 2535, 75), mix.inputs[2])
    shader = node("ShaderNodeEmission", "刷り上がり", 2960, 610)
    set_input(mix.outputs[0], shader.inputs["Color"])
    out = node("NodeGroupOutput", "出力", 3170, 610)
    set_input(shader.outputs[0], out.inputs[0])
    for item in tree.nodes:
        item.select = False
    tree.asset_mark()
    tree.asset_data.description = tree.description
    tree.use_fake_user = True
    return tree


def add_halftone_preset(base_group):
    """Build an independent material preset using the existing group's light mask."""
    material = bpy.data.materials.new(MATERIAL_NAME)
    material.diffuse_color = rgba("F2AD9C")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    base = tree.nodes.new("ShaderNodeGroup")
    base.node_tree = base_group
    base.name = base_group.name
    base.label = "影の範囲"
    base.width, base.location = 225, (-420, 120)
    for control in base.inputs:
        control.hide = control.name not in {"影の広さ", "境界のにじみ"}
    base.inputs["影の広さ"].default_value = 0.36
    base.inputs["境界のにじみ"].default_value = 0.08
    base.outputs["シェーダー"].hide = True
    screen = tree.nodes.new("ShaderNodeGroup")
    screen.node_tree = halftone_group()
    screen.name = GROUP_NAME
    screen.label = "影の網点"
    screen.width, screen.location = 240, (-115, 120)
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (220, 120)
    tree.links.new(base.outputs[MASK], screen.inputs[MASK])
    tree.links.new(screen.outputs[0], output.inputs["Surface"])
    for item in tree.nodes:
        item.select = item == screen
    tree.nodes.active = screen
    material.use_fake_user = True
    material.asset_mark()
    material.asset_data.description = "EEVEE用。影にオブジェクト固定の丸い網点を刷ります。UV不要。"
    return material
