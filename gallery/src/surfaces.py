"""25 UV-free, editable materials for Blender 4.3. Each build returns one Material."""
import math

import bpy


SPECS = [
    ("絹の綾", "舞台衣装や上張りの布に。斜めに走る綾目が、丸みの上でやわらかい光沢を拾います。", "「綾の向き」で角度、「綾目」で間隔を調整。プリンシプルのシーンで縁の光沢を調整します。"),
    ("刺し子の破線", "濃紺の布に白い運針を並べた模様。小物入れや椅子張り向けです。", "「運針」でひと針の長さ、「行の間隔」で列数を変更。投影面は「刺す面」の角度で合わせます。"),
    ("平織りの麻", "縦糸と横糸の交差が浮く生成りの粗布。帆布や包装材に使えます。", "「縦糸」「横糸」のスケールで糸数を変更。「織りの起伏」の強さで粗さを調整します。"),
    ("積層合板の木端", "切断面に薄い単板の層が現れる素材。棚板や治具の木端に割り当てます。", "「単板の積層」で層の数、「層の配色」で単板と接着層の色を変更します。"),
    ("輪切りの年輪", "中心を持つ木口の年輪。丸太の切り株や木製ノブの端面に使えます。", "「年輪の中心」のベクトルで芯を移動。「年輪」で年輪の間隔とゆがみを調整します。"),
    ("ゆらぐ板目", "長手に伸びる濃い導管と明るい春材。家具の木部や取っ手の表面に。", "「木取り」で木目方向と伸びを、「導管の蛇行」の歪みで木目の乱れを変更します。"),
    ("青磁の貫入", "淡い青緑の釉層に、細いひびが枝分かれします。器や施釉タイルに。", "「ひびの区画」で割れの大きさ、「染み込んだ線」で線幅と釉色を調整します。"),
    ("飴釉の流れ", "器の肩から流れた飴色の釉と、裾の露出した素地。縦長の器に向きます。", "「釉の裾」の境界2点を一緒に動かすと釉の高さが変化。「垂れ幅」で流れの長さを変更します。"),
    ("短冊彫りの器肌", "陶土に短冊形の彫りを段違いに並べた模様。側面が広い花器や鉢に向きます。", "「胴を展開する向き」で刻む面を選び、「一段おきの刻み」で段の高さと刻み幅を調整します。"),
    ("鉄粉の化粧土", "淡い焼き肌に鉄分が焼けた斑点を散らした仕上げ。素朴な皿や鉢に。", "「鉄粉の核」で粒の間隔、「焼けた点」の茶色い領域を広げると鉄斑が太ります。"),
    ("鎚目の銅", "打ち跡の浅いくぼみが反射を小さく区切ります。打ち出し金物や照明傘に。", "「鎚の跡」のスケールで一打の大きさ、「打ち込み」の距離でへこみの深さを調整します。"),
    ("一方向の研磨鋼", "細い擦り傷が同じ方向にそろう鋼板。操作盤や機器の外装に。", "「研磨方向」で筋の向きと長さを変え、「研磨面の粗さ」の明るい側で艶消しを強めます。"),
    ("旋盤の送り目", "回転軸から同心円状に続く工具痕。ノブやフランジの正面に割り当てます。", "「旋盤の軸」で中心を合わせ、「刃の送り」で一周ごとの工具痕の間隔を変更します。"),
    ("緑青の銅板", "緑青に覆われた部分と銅色が残る部分で、色・金属反射・粗さが同時に変わります。", "「酸化境界」を左へ寄せると緑青が増えます。「酸化の島」で腐食範囲の大きさを変更します。"),
    ("菱形の滑り止め", "斜めの格子に独立した短い突起が並ぶ踏板。ステップや足場の寄りに。", "「菱の角度」で列を回転。「突起の断面」の白点で山の幅、「押し出し」で高さを調整します。"),
    ("成形ゴムの縦リブ", "グリップが手に掛かるよう、暗いゴムに縦溝を刻んだ仕上げ。", "「軸の位置」で握りの中心を合わせ、「円周のリブ数」で一周の本数、「溝の深さ」で起伏を変更します。"),
    ("圧縮コルク", "色の違うコルク片を圧着した断面。栓、床材、吸音パネル向けです。", "「コルク片」で粒度、「片ごとの色」で破片の明暗、「隙間」で境目の幅を調整します。"),
    ("大粒のテラゾー", "白い種石と色石が素地に埋まった研ぎ出し材。床や洗面台の天板に。", "「種石の間隔」で粒度、「セメントの余白」で石と素地の面積比、「石の配色」で石種の色を調整します。"),
    ("墨流しの大理石", "緩やかに流れる石目の中を、白い筋と細い褐色の脈が走ります。", "「石脈の流れ」の歪みで蛇行、「脈の濃淡」で脈の幅を調整。縞の方向は「切り出し面」で変更できます。"),
    ("層の剝がれた粘板岩", "横方向の薄い堆積層と、剝離した暗い面を重ねた岩肌。崖や石積みの側面に。", "「地層の圧縮」で層の密度、「割れ肌」のスケールで剝離片の大きさを調整します。"),
    ("乳白の蝋", "半透明の蜜色を含んだ蝋の塊。彫刻の雛形やキャンドルの質感に。", "「蝋の濁り」で内側の雲の大きさを変更。プリンシプルのサブサーフェスのスケールはモデルの実寸に合わせます。"),
    ("網点の二色刷り", "規則正しい網点が、濃度むらに応じて太ったり痩せたりする版画風の面。", "「版の傾き」でスクリーン角度、「網点ピッチ」で網の細かさ、「インク量」で点の大きさを変更します。"),
    ("段ボールの片面段", "ライナーの上に段が露出したクラフト紙。包装や模型の屋根に。", "「波形の段」で段数、「紙の毛羽」で繊維の細かさ、「段の山高」で高さを変更します。"),
    ("溶接ビード", "素地に沿って一本の溶接痕を引き、リズムのある鱗状のビードと熱変色を出します。", "「溶接線の高さ」で線を移動し、「溶接帯」で幅を変更。「送りの鱗」で一つ一つの痕の間隔を調整します。"),
    ("欠けた焼付塗装", "塗膜の欠けに地金と錆の細い縁がのぞく外装。使い込んだ工具や鋼製家具に。", "「塗膜の島」のスケールで欠けの大きさ、「欠けの縁」の境界で錆や地金の露出を調整します。"),
]


