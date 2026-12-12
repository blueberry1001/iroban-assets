"""A bounded Repeat Zone evaluates the original knob generator once per specimen."""
import bpy


NAME = "IROBAN • ノブ配列"


def build_knob_array(knob):
    """Register an editable geometry asset without placing anything in a scene."""
    tree = bpy.data.node_groups.new(NAME, 'GeometryNodeTree')
    tree.is_modifier = True
    tree.description = "先頭を原点にX方向へ並べます。同じシード・同じ番号なら同じ形。溝と裾の形が個体ごとに変わります。"
    tree.interface.new_socket(name='ジオメトリ', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    for name, kind, default, lo, hi, tip in (
            ('個数', 'NodeSocketInt', 5, 1, 8, '1～8個。増減しても残る番号の形は維持されます'),
            ('間隔', 'NodeSocketFloat', 2.25, 2.2, 10.0, '隣のノブまでの中心間距離'),
            ('シード', 'NodeSocketInt', 7, 0, 9999, '形の組合せを決める整数。同じ値に戻すと同じ形に戻ります'),
            ('形のばらつき', 'NodeSocketFloat', .85, 0., 1., '0で同じ形。上げると溝数、深さ、裾の張りの違いが大きくなります')):
        s = tree.interface.new_socket(name=name, in_out='INPUT', socket_type=kind)
        s.min_value, s.max_value, s.default_value, s.description = lo, hi, default, tip
    s = tree.interface.new_socket(name='マテリアル', in_out='INPUT', socket_type='NodeSocketMaterial')
    s.description = '全てのノブに使用するマテリアル'

    def node(kind, label, x, y):
        n = tree.nodes.new(kind)
        n.label, n.location, n.width = label, (x, y), 172
        return n

    def feed(sock, value):
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, sock)
        else:
            sock.default_value = value

    def controls(names, x, y):
        n = node('NodeGroupInput', '配列の設定', x, y)
        for sock in n.outputs:
            sock.hide = sock.name not in names
        return n.outputs

    def math(op, label, x, y, *values):
        n = node('ShaderNodeMath', label, x, y)
        n.operation = op
        for sock, value in zip(n.inputs, values):
            feed(sock, value)
        return n.outputs[0]

    count = controls({'個数'}, -1120, 660)
    clamp = node('ShaderNodeClamp', '計算量の上限', -900, 670)
    feed(clamp.inputs['Value'], count['個数'])
    clamp.inputs['Min'].default_value = 1
    clamp.inputs['Max'].default_value = 8

    start = node('GeometryNodeRepeatInput', '個体ごとに成形', -665, 660)
    end = node('GeometryNodeRepeatOutput', '並べたノブ', 1360, 660)
    start.pair_with_output(end)
    feed(start.inputs['Iterations'], clamp.outputs[0])
    settings = controls({'シード', '形のばらつき'}, -680, 285)
    random = node('FunctionNodeRandomValue', '個体番号とシードを組にする', -415, 295)
    random.data_type = 'FLOAT_VECTOR'
    feed(random.inputs['ID'], start.outputs['Iteration'])
    feed(random.inputs['Seed'], settings['シード'])
    random.inputs['Min'].default_value = (-1, -1, -1)
    random.inputs['Max'].default_value = (1, 1, 1)
    variation = node('ShaderNodeVectorMath', '三つの形状の変化幅', -190, 290)
    variation.operation = 'SCALE'
    feed(variation.inputs[0], random.outputs['Value'])
    feed(variation.inputs['Scale'], settings['形のばらつき'])
    axes = node('ShaderNodeSeparateXYZ', '溝数・深さ・裾', 25, 295)
    feed(axes.inputs[0], variation.outputs['Vector'])

    lobes = math('MULTIPLY_ADD', '溝数 4～16', 265, 350, axes.outputs['X'], 6., 10.)
    lobes = math('ROUND', '溝の本数は整数', 490, 360, lobes)
    depth = math('MULTIPLY_ADD', '溝の深さ 0.06～0.44', 265, 100, axes.outputs['Y'], .19, .25)
    flare = math('MULTIPLY_ADD', '裾の張り −0.30～0.54', 265, -155, axes.outputs['Z'], .42, .12)
    mat = controls({'マテリアル'}, 490, -150)
    part = node('GeometryNodeGroup', '各番号で元のノブを成形', 720, 330)
    part.node_tree = knob
    part.inputs['基準半径'].default_value = .70
    part.inputs['高さ'].default_value = .82
    for key, value in [('溝の数', lobes), ('溝の深さ', depth), ('裾の張り', flare), ('マテリアル', mat['マテリアル'])]:
        feed(part.inputs[key], value)

    step = controls({'間隔'}, -415, 955)
    offset = math('MULTIPLY', '番号 × 間隔', -165, 935, start.outputs['Iteration'], step['間隔'])
    translate = node('ShaderNodeCombineXYZ', 'X方向に並べる', 490, 885)
    feed(translate.inputs['X'], offset)
    transform = node('GeometryNodeTransform', '成形した個体を配置', 930, 525)
    feed(transform.inputs['Geometry'], part.outputs['ジオメトリ'])
    feed(transform.inputs['Translation'], translate.outputs['Vector'])
    join = node('GeometryNodeJoinGeometry', 'これまでの列に連結', 1150, 630)
    feed(join.inputs['Geometry'], start.outputs['Geometry'])
    feed(join.inputs['Geometry'], transform.outputs['Geometry'])
    feed(end.inputs['Geometry'], join.outputs['Geometry'])
    output = node('NodeGroupOutput', 'ノブ配列', 1590, 665)
    feed(output.inputs['ジオメトリ'], end.outputs['Geometry'])
    for item in tree.nodes:
        item.select = False
    tree.use_fake_user = True
    tree.asset_mark()
    tree.asset_data.description = tree.description
    tree.asset_data.tags.new('形状バリエーション')
    return tree
