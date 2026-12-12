"""A progressive, fixed-footprint leaf patch. Each blade is one connected surface."""
import bpy


GROUP_NAME = "IROBAN • 葉のパッチ"
OBJECT_NAME = "IROBAN • 配置用 06 葉のパッチ"
ID_ATTRIBUTE = "iroban_leaf_id"


class Section:
    """Place a related set of field nodes together inside an editable node frame."""
    def __init__(self, tree, title, location, color):
        self.tree = tree
        self.frame = tree.nodes.new("NodeFrame")
        self.frame.label = title
        self.frame.location = location
        self.frame.use_custom_color = True
        self.frame.color = color
        self.frame.label_size = 23

    def node(self, kind, label, x, y):
        node = self.tree.nodes.new(kind)
        node.parent = self.frame
        node.label = label
        node.location = (x, y)
        node.width = 158
        return node

    def put(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def control(self, name, x, y):
        node = self.node("NodeGroupInput", "パッチの設定", x, y)
        for socket in node.outputs:
            socket.hide = socket.name != name
        return node.outputs[name]

    def calc(self, operation, label, x, y, *values):
        node = self.node("ShaderNodeMath", label, x, y)
        node.operation = operation
        for value, socket in zip(values, node.inputs):
            self.put(value, socket)
        return node.outputs[0]

    def xyz(self, label, x, y, a, b, c):
        node = self.node("ShaderNodeCombineXYZ", label, x, y)
        for value,socket in zip((a,b,c),node.inputs):
            self.put(value, socket)
        return node.outputs[0]

    def vector(self, op, label, x, y, left, right):
        node = self.node("ShaderNodeVectorMath", label, x, y)
        node.operation = op
        self.put(left, node.inputs[0])
        self.put(right, node.inputs["Scale"] if op=="SCALE" else node.inputs[1])
        return node.outputs[0]

    def random_vector(self, label, x, y, ids, seed, minimum, maximum):
        node=self.node("FunctionNodeRandomValue", label, x, y)
        node.data_type="FLOAT_VECTOR"
        for name,value in (("Min",minimum),("Max",maximum)):
            socket=next(s for s in node.inputs if s.name==name and s.type=="VECTOR")
            self.put(value,socket)
        self.put(ids,node.inputs["ID"])
        self.put(seed,node.inputs["Seed"])
        return next(s for s in node.outputs if s.type=="VECTOR")


def build_leaf_patch(material):
    """Return a marked reusable GN group and its unlinked, configured mesh host."""
    tree=bpy.data.node_groups.new(GROUP_NAME,"GeometryNodeTree")
    tree.is_modifier=True
    tree.description="5×5の面に葉を配置。密度を増やしても既存の葉は動きません。シードは輪郭だけを変えます。"
    tree.interface.new_socket(name="ジオメトリ",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    specs=[
        ("密度","NodeSocketFloat",.64,0,1,"25区画に葉を足します。0で空、0.04で原点に1枚、1で25枚"),
        ("パッチ幅","NodeSocketFloat",5.0,.25,30,"正方形の配列幅。1区画はこの幅の1/5（BU）"),
        ("葉の長さ","NodeSocketFloat",.72,.05,4,"すべての葉の付け根から先端までの距離（+Y、BU）"),
        ("葉の幅","NodeSocketFloat",.36,.02,2,"標準の葉身幅（BU）。輪郭ごとに張り出しが変わります"),
        ("ふくらみ","NodeSocketFloat",.15,0,.4,"中脈の持ち上がり。葉長に対する比率、0で平面"),
        ("形のばらつき","NodeSocketFloat",.80,0,1,"肩の位置、左右への曲がりとひねり。0で同じ標準形"),
        ("シード","NodeSocketInt",7,0,9999,"葉ごとの輪郭を引き直します。位置・長さ・向きは維持"),
    ]
    for name,kind,default,low,high,tip in specs:
        socket=tree.interface.new_socket(name=name,in_out="INPUT",socket_type=kind)
        socket.min_value,socket.max_value,socket.default_value=low,high,default
        socket.description=tip
    socket=tree.interface.new_socket(name="マテリアル",in_out="INPUT",socket_type="NodeSocketMaterial")
    socket.default_value=material
    socket.description="葉身全体に使う素材。山折りの光を拾う色版素材がおすすめ"

    # One welded grid makes each pointed blade. The interior stays quadrilateral.
    blade=Section(tree,"葉身の面 ｜ 両端を一点に溶接",(-2200,1130),(.16,.30,.22))
    grid=blade.node("GeometryNodeMeshGrid","葉の基準格子",0,100)
    for key,value in (("Size X",1.0),("Size Y",1.0),("Vertices X",5),("Vertices Y",17)):
        grid.inputs[key].default_value=value
    pos=blade.node("GeometryNodeInputPosition","格子座標",0,-170).outputs[0]
    xyz=blade.node("ShaderNodeSeparateXYZ","長手方向",190,-150)
    blade.put(pos,xyz.inputs[0])
    y=xyz.outputs["Y"]
    absy=blade.calc("ABSOLUTE","端までの距離",380,-120,y)
    ends=blade.calc("GREATER_THAN","付け根と先端",570,-110,absy,.4999)
    collapse=blade.node("GeometryNodeSetPosition","両端を軸上へ",790,100)
    blade.put(grid.outputs["Mesh"],collapse.inputs["Geometry"])
    blade.put(ends,collapse.inputs["Selection"])
    blade.put(blade.xyz("端の座標",580,-335,0,y,0),collapse.inputs["Position"])
    joined=blade.node("GeometryNodeMergeByDistance","端点を共有",990,100)
    joined.mode="ALL"
    blade.put(collapse.outputs[0],joined.inputs["Geometry"])
    joined.inputs["Distance"].default_value=.0001

    seeds=Section(tree,"増える順序 ｜ IDは密度から独立",(-2200,120),(.22,.25,.33))
    line=seeds.node("GeometryNodeMeshLine","25の候補",0,60)
    line.inputs["Count"].default_value=25
    eid=seeds.node("GeometryNodeInputIndex","元の区画ID",0,-180).outputs[0]
    store=seeds.node("GeometryNodeStoreNamedAttribute","葉IDを保存",200,60)
    store.domain="POINT"
    store.data_type="INT"
    store.inputs["Name"].default_value=ID_ATTRIBUTE
    seeds.put(line.outputs[0],store.inputs["Geometry"])
    seeds.put(eid,store.inputs["Value"])
    capacity=seeds.calc("MULTIPLY_ADD","密度から枚数",200,-270,seeds.control("密度",0,-365),25,.5)
    count=seeds.calc("FLOOR","四捨五入",400,-265,capacity)
    keep=seeds.calc("LESS_THAN","密度に含むID",600,-245,eid,count)
    stamp=seeds.node("GeometryNodeInstanceOnPoints","候補ごとに一枚",800,60)
    # Initial vertices merely carry IDs. Stack the templates at the origin;
    # their positions are then pure local leaf coordinates during deformation.
    zero=seeds.node("GeometryNodeSetPosition","配置前の原点",425,65)
    seeds.put(store.outputs[0],zero.inputs["Geometry"])
    zero.inputs["Position"].default_value=(0,0,0)
    seeds.put(zero.outputs[0],stamp.inputs["Points"])
    seeds.put(keep,stamp.inputs["Selection"])
    seeds.put(joined.outputs[0],stamp.inputs["Instance"])
    realized=seeds.node("GeometryNodeRealizeInstances","葉の独立した面",1000,60)
    seeds.put(stamp.outputs[0],realized.inputs[0])

    # Global positions are independent of the shape seed and of how many leaves
    # are visible. Multiplication by 7 permutes all 25 grid cells one-to-one.
    cells=Section(tree,"根元の位置 ｜ 二次元の5×5区画",(-905,-1040),(.27,.25,.18))
    attr=cells.node("GeometryNodeInputNamedAttribute","保存済みID",0,0)
    attr.data_type="INT"
    attr.inputs["Name"].default_value=ID_ATTRIBUTE
    ids=attr.outputs["Attribute"]
    perm=cells.calc("MULTIPLY_ADD","中心から飛び飛びに",200,80,ids,7,12)
    cell=cells.calc("MODULO","区画番号",400,80,perm,25)
    col=cells.calc("MODULO","列",600,140,cell,5)
    row=cells.calc("DIVIDE","行を分割",600,-65,cell,5)
    row=cells.calc("FLOOR","行",800,-65,row)
    gx=cells.calc("SUBTRACT","列の中心",1000,140,col,2)
    gy=cells.calc("SUBTRACT","行の中心",1000,-65,row,2)
    regular=cells.xyz("規則配置",1200,150,gx,gy,0)
    jitter=cells.random_vector("固定した区画内のずれ",620,-335,ids,761,
                               (-.17,-.17,0),(.17,.17,0))
    others=cells.calc("GREATER_THAN","最初の根元は原点",620,-625,ids,.5)
    jitter=cells.vector("SCALE","ID0を固定",1000,-340,jitter,others)
    center=cells.vector("ADD","区画内の根元",1420,140,regular,jitter)
    spacing=cells.calc("MULTIPLY","区画の幅",1230,-200,cells.control("パッチ幅",1010,-610),.2)
    origin=cells.vector("SCALE","根元の実座標",1630,140,center,spacing)

    form=Section(tree,"個体の形 ｜ 配置と独立した乱数",(-835,2130),(.16,.29,.25))
    rand=form.random_vector("IDに固定した輪郭の値",210,20,ids,form.control("シード",0,30),
                            (-1,-1,-1),(1,1,1))
    rand=form.vector("SCALE","ばらつき0で標準形",420,20,rand,form.control("形のばらつき",200,-260))
    parts=form.node("ShaderNodeSeparateXYZ","肩・曲がり・ひねり",640,20)
    form.put(rand,parts.inputs[0])
    shoulder,curl,twist=parts.outputs

    shape=Section(tree,"輪郭 ｜ 葉幅・肩・先に向かう曲がり",(-830,860),(.21,.32,.18))
    position=shape.node("GeometryNodeInputPosition","葉の基準点",0,120).outputs[0]
    axes=shape.node("ShaderNodeSeparateXYZ","横幅と長手",200,120)
    shape.put(position,axes.inputs[0])
    u=shape.calc("MULTIPLY","中脈からの比",405,160,axes.outputs["X"],2)
    t=shape.calc("ADD","根元0 → 先端1",405,-55,axes.outputs["Y"],.5)
    wave=shape.calc("SINE","葉縁の張り",800,-60,shape.calc("MULTIPLY","葉の半周期",605,-60,t,3.14159265))
    bell=shape.calc("MAXIMUM","端はゼロ",1000,-60,wave,0)
    along=shape.calc("MULTIPLY_ADD","長手の位置",600,-275,t,2,-1)
    bias=shape.calc("MULTIPLY_ADD","肩の偏り",800,-300,shoulder,.89,.06)
    profile=shape.calc("MULTIPLY_ADD","肩を先・根側へ",1000,-300,bias,along,1)
    width=shape.control("葉の幅",790,280)
    half=shape.calc("MULTIPLY","片側の幅",1000,290,width,.5)
    breadth=shape.calc("MULTIPLY_ADD","輪郭の張り",1000,490,twist,.28,1)
    span=shape.calc("MULTIPLY","個体の半幅",1210,290,half,breadth)
    span=shape.calc("MULTIPLY","葉縁までの距離",1420,290,span,bell)
    span=shape.calc("MULTIPLY","肩の配分",1630,290,span,profile)
    taper=shape.calc("MULTIPLY","中脈から端へ",1840,290,span,u)
    bend=shape.calc("MULTIPLY","曲がりの強さ",1210,-185,curl,width)
    bend=shape.calc("MULTIPLY","先側の曲がり",1420,-185,bend,t)
    bend=shape.calc("MULTIPLY","端点は軸に戻す",1630,-185,bend,bell)
    out_x=shape.calc("ADD","湾曲した横位置",2050,260,taper,bend)
    length=shape.control("葉の長さ",1430,-470)
    out_y=shape.calc("MULTIPLY","一定の葉長",1840,-170,t,length)

    fold=Section(tree,"折り目 ｜ 光を拾う中脈", (1390,-260),(.19,.24,.34))
    au=fold.calc("ABSOLUTE","端までの比",0,100,u)
    ridge=fold.calc("MULTIPLY_ADD","鋭い中脈と低い縁",210,105,au,-.78,1)
    skew=fold.calc("MULTIPLY","左右のひねり",0,-100,twist,u)
    skew=fold.calc("MULTIPLY","先と根で反転",210,-100,skew,along)
    ridge=fold.calc("MULTIPLY_ADD","折り目の傾き",425,105,skew,.3,ridge)
    rise=fold.calc("MULTIPLY","中脈の高さ",210,-340,length,fold.control("ふくらみ",0,-355))
    rise=fold.calc("MULTIPLY","先と根は接地",425,-160,rise,bell)
    out_z=fold.calc("MULTIPLY","仕上がりの高さ",640,100,rise,ridge)

    finish=Section(tree,"組み立て ｜ 葉ごとのIDを出力", (2390,620),(.23,.29,.19))
    surface=finish.xyz("葉の局所形状",0,120,out_x,out_y,out_z)
    placed=finish.vector("ADD","根元から配置",210,120,surface,origin)
    final=finish.node("GeometryNodeSetPosition","葉を成形して配置",425,260)
    finish.put(realized.outputs[0],final.inputs["Geometry"])
    finish.put(placed,final.inputs["Position"])
    # Explicit point-domain storage also makes the stable ID useful downstream.
    write=finish.node("GeometryNodeStoreNamedAttribute","点属性 iroban_leaf_id",635,260)
    write.domain="POINT"
    write.data_type="INT"
    write.inputs["Name"].default_value=ID_ATTRIBUTE
    finish.put(final.outputs[0],write.inputs["Geometry"])
    finish.put(ids,write.inputs["Value"])
    ink=finish.node("GeometryNodeSetMaterial","葉のマテリアル",845,260)
    finish.put(write.outputs[0],ink.inputs["Geometry"])
    finish.put(finish.control("マテリアル",635,-20),ink.inputs["Material"])
    output=finish.node("NodeGroupOutput","葉のパッチ",1050,260)
    finish.put(ink.outputs[0],output.inputs[0])
    for node in tree.nodes:
        node.select=False
    tree.use_fake_user=True
    tree.asset_mark()
    tree.asset_data.description=tree.description
    obj=bpy.data.objects.new(OBJECT_NAME,bpy.data.meshes.new("葉パッチ・生成元"))
    modifier=obj.modifiers.new("葉のパッチ","NODES")
    modifier.node_group=tree
    obj.use_fake_user=True
    obj.asset_mark()
    obj.asset_data.description="葉の向きと長さをそろえ、輪郭の個体差で面を作ります。密度0.04で1枚。"
    return tree,obj
