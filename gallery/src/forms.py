"""Twenty-five original editable mesh parts. build(51..75) adds one local object."""
import math

import bpy
from mathutils import Vector


SPECS = [
    ("二溝プーリー", "平行な二条のVベルトを案内する溝車。軸穴は貫通しています。", "シェイプキー「軸方向に延長」で溝の間隔を広げます。"),
    ("櫛形ヒートシンク", "基板や電源装置の筐体に据える、端部に切欠きのある放熱器。", "「フィン高さ」で基台を固定したまま羽根を高くします。"),
    ("自在キャスター", "台車の脚元に置ける、タイヤ・車軸・旋回座を備えた車輪。", "「首を伸ばす」で旋回座と取付板の高さを変えます。"),
    ("三連ローラーガイド", "ケーブルや小幅ベルトを両側と底面で支える案内部品。", "「ガイド間隔」で左右の縦ローラーを広げます。"),
    ("フランジ付きエルボ", "管路を90度曲げる中空継手。端面と内部の穴まで造形しています。", "「直管の延長」で横向きの口元をフランジごと伸ばします。"),
    ("微動送りねじ", "治具や計測台に添える、実際の螺旋山とローレットを持つ送り機構。", "「送り量」で送り軸・つまみをナットから引き出します。"),
    ("台座付き軸受", "機械フレームに据える軸受。軸穴、内輪、シールを分けています。", "「取付脚の張り」で左右の足先を伸ばします。"),
    ("握り付き手回し輪", "工作機械や弁に使う四本スポークの手回し輪。", "「握りの長さ」で偏心した回し手を手前に伸ばします。"),
    ("引寄せラッチ", "箱や点検扉の合わせ目に使う、受け・引き金・ワイヤの締結具。", "「レバーを起こす」で軸を中心に操作レバーを開きます。"),
    ("リブ付き足踏みペダル", "運転席・卓上機械用の踏板。靴がかかる横リブ付きです。", "「踏み込み」で踏板とリブを根元の支点から下げます。"),
    ("外壁ルーバー", "外壁や機器室の開口に入れる、奥まで通風できる羽板枠。", "「羽根角」で各羽板を自身の横軸から回します。"),
    ("迫石のアーチ", "積み石の門や窓に使う半円アーチ。石ごとに独立した立体です。", "「壁厚」で開口幅を保ったままアーチを前後に厚くします。"),
    ("螺旋階段ユニット", "芯柱、扇形の踏板、手すりをまとめた小型の螺旋階段。", "「階高」で上り量を増やします。段数の編集には「踏板」頂点グループを使います。"),
    ("箱トラス梁", "仮設舞台や架構に使う、両面に斜材を渡した立体梁。", "「梁せい」で上下の弦材間隔を広げます。"),
    ("桟付き波瓦", "谷と山が連続する屋根用の瓦。重ね端と裏側の引掛け桟付き。", "「反り」で瓦の波の深さを強調します。"),
    ("菱組子の建具", "格子越しの光を落とす木製パネル。実際に開口があります。", "編集モードで「菱桟」頂点グループを選び、枠と分けて調整できます。"),
    ("三節の鎖樋", "軒下に吊るす、底穴のある雨受けカップと鎖の連なり。", "編集モードでカーソルをカップに置きLで一節を選び、径を調整します。"),
    ("タービン換気塔", "屋根に据える換気部品。ねじれた薄い羽根と雨よけ笠付き。", "「笠を上げる」で支柱と笠の間隔を広げます。"),
    ("木の持送り", "軒や棚の張り出しを支える、曲線をくり抜いた木製の腕木。", "「持ち出し」で壁側を固定して腕の張り出しを延ばします。"),
    ("八角の頂華", "門柱・屋根棟の端部に置ける、段台と尖頭の飾り。", "「尖頭の高さ」で下台を保持したまま先端を伸ばします。"),
    ("把手付き透かし籠", "小物の収納や卓上の静物に使う、胴に透けのある編み籠。", "「把手の高さ」で籠本体を変えずに持ち手を高くします。"),
    ("卓上イーゼル", "ポスターや絵皿を受ける、後ろ脚のある木製展示台。", "「受け桟の位置」で絵を支える横桟と返しを上下できます。"),
    ("工房のCクランプ", "材料の仮固定に使う、ねじ先の押し皿が見える締付け具。", "「締め込み」でねじ・押し皿・横棒を固定側に近づけます。"),
    ("格子の角行灯", "紙面を桟で区切った角形照明の筐体。室内や縁側の小道具に。", "「灯室の高さ」で上枠と紙面を伸ばします。発光させるには「和紙」材を調整します。"),
    ("片口の釉鉢", "丸い器の縁が一箇所で張り出す片口。内面・注ぎ口・高台を備えます。", "「注ぎ口の張り」で片側の口縁だけを引き出します。"),
]

PALETTE = {
    "blue":("青緑塗装","367E80",.27,.40), "dark":("鉄紺","334654",.55,.43),
    "steel":("亜鉛鋼","A8BBB6",.72,.36), "gold":("真鍮","C99A55",.66,.32),
    "black":("ゴム","283439",.0,.78), "red":("朱塗装","D46C4F",.22,.45),
    "ivory":("象牙釉","E8DCC0",.05,.33), "wood":("栗木","A57248",.0,.55),
    "lightwood":("白木","D2A775",.0,.55), "slate":("青灰瓦","607782",.04,.53),
    "sand":("砂岩","CEAF84",.0,.70), "sand2":("砂岩・明","E2C99F",.0,.72),
    "amber":("飴釉","B4773D",.10,.29), "paper":("和紙","F0D89F",.0,.65),
}
V=Vector
TAU=math.tau


