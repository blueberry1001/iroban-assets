"""Appendable lighting collections 026–050. Coordinates are in Blender units.

build() returns unlinked objects. The caller links every returned object to one
collection; the lights and shutters share no dependencies with a preview stage.
"""
from math import atan2, cos, hypot, pi, radians, sin
from random import Random

import bpy
from mathutils import Quaternion, Vector


SPECS = [
    ("北窓の大面光", "大型の縦窓に寄せて、陶器や布の丸みを柔らかく読む。", "「北窓」の幅を広げると影の境界が柔らかくなる。「室内反射」で暗部を調整。"),
    ("輪郭を割る片明かり", "片側から細い光を入れ、彫刻の左右を明暗で分ける。", "「横の切り光」を正面へ回すと、明るい側が広がる。"),
    ("鼻下に落ちる蝶影", "正面の高い面光源で、顔や立像の突出部の下に短い影をつくる。", "「高い正面光」を下げると、鼻下やあごの影が短くなる。"),
    ("黒地の二本縁", "左右の後方から輪郭を拾い、黒い衣装や金物の外形を見せる。", "左右の「縁」を外へ開くと輪郭が細くなる。「正面の返し」で正面を起こす。"),
    ("天井の紗幕", "上面の広い反射と足元の薄い影で、卓上の製品を簡潔に見せる。", "「真上の紗」を低くすると、天面の反射が大きくなる。"),
    ("地平線の長い影", "低い太陽で床に長い影を伸ばし、起伏の低い模様を拾う。", "「低い太陽」を回転して影を振る。ライトデータの「角度」を大きくすると影の縁がぼける。"),
    ("円舞台の追い明かり", "頭上に小さな光だまりを作り、周囲の床から被写体を切り離す。", "「円のスポット」のスポットサイズで直径、ブレンドで境界の柔らかさを調整。"),
    ("斜交する二色の舞台", "左右から色の異なる二つの斜光を交差させ、色の重なる位置を作る。", "「青緑の斜光」か「琥珀の斜光」を回転し、二色が交わる位置をずらす。"),
    ("床に抜ける逆光", "背景側の床へ光を落とし、床の明るさで立像のシルエットを抜く。", "「奥の床だまり」を被写体の後方へ向ける。「輪郭の返し」は弱めから調整。"),
    ("上下の貝殻光", "上下から正面を挟んで、人物・キャラクターの目元やあごの影を浅くする。", "「下の白板」を減光すると、上からの立体感が強まる。"),
    ("漆器の縦写り", "光沢面に細い縦の映り込みを作り、瓶や漆器の曲率を見せる。", "「縦の写り込み」の横幅を変えて反射帯を整える。「肩の短い返し」で肩口を拾う。"),
    ("作業机の三連管", "天井の細長い灯具を三列並べ、金属面に反射列を映す。", "三本の間隔を広げると反射列が離れる。細さは各灯の短辺で調整。"),
    ("回廊の光だまり", "手前・中央・奥で交互に照射し、床に奥行きのある明暗のリズムを作る。", "「手前」「中央」「奥」の各スポットを個別に向け、床上の間隔を調整。"),
    ("舞台端のフットライト", "床近くの三灯を客席側からあおり、顔やひだに上向きの陰影をつける。", "足元三灯を上げると影が浅くなる。「袖の上明かり」で肩を分離。"),
    ("ずれた二重影", "離した小光源で同じ物体から床へ二本の影を落とす。", "「影A」「影B」の左右間隔を広げると影が分かれる。二灯の半径で縁をぼかす。"),
    ("十字桟の角窓", "角窓の外枠と十字桟の影で、室内に四つの窓明かりを落とす。", "「遮光板」を光軸まわりに回すと格子が傾く。「窓の投射」の半径で影をぼかす。"),
    ("ブラインドの水平影", "横桟の細い影を組み、被写体と床にブラインド状の明暗を通す。", "「遮光板」を縦に拡大すると影の間隔が広がる。灯の半径を小さくすると影が締まる。"),
    ("斜めルーバーの太い影", "上手から広い斜め帯をかけ、建築模型やタイトル背景に方向をつける。", "「遮光板」を光軸まわりに回転して帯の角度を変更。板を横へずらすと位相が変わる。"),
    ("格子戸からの三筋", "暗い室内を想定し、細い縦三筋だけを被写体と床へ通す。", "「遮光板」をローカルX方向に動かし、中央の一筋を見せたい面に合わせる。"),
    ("枝越しの木漏れ日", "大小の葉影と枝の影を重ね、屋外や窓辺に不規則な光の斑を作る。", "「枝葉の遮光板」を光軸に沿って動かすと斑の大きさが変わる。"),
    ("有孔板の丸い光点", "丸穴の並ぶ板で光を抜き、反復する光点を床と正面に投射する。", "「丸穴の遮光板」のローカルXYを均等に拡大すると、光点の径と間隔が広がる。"),
    ("半開きの扉", "上下で幅の違う細い開口から鋭い光を入れ、視線を一部分へ集める。", "「遮光板」を横へ移動し、細い開口を見せたい部分に合わせる。"),
    ("土間からの反照", "上の寒色と下から返る広い暖色で、ひさしの下や土間の照り返しを作る。", "「床の暖かい返し」の出力で下側の温かさを調整。「空の回り込み」は上面用。"),
    ("弧を描くアーチ窓", "半円形の上端を持つ大きな開口と中央の桟で、アーチ窓の明かりを投射する。", "「アーチの遮光板」をローカルYへ動かし、上端の弧を床や壁に合わせる。"),
    ("卓上ランタンの近接光", "被写体の脇に点光源を置き、近い面と遠い面で大きな明るさの差を作る。", "「ランタンの芯」を被写体に近づけるほど光量差が増す。「奥の宵光」で暗部を整える。"),
]


