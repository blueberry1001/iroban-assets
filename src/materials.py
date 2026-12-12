"""Original two-ink EEVEE shader. Public values are per material instance."""
import bpy


GROUP = "IROBAN • 二色刷り"
MAIN = "IROBAN • 01 翡翠"
OCHRE = "IROBAN • 02 山吹"
DUSK = "IROBAN • 03 薄暮"


def rgba(hexcode):
    def linear(byte):
        x = byte / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return tuple(linear(int(hexcode[i:i + 2], 16)) for i in (0, 2, 4)) + (1.0,)


def make_group():
    tree = bpy.data.node_groups.new(GROUP, 'ShaderNodeTree')
    tree.description = "照明の明暗を二色に置き換え、インクを紙に刷ったような粒を重ねます。EEVEE用。"
    tree.interface.new_socket(name="シェーダー", in_out='OUTPUT', socket_type='NodeSocketShader')
    raw_color = tree.interface.new_socket(name="刷り色", in_out='OUTPUT', socket_type='NodeSocketColor')
    raw_color.description = "紙目まで含めた最終色。色補正などのカラー入力に接続できます"
    light_mask = tree.interface.new_socket(name="明部マスク", in_out='OUTPUT', socket_type='NodeSocketFloat')
    light_mask.description = "照明と境界のにじみを反映。黒が影、白が明部。紙目には影響されません"
    for name, code, desc in [('明部の色', '39AD99', '光が当たった面のインク色'),
                             ('影の色', '155660', '暗い面と落ち影に使うインク色')]:
        s = tree.interface.new_socket(name=name, in_out='INPUT', socket_type='NodeSocketColor')
        s.default_value, s.description = rgba(code), desc
    for name, val, lo, hi, desc in [
            ('影の広さ', .34, 0, 2, '大きくすると影色の面積が広がります。照明の強さに合わせて調整'),
            ('境界のにじみ', .035, .001, .5, '明暗が混ざる幅。小さくすると硬いセル影'),
            ('紙目の強さ', .28, 0, 1, 'インクに紙色がのぞく量。0で均一なベタ塗り'),
            ('紙目の細かさ', 150, 1, 500, '生成座標を使った粒の密度。大きいほど細かくなります')]:
        s = tree.interface.new_socket(name=name, in_out='INPUT', socket_type='NodeSocketFloat')
        s.min_value, s.max_value, s.default_value, s.description = lo, hi, val, desc

    def node(kind, label, x, y, width=165):
        n = tree.nodes.new(kind)
        n.label, n.location, n.width = label, (x, y), width
        return n

    def controls(names, x, y):
        n = node('NodeGroupInput', '素材の設定', x, y)
        for out in n.outputs:
            out.hide = out.name not in names
        return n

    link = tree.links.new
    diffuse = node('ShaderNodeBsdfDiffuse', '白い面で照明を測る', 0, 450)
    diffuse.inputs['Color'].default_value = (1, 1, 1, 1)
    conversion = node('ShaderNodeShaderToRGB', '照明を色に変換', 220, 450)
    luma = node('ShaderNodeRGBToBW', '明るさだけを使う', 430, 450)
    link(diffuse.outputs[0], conversion.inputs[0])
    link(conversion.outputs['Color'], luma.inputs[0])

    limits = controls({'影の広さ', '境界のにじみ'}, 0, 170)
    for y, op, label in [(190, 'SUBTRACT', '影色の端'), (-10, 'ADD', '明部色の端')]:
        edge = node('ShaderNodeMath', label, 400, y)
        edge.operation = op
        link(limits.outputs['影の広さ'], edge.inputs[0])
        link(limits.outputs['境界のにじみ'], edge.inputs[1])
        if op == 'SUBTRACT':
            lower = edge
        else:
            upper = edge
    band = node('ShaderNodeMapRange', '明暗の境界', 660, 410)
    band.interpolation_type = 'SMOOTHSTEP'
    link(luma.outputs[0], band.inputs['Value'])
    link(lower.outputs[0], band.inputs['From Min'])
    link(upper.outputs[0], band.inputs['From Max'])
    colors = controls({'明部の色', '影の色'}, 660, 50)
    palette = node('ShaderNodeMixRGB', '二色を刷り分ける', 900, 410)
    link(band.outputs[0], palette.inputs[0])
    link(colors.outputs['影の色'], palette.inputs[1])
    link(colors.outputs['明部の色'], palette.inputs[2])

    coords = node('ShaderNodeTexCoord', 'UV不要の生成座標', 0, -280)
    grain_control = controls({'紙目の細かさ'}, 0, -540)
    noise = node('ShaderNodeTexNoise', '紙の凹凸', 220, -290)
    noise.inputs['Detail'].default_value = 1.3
    link(coords.outputs['Generated'], noise.inputs['Vector'])
    link(grain_control.outputs['紙目の細かさ'], noise.inputs['Scale'])
    peaks = node('ShaderNodeMapRange', '紙がのぞく粒', 450, -290)
    peaks.interpolation_type = 'SMOOTHSTEP'
    peaks.inputs['From Min'].default_value = .52
    peaks.inputs['From Max'].default_value = .72
    peaks.inputs['To Max'].default_value = .58
    link(noise.outputs['Fac'], peaks.inputs['Value'])
    amount = controls({'紙目の強さ'}, 450, -600)
    grain = node('ShaderNodeMath', '紙目の濃度', 700, -290)
    grain.operation = 'MULTIPLY'
    link(peaks.outputs[0], grain.inputs[0])
    link(amount.outputs['紙目の強さ'], grain.inputs[1])
    printed = node('ShaderNodeMixRGB', '紙色を重ねる', 1130, 200)
    printed.inputs[2].default_value = rgba('F3DFC2')
    link(grain.outputs[0], printed.inputs[0])
    link(palette.outputs[0], printed.inputs[1])
    shader = node('ShaderNodeEmission', '刷り上がり', 1340, 200)
    output = node('NodeGroupOutput', '', 1550, 200)
    link(printed.outputs[0], shader.inputs['Color'])
    link(shader.outputs[0], output.inputs['シェーダー'])
    link(printed.outputs[0], output.inputs['刷り色'])
    link(band.outputs[0], output.inputs['明部マスク'])
    for n in tree.nodes:
        n.select = False
    tree.use_fake_user = True
    tree.asset_mark()
    tree.asset_data.description = tree.description
    return tree


