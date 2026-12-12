"""A reusable flat fan of tapered graphic strokes. Local +Z faces the camera."""
import bpy


GROUP_NAME = "IROBAN • 扇の集中線"
OBJECT_NAME = "IROBAN • 配置用 05 扇の集中線"
INK_NAME = "集中線 ｜ 藍インク"


def ink_material():
    mat = bpy.data.materials.new(INK_NAME)
    mat.diffuse_color = (0.030, 0.062, 0.090, 1)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    ink = tree.nodes.new("ShaderNodeEmission")
    ink.inputs["Color"].default_value = mat.diffuse_color
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location.x = 240
    tree.links.new(ink.outputs[0], output.inputs["Surface"])
    return mat


def build_film_accent():
    """Return the portable Geometry Nodes group and an unlinked, configured object."""
    ink = ink_material()
    tree = bpy.data.node_groups.new(GROUP_NAME, "GeometryNodeTree")
    tree.is_modifier = True
    tree.description = "ローカルXYに集中線を生成。「開き」を0から1へ動かすと内側から伸びます。"
    tree.interface.new_socket(name="ジオメトリ", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    specs = [
        ("本数", "NodeSocketInt", 29, 1, 160, "線の本数。360度で端が重複しません"),
        ("扇の角度", "NodeSocketFloat", 360, 1, 360, "線を置く扇の幅（度）。360で全周"),
        ("向き", "NodeSocketFloat", 90, -360, 360, "扇の中心角。0度は+X、90度は+Y"),
        ("内半径", "NodeSocketFloat", 0.86, 0, 20, "最大に開いた時の、中心から線の始点までの距離"),
        ("線の長さ", "NodeSocketFloat", 0.88, 0.01, 20, "最大に開いたときの線の長さ"),
        ("線の幅", "NodeSocketFloat", 0.095, 0.001, 4, "一本の線の幅"),
        ("抑揚", "NodeSocketFloat", 0.68, 0, 1, "太さと長さに規則的な大小を付ける量"),
        ("開き", "NodeSocketFloat", 1, 0, 1, "0で消え、1で全開。アニメーション向け"),
    ]
    for name, kind, default, low, high, description in specs:
        sk = tree.interface.new_socket(name=name, in_out="INPUT", socket_type=kind)
        sk.min_value, sk.max_value, sk.default_value = low, high, default
        sk.description = description
    socket = tree.interface.new_socket(name="インク", in_out="INPUT", socket_type="NodeSocketMaterial")
    socket.description = "線全体に使うマテリアル"
    socket.default_value = ink

    def node(kind, label, x, y):
        n = tree.nodes.new(kind)
        n.label = label
        n.location = (x, y)
        n.width = 158
        return n

    def assign(value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value

    def control(name, x, y):
        item = node("NodeGroupInput", "設定", x, y)
        for out in item.outputs:
            out.hide = out.name != name
        return item.outputs[name]

    def calc(op, label, x, y, *values):
        item = node("ShaderNodeMath", label, x, y)
        item.operation = op
        for value, sock in zip(values, item.inputs):
            assign(value, sock)
        return item.outputs[0]

    def vector(label, x, y, a, b, c):
        item = node("ShaderNodeCombineXYZ", label, x, y)
        for v, sk in zip((a,b,c), item.inputs):
            assign(v, sk)
        return item.outputs[0]

    # Six real vertices and one face form a tapered stroke; its origin is the tip.
    hexagon = node("GeometryNodeMeshCircle", "一本の輪郭", -1530, 1260)
    hexagon.fill_type = "NGON"
    hexagon.inputs["Vertices"].default_value = 6
    pos = node("GeometryNodeInputPosition", "元の座標", -1530, 970)
    parts = node("ShaderNodeSeparateXYZ", "輪郭を分解", -1340, 970)
    assign(pos.outputs[0], parts.inputs[0])
    t = calc("MULTIPLY_ADD", "内端から外端", -1140, 1090, parts.outputs["X"], .5, .5)
    taper = calc("MULTIPLY_ADD", "外側を太く", -945, 890, t, .58, .12)
    edge_y = calc("MULTIPLY", "線幅の形", -748, 905, parts.outputs["Y"], taper)
    profile = vector("先細りの面", -540, 1110, t, edge_y, 0)
    nib = node("GeometryNodeSetPosition", "一本の集中線", -335, 1260)
    assign(hexagon.outputs["Mesh"], nib.inputs["Geometry"])
    assign(profile, nib.inputs["Position"])

    # Full circles use N equal steps, open arcs use N-1 and span both ends.
    # With just one stroke the normalized angle is zero (the fan centre).
    n = control("本数", -1530, 510)
    sweep = control("扇の角度", -1530, 325)
    idx = node("GeometryNodeInputIndex", "線の番号", -1530, 125).outputs[0]
    count_less = calc("SUBTRACT", "開いた弧の分母", -1320, 550, n, 1)
    full = calc("GREATER_THAN", "全周か", -1320, 320, sweep, 359.999)
    steps = calc("ADD", "重複しない分母", -1120, 530, count_less, full)
    denom = calc("MAXIMUM", "一本でも有効", -925, 535, steps, 1)
    ratio = calc("DIVIDE", "通し番号を正規化", -720, 535, idx, denom)
    centered = calc("SUBTRACT", "扇の中央を原点に", -515, 535, ratio, .5)
    multiple = calc("GREATER_THAN", "複数本", -1120, 295, n, 1)
    offset = calc("MULTIPLY", "一本の時は中央", -290, 535, centered, multiple)
    radians = calc("MULTIPLY_ADD", "向きを加算（度）", -65, 535, offset, sweep,
                   control("向き", -280, 330))
    angle = calc("RADIANS", "回転角", 125, 535, radians)
    ex = calc("COSINE", "X方向", 325, 630, angle)
    ey = calc("SINE", "Y方向", 325, 420, angle)
    direction = vector("放射方向", 535, 610, ex, ey, 0)
    rotation = vector("線の向き", 535, 370, 0, 0, angle)

    phase = control("開き", -1470, -100)
    span = calc("MULTIPLY_ADD", "中心から開く", -1250, -85, phase, .38, .62)
    radial = calc("MULTIPLY", "始点の半径", -1030, -85, span, control("内半径", -1250, -285))
    displacement = node("ShaderNodeVectorMath", "始点の位置", 745, 600)
    displacement.operation = "SCALE"
    assign(direction, displacement.inputs[0])
    assign(radial, displacement.inputs["Scale"])

    # Repeating groups of five give a legible rhythm at any frame, without jitter.
    stagger = calc("MULTIPLY", "線のリズム", -1250, -520, idx, 3)
    stagger = calc("MODULO", "5本の反復", -1040, -510, stagger, 5)
    stagger = calc("MULTIPLY", "長短の幅", -845, -510, stagger, .145)
    variation = calc("MULTIPLY", "抑揚を適用", -640, -500, stagger, control("抑揚", -845, -730))
    rhythm = calc("SUBTRACT", "長さの比率", -425, -500, 1, variation)
    live_length = calc("MULTIPLY", "出現する長さ", -405, -235, phase, control("線の長さ", -625, -230))
    length = calc("MULTIPLY", "各線の長さ", -185, -260, rhythm, live_length)
    opening_width = calc("SQRT", "出現する太さ", -410, -785, phase)
    width = calc("MULTIPLY", "設定する太さ", -180, -770, opening_width, control("線の幅", -405, -990))
    width = calc("MULTIPLY", "各線の太さ", 20, -730, width, rhythm)
    scale = vector("線の寸法", 230, -310, length, width, 1)

    points = node("GeometryNodeMeshLine", "本数分の点", 550, 1260)
    points.inputs["Offset"].default_value = (0,0,1)
    assign(n, points.inputs["Count"])
    position_points = node("GeometryNodeSetPosition", "扇に沿って配置", 945, 1150)
    assign(points.outputs["Mesh"], position_points.inputs["Geometry"])
    assign(displacement.outputs[0], position_points.inputs["Position"])
    stamp = node("GeometryNodeInstanceOnPoints", "面を並べる", 1160, 1200)
    assign(position_points.outputs[0], stamp.inputs["Points"])
    assign(nib.outputs[0], stamp.inputs["Instance"])
    assign(rotation, stamp.inputs["Rotation"])
    assign(scale, stamp.inputs["Scale"])
    realize = node("GeometryNodeRealizeInstances", "線を実体化", 1370, 1200)
    assign(stamp.outputs[0], realize.inputs[0])
    hide = node("GeometryNodeDeleteGeometry", "閉じたら非表示", 1580, 1200)
    hide.domain = "POINT"
    assign(realize.outputs[0], hide.inputs["Geometry"])
    # A scalar socket with a minimum of zero permits an exact zero comparison.
    off = calc("LESS_THAN", "開きがゼロ", 1360, 880,
               control("開き", 1150, 840), 0.000001)
    assign(off, hide.inputs["Selection"])
    color = node("GeometryNodeSetMaterial", "インクで刷る", 1790, 1200)
    assign(hide.outputs[0], color.inputs["Geometry"])
    assign(control("インク", 1570, 905), color.inputs["Material"])
    output = node("NodeGroupOutput", "集中線", 2000, 1200)
    assign(color.outputs[0], output.inputs["ジオメトリ"])
    for item in tree.nodes:
        item.select = False
    tree.use_fake_user = True
    tree.asset_mark()
    tree.asset_data.description = tree.description
    mesh = bpy.data.meshes.new("集中線・生成元")
    obj = bpy.data.objects.new(OBJECT_NAME, mesh)
    mod = obj.modifiers.new("扇の集中線", "NODES")
    mod.node_group = tree
    obj.use_fake_user = True
    obj.asset_mark()
    obj.asset_data.description = "そのまま置ける集中線。ローカルXY面に線が開きます。"
    return tree, obj
