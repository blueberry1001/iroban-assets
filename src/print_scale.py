"""Add optional object-scale compensation to the portable halftone material."""
import bpy

from halftone import GROUP_NAME, MATERIAL_NAME


CONTROL = '実寸で揃える'


def compensate_print_scale():
    tree = bpy.data.node_groups[GROUP_NAME]
    # Keep the old local-unit convention for callers of the group. The portable
    # ready-made material opts into physical spacing for imported meshes.
    control = tree.interface.new_socket(name=CONTROL, in_out='INPUT', socket_type='NodeSocketBool')
    control.default_value = False
    control.description = 'オンで1 Blender単位あたりの線数を揃えます。オフで元メッシュに固定します。'
    tree.interface.items_tree['線数'].description = '1単位あたりの列数。実寸で揃えるとシーン内の長さが基準。'
    tree.description = '物体のローカル面に沿う網点。実寸で揃えると未適用スケールを補正します。'
    items = tree.nodes
    link = tree.links.new
    def node(kind, label, x, y):
        n = items.new(kind)
        n.label = label
        n.location = x, y
        n.width = 165
        return n

    split = next(n for n in items if n.label == '局所座標')
    local = split.inputs[0].links[0].from_socket
    axes = node('ShaderNodeCombineXYZ', '各軸の実長', -820, 1340)
    for index, name in enumerate('XYZ'):
        y = 1760 - index * 270
        basis = node('ShaderNodeVectorTransform', '局所'+name+'の基底', -1260, y)
        basis.vector_type = 'VECTOR'
        basis.convert_from = 'OBJECT'
        basis.convert_to = 'WORLD'
        basis.inputs['Vector'].default_value = tuple(1 if k==index else 0 for k in range(3))
        length = node('ShaderNodeVectorMath', name+'軸の長さ', -1040, y)
        length.operation = 'LENGTH'
        link(basis.outputs['Vector'], length.inputs[0])
        link(length.outputs['Value'], axes.inputs[index])
    physical = node('ShaderNodeVectorMath', '局所座標を実寸へ', -590, 1260)
    physical.operation = 'MULTIPLY'
    # The existing object-space position stays pinned during translation and rotation.
    local.node.location = -840, 780
    link(local, physical.inputs[0])
    link(axes.outputs[0], physical.inputs[1])
    selector = node('NodeGroupInput', '実寸／元メッシュ', -575, 950)
    for socket in selector.outputs:
        socket.hide = socket.name != CONTROL
    mix = node('ShaderNodeMix', '印刷の基準', -320, 1100)
    mix.data_type = 'VECTOR'
    link(selector.outputs[CONTROL], mix.inputs[0])
    for name, source in [('A',local),('B',physical.outputs['Vector'])]:
        input_socket = next(s for s in mix.inputs if s.name==name and s.type=='VECTOR')
        link(source, input_socket)
    link(next(s for s in mix.outputs if s.type=='VECTOR'), split.inputs[0])
    bpy.data.materials[MATERIAL_NAME].node_tree.nodes[GROUP_NAME].inputs[CONTROL].default_value=True
    for n in items:
        n.select = False