def rgb(hex_color):
    srgb = [int(hex_color[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb) + (1.0,)


def connect(tree, socket, value):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, socket)
    else:
        socket.default_value = value


class Surface:
    def __init__(self, number):
        self.mat = bpy.data.materials.new(f"{number:03} {SPECS[number - 1][0]}")
        self.mat.use_nodes = True
        self.tree = self.mat.node_tree
        self.tree.nodes.clear()
        coords = self.node("ShaderNodeTexCoord", "オブジェクト内の座標")
        self.uv = coords.outputs["Generated"]

    def node(self, kind, label):
        n = self.tree.nodes.new(kind)
        n.label = n.name = label
        n.width = 195
        return n

    def map(self, label, scale=(1, 1, 1), rotation=(0, 0, 0), origin=(0, 0, 0)):
        n = self.node("ShaderNodeMapping", label)
        self.tree.links.new(self.uv, n.inputs["Vector"])
        n.inputs["Location"].default_value = origin
        n.inputs["Scale"].default_value = scale
        n.inputs["Rotation"].default_value = tuple(math.radians(i) for i in rotation)
        return n.outputs["Vector"]

    def calc(self, op, label, a, b=0):
        n = self.node("ShaderNodeMath", label)
        n.operation = op
        connect(self.tree, n.inputs[0], a)
        connect(self.tree, n.inputs[1], b)
        return n.outputs[0]

    def xyz(self, coordinate=None):
        n = self.node("ShaderNodeSeparateXYZ", "座標を分ける")
        connect(self.tree, n.inputs[0], self.uv if coordinate is None else coordinate)
        return n.outputs

    def noise(self, label, size, detail=2, distortion=0, coordinate=None):
        n = self.node("ShaderNodeTexNoise", label)
        n.inputs["Scale"].default_value = size
        n.inputs["Detail"].default_value = detail
        n.inputs["Distortion"].default_value = distortion
        connect(self.tree, n.inputs["Vector"], self.uv if coordinate is None else coordinate)
        return n.outputs["Fac"]

    def wave(self, label, direction, size, distortion=0, coordinate=None, rings=False):
        n = self.node("ShaderNodeTexWave", label)
        n.wave_type = "RINGS" if rings else "BANDS"
        if rings:
            n.rings_direction = direction
        else:
            n.bands_direction = direction
        n.inputs["Scale"].default_value = size
        n.inputs["Distortion"].default_value = distortion
        n.inputs["Detail Scale"].default_value = 0.65
        connect(self.tree, n.inputs["Vector"], self.uv if coordinate is None else coordinate)
        return n.outputs["Fac"]

    def cells(self, label, size, feature="F1", coordinate=None, jitter=1, dims="3D"):
        n = self.node("ShaderNodeTexVoronoi", label)
        n.voronoi_dimensions = dims
        n.feature = feature
        n.inputs["Scale"].default_value = size
        n.inputs["Randomness"].default_value = jitter
        connect(self.tree, n.inputs["Vector"], self.uv if coordinate is None else coordinate)
        return n.outputs

    def ramp(self, label, factor, stops, interpolation="EASE"):
        n = self.node("ShaderNodeValToRGB", label)
        self.tree.links.new(factor, n.inputs[0])
        r = n.color_ramp
        r.interpolation = interpolation
        r.elements.remove(r.elements[1])
        for i, (position, color) in enumerate(stops):
            point = r.elements[0] if not i else r.elements.new(position)
            point.position = position
            point.color = (color, color, color, 1) if isinstance(color, (float, int)) else rgb(color)
        return n.outputs[0]

    def mix(self, label, factor, a, b):
        n = self.node("ShaderNodeMixRGB", label)
        for socket, value in zip(n.inputs, (factor, a, b)):
            connect(self.tree, socket, rgb(value) if isinstance(value, str) else value)
        return n.outputs[0]

    def bump(self, label, field, distance, strength=0.45, invert=False):
        n = self.node("ShaderNodeBump", label)
        n.invert = invert
        n.inputs["Distance"].default_value = distance
        n.inputs["Strength"].default_value = strength
        self.tree.links.new(field, n.inputs["Height"])
        return n.outputs["Normal"]

    def finish(self, color, rough, metal=0, normal=None, **options):
        n = self.node("ShaderNodeBsdfPrincipled", "プリンシプル")
        connect(self.tree, n.inputs["Base Color"], rgb(color) if isinstance(color, str) else color)
        connect(self.tree, n.inputs["Roughness"], rough)
        connect(self.tree, n.inputs["Metallic"], metal)
        if normal is not None:
            connect(self.tree, n.inputs["Normal"], normal)
        for name, value in options.items():
            connect(self.tree, n.inputs[name], value)
        out = self.node("ShaderNodeOutputMaterial", "マテリアル出力")
        self.tree.links.new(n.outputs[0], out.inputs["Surface"])
        # Place the graph in successive left-to-right columns. The longest
        # dependency path wins when two branches rejoin at different depths.
        depths = {}
        def depth(node):
            if node.name not in depths:
                children = [depth(link.from_node) for inp in node.inputs for link in inp.links]
                depths[node.name] = max(children, default=-1) + 1
            return depths[node.name]
        next_y = {}
        for node in self.tree.nodes:
            x = depth(node)
            y = next_y.get(x, 0)
            node.location = (x * 255, y)
            next_y[x] = y - (440 if node.type in {"BSDF_PRINCIPLED", "MAPPING", "TEX_VORONOI", "TEX_NOISE", "TEX_WAVE"} else 265)
            node.select = False
        self.tree.nodes.active = n
        return self.mat


def build(n):
    if not 1 <= n <= len(SPECS):
        raise ValueError(f"Material number out of range: {n}")
    s = Surface(n)
    if n == 1:
        uv = s.map("綾の向き", rotation=(17, 41, 34))
        twill = s.wave("綾目", "X", 16, 0.12, uv)
        thread = s.wave("繻子のよこ糸", "Y", 24, 0, uv)
        relief = s.calc("MULTIPLY", "糸の乗り越し", twill, thread)
        color = s.ramp("藍鼠の絹糸", twill, [(.1, "3D5A5F"), (.83, "516D70")])
        return s.finish(color, .35, normal=s.bump("織りの凹凸", relief, .0018), **{"Sheen Weight": .55, "Sheen Roughness": .40, "Anisotropic": .5})
    if n == 2:
        uv = s.map("刺す面", rotation=(31, 0, -17))
        row = s.wave("行の間隔", "Y", 3.6, .16, uv)
        needle = s.wave("運針", "X", 7.3, .12, uv)
        thread = s.calc("MULTIPLY", "一針の輪郭", row, needle)
        mask = s.ramp("白糸の太さ", thread, [(.52, 0), (.61, 1)])
        fleece = s.noise("布の毛羽", 87, 1.5)
        relief = s.calc("MULTIPLY","針目の厚み", mask, .8)
        color = s.mix("藍布に刺す", mask, "233743", "EBDCB8")
        rough = s.ramp("布の反射", fleece, [(0, .68), (1, .93)])
        return s.finish(color, rough, normal=s.bump("糸の盛り上がり", relief, .006), **{"Sheen Weight": .26})
    if n == 3:
        uv = s.map("織りの面", rotation=(27, 0, 8))
        warp = s.wave("縦糸", "X", 7.8, .45, uv)
        weft = s.wave("横糸", "Y", 7.2, .38, uv)
        ridge = s.calc("MAXIMUM", "交差する糸", warp, weft)
        fleck = s.noise("麻の色むら", 7, 3)
        tone = s.calc("MULTIPLY", "糸と目の陰影", ridge, fleck)
        color = s.ramp("麻糸の色", tone, [(0, "4B4332"), (.31, "9C8767"), (.73, "E1CFA5")])
        return s.finish(color, .81, normal=s.bump("織りの起伏", ridge, .009), **{"Sheen Weight": .36})
    if n == 4:
        layer = s.wave("単板の積層", "Z", 5.2, .24)
        color = s.ramp("層の配色", layer, [(0, "623F29"), (.1, "926A45"), (.25, "C09C6C"), (.76, "D6B989"), (.87, "A7805C"), (1, "E2BF92")])
        return s.finish(color, .57, normal=s.bump("木端の段差", layer, .003))
    if n == 5:
        uv = s.map("年輪の中心", origin=(-.47, -.56, 0))
        ring = s.wave("年輪", "Z", 4.5, 2.8, uv, rings=True)
        color = s.ramp("晩材の境", ring, [(0, "BF8C59"), (.67, "CDA471"), (.83, "805638"), (.94, "623E2F"), (1, "B38452")])
        return s.finish(color, .58, normal=s.bump("春材の起伏", ring, .004))
    if n == 6:
        uv = s.map("木取り", scale=(1.1, .11, .28), rotation=(0, -7, -6))
        timber = s.noise("導管の蛇行", 7, 3.4, 2.2, uv)
        color = s.ramp("導管と春材", timber, [(.2,"4D2A1B"), (.39,"894D2D"), (.49,"B37A4D"), (.54,"78432C"), (.59,"A16C42"), (.79,"D8A36C")])
        return s.finish(color, .41, normal=s.bump("木肌", timber, .011), **{"Coat Weight": .16})
    if n == 7:
        edge = s.cells("ひびの区画", 6.2, "DISTANCE_TO_EDGE")["Distance"]
        color = s.ramp("染み込んだ線", edge, [(0, "426457"), (.015, "647C60"), (.032, "A1BEA9"), (.15, "B5CDB9"), (.48, "9DBDAC")])
        return s.finish(color, .2, normal=s.bump("浅いひび", edge, .004), **{"Coat Weight": .52, "Coat Roughness": .16})
    if n == 8:
        uv = s.map("縦に流れる釉", scale=(1, 1, .12))
        runoff = s.noise("釉の垂れ", 6, 1.5, .35, uv)
        height = s.xyz()["Z"]
        variation = s.calc("MULTIPLY", "垂れ幅", runoff, .68)
        combined = s.calc("ADD", "釉の高さ", height, variation)
        mask = s.ramp("釉の裾", combined, [(.62, 0), (.65, 1)])
        glaze = s.ramp("飴色の深さ", runoff, [(.22, "603224"), (.76, "B16B34")])
        color = s.mix("釉と素地", mask, "CFAC88", glaze)
        rough = s.ramp("釉と素地の反射", mask, [(0,.86),(1,.19)])
        return s.finish(color, rough, normal=s.bump("釉の厚み", mask, .013), **{"Coat Weight": mask})
    if n == 9:
        uv = s.map("胴を展開する向き", scale=(1,1,1), rotation=(76, 0, 14))
        node = s.node("ShaderNodeTexBrick", "一段おきの刻み")
        connect(s.tree, node.inputs["Vector"], uv)
        node.inputs["Scale"].default_value = 3
        node.inputs["Brick Width"].default_value = .30
        node.inputs["Row Height"].default_value = .24
        node.inputs["Mortar Size"].default_value = .065
        node.inputs["Mortar Smooth"].default_value = .85
        mask = node.outputs["Fac"]
        color = s.ramp("彫りの底", mask, [(.03,"5E5240"), (.73,"B59971"), (.98,"CAB492")])
        return s.finish(color, .58, normal=s.bump("鉋の深さ", mask, .013, .6))
    if n == 10:
        cell = s.cells("鉄粉の核", 14)["Distance"]
        body = s.noise("土のにじみ", 4.2)
        clay = s.ramp("素地の色", body, [(.18,"C5B79B"), (.77,"E4D7B9")])
        spot = s.ramp("焼けた点", cell, [(.05,0),(.16,.14),(.26,1)])
        color = s.mix("鉄粉と化粧土", spot, "50382A", clay)
        return s.finish(color,.49,normal=s.bump("焼き肌",cell,.00085), **{"Coat Weight": .22})
    if n == 11:
        hammer = s.cells("鎚の跡", 7.5, jitter=.72)["Distance"]
        patina = s.noise("銅の色むら", 3.1)
        color = s.ramp("銅の地色",patina,[(.1,"985D49"),(.72,"D08F70")])
        return s.finish(color,.27,.87,s.bump("打ち込み", hammer,.042,.64))
    if n == 12:
        uv = s.map("研磨方向", scale=(.075, 2.2, 1.4), rotation=(0, 0, 6))
        grain = s.noise("研磨筋", 33, 1.2, 0, uv)
        rough = s.ramp("研磨面の粗さ", grain, [(.16,.19),(.81,.52)])
        tone = s.ramp("鋼の地肌", grain, [(.18,"98A4A5"),(.8,"D0D7D5")])
        return s.finish(tone, rough, .92,s.bump("微細な擦り傷",grain,.00065), **{"Anisotropic": .77})
    if n == 13:
        uv = s.map("旋盤の軸",origin=(-.5,-.5,0))
        cut = s.wave("刃の送り","Z",10,0,uv,rings=True)
        rough = s.ramp("刃跡の反射",cut,[(0,.22),(1,.46)])
        tone = s.ramp("旋削面",cut,[(0,"A5AFAD"),(1,"CFD0C8")])
        return s.finish(tone,rough,.88,s.bump("送り溝",cut,.0025,.36))
    if n == 14:
        patina = s.noise("酸化の島",3.2,5.4,.42)
        mask = s.ramp("酸化境界",patina,[(.43,0),(.56,1)])
        pigment = s.ramp("緑青の斑",patina,[(.40,"45665C"),(.56,"58917E"),(.76,"91AF94")])
        color = s.mix("銅と緑青",mask,"AC6349",pigment)
        rough = s.ramp("酸化面の粗さ",mask,[(0,.27),(1,.81)])
        metal = s.calc("SUBTRACT","残った金属",1,mask)
        return s.finish(color,rough,metal,s.bump("腐食の凹凸",patina,.017))
    if n == 15:
        uv = s.map("菱の角度",rotation=(24,0,36))
        xx = s.wave("縦の列","X",3.2,0,uv)
        yy = s.wave("横の列","Y",5.1,0,uv)
        diamond = s.calc("MULTIPLY","突起の交点",xx,yy)
        bump = s.ramp("突起の断面",diamond,[(.12,0),(.64,1)])
        tone = s.ramp("鋼板と突起",bump,[(0,"667177"),(1,"B6BFBC")])
        return s.finish(tone,.4,.76,s.bump("押し出し",bump,.022,.65))
    if n == 16:
        uv = s.map("軸の位置",origin=(-.5,-.5,0))
        xy = s.xyz(uv)
        angle = s.calc("ARCTAN2","円周の角度",xy["Y"],xy["X"])
        repeat = s.calc("MULTIPLY","円周のリブ数",angle,24)
        phase = s.calc("SINE","溝の周期",repeat)
        mask = s.ramp("リブ断面",phase,[(.04,.05),(.7,1)])
        tone = s.ramp("ゴムの陰影",mask,[(0,"273033"),(1,"505C5F")])
        return s.finish(tone,.67,normal=s.bump("溝の深さ",mask,.012,.6))
    if n == 17:
        cell = s.cells("コルク片",13)
        colors = s.ramp("片ごとの色",cell["Color"],[(.1,"795234"),(.35,"AE7C4B"),(.61,"C39A68"),(.9,"DBB789")])
        edge = s.cells("粒の境目",13,"DISTANCE_TO_EDGE")["Distance"]
        mask = s.ramp("隙間",edge,[(0,.45),(.034,1)])
        colors = s.mix("粒を圧着",mask,"573E2D",colors)
        return s.finish(colors,.84,normal=s.bump("圧着の起伏",edge,.006))
    if n == 18:
        cell = s.cells("種石の間隔",6.9)
        edge = s.cells("割った種石の縁",6.9,"DISTANCE_TO_EDGE")["Distance"]
        mask = s.ramp("セメントの余白",edge,[(.095,0),(.118,1)])
        chips = s.ramp("石の配色",cell["Color"],[(0,"394E51"),(.23,"394E51"),(.24,"BB7C66"),(.48,"BB7C66"),(.49,"E4DABB"),(.68,"E4DABB"),(.69,"979877"),(1,"979877")])
        tone = s.mix("石を研ぎ出す",mask,"C5BCAB",chips)
        return s.finish(tone,.35,normal=s.bump("研ぎ面",mask,.0015), **{"Coat Weight": .21})
    if n == 19:
        uv = s.map("切り出し面",rotation=(21,-9,33))
        vein = s.wave("石脈の流れ","X",1.25,10.5,uv)
        tone = s.ramp("脈の濃淡",vein,[(0,"474E4A"),(.11,"606C61"),(.32,"44544D"),(.71,"354A43"),(.86,"B0B5A3"),(.92,"E0DAC5"),(.97,"9D8872"),(1,"5B6257")])
        return s.finish(tone,.24,normal=s.bump("石目",vein,.0018), **{"Coat Weight": .26})
    if n == 20:
        uv = s.map("地層の圧縮",scale=(.55,.63,5.7))
        seam = s.noise("堆積層",3.8,2.5,.29,uv)
        chip = s.noise("割れ肌",4.1,1.8,.1)
        fraction = s.calc("MULTIPLY","薄片の面",seam,chip)
        tone = s.ramp("層の濃淡",fraction,[(.07,"39414A"),(.21,"575B62"),(.28,"767E82"),(.36,"444C52"),(.51,"8A8D89")])
        return s.finish(tone,.8,normal=s.bump("剝離面",fraction,.085,.56))
    if n == 21:
        cloud = s.noise("蝋の濁り",2.5,2.5,1.2)
        tone = s.ramp("蜜色の内包物",cloud,[(.12,"CD975A"),(.43,"E4BC79"),(.71,"F2DEAE"),(.9,"F3E5C9")])
        return s.finish(tone,.36, **{"Subsurface Weight": .65,"Subsurface Radius": (1,.55,.26),"Subsurface Scale": .09,"Coat Weight": .1})
    if n == 22:
        uv = s.map("版の傾き",rotation=(21,0,26))
        dots = s.cells("網点ピッチ",20,coordinate=uv,jitter=0,dims="2D")["Distance"]
        wash = s.noise("手刷りの濃淡",1.8,2.5,.48)
        amount = s.calc("MULTIPLY","インク量",wash,.92)
        mask = s.calc("LESS_THAN","点を刷る",dots,amount)
        tone = s.mix("紙と印刷インク",mask,"E2CFAD","2B5156")
        return s.finish(tone,.84,normal=s.bump("インクの厚み",mask,.0008))
    if n == 23:
        corr = s.wave("波形の段","X",3.25,.13)
        fibers = s.noise("紙の毛羽",115,1.2)
        relief = s.calc("MULTIPLY","紙繊維の濃度",fibers,.13)
        field = s.calc("ADD","段と紙肌",corr,relief)
        tone = s.ramp("クラフト紙",field,[(.05,"8C6845"),(.45,"B08B58"),(.86,"C8A773"),(1,"D2B17C")])
        return s.finish(tone,.85,normal=s.bump("段の山高",field,.035,.85))
    if n == 24:
        height = s.xyz()["Z"]
        edge = s.calc("SUBTRACT","溶接線の高さ",height,.5)
        distance = s.calc("ABSOLUTE","中心線までの距離",edge)
        band = s.ramp("溶接帯",distance,[(.017,1),(.051,0)])
        scale = s.wave("送りの鱗","X",7.5,.72)
        bead = s.calc("MULTIPLY","ビードの厚み",band,scale)
        colors = s.ramp("熱変色",distance,[(0,"AEA598"),(.036,"A79984"),(.047,"846653"),(.069,"786E83"),(.081,"737F86"),(.1,"7E898B")])
        return s.finish(colors,.35,.83,s.bump("肉盛り",bead,.034,.67))
    island = s.noise("塗膜の島",4.9,5.1,.60)
    tone = s.ramp("欠けの縁",island,[(.21,"6E6F66"),(.387,"9A9890"),(.399,"754A31"),(.415,"6B432C"),(.431,"DFA344"),(.49,"CF903A"),(.78,"C68937")])
    coating = s.ramp("塗膜の厚み",island,[(.397,0),(.429,1)])
    metal = s.ramp("露出した地金",island,[(.383,.75),(.402,.07)])
    rough = s.ramp("塗膜の光沢",island,[(.39,.66),(.435,.32)])
    return s.finish(tone,rough,metal,s.bump("欠けの段差",coating,.008), **{"Coat Weight": .24})