_TARGET = (0, 0, .8)
_WHITE = (1., .94, .84)
_COOL = (.70, .84, 1.)
_SKY = (.53, .69, 1.)
_WARM = (1., .69, .40)


def world(position):
    """(image right, away from camera, world height), camera at (4,-6)."""
    right, back, z = position
    k = 1 / (13 ** .5)
    return Vector(((3*right - 2*back)*k, (2*right + 3*back)*k, z))


class Rig:
    def __init__(self, number):
        self.number = number
        self.objects = []

    def lamp(self, name, kind, location, target, energy, color, roll=0):
        name = f"{self.number:03d} ｜ {name}"
        data = bpy.data.lights.new(name, kind)
        obj = bpy.data.objects.new(name, data)
        obj.location = world(location)
        rotate = (world(target) - obj.location).to_track_quat('-Z', 'Y')
        obj.rotation_euler = (rotate @ Quaternion((0, 0, 1), radians(roll))).to_euler()
        data.energy = energy
        data.color = color
        self.objects.append(obj)
        return obj

    def area(self, name, pos, energy, width, height, color=_WHITE, target=_TARGET, roll=0):
        obj = self.lamp(name, 'AREA', pos, target, energy, color, roll)
        obj.data.shape = 'RECTANGLE'
        obj.data.size = width
        obj.data.size_y = height
        return obj

    def spot(self, name, pos, target, energy, angle, blend=.25, radius=.06, color=_WHITE):
        obj = self.lamp(name, 'SPOT', pos, target, energy, color)
        obj.data.spot_size = radians(angle)
        obj.data.spot_blend = blend
        obj.data.shadow_soft_size = radius
        return obj

    def point(self, name, pos, energy, radius, color):
        obj = self.lamp(name, 'POINT', pos, _TARGET, energy, color)
        obj.data.shadow_soft_size = radius
        return obj

    def shadow_plate(self, name, lamp, target, polygons, fraction=.12):
        """Model the aperture near the light. Plate XY are image-plane axes.

        Polygon units correspond to their projected lengths at the target.
        The object's local axes remain useful when the receiver adjusts the mask.
        """
        verts, faces = [], []
        for polygon in polygons:
            start = len(verts)
            verts.extend((x*fraction, y*fraction, 0) for x, y in polygon)
            faces.append(tuple(range(start, len(verts))))
        title = f"{self.number:03d} ｜ {name}"
        mesh = bpy.data.meshes.new(title)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        absorber = bpy.data.materials.new(f"{self.number:03d} ｜ 黒い遮光材")
        absorber.diffuse_color = (.006, .006, .006, 1)
        absorber.use_nodes = True
        shader = absorber.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = absorber.diffuse_color
        shader.inputs["Roughness"].default_value = 1.
        mesh.materials.append(absorber)
        obj = bpy.data.objects.new(title, mesh)
        obj.location = lamp.location.lerp(world(target), fraction)
        obj.rotation_euler = lamp.rotation_euler.copy()
        obj.visible_camera = False
        self.objects.append(obj)
        return obj


def box(x1, y1, x2, y2):
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


def outside(x1, y1, x2, y2, edge=6):
    """Opaque framing around a bounded rectangular opening."""
    return [box(-edge,-edge,x1,edge), box(x2,-edge,edge,edge),
            box(x1,-edge,x2,y1), box(x1,y2,x2,edge)]


def tilted(poly, angle):
    theta = radians(angle)
    return [(x*cos(theta)-y*sin(theta), x*sin(theta)+y*cos(theta)) for x,y in poly]