def material(key):
    title,hexcode,metal,rough=PALETTE[key]
    name="造形部品 ｜ "+title
    existing=bpy.data.materials.get(name)
    if existing: return existing
    srgb=[int(hexcode[i:i+2],16)/255 for i in (0,2,4)]
    color=tuple(s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4 for s in srgb)+(1.,)
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=color
    bsdf=mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value=color
    bsdf.inputs["Metallic"].default_value=metal
    bsdf.inputs["Roughness"].default_value=rough
    return mat


class Mesh:
    def __init__(self):
        self.verts=[]; self.faces=[]; self.slots=[]; self.smooth=[]; self.mats=[]
        self.parts=[]

    def piece(self, tag, mat, verts, faces, smooth=False):
        start=len(self.verts)
        verts=[V(v) for v in verts]
        self.verts.extend(verts)
        if mat not in self.mats: self.mats.append(mat)
        self.slots.extend([self.mats.index(mat)]*len(faces))
        self.smooth.extend(smooth if isinstance(smooth,list) else [smooth]*len(faces))
        self.faces.extend(tuple(start+i for i in f) for f in faces)
        center=sum(verts,V((0,0,0)))/len(verts)
        self.parts.append((tag,start,len(self.verts),center))

    def slab(self, tag, mat, points, center, depth, axis="Z"):
        # Points are given in XY, XZ, or YZ as chosen by the extrusion axis.
        a,b={"Z":((1,0,0),(0,1,0)),"Y":((1,0,0),(0,0,1)),
             "X":((0,1,0),(0,0,1))}[axis]
        u,v=V(a),V(b); normal=u.cross(v); center=V(center)
        coords=list(points); n=len(coords)
        area=sum(coords[i][0]*coords[(i+1)%n][1]-coords[(i+1)%n][0]*coords[i][1] for i in range(n))
        if area<0: coords.reverse()
        verts=[center+u*x+v*y+normal*h for h in (-depth/2,depth/2) for x,y in coords]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        self.piece(tag,mat,verts,faces)

    def box(self, tag, mat, center, size):
        x,y,z=size
        self.slab(tag,mat,[(-x/2,-y/2),(x/2,-y/2),(x/2,y/2),(-x/2,y/2)],center,z)

    def turn(self,tag,mat,profile,center=(0,0,0),axis=(0,0,1),n=64,loop=False,faceted=False):
        axis=V(axis).normalized(); center=V(center)
        u=V((1,0,0)) if abs(axis.x)<.85 else V((0,1,0))
        u=(u-axis*u.dot(axis)).normalized(); v=axis.cross(u)
        verts=[]; rows=[]; faces=[]; smooth=[]
        for radius,h in profile:
            row=[]
            for i in range(1 if radius==0 else n):
                angle=TAU*i/n
                row.append(len(verts))
                verts.append(center+h*axis+radius*(u*math.cos(angle)+v*math.sin(angle)))
            rows.append(row)
        for k in range(len(rows) if loop else len(rows)-1):
            j=(k+1)%len(rows); lower,upper=rows[k],rows[j]
            flat=faceted or abs(profile[k][1]-profile[j][1])<1e-8
            for i in range(n):
                nxt=(i+1)%n
                if len(lower)==1: poly=(lower[0],upper[nxt],upper[i])
                elif len(upper)==1: poly=(lower[i],lower[nxt],upper[0])
                else: poly=(lower[i],lower[nxt],upper[nxt],upper[i])
                faces.append(poly); smooth.append(not flat)
        self.piece(tag,mat,verts,faces,smooth)

    def cyl(self,tag,mat,c,r,d,axis=(0,0,1),n=48):
        self.turn(tag,mat,[(0,-d/2),(r,-d/2),(r,d/2),(0,d/2)],c,axis,n,faceted=n<10)

    def ring(self,tag,mat,c,outer,inner,depth,axis=(0,0,1),n=64):
        self.turn(tag,mat,[(inner,-depth/2),(outer,-depth/2),(outer,depth/2),(inner,depth/2)],
                  c,axis,n,loop=True,faceted=n<10)

    def beam(self,tag,mat,a,b,width,depth):
        a,b=V(a),V(b); t=(b-a).normalized()
        ref=V((0,1,0)) if abs(t.y)<.9 else V((0,0,1))
        u=t.cross(ref).normalized(); v=t.cross(u)
        verts=[p+u*x*width/2+v*y*depth/2 for p in (a,b) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.piece(tag,mat,verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

    def tube(self,tag,mat,points,r,inner=0,loop=False,sides=12):
        points=[V(p) for p in points]; count=len(points); verts=[]; faces=[]; smooth=[]
        widths=(r,inner) if inner else (r,)
        for radius in widths:
            last=None
            for i,p in enumerate(points):
                a=points[(i-1)%count] if i or loop else p
                b=points[(i+1)%count] if i<count-1 or loop else p
                t=(b-a).normalized()
                if last is None:
                    pole=V((0,1,0)) if abs(t.y)<.90 else V((0,0,1))
                    last=(pole-t*pole.dot(t)).normalized()
                last=(last-t*last.dot(t)).normalized()
                across=t.cross(last)
                for j in range(sides):
                    theta=TAU*j/sides
                    verts.append(p+radius*(math.cos(theta)*last+math.sin(theta)*across))
        layer=count*sides
        for skin in range(len(widths)):
            for i in range(count if loop else count-1):
                for j in range(sides):
                    k=(j+1)%sides; ni=(i+1)%count
                    f=(i*sides+j,i*sides+k,ni*sides+k,ni*sides+j)
                    faces.append(tuple(x+skin*layer for x in (f if not skin else f[::-1])))
                    smooth.append(True)
        if not loop:
            for i in (0,count-1):
                ids=[i*sides+j for j in range(sides)]
                if inner:
                    for j in range(sides):
                        k=(j+1)%sides
                        f=(ids[j],ids[k],ids[k]+layer,ids[j]+layer)
                        faces.append(f if i else f[::-1]); smooth.append(False)
                else:
                    faces.append(tuple(ids if i else reversed(ids))); smooth.append(False)
        self.piece(tag,mat,verts,faces,smooth)

    def finish(self,n,bevel=.014,shape=None):
        lo=V([min(p[i] for p in self.verts) for i in range(3)])
        hi=V([max(p[i] for p in self.verts) for i in range(3)])
        center=V(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z)); scale=1.9/max(hi-lo)
        title=SPECS[n-51][0]; name=f"{n:03d} ｜ {title}"
        mesh=bpy.data.meshes.new(title)
        mesh.from_pydata([(p-center)*scale for p in self.verts],[],self.faces); mesh.update()
        obj=bpy.data.objects.new(name,mesh); bpy.context.scene.collection.objects.link(obj)
        for mat in self.mats: mesh.materials.append(material(mat))
        for poly,slot,smooth in zip(mesh.polygons,self.slots,self.smooth):
            poly.material_index=slot; poly.use_smooth=smooth
        for tag,start,end,_ in self.parts:
            group=obj.vertex_groups.get(tag) or obj.vertex_groups.new(name=tag)
            group.add(list(range(start,end)),1,"REPLACE")
        if shape:
            obj.shape_key_add(name="Basis")
            key=obj.shape_key_add(name=shape[0])
            for tag,start,end,local in self.parts:
                for i in range(start,end):
                    v=self.verts[i]
                    key.data[i].co=(V(shape[1](v,tag,local))-center)*scale
        if bevel:
            b=obj.modifiers.new("稜線の丸み","BEVEL"); b.width=bevel*scale; b.segments=3
            b.limit_method="ANGLE"; b.angle_limit=.50; b.harden_normals=True
            normal=obj.modifiers.new("面の法線","WEIGHTED_NORMAL"); normal.keep_sharp=True
        obj["用途"],obj["調整"]=SPECS[n-51][1:]
        return obj


def ring_xy(cx,cy,z,r,n=72):
    return [(cx+r*math.cos(TAU*i/n),cy+r*math.sin(TAU*i/n),z) for i in range(n)]


def helix(mesh,tag,mat,center,radius,height,turns,thickness):
    cx,cy,z=center; steps=round(turns*24)
    mesh.tube(tag,mat,[(cx+radius*math.cos(TAU*turns*i/steps),cy+radius*math.sin(TAU*turns*i/steps),
                        z+height*i/steps) for i in range(steps+1)],thickness,sides=8)


def rotate_x(v,y,z,angle):
    c,s=math.cos(angle),math.sin(angle)
    return (v.x,y+c*(v.y-y)-s*(v.z-z),z+s*(v.y-y)+c*(v.z-z))


def pulley(m):
    a=(0,1,0); c=(0,0,.94)
    profile=[(.22,-.29),(.49,-.29),(.51,-.20),(.85,-.20),(.91,-.17),(.91,-.135),
             (.71,-.065),(.71,-.035),(.91,.032),(.91,.073),(.71,.136),(.71,.158),
             (.91,.224),(.91,.267),(.86,.29),(.47,.29),(.46,.34),(.22,.34)]
    m.turn("溝車","dark",profile,c,a,96,loop=True)
    m.ring("軸カラー","gold",(0,-.31,.94),.36,.22,.055,a)
    m.ring("正面リム","steel",(0,-.21,.94),.80,.765,.018,a)
    return .009,("軸方向に延長",lambda p,t,c:(p.x,p.y*1.45,p.z))


def heatsink(m):
    m.box("基台","dark",(0,0,.095),(1.88,1.30,.19))
    for i in range(11):
        x=(i-5)*.155
        pts=[(-.59,.18),(.59,.18),(.59,.70),(.48,.80),(.16,.80),(.115,.70),
             (-.115,.70),(-.16,.80),(-.48,.80),(-.59,.70)]
        m.slab("放熱フィン","steel",pts,(x,0,0),.068,"X")
    for y in (-.55,.55):
        for x in (-.87,.87): m.cyl("取付ねじ","gold",(x,y,.196),.044,.018,n=6)
    return .007,("フィン高さ",lambda p,t,c:(p.x,p.y,p.z+(.55*max(0,p.z-.18) if t=="放熱フィン" else 0)))


def caster(m):
    axis=(0,1,0); c=(-.11,0,.59)
    m.turn("タイヤ","black",[(.27,-.19),(.43,-.19),(.55,-.14),(.59,-.075),
                            (.59,.075),(.55,.14),(.43,.19),(.27,.19)],c,axis,72,loop=True)
    m.ring("ホイール","blue",c,.43,.10,.31,axis)
    m.cyl("車軸","steel",c,.10,.69,axis)
    cheek=[(-.26,.54),(-.19,.44),(-.03,.44),(.40,.98),(.39,1.22),(.17,1.24),(.13,1.05)]
    for sign in (-1,1):
        m.slab("フォーク","steel",cheek,(0,.225*sign,0),.075,"Y")
        m.cyl("車軸ナット","gold",(-.11,.295*sign,.59),.127,.07,axis,6)
    m.box("肩金具","steel",(.265,0,1.18),(.34,.50,.13))
    m.cyl("首軸","dark",(.26,0,1.29),.17,.25)
    m.cyl("旋回座","gold",(.26,0,1.39),.26,.12)
    m.box("取付板","steel",(.26,0,1.48),(.88,.68,.075))
    return .015,("首を伸ばす",lambda p,t,c:(p.x,p.y,p.z+(.28 if t in ("旋回座","取付板") else max(0,p.z-1.165)*1.25 if t=="首軸" else 0)))


def rollers(m):
    m.box("土台","blue",(0,0,.10),(1.94,1.03,.2))
    for x in (-.61,.61):
        for h in (.27,1.10): m.cyl("ガイド金具","gold",(x,-.07,h),.19,.095)
        m.turn("縦ローラー","steel",[(0,.30),(.17,.30),(.185,.38),(.128,.51),(.128,.88),(.185,1.02),(.17,1.065),(0,1.065)],(x,-.07,0))
        m.cyl("軸端","dark",(x,-.07,1.16),.118,.055,n=6)
    m.turn("横ローラー","dark",[(0,-.56),(.15,-.56),(.18,-.48),(.123,-.34),(.123,.34),(.18,.48),(.15,.56),(0,.56)],(0,.19,.4),(1,0,0))
    for x in (-.56,.56): m.box("横軸台","steel",(x,.19,.29),(.10,.31,.29))
    return .011,("ガイド間隔",lambda p,t,c:(p.x+(.115*(1 if c.x>0 else -1) if t in {"ガイド金具","縦ローラー","軸端"} else 0),p.y,p.z))


def elbow(m):
    radius=.59
    path=[(0,0,.08),(0,0,.39)]
    for i in range(1,22):
        a=i*math.pi/42; path.append((radius*(1-math.cos(a)),0,.39+radius*math.sin(a)))
    path.extend(((.82,0,.98),(1.095,0,.98)))
    m.tube("管本体","blue",path,.285,.214,sides=40)
    for c,axis in [((0,0,.095),(0,0,1)),((1.015,0,.98),(1,0,0))]:
        m.ring("フランジ","steel",c,.41,.278,.13,axis,n=64)
        for i in range(6):
            theta=TAU*i/6
            tip=(.34*math.cos(theta),.34*math.sin(theta),.18) if axis[2] else (1.105,.34*math.cos(theta),.98+.34*math.sin(theta))
            m.cyl("ボルト","gold",tip,.047,.045,axis,n=6)
    return .007,("直管の延長",lambda p,t,c:(p.x+.42*min(1,max(0,(p.x-.60)/.37)),p.y,p.z))


def screw(m):
    m.cyl("据付座","dark",(0,0,.09),.55,.18,n=8)
    m.cyl("送りナット","blue",(0,0,.28),.37,.32,n=6)
    m.cyl("送り軸","steel",(0,0,.81),.145,.99)
    helix(m,"ねじ山","steel",(0,0,.38),.146,.87,8,.026)
    m.turn("つまみ","gold",[(0,1.23),(.20,1.23),(.26,1.31),(.34,1.37),(.34,1.56),(.29,1.60),(0,1.60)])
    for i in range(32):
        a=TAU*i/32
        m.tube("縦目","gold",[(.338*math.cos(a),.338*math.sin(a),1.38),(.338*math.cos(a+.045),.338*math.sin(a+.045),1.55)],.013,sides=6)
    return .009,("送り量",lambda p,t,c:(p.x,p.y,p.z+(.19 if t not in ("据付座","送りナット") else 0)))


def bearing(m):
    a=(0,1,0); z=.71
    for sign in (-1,1):
        m.box("取付脚","blue",(.56*sign,0,.14),(.74,.64,.28))
        m.cyl("足ボルト","steel",(.76*sign,0,.30),.101,.065,n=6)
        pts=[(.20,.18),(.78,.18),(.60,.39),(.48,.74),(.29,.75)]
        m.slab("脚リブ","blue",[(x*sign,h) for x,h in pts],(0,0,0),.42,"Y")
    m.ring("鋳物ハウジング","blue",(0,0,z),.58,.37,.52,a)
    m.ring("シール","black",(0,0,z),.405,.294,.55,a)
    m.ring("内輪","steel",(0,0,z),.310,.211,.65,a)
    m.cyl("給脂口","gold",(0,0,1.31),.059,.13,n=6)
    return .015,("取付脚の張り",lambda p,t,c:(p.x+(max(0,abs(p.x)-.43)*.55*(1 if p.x>0 else -1) if t in ("取付脚","足ボルト") else 0),p.y,p.z))


def wheel(m):
    c=(0,0,.93); a=(0,1,0)
    circle=[(.82*math.cos(TAU*i/80),.025,.93+.82*math.sin(TAU*i/80)) for i in range(80)]
    m.tube("輪縁","blue",circle,.10,loop=True,sides=14)
    m.ring("ボス","dark",c,.23,.11,.34,a)
    m.ring("カラー","gold",(0,-.172,.93),.18,.11,.035,a)
    for i in range(4):
        th=TAU*i/4+.34
        m.beam("スポーク","blue",(.14*math.cos(th),0,.93+.14*math.sin(th)),(.83*math.cos(th),.025,.93+.83*math.sin(th)),.13,.11)
    x,z=.82*math.cos(.34),.93+.82*math.sin(.34)
    m.cyl("握り軸","steel",(x,-.16,z),.065,.36,a)
    m.turn("握り","black",[(0,-.45),(.068,-.45),(.109,-.39),(.12,-.29),(.10,-.20),(.058,-.13),(0,-.13)],(x,0,z),a)
    return .013,("握りの長さ",lambda p,t,c:(p.x,p.y+(.7*min(0,p.y+.11) if t in ("握り","握り軸") else 0),p.z))


def latch(m):
    m.box("本体板","steel",(0,-.24,.045),(.69,1.12,.09))
    m.box("受け板","steel",(0,.68,.045),(.65,.42,.09))
    m.box("受け爪","gold",(0,.62,.19),(.43,.15,.25))
    for x in (-.255,.255):
        for y in (-.66,.76):m.cyl("皿ねじ","dark",(x,y,.096),.051,.023)
        m.box("軸受","blue",(x,-.14,.20),(.10,.31,.23))
    m.cyl("支点","gold",(0,-.14,.25),.071,.67,(1,0,0))
    m.slab("レバー","red",[(-.77,.31),(-.73,.245),(-.19,.21),(-.065,.27),(-.14,.36),(-.31,.31)],(0,0,0),.32,"X")
    for x in (-.183,.183):
        m.tube("引きばね","dark",[(x,-.22,.31),(x,.39,.30),(x,.59,.35)],.030)
    m.tube("引きばね","dark",[(-.183,.59,.35),(.183,.59,.35)],.030)
    return .012,("レバーを起こす",lambda p,t,c:rotate_x(p,-.14,.25,-.62) if t=="レバー" else p)


def pedal(m):
    m.box("基台","dark",(0,0,.085),(.80,1.50,.17))
    for x in (-.29,.29):m.box("ヒンジ台","steel",(x,-.47,.22),(.13,.28,.27))
    m.cyl("支点軸","gold",(0,-.47,.32),.09,.86,(1,0,0))
    pts=[(-.59,.29),(.63,.61),(.69,.67),(.66,.73),(-.57,.41)]
    m.slab("踏板","blue",pts,(0,0,0),.73,"X")
    for j in range(7):
        y=-.43+j*.155; z=.445+(y+.43)*.253
        m.beam("横リブ","black",(-.315,y,z),(.315,y,z),.047,.065)
    return .012,("踏み込み",lambda p,t,c:rotate_x(p,-.47,.32,-.19) if t in ("踏板","横リブ") else p)


def louver(m):
    for x in (-.81,.81):
        m.box("外枠","dark",(x,0,.74),(.13,.36,1.48))
        m.box("見切り","steel",(x,-.195,.74),(.105,.045,1.48))
    for z in (.065,1.415):
        m.box("外枠","dark",(0,0,z),(1.63,.36,.13))
        m.box("見切り","steel",(0,-.195,z),(1.63,.045,.087))
    for i in range(5):
        z=.23+i*.245
        m.slab("羽根","blue",[(-.235,-.07),(.16,.085),(.145,.126),(-.235,-.024)],
               (0,0,z),1.54,"X")
    return .009,("羽根角",lambda p,t,c:rotate_x(p,c.y,c.z,.40) if t=="羽根" else p)


def arch(m):
    for sign in (-1,1):
        m.box("基壇","sand2",(.795*sign,0,.09),(.45,.52,.18))
        m.box("柱脚","sand",(.795*sign,0,.32),(.325,.40,.31))
        m.box("起拱石","sand2",(.795*sign,0,.505),(.39,.46,.095))
    for j in range(11):
        a=j*math.pi/11+.009
        b=(j+1)*math.pi/11-.009
        r0=.625 if j!=5 else .596
        r1=.965 if j!=5 else 1.036
        coords=[(r*math.cos(th),.55+r*math.sin(th))
                for r,th in ((r0,a),(r1,a),(r1,(a+b)/2),(r1,b),(r0,b),(r0,(a+b)/2))]
        m.slab("要石" if j==5 else "迫石","sand2" if j%3==2 or j==5 else "sand",
               coords,(0,0,0),.48 if j==5 else .42,"Y")
    return .009,("壁厚",lambda p,t,c:(p.x,p.y*1.48,p.z))


def stairs(m):
    m.cyl("芯柱","dark",(0,0,.96),.101,1.92)
    m.cyl("柱脚","steel",(0,0,.072),.29,.14)
    rises=[]
    for j in range(9):
        a=-1.45+j*.45; b=a+.448; z=.15+j*.165
        poly=[(r*math.cos(th),r*math.sin(th)) for r,seq in ((.115,range(6)),(.82,range(5,-1,-1)))
              for th in [a+(b-a)*i/5 for i in seq]]
        m.slab("踏板","lightwood",poly,(0,0,z),.075)
        aa=a+.36; x=.757*math.cos(aa); y=.757*math.sin(aa)
        m.cyl("手すり子","steel",(x,y,z+.235),.024,.47)
        rises.append((x,y,z+.47))
    m.tube("手すり","gold",rises,.039,sides=14)
    return .007,("階高",lambda p,t,c:(p.x,p.y,p.z*1.23))


def truss(m):
    span=1.02; w=.275; h=.50
    for y in (-w,w):
        for z in (.067,h):
            m.tube("弦材","steel",[(-span,y,z),(span,y,z)],.057,sides=14)
        for k in range(4):
            x0=-span+k*span/2; x1=x0+span/2
            z0,z1=(.067,h) if k%2==0 else (h,.067)
            m.tube("斜材","blue",[(x0,y,z0),(x1,y,z1)],.035)
        for x in (-span,span):m.tube("端縦材","steel",[(x,y,.067),(x,y,h)],.041)
    for j in range(5):
        x=-span+j*span/2
        for z in (.067,h):m.tube("横つなぎ","steel",[(x,-w,z),(x,w,z)],.033)
        if j<4: m.tube("平面筋交い","blue",[(x,-w,h),(x+span/2,w,h)],.025)
    return .004,("梁せい",lambda p,t,c:(p.x,p.y,p.z*1.48))


def tile(m):
    # Both skins use the same continuous S profile; perimeter faces close real thickness.
    width,depth=.88,.67
    def height(x): return .18+.13*math.cos(2.8*math.pi*(x/width+1)/2)+.050*(x/width)
    xs=[-width+2*width*i/64 for i in range(65)]
    profile=[(x,height(x)) for x in xs]+[(x,height(x)-.065) for x in reversed(xs)]
    m.slab("瓦本体","slate",profile,(0,0,0),2*depth,"Y")
    for x in (-.55,.37):
        section=[x-.14+.28*i/8 for i in range(9)]
        rib=[(v,height(v)-.059) for v in section]+[(v,height(v)-.18) for v in reversed(section)]
        m.slab("引掛け桟","slate",rib,(0,.48,0),.13,"Y")
    m.tube("重ね縁","slate",[(xs[-1],-.685,height(xs[-1])-.025),(xs[-1],.685,height(xs[-1])-.025)],.052)
    return .004,("反り",lambda p,t,c:(p.x,p.y,p.z+.5*(height(p.x)-.16)))


def kumiko(m):
    a,b=.81,.78
    for sign in (-1,1):
        m.box("框","wood",(sign*(a+.054),0,b+.09),(.108,.115,1.73))
        m.box("框","wood",(0,0,b+.09+sign*(b+.035)),(1.63,.115,.082))
    # Clip y=m*x+b against a rectangular opening; each resulting strip is editable.
    for slope in (-.94,.94):
        for i in range(-4,5):
            offset=i*.35
            candidates=[]
            for x in (-a,a):
                z=slope*x+offset
                if -b-1e-8<=z<=b+1e-8: candidates.append((x,z))
            for z in (-b,b):
                x=(z-offset)/slope
                if -a+1e-8<x<a-1e-8: candidates.append((x,z))
            if len(candidates)!=2:continue
            p,q=candidates
            y=.019 if slope>0 else -.019
            m.beam("菱桟","lightwood",(p[0],y,p[1]+b+.09),(q[0],y,q[1]+b+.09),.041,.055)
    return .005,None


def rain_chain(m):
    for j in range(3):
        z=.16+j*.54
        profile=[(.048,0),(.105,.007),(.140,.10),(.222,.24),(.259,.29),(.262,.315),
                 (.235,.32),(.215,.282),(.120,.12),(.047,.033)]
        m.turn("雨受け","amber",profile,(0,0,z),n=48,loop=True)
        m.tube("口巻き","gold",ring_xy(0,0,z+.305,.251,48),.017,loop=True,sides=8)
        m.tube("渡し金","gold",[(-.215,0,z+.26),(0,0,z+.22),(.215,0,z+.26)],.015)
        for k in range(2):
            cz=z+.42+k*.14
            line=[]
            for i in range(40):
                a=TAU*i/40
                if k%2==0:line.append((.061*math.cos(a),0,cz+.125*math.sin(a)))
                else:line.append((0,.058*math.cos(a),cz+.118*math.sin(a)))
            m.tube("鎖環","gold",line,.019,loop=True,sides=8)
    m.tube("下環","gold",[(.053*math.cos(TAU*i/36),0,.12+.095*math.sin(TAU*i/36)) for i in range(36)],.018,loop=True,sides=8)
    return .004,None


def turbine(m):
    m.box("台座","dark",(0,0,.08),(1.33,1.33,.16))
    m.turn("立上り","steel",[(0,.13),(.51,.13),(.48,.28),(.40,.37),(.43,.42),(.36,.45),(0,.42)])
    for i in range(13):
        base=TAU*i/13; pts=[]; faces=[]
        for skin in (0,1):
            for j in range(10):
                t=j/9; r=.395+.215*math.sin(math.pi*t)
                for k in (0,1):
                    th=base+.55*t+(k-.5)*.31
                    rr=r+skin*.014
                    pts.append((rr*math.cos(th),rr*math.sin(th),.40+t*.67))
        for j in range(9):
            a=2*j
            faces.extend(((a,a+2,a+3,a+1),(20+a,21+a,23+a,22+a),
                          (a,20+a,22+a,a+2),(a+1,a+3,23+a,21+a)))
        faces.extend(((0,1,21,20),(18,38,39,19)))
        m.piece("ねじり羽根","steel",pts,faces)
    m.cyl("回転軸","dark",(0,0,.77),.074,.90)
    m.turn("笠","blue",[(0,1.052),(.47,1.052),(.53,1.10),(.39,1.18),(.14,1.25),(0,1.26)])
    return .005,("笠を上げる",lambda p,t,c:(p.x,p.y,p.z+(.14 if t=="笠" else .20*max(0,p.z-.50) if t=="回転軸" else 0)))


def corbel(m):
    p=[(-.76,.06),(-.49,.06),(-.46,.22),(-.42,.39),(-.32,.57),(-.18,.72),
       (.02,.85),(.25,.94),(.54,.98),(.71,.99),(.72,1.14),(-.76,1.14)]
    m.slab("曲線腕木","wood",p,(0,0,0),.32,"Y")
    m.box("壁側座板","dark",(-.772,0,.61),(.14,.52,1.21))
    m.box("棚受座","lightwood",(0,0,1.175),(1.65,.53,.115))
    for z in (.25,.89):
        m.cyl("込栓","gold",(-.60,-.17,z),.057,.037,(0,1,0))
    return .012,("持ち出し",lambda p,t,c:(p.x+.36*max(0,p.x+.73),p.y,p.z))


def finial(m):
    m.turn("段台","sand",[(0,0),(.50,0),(.50,.12),(.42,.16),(.42,.21),(.34,.27),
                          (.34,.36),(.28,.40),(0,.40)],n=8,faceted=True)
    m.turn("台輪","sand2",[(0,.34),(.32,.34),(.37,.42),(.35,.49),(.25,.54),(0,.54)],n=8,faceted=True)
    m.turn("宝珠","sand",[(0,.46),(.18,.46),(.23,.57),(.34,.68),(.36,.78),
                         (.32,.87),(.23,.98),(.13,1.05),(.085,1.18),(0,1.34)],n=8,faceted=True)
    m.turn("尖頭","gold",[(0,1.03),(.105,1.03),(.122,1.09),(.079,1.15),(.032,1.37),(0,1.56)],n=8,faceted=True)
    return .007,("尖頭の高さ",lambda p,t,c:(p.x,p.y,p.z+.65*max(0,p.z-1.03)))


def basket(m):
    n=18
    m.turn("底板","wood",[(0,.0),(.42,.0),(.44,.05),(.42,.085),(0,.085)],n=64)
    for i in range(n):
        a=TAU*i/n; pts=[];faces=[]
        for z,r,w in ((.055,.405,.11),(.28,.53,.118),(.61,.64,.110)):
            for rr,ang in ((r-.022,a-w),(r+.016,a-w),(r+.016,a+w),(r-.022,a+w)):
                pts.append((rr*math.cos(ang),rr*math.sin(ang),z))
        faces=[(3,2,1,0),(8,9,10,11)]
        for j in (0,4):
            for k in range(4): faces.append((j+k,j+(k+1)%4,j+4+(k+1)%4,j+4+k))
        m.piece("縦ひご","lightwood",pts,faces)
    for j,(z,r) in enumerate(((.12,.443),(.24,.505),(.37,.558),(.49,.6),(.608,.65))):
        line=[]
        for k in range(108):
            a=TAU*k/108; rr=r+.017*math.cos(n*a/2+j*math.pi)
            line.append((rr*math.cos(a),rr*math.sin(a),z))
        m.tube("横ひご","wood",line,.026 if j<4 else .043,loop=True,sides=8)
    points=[(.615*math.cos(i*math.pi/44),0,.57+.81*math.sin(i*math.pi/44)) for i in range(45)]
    m.tube("把手","wood",points,.052,sides=12)
    for x in (-.616,.616): m.cyl("留め鋲","gold",(x,0,.58),.056,.14,(0,1,0))
    return .004,("把手の高さ",lambda p,t,c:(p.x,p.y,p.z+(.55*max(0,p.z-.57) if t=="把手" else 0)))


def easel(m):
    for sign in (-1,1):
        m.beam("前脚","lightwood",(.62*sign,-.32,.03),(.145*sign,.16,1.61),.105,.105)
    m.beam("後脚","wood",(0,.60,.03),(0,.10,1.43),.105,.13)
    m.beam("背桟","wood",(-.34,-.08,.94),(.34,-.08,.94),.09,.1)
    m.box("受け桟","wood",(0,-.245,.49),(1.21,.32,.10))
    m.box("受け返し","lightwood",(0,-.39,.535),(1.21,.07,.13))
    m.cyl("蝶番","gold",(0,.10,1.41),.073,.49,(1,0,0))
    m.beam("上押さえ","wood",(0,-.04,.74),(0,.21,1.78),.11,.095)
    return .012,("受け桟の位置",lambda p,t,c:(p.x,p.y+(.072 if t in ("受け桟","受け返し") else 0),p.z+(.24 if t in ("受け桟","受け返し") else 0)))


def clamp(m):
    profile=[(.46,1.34),(-.48,1.34),(-.67,1.21),(-.74,.97),(-.74,.35),(-.64,.17),
             (-.44,.10),(.43,.10),(.43,.32),(-.31,.32),(-.46,.43),(-.46,.94),
             (-.39,1.08),(.46,1.08)]
    m.slab("鋳造枠","red",profile,(0,0,0),.24,"Y")
    m.box("固定あご","steel",(.35,0,1.065),(.28,.33,.085))
    m.turn("ねじ受け","dark",[(0,.10),(.145,.10),(.158,.32),(.135,.37),(0,.37)],(.34,0,0),n=12)
    m.cyl("ねじ軸","steel",(.34,0,.30),.066,1.05)
    helix(m,"ねじ山","steel",(.34,0,-.18),.067,.94,10,.016)
    m.turn("押し皿","steel",[(0,.75),(.065,.75),(.083,.80),(.158,.83),(.16,.88),(0,.88)],(.34,0,0))
    m.cyl("握り頭","dark",(.34,0,-.235),.093,.15)
    m.cyl("横棒","steel",(.31,0,-.25),.033,.57,(1,0,0))
    for x in (.025,.60):m.cyl("横棒端","gold",(x,0,-.25),.055,.055,(1,0,0))
    return .009,("締め込み",lambda p,t,c:(p.x,p.y,p.z+(.13 if t not in ("鋳造枠","固定あご","ねじ受け") else 0)))


def lantern(m):
    m.box("下台","wood",(0,0,.115),(1.02,.88,.17))
    for x in (-.395,.395):
        for y in (-.32,.32):
            m.box("脚","dark",(x,y,.065),(.115,.115,.13))
            m.box("四隅の柱","wood",(x,y,.72),(.085,.085,1.09))
    m.box("紙面","paper",(0,0,.73),(.76,.62,1.08))
    for sign in (-1,1):
        for z in (.38,.77,1.12):
            m.box("胴桟","lightwood",(0,sign*.326,z),(.79,.043,.045))
            m.box("胴桟","lightwood",(sign*.395,0,z),(.043,.64,.045))
        for x in (-.15,.15):m.box("竪桟","wood",(x,sign*.325,.73),(.031,.042,1.05))
        m.box("竪桟","wood",(sign*.396,0,.73),(.04,.037,1.05))
    m.box("上框","wood",(0,0,1.30),(1.0,.86,.105))
    m.box("天板","dark",(0,0,1.37),(.82,.70,.065))
    m.tube("吊り手","gold",[(.17*math.cos(i*math.pi/32),0,1.39+.19*math.sin(i*math.pi/32)) for i in range(33)],.024)
    return .006,("灯室の高さ",lambda p,t,c:(p.x,p.y,p.z+.30*min(1,max(0,(p.z-.21)/1.06))))


def spouted_bowl(m):
    profile=[(.0,.10),(.24,.10),(.28,.15),(.42,.21),(.59,.33),(.70,.49),(.74,.62),
             (.738,.65),(.714,.664),(.69,.63),(.65,.49),(.55,.35),(.36,.23),(.21,.19),(.0,.19)]
    n=88; verts=[]; faces=[]; rows=[]
    for r,z in profile:
        row=[]
        for i in range(1 if r==0 else n):
            a=TAU*i/n
            promote=max(0,(z-.35)/.314)**1.8 * max(0,math.cos(a))**22
            row.append(len(verts))
            verts.append((r*math.cos(a)+.24*promote,r*math.sin(a),z+.103*promote))
        rows.append(row)
    for low,high in zip(rows,rows[1:]):
        for i in range(n):
            j=(i+1)%n
            if len(low)==1:faces.append((low[0],high[j],high[i]))
            elif len(high)==1:faces.append((low[i],low[j],high[0]))
            else:faces.append((low[i],low[j],high[j],high[i]))
    m.piece("釉の器","ivory",verts,faces,smooth=True)
    m.ring("高台","amber",(0,0,.065),.27,.192,.13)
    def morph(p,t,c):
        amount=max(0,min(1,(p.x-.48)/.48))*max(0,min(1,(p.z-.4)/.35)) if t=="釉の器" else 0
        return (p.x+.30*amount,p.y,p.z+.050*amount)
    return .003,("注ぎ口の張り",morph)


BUILDERS=(pulley,heatsink,caster,rollers,elbow,screw,bearing,wheel,latch,pedal,louver,arch,
          stairs,truss,tile,kumiko,rain_chain,turbine,corbel,finial,basket,easel,clamp,lantern,spouted_bowl)


def build(n):
    if not 51<=n<=75:raise ValueError("forms.build expects a catalogue number from 51 to 75")
    mesh=Mesh()
    bevel,shape=BUILDERS[n-51](mesh)
    return mesh.finish(n,bevel,shape)