def build_materials():
    tree = make_group()
    recipes = [
        # key, datablock, lit hex, dark hex, threshold, softness, grain, frequency
        ('body', MAIN, '39AD99', '155660', .34, .035, .28, 150),
        ('ochre', OCHRE, 'FFC857', 'AC452E', .44, .008, .0, 150),
        ('dusk', DUSK, 'B2B4ED', '4C456E', .35, .16, .73, 70),
        ('cream', '部品 • 象牙', 'FFE5AB', 'BE986F', .32, .05, .13, 130),
        ('ink', '部品 • 濃藍', '314A56', '152F40', .34, .04, .08, 120),
        ('accent', '部品 • 朱', 'FF694A', 'BB443E', .34, .025, .14, 130),
        ('metal', '部品 • 錫', 'C4D5C6', '748C91', .36, .045, .12, 145),
        ('shadow', '部品 • 墨', '243946', '112531', .37, .035, .025, 150),
        ('paper', '部品 • 白磁', 'F3EAD0', 'BDAF9B', .32, .06, .16, 140)]
    result = {}
    for key, name, lit, dark, threshold, softness, grain, frequency in recipes:
        m = bpy.data.materials.new(name)
        m.diffuse_color = rgba(lit)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        instance = m.node_tree.nodes.new('ShaderNodeGroup')
        instance.node_tree = tree
        instance.name = GROUP
        instance.label = '色版 ｜ 二色刷り'
        instance.location = (-240, 140)
        instance.width = 270
        for socket, value in zip(instance.inputs, (rgba(lit), rgba(dark), threshold, softness, grain, frequency)):
            socket.default_value = value
        output = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
        output.location = (120, 140)
        m.node_tree.links.new(instance.outputs[0], output.inputs['Surface'])
        output.select = False
        instance.select = True
        m.node_tree.nodes.active = instance
        if key in {'body', 'ochre', 'dusk'}:
            m.use_fake_user = True
            m.asset_mark()
            m.asset_data.description = f'{name} ｜ EEVEE用。シェーダーエディターで色・境界・紙目を調整。'
        result[key] = m
    return result