def branch(x1, y1, x2, y2, width):
    length = hypot(x2-x1, y2-y1)
    theta = atan2(y2-y1, x2-x1)
    strip = box(0, -width/2, length, width/2)
    return [(x1 + x*cos(theta)-y*sin(theta), y1 + x*sin(theta)+y*cos(theta)) for x,y in strip]


def foliage():
    rng = Random(4503)
    polygons = [branch(-3.2,-1.7,2.3,2.3,.12), branch(-1.1,-.15,2.7,-1.2,.085),
                branch(-.3,.45,-1.6,2.5,.08)]
    for cx,cy in [(-2,-.6),(-1,.3),(.4,.9),(1.5,1.7),(1,-.8),(-1.2,1.6)]:
        for _ in range(12):
            x,y = cx+rng.uniform(-.65,.65),cy+rng.uniform(-.55,.55)
            size = rng.uniform(.12,.33)
            angle = rng.uniform(-75,75)
            blade = [(size,0),(.45*size,.44*size),(-.3*size,.50*size),(-size,0),
                     (-.45*size,-.43*size),(.40*size,-.49*size)]
            polygons.append([(x+u,y+v) for u,v in tilted(blade,angle)])
    return polygons


def perforated():
    """Real apertures from a ring of quadrilaterals in every square tile."""
    polygons = []
    cell, radius = .82, .25
    for x in range(-4, 5):
        for y in range(-4, 5):
            outer, inner = [], []
            for i in range(16):
                theta = 2*pi*i/16
                dx,dy = cos(theta),sin(theta)
                square = .5*cell/max(abs(dx),abs(dy))
                outer.append((cell*x+square*dx,cell*y+square*dy))
                inner.append((cell*x+radius*dx,cell*y+radius*dy))
            for i in range(16):
                j=(i+1)%16
                polygons.append((inner[i],outer[i],outer[j],inner[j]))
    return polygons


def aperture(number):
    if number == 41:
        return outside(-1.8,-1.50,1.8,1.50)+[box(-.06,-1.5,.06,1.5),box(-1.8,-.07,1.8,.07)]
    if number == 42:
        return [box(-6,y*.52-.11,6,y*.52+.11) for y in range(-9,10)]
    if number == 43:
        return [tilted(box(-8,y*1.12-.25,8,y*1.12+.25),33) for y in range(-7,8)]
    if number == 44:
        return [box(-6,-6,-1.29,6),box(-.93,-6,-.18,6),box(.18,-6,.93,6),box(1.29,-6,6,6)]
    if number == 45:
        return foliage()
    if number == 46:
        return perforated()
    if number == 47:
        return [[(-6,-6),(-.12,-6),(-.68,6),(-6,6)],[(.22,-6),(6,-6),(6,6),(.69,6)]]
    # Rectangular jambs with a semicircular arch spanning x = -1.65 ... 1.65.
    radius, spring = 1.65, .0
    arch = outside(-radius,-1.65,radius,3.0)
    for i in range(48):
        a,b = pi*i/48, pi*(i+1)/48
        x1,y1 = radius*cos(a), spring+radius*sin(a)
        x2,y2 = radius*cos(b), spring+radius*sin(b)
        arch.append([(x1,y1),(x1,3.),(x2,3.),(x2,y2)])
    arch.append(box(-.045,-1.65,.045,1.65))
    return arch


def projected_window(rig, number):
    locations = {
        41:(-3.6,-3.3,4.3), 42:(-4.5,-2.8,4.6), 43:(3.,-1.4,6.5),
        44:(-2.7,-4.4,3.9), 45:(-3.6,-1.6,5.7), 46:(2.5,-2.3,5.8),
        47:(-3.9,-2.5,3.6), 49:(2.3,-4.2,4.3),
    }
    pos=locations[number]
    target=(0,0,.67)
    energy = 10000 if number in (44,46,47) else 7600
    # These wide shutters approach the camera's side edges. Move each emitter
    # and its plate back along the same optical axis, compensating for distance.
    # The whole flag then stays off screen even in engines without ray visibility.
    if number in (44,49):
        distance_scale = 1.45
        pos = tuple(b + (a-b)*distance_scale for a,b in zip(pos,target))
        energy *= distance_scale**2
    lamp=rig.spot("窓の投射",pos,target,energy,54,.06,.006,_WHITE)
    name={45:"枝葉の遮光板",46:"丸穴の遮光板",49:"アーチの遮光板"}.get(number,"遮光板")
    rig.shadow_plate(name,lamp,target,aperture(number))
    rig.area("室内の淡い返し",(1,-3.0,3.3),85,4.5,3.3,_COOL)


def build(n):
    if not 26 <= n <= 50:
        raise ValueError(f"No lighting rig numbered {n}")
    r = Rig(n)
    if n == 26:
        r.area("北窓",(-3.1,-2.7,3.3),690,3.3,4.4,_COOL)
        r.area("室内反射",(3.4,-.4,2.),115,4.,3.,_WHITE)
    elif n == 27:
        r.area("横の切り光",(-3.6,.08,1.7),420,.85,2.7)
        r.area("わずかな壁返し",(3.4,-2.2,2.2),32,3.8,3.2,_COOL)
    elif n == 28:
        r.area("高い正面光",(0,-2.5,5.0),640,1.3,1.15)
        r.area("背の薄い離れ",(.4,2.6,3.4),125,2.5,2.0,_COOL)
    elif n == 29:
        r.area("左の縁",(-2.6,2.3,2.6),610,.7,3.0,_COOL)
        r.area("右の縁",(2.3,2.7,2.0),470,.65,2.6,_WHITE)
        r.area("正面の返し",(0,-3.7,2.1),62,4.,3.,_COOL)
    elif n == 30:
        r.area("真上の紗",(0,0,5.1),850,4.2,4.2,_WHITE)
    elif n == 31:
        sun=r.lamp("低い太陽",'SUN',(-6.5,.3,2.05),_TARGET,2.3,_WARM)
        sun.data.angle=radians(1.5)
        r.area("空の補助",(0,-1.4,5.4),155,5.,4.3,_SKY)
    elif n == 32:
        r.spot("円のスポット",(.15,-.65,5.8),(0,0,0),6600,32,.23,.09)
        r.area("幕からの返し",(-2.,-2.7,2.3),73,3.4,3.0,_COOL)
    elif n == 33:
        r.spot("青緑の斜光",(-3.4,-2.4,3.4),(.40,.20,.45),5500,37,.35,.12,(.26,.77,1))
        r.spot("琥珀の斜光",(3.1,.9,3.1),(-.55,-.22,.42),5400,34,.32,.09,(1,.47,.16))
    elif n == 34:
        r.spot("奥の床だまり",(-.1,3.6,3.0),(0,1.3,0),4400,58,.45,.14)
        r.area("輪郭の返し",(2.1,1.3,2.5),190,.65,2.4,_COOL)
        r.area("客席側の残光",(0,-3.6,2.1),58,4.2,3.4,_COOL)
    elif n == 35:
        r.area("上のソフトボックス",(.1,-3.1,3.7),620,2.7,1.5)
        r.area("下の白板",(0,-2.3,.32),170,2.5,.75,_COOL)
    elif n == 36:
        r.area("縦の写り込み",(-2.4,-1.7,2.0),310,.22,3.7)
        r.area("肩の短い返し",(1.7,1.0,2.9),215,1.1,.45,_COOL)
    elif n == 37:
        for x, watts in [(-1.55,190),(0,240),(1.55,185)]:
            r.area(f"天井管 {x:+.2f}",(x,-.15,3.7),watts,.17,3.15,_COOL,(x,-.15,0))
    elif n == 38:
        r.spot("手前のたまり",(-1.15,-2.05,3.9),(-.6,-1.25,0),3100,31,.34,.10)
        r.spot("中央のたまり",(1.3,-.4,4.3),(.20,.15,.65),3800,32,.26,.10)
        r.spot("奥のたまり",(-1.0,2.5,3.8),(-.35,1.65,0),3400,33,.32,.10)
    elif n == 39:
        for x in (-1.55,0,1.55):
            r.spot(f"足元 {x:+.2f}",(x,-2.0,.30),(.35*x,0,1.12),530,49,.58,.14,_WARM)
        r.area("袖の上明かり",(-.9,1.5,4.4),175,2.1,2.3,_SKY)
    elif n == 40:
        r.spot("影A",(-2.25,-3.1,3.45),(0,.25,.35),3000,61,.50,.045)
        r.spot("影B",(.5,-3.5,3.50),(0,.25,.35),2900,59,.50,.045)
    elif 41 <= n <= 47 or n == 49:
        projected_window(r,n)
    elif n == 48:
        r.area("床の暖かい返し",(-2.25,-1.35,.17),340,3.9,1.1,_WARM,(0,0,1.55))
        r.area("空の回り込み",(.7,1.0,4.4),510,5.8,3.,_SKY)
    elif n == 50:
        r.point("ランタンの芯",(-1.62,-.65,.92),95,.23,(1,.55,.23))
        r.area("奥の宵光",(1.8,2.1,3.4),195,3.5,3.2,_SKY)
    return r.objects
