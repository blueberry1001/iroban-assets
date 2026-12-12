"""Architectural and textile panels 076–100. Positive profile depth faces -Y."""
import math
import random

import bpy
from mathutils import Vector


SPECS = [
    ("麻の葉の組子", "三角形の中で三つの桟が出会う、光の抜ける木の間仕切り。", "編集モードで桟にカーソルを合わせて L。選んだ桟の断面や位置を変更できます。"),
    ("七宝つなぎの欄間", "交差する円弧を真鍮の丸棒で組んだ、透かし彫りの欄間。", "円弧を L で選び、正面から移動・拡縮。枠と円弧は別の材質スロットです。"),
    ("ねじり格子", "板が床から天井へ徐々にひねられ、視線によって開き方が変わる衝立。", "正面で上端の頂点列を選んで編集。板ごとに L で選択できます。"),
    ("腰付きの障子", "白い紙、非対称の横桟、腰の木板を一枚にまとめた室内建具。", "「和紙」を材質で選択して色を変更。桟は編集モードで個別に動かせます。"),
    ("寄せ木の山形張り", "斜めに切った短冊を左右で突き合わせた、矢羽根状の羽目板。", "板を L で選び材質を割り当てると、列ごとの木の組み合わせが変わります。"),
    ("ミウラ折りの吸音面", "山と谷がずれながら続く折板。斜光を受ける舞台の背景や天井用。", "編集モードで横の折り目の列を選択し、奥行き方向に動かして折りを深くします。"),
    ("半円尾のこけら板", "一段ずつ重なる丸い木片を葺いた妻壁。端で切った半円も立体です。", "各片にカーソルを合わせ L で選び、奥行きや材質を編集できます。"),
    ("平織りの籐座面", "縦と横の帯が一目ごとに上下を入れ替える、籐の背もたれや座面。", "帯を L で選択して太さを変更。オブジェクトを横に寝かせて座面に使えます。"),
    ("金輪の鎖帷子", "傾きを交互に変えた楕円環が連なる金属の幕。衣装や吊り幕の近景用。", "環を L で選んで拡縮・回転。複数の環をまとめて移動すれば裾が変形します。"),
    ("丸孔パンチング板", "板を貫く円孔と穴の内壁を持つ、スピーカーや通気口用の打ち抜き板。", "正面の穴周囲の頂点ループを選び、個別の原点で拡縮すると開口が変わります。"),
    ("展張メタル", "斜めの金属帯と短い結節が続く菱目の網。作業台の背板やガード用。", "帯と結節を編集モードで選択。X方向に全体を伸ばすと網目も横長になります。"),
    ("弧を重ねる花ブロック", "向きを90度ずつ変えた扇形の透かし目が続く、厚い焼き物の塀。", "一区画の弧と仕切りを選んで正面から回転。継ぎ目を残して組み替えられます。"),
    ("外付けの可動ルーバー", "水平の羽根を傾け、両脇の支持部材と組み合わせた日よけ。", "側面視で羽根を L で選び、X軸回転で角度を調整。軸は羽根の中央です。"),
    ("鉛桟の色ガラス", "段状のアーチを鉛桟と色面で組んだ、建物の扉や採光窓。", "材質スロットで各ガラスの色や透過を変更。桟も独立した部材です。"),
    ("蛇籠の石壁", "奥行きのある角石を、縦横の金網で包んだ土留めの断片。", "石にカーソルを合わせ L で選択し、回転・移動。金網は材質からまとめて選べます。"),
    ("扇の折り壁", "一つの支点から山谷が広がる扇形の折り壁。展示台の背景や舞台飾りに。", "正面から外周の頂点だけを広げると、扇の開きと縦横比を調整できます。"),
    ("六角セルの音響壁", "底の深さが異なる六角筒を組んだ吸音壁の模型。斜めのカメラで内壁が見えます。", "各セルの奥板を L で選んで奥行きを変更。枠と底板は別部材です。"),
    ("張力膜と縁索", "四隅を交互の奥行きで支えた双曲面の布。四隅の張りと縁のロープを持つ壁飾り。", "布の四隅や中央の頂点をプロポーショナル編集で移動。縁索も同時に選択できます。"),
    ("ボタン締めの椅子張り", "斜め格子の谷へボタンを打った、膨らみのある椅子の背や室内装飾。", "張り布は連続メッシュです。ボタンと縁のパイピングは材質スロットごとに選択できます。"),
    ("波板と座金", "正弦断面の板金に、山の上から座金を打った外壁の小片。", "正面で板だけを L で選んで奥行きを縮めると波が浅くなります。"),
    ("等高線の積層板", "切り出した輪郭の異なる板を順に積み、丘の起伏を作った壁面模型。", "各層は独立しています。L で選び、奥行き・スケールを変えて起伏を調整します。"),
    ("縁取りの畳敷き", "中央の一枚を六枚で囲うように納めた畳。畳縁と、目の方向の違いが見えます。", "各畳の表・縁・筋をまとめて選んで配置。床用途はオブジェクトを寝かせます。"),
    ("割石の乱張り", "不規則な割石を目地で隔て、表面の傾きも変えた低い石積み。", "一枚の石を L で選択して張り出しを調整。目地は背面の独立した面です。"),
    ("釉薬タイルの立体ピラミッド", "四面の稜線を違う位置で交わらせた、焼き物のファセットタイル。", "各タイルの頂点を選んで移動。尖りの高さや反射の向きを変えられます。"),
    ("渦巻きの手摺", "曲げた鉄の渦と直線の手摺を合わせた、階段踊り場や窓辺の装飾柵。", "渦一本を L で選び、正面で拡縮・移動。柱と手摺は別部材です。"),
]

# Linear RGB, metallic and roughness; the Japanese names double as edit selections.
STOCK = {
    "檜": ((.51,.29,.12),0,.47), "白木": ((.64,.43,.22),0,.53),
    "胡桃": ((.23,.092,.038),0,.45), "古材": ((.13,.057,.032),0,.6),
    "竹": ((.50,.34,.135),0,.55), "籐": ((.63,.435,.196),0,.55),
    "真鍮": ((.55,.34,.12),.72,.30), "黒鉄": ((.095,.102,.10),.58,.40),
    "錫": ((.46,.52,.53),.71,.34), "緑青": ((.075,.255,.235),.45,.42),
    "和紙": ((.84,.76,.57),0,.81), "麻布": ((.68,.54,.37),0,.82),
    "深緑布": ((.044,.18,.135),0,.62), "金茶糸": ((.55,.352,.124),0,.65),
    "陶土": ((.53,.215,.106),0,.68), "砂岩": ((.54,.44,.285),0,.86),
    "炻器": ((.43,.22,.124),0,.59), "常滑": ((.63,.315,.155),0,.58),
    "漆喰": ((.76,.72,.62),0,.76), "目地": ((.135,.127,.112),0,.9),
    "石灰岩": ((.55,.52,.425),0,.8), "粘板岩": ((.17,.226,.225),0,.77),
    "石英": ((.66,.58,.49),0,.72), "灰石": ((.34,.337,.295),0,.78),
    "藺草": ((.47,.435,.19),0,.77), "若草": ((.59,.54,.265),0,.74),
    "濃藍": ((.037,.091,.12),0,.65), "青磁": ((.182,.426,.371),0,.24),
    "乳白釉": ((.65,.70,.60),0,.24), "深青釉": ((.06,.205,.254),0,.27),
    "琥珀硝子": ((.72,.36,.063),0,.23), "浅葱硝子": ((.12,.49,.46),0,.26),
    "乳白硝子": ((.72,.73,.61),0,.35), "鉛": ((.08,.082,.078),.45,.43),
}
TAU = 2*math.pi


class Panel:
    def __init__(self, n):
        self.n = n
        self.verts, self.faces, self.slots, self.indices = [], [], [], []
        self.bevel = .005

    def add(self, points, faces, mat):
        if mat not in self.slots:
            self.slots.append(mat)
        j = self.slots.index(mat)
        start = len(self.verts)
        self.verts.extend((x,-depth,z) for x,z,depth in points)
        self.faces.extend(tuple(start+i for i in face) for face in faces)
        self.indices.extend([j]*len(faces))

    def solid(self, poly, back, front, mat):
        if len(poly) < 3:
            return
        area = sum(x*v-z*u for (x,z),(u,v) in zip(poly,poly[1:]+poly[:1]))
        if abs(area)<.000001:
            return
        if area<0:
            poly=list(reversed(poly))
            if isinstance(front,list):
                front=list(reversed(front))
        k=len(poly)
        ds=front if isinstance(front,list) else [front]*k
        pts=[(x,z,back) for x,z in poly]+[(x,z,d) for (x,z),d in zip(poly,ds)]
        faces=[tuple(reversed(range(k))),tuple(range(k,2*k))]
        faces += [(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
        self.add(pts,faces,mat)

    def box(self,x1,z1,x2,z2,back,front,mat):
        self.solid([(x1,z1),(x2,z1),(x2,z2),(x1,z2)],back,front,mat)

    def frame(self,mat,w=.065,back=-.10,front=.07):
        self.box(-1,0,-1+w,2,back,front,mat)
        self.box(1-w,0,1,2,back,front,mat)
        self.box(-1+w,0,1-w,w,back,front,mat)
        self.box(-1+w,2-w,1-w,2,back,front,mat)

    def bar(self,a,b,width,back,front,mat):
        x,z=a; u,v=b
        length=math.hypot(u-x,v-z)
        if length<.0001: return
        dx,dz=-(v-z)*width/(2*length),(u-x)*width/(2*length)
        self.solid([(x+dx,z+dz),(x-dx,z-dz),(u-dx,v-dz),(u+dx,v+dz)],back,front,mat)

    def tube(self,path,r,mat,sides=8,closed=False):
        # Parallel transport the cross-section; tilted rings and helices stay round.
        vs=[Vector(p) for p in path]
        if len(vs)<2: return
        pts=[]; faces=[]; normal=None
        for i,v in enumerate(vs):
            before=vs[(i-1)%len(vs)] if closed else vs[max(0,i-1)]
            after=vs[(i+1)%len(vs)] if closed else vs[min(len(vs)-1,i+1)]
            tangent=(after-before).normalized()
            if normal is None:
                normal=tangent.cross(Vector((0,0,1)))
                if normal.length<.001: normal=tangent.cross(Vector((0,1,0)))
            normal=(normal-tangent*normal.dot(tangent)).normalized()
            side=tangent.cross(normal)
            for j in range(sides):
                a=TAU*j/sides
                pts.append(tuple(v+r*(normal*math.cos(a)+side*math.sin(a))))
        for i in range(len(vs) if closed else len(vs)-1):
            for j in range(sides):
                k=(i+1)%len(vs); h=(j+1)%sides
                faces.append((i*sides+h,k*sides+h,k*sides+j,i*sides+j))
        if not closed:
            faces += [tuple(reversed(range(sides))),tuple(range(len(pts)-sides,len(pts)))]
        self.add(pts,faces,mat)

    def object(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        for slot in self.slots:
            color,metal,rough=STOCK[slot]
            m=bpy.data.materials.new(f"{self.n:03d} ｜ {slot}")
            m.diffuse_color=(*color,1)
            m.use_nodes=True
            bs=m.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Base Color"].default_value=(*color,1)
            bs.inputs["Roughness"].default_value=rough
            bs.inputs["Metallic"].default_value=metal
            if "硝子" in slot:
                bs.inputs["Transmission Weight"].default_value=.22
            if slot in ("麻布","深緑布","藺草","若草"):
                bs.inputs["Sheen Weight"].default_value=.28
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index",self.indices)
        if self.bevel:
            b=obj.modifiers.new("面取り幅","BEVEL")
            b.width=self.bevel; b.segments=2
            b.harden_normals=True
            w=obj.modifiers.new("面の法線","WEIGHTED_NORMAL")
            w.keep_sharp=True
        return obj


def cut(poly,axis,edge,sign):
    result=[]
    if not poly:return result
    a=poly[-1]
    for b in poly:
        va=sign*(a[axis]-edge); vb=sign*(b[axis]-edge)
        if (va<0)!=(vb<0):
            t=va/(va-vb)
            result.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
        if vb>=0: result.append(b)
        a=b
    return result


def bounds(poly,x1=-.95,x2=.95,z1=.05,z2=1.95):
    for axis,edge,sign in ((0,x1,1),(0,x2,-1),(1,z1,1),(1,z2,-1)):
        poly=cut(poly,axis,edge,sign)
    return poly


def clipped_line(p,a,b,width,back,front,mat):
    x,z=a; u,v=b
    h=math.hypot(u-x,v-z)
    if h<.0001:return
    dx,dz=-(v-z)*width/(2*h),(u-x)*width/(2*h)
    p.solid(bounds([(x+dx,z+dz),(x-dx,z-dz),(u-dx,v-dz),(u+dx,v+dz)]),back,front,mat)


def kumiko(p):
    pitch=.52
    h=pitch*math.sqrt(3)/2
    edges=set()
    for j in range(-1,6):
        for i in range(-4,4):
            x=i*pitch+(j%2)*pitch/2
            z=j*h+.08
            for sign in (1,-1):
                tri=[(x,z),(x+pitch,z),(x+pitch/2,z+sign*h)]
                ctr=(x+pitch/2,z+sign*h/3)
                for a,b in zip(tri,tri[1:]+tri[:1]):
                    key=tuple(sorted((tuple(round(q,5) for q in a),tuple(round(q,5) for q in b))))
                    if key not in edges:
                        clipped_line(p,a,b,.025,-.03,.055,"檜")
                        edges.add(key)
                    clipped_line(p,ctr,a,.018,-.017,.047,"白木")
    p.frame("胡桃",.06)


def shippo(p):
    p.frame("黒鉄",.055)
    for i in range(-2,3):
        for j in range(-1,6):
            x=i*.44; z=.12+j*.44
            # Repeat circles on a square lattice; trim each arc against its frame.
            pts=[(x+.31*math.cos(k*TAU/56),z+.31*math.sin(k*TAU/56),.015) for k in range(57)]
            runs=[]; run=[]
            for pt in pts:
                if -.963<=pt[0]<=.963 and .036<=pt[1]<=1.964:
                    run.append(pt)
                elif run:
                    runs.append(run); run=[]
            if run: runs.append(run)
            for path in runs:
                if len(path)>2:
                    closed=len(path)==57
                    p.tube(path[:-1] if closed else path,.014,"真鍮",8,closed)
    p.bevel=0


def twists(p):
    p.frame("古材",.065)
    for i in range(9):
        x=(i-4)*.201
        pts=[]; faces=[]
        for k in range(31):
            t=k/30
            a=(t-.5)*math.pi*1.60 + .23*math.sin(i*.57)
            for w,d in [(-.082,-.018),(.082,-.018),(.082,.018),(-.082,.018)]:
                pts.append((x+w*math.cos(a)-d*math.sin(a),.055+t*1.89,w*math.sin(a)+d*math.cos(a)))
            if k:
                for j in range(4):
                    l=(j+1)%4
                    faces.append((4*(k-1)+j,4*(k-1)+l,4*k+l,4*k+j))
        faces.extend(((3,2,1,0),(120,121,122,123)))
        # Cross-sections sweep in +z, which is the second profile coordinate.
        p.add(pts,[tuple(reversed(f)) for f in faces],"檜" if i%3 else "胡桃")


def shoji(p):
    p.frame("胡桃",.065,-.065,.08)
    p.box(-.94,.39,.94,1.94,-.045,-.039,"和紙")
    for i in range(7):
        x=-.935+i*.268
        p.box(x,.06,x+.265,.43,-.04,.026,"檜" if i%3 else "白木")
    for x in (-.52,-.10,.52):
        p.box(x-.016,.415,x+.016,1.94,-.03,.045,"胡桃")
    for z in (.405,.80,1.35,1.63,1.72):
        p.box(-.94,z-.014,.94,z+.014,-.033,.048,"胡桃")


def chevron(p):
    p.box(-1,0,1,2,-.11,-.055,"古材")
    for i in range(4):
        for j in range(-3,13):
            x=-1+i*.5; z=j*.19
            shift=.36*(1 if i%2==0 else -1)
            poly=bounds([(x+.004,z+.006),(x+.496,z+shift+.006),
                         (x+.496,z+shift+.184),(x+.004,z+.184)],-1,1,0,2)
            p.solid(poly,-.052,.012,("檜","白木","胡桃","古材")[(i*3+j*7+j//3)%4])
    p.bevel=.003


def miura(p):
    pts=[]; faces=[]
    for j in range(9):
        for i in range(8):
            x=-1+i*.27+(j%2)*.106
            pts.append((x,j*.244,.01+(i%2)*.143))
    for j in range(8):
        for i in range(7):
            k=j*8+i; faces.append((k,k+1,k+9,k+8))
    p.add(pts,faces,"麻布")
    p.bevel=0


def shingles(p):
    p.box(-1,0,1,2,-.101,-.075,"古材")
    for j in range(8):
        for i in range(-1,6):
            x=-.80+i*.40+(j%2)*.2
            z=.16+j*.25
            outline=[(x-.196,z+.29),(x+.196,z+.29)]
            outline.extend((x+.196*math.cos(k*math.pi/20),z-.146*math.sin(k*math.pi/20)) for k in range(21))
            poly=bounds(outline,-1,1,0,2)
            if poly:
                # Forward-sloping lower edge casts the shadow onto the row below.
                ds=[.042-(v-z)*.19 for _,v in poly]
                p.solid(poly,-.03,ds,("檜","胡桃","白木")[(i*11+j*7+i*j)%3])
    p.bevel=.004


def basket(p):
    count=11; pitch=.165; width=.111
    for direction in (0,1):
        for i in range(count):
            cross=(i-5)*pitch
            pts=[]; faces=[]
            for k in range(89):
                along=-.94+1.88*k/88
                d=.032*math.cos(math.pi*(along/pitch+i))*(1 if direction==0 else -1)
                for w,thick in [(-width/2,-.011),(width/2,-.011),(width/2,.011),(-width/2,.011)]:
                    x,z=(cross+w,1+along) if direction==0 else (along,1+cross+w)
                    pts.append((x,z,d+thick))
                if k:
                    for v in range(4):
                        h=(v+1)%4; faces.append(((k-1)*4+v,(k-1)*4+h,k*4+h,k*4+v))
            faces += [(3,2,1,0),(352,353,354,355)]
            if direction==0: faces=[tuple(reversed(f)) for f in faces]
            p.add(pts,faces,"籐" if direction==0 else "竹")
    p.frame("胡桃",.066,-.06,.055)


def mail(p):
    for j in range(12):
        for i in range(9-(j%2)):
            x=-.86+.215*i+.106*(j%2)
            z=.11+j*.16
            a=(.67 if j%2 else -.67)
            path=[]
            for k in range(42):
                t=k*TAU/42
                path.append((x+.15*math.cos(t),z+.139*math.sin(t)*math.cos(a),.139*math.sin(t)*math.sin(a)))
            p.tube(path,.0155,"錫" if j%4!=1 else "黒鉄",8,True)
    p.bevel=0


def punched(p):
    pitch=.232
    for i in range(8):
        for j in range(8):
            x=(i-3.5)*pitch; z=1+(j-3.5)*pitch
            pts=[]; faces=[]; n=32
            for d,r in ((-.035,None),(.034,None),(-.035,.077),(.034,.077)):
                for k in range(n):
                    a=k*TAU/n; cs,sn=math.cos(a),math.sin(a)
                    s=r if r else pitch*.5/max(abs(cs),abs(sn))
                    pts.append((x+s*cs,z+s*sn,d))
            for k in range(n):
                h=(k+1)%n
                faces.extend(((n+k,n+h,3*n+h,3*n+k),(k,2*n+k,2*n+h,h),(2*n+k,3*n+k,3*n+h,2*n+h)))
            p.add(pts,faces,"緑青")
    p.frame("緑青",.072,-.035,.034)
    p.bevel=0


def expanded(p):
    dz=.15; dx=.225
    for j in range(13):
        for i in range(-1,6):
            x=-.90+i*2*dx+(j%2)*dx; z=.08+j*dz
            for s in (-1,1):
                clipped_line(p,(x,z+.028),(x+s*dx,z+dz-.028),.036,-.025,.020,"黒鉄")
            clipped_line(p,(x,z-.033),(x,z+.033),.054,-.034,.042,"黒鉄")
    p.frame("黒鉄",.048,-.042,.045)


def breezeblock(p):
    pitch=.485
    for k in range(5):
        u=(k-2)*pitch
        p.box(u-.013,1-2*pitch,u+.013,1+2*pitch,-.135,.1,"砂岩")
        p.box(-2*pitch,1+u-.013,2*pitch,1+u+.013,-.135,.1,"砂岩")
    for i in range(4):
        for j in range(4):
            x=(i-1.5)*pitch; z=1+(j-1.5)*pitch
            w=pitch/2
            rot=(i+2*(j%2))%4
            cx=x+(-1 if rot in (0,3) else 1)*w
            cz=z+(-1 if rot in (0,1) else 1)*w
            for radius in (.215,.425):
                a0=rot*math.pi/2
                poly=[(cx+(radius+.022)*math.cos(a0+k*math.pi/48),cz+(radius+.022)*math.sin(a0+k*math.pi/48)) for k in range(25)]
                poly.extend((cx+(radius-.022)*math.cos(a0+k*math.pi/48),cz+(radius-.022)*math.sin(a0+k*math.pi/48)) for k in reversed(range(25)))
                p.solid(poly,-.135,.1,"砂岩")


def louvers(p):
    for x in (-.92,.92):
        p.box(x-.048,0,x+.048,2,-.13,.145,"黒鉄")
    for i in range(9):
        z=.14+i*.213
        profile=[(z+.109,-.132),(z+.105,-.151),(z-.112,.121),(z-.096,.143)]
        pts=[(x,h,d) for x in (-.886,.886) for h,d in profile]
        p.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"白木")
        for x in (-.91,.91):
            p.tube([(x-.032,z,0),(x+.032,z,0)],.043,"真鍮",12)
    p.bevel=.004


def stained(p):
    p.box(-.98,.01,.98,1.99,-.05,-.025,"乳白硝子")
    p.frame("鉛",.059,-.06,.055)
    cx,cz=0,1.04
    radii=[.89,.58,.27]
    for j,r in enumerate(radii):
        pts=[(cx-r,.065),(cx+r,.065),(cx+r,cz)]
        pts.extend((cx+r*math.cos(i*math.pi/48),cz+r*math.sin(i*math.pi/48)) for i in range(1,49))
        d=-.017+j*.009
        p.solid(pts,d-.005,d,("琥珀硝子","浅葱硝子","乳白硝子")[j])
        path=[(-r,.06,.037),(-r,cz,.037)]
        path.extend((r*math.cos(k*math.pi/48),cz+r*math.sin(k*math.pi/48),.037) for k in range(47,-1,-1))
        path.append((r,.06,.037))
        p.tube(path,.020,"鉛")
    for z in (.52,1.04):
        p.box(-.95,z-.015,.95,z+.015,.001,.048,"鉛")
    for a in (math.pi/4,math.pi/2,math.pi*.75):
        p.bar((.275*math.cos(a),cz+.275*math.sin(a)),(.892*math.cos(a),cz+.892*math.sin(a)),.029,.006,.045,"鉛")
    p.bevel=.002


def gabion(p):
    rng=random.Random(903)
    for row in range(6):
        for col in range(5):
            x=-.76+col*.38+rng.uniform(-.035,.035); z=.185+row*.32
            w=rng.uniform(.202,.25); h=rng.uniform(.157,.20)
            poly=[(x+w*math.cos(a*TAU/7+.16*row)*rng.uniform(.81,1.06),z+h*math.sin(a*TAU/7+.16*row)*rng.uniform(.84,1.06)) for a in range(7)]
            mat=rng.choice(("灰石","石灰岩","粘板岩","石英"))
            d=rng.uniform(.024,.095)
            pts=[(u,v,-.15) for u,v in poly]+[(x+(u-x)*.86,z+(v-z)*.86,d+rng.uniform(-.03,.01)) for u,v in poly]+[(x-.028,z+.041,d+.041)]
            faces=[tuple(reversed(range(7)))]
            for k in range(7):
                h1=(k+1)%7
                faces.extend(((k,h1,h1+7,k+7),(k+7,h1+7,14)))
            p.add(pts,faces,mat)
    for i in range(9):
        x=-.98+i*.245
        p.tube([(x,.015,.15),(x,1.98,.15)],.012,"黒鉄")
        p.tube([(x,.015,-.18),(x,1.98,-.18)],.010,"黒鉄")
    for j in range(11):
        z=.012+j*.196
        p.tube([(-.989,z,.15),(.989,z,.15),(.989,z,-.18),(-.989,z,-.18)],.011,"黒鉄",8,True)
    p.bevel=.003


def fan(p):
    cx,cz=0,.175
    lo,hi=.15,math.pi-.15
    pts=[]; faces=[]
    for k in range(31):
        a=lo+(hi-lo)*k/30
        for r,d in ((.17,0),(.32,.03 if k%2 else 0),(1.02,.13 if k%2 else 0)):
            pts.append((cx+1.02*r*math.cos(a),cz+1.53*r*math.sin(a),d))
        if k:
            for q in (0,1):
                i=(k-1)*3+q; faces.append((i,i+1,i+4,i+3))
    p.add(pts,faces,"和紙")
    for k in range(0,31,2):
        a=lo+(hi-lo)*k/30
        p.bar((cx,cz),(cx+.99*math.cos(a),cz+1.49*math.sin(a)),.018,-.016,.016,"竹")
    p.box(-.13,0,.13,.20,-.08,.05,"胡桃")
    ring=[(.07*math.cos(k*TAU/28),cz+.07*math.sin(k*TAU/28)) for k in range(28)]
    p.solid(ring,.015,.06,"真鍮")
    p.bevel=.003


def honeycomb(p):
    r=.257
    for i in range(5):
        for j in range(4):
            x=(i-2)*1.5*r
            z=.24+j*math.sqrt(3)*r+(i%2)*math.sqrt(3)*r*.5
            poly=[(x+(r-.013)*math.cos(k*TAU/6),z+(r-.013)*math.sin(k*TAU/6)) for k in range(6)]
            d=.005+.15*((i*i+3*j+j*i)%5)/4
            p.solid(poly,-.13,-.11,("胡桃","古材")[(i+j)%2])
            for a,b in zip(poly,poly[1:]+poly[:1]):
                p.bar(a,b,.019,-.11,d,"砂岩" if (i+j)%3 else "炻器")


def membrane(p):
    n=23; pts=[]; faces=[]
    def coord(u,v):
        return (u*(.82+.15*v*v),1+v*(.80+.15*u*u),.31*u*v+.075*(1-u*u)*(1-v*v))
    for j in range(n):
        for i in range(n):
            pts.append(coord(2*i/(n-1)-1,2*j/(n-1)-1))
            if i and j:
                k=j*n+i
                faces.append((k-n-1,k-n,k,k-1))
    p.add(pts,faces,"麻布")
    for s in (-1,1):
        p.tube([coord(s,2*k/(n-1)-1) for k in range(n)],.019,"金茶糸")
        p.tube([coord(2*k/(n-1)-1,s) for k in range(n)],.019,"金茶糸")
        for t in (-1,1):
            x,z,d=coord(s,t)
            p.tube([(x,z,d),(s*1.01,1+t, d-.03)],.024,"黒鉄")
    p.bevel=0


def cushion(p):
    n=65; pts=[]; faces=[]; pitch=.62
    for j in range(n):
        for i in range(n):
            x=-1+2*i/(n-1); z=2*j/(n-1)
            a=abs(math.sin(math.pi*(x+z)/pitch))
            b=abs(math.sin(math.pi*(x-z)/pitch))
            d=.007+.105*(a*b)**.55
            pts.append((x,z,d))
            if i and j:
                k=j*n+i; faces.append((k-n-1,k-n,k,k-1))
    p.add(pts,faces,"深緑布")
    for j in range(1,7):
        z=j*pitch/2
        for i in range(-3,4):
            if (i+j)%2:continue
            x=i*pitch/2
            poly=[(x+.037*math.cos(k*TAU/16),z+.037*math.sin(k*TAU/16)) for k in range(16)]
            p.solid(poly,.008,.038,"真鍮")
    p.tube([(-1,.01,.029),(1,.01,.029),(1,1.99,.029),(-1,1.99,.029)],.016,"金茶糸",8,True)
    p.box(-1,0,1,2,-.11,-.001,"深緑布")
    p.bevel=0


def corrugated(p):
    count=112
    pts=[]; faces=[]
    for i in range(count+1):
        x=-1+2*i/count; d=.055*math.cos(7*math.pi*(x+1))
        pts.extend(((x,0,d),(x,2,d),(x,0,d-.014),(x,2,d-.014)))
        if i:
            k=4*i
            faces.extend(((k-4,k,k+1,k-3),(k-2,k-1,k+3,k+2),
                          (k-4,k-2,k+2,k),(k-3,k+1,k+3,k-1)))
    faces.extend(((0,1,3,2),(count*4,count*4+2,count*4+3,count*4+1)))
    p.add(pts,faces,"錫")
    for z in (.26,1.00,1.74):
        for i in range(1,7,2):
            x=-1+2*i/7
            for r,b,f,m,sides in ((.049,.051,.068,"黒鉄",20),(.031,.068,.093,"真鍮",6)):
                poly=[(x+r*math.cos(k*TAU/sides),z+r*math.sin(k*TAU/sides)) for k in range(sides)]
                p.solid(poly,b,f,m)
    p.bevel=.0025


def contour(p):
    p.box(-1,0,1,2,-.10,-.041,"古材")
    for i in range(9):
        r=1-i*.092; cx=-.13+i*.014; cz=1.13+i*.016
        poly=[]
        for k in range(72):
            a=k*TAU/72
            w=r*(.81+.103*math.sin(3*a+.4)+.075*math.sin(5*a+i*.125))
            poly.append((cx+w*math.cos(a),cz+w*math.sin(a)))
        d=-.04+i*.039
        p.solid(poly,d,d+.039,("檜","白木")[(i//2)%2])
    p.bevel=.003


def tatami(p):
    rects=[(-1,0,0,.5),(-1,.5,-.5,1.5),(-1,1.5,0,2),(-.5,.5,.5,1.5),
           (0,1.5,1,2),(.5,.5,1,1.5),(0,0,1,.5)]
    # One square and six half-width mats form a pinwheel assembly.
    for i,(x,z,u,v) in enumerate(rects):
        m="若草" if i%3==0 else "藺草"
        p.box(x+.004,z+.004,u-.004,v-.004,-.06,.012,m)
        along=u-x>=v-z
        total=(u-x) if along else (v-z)
        num=round(total/.024)
        for k in range(1,num):
            t=k/num
            if along:
                p.box(x+(u-x)*t-.002,z+.03,x+(u-x)*t+.002,v-.03,.012,.015,"若草" if m=="藺草" else "藺草")
            else:
                p.box(x+.03,z+(v-z)*t-.002,u-.03,z+(v-z)*t+.002,.012,.015,"若草" if m=="藺草" else "藺草")
        for d in (0,1):
            if along:
                q=z+(v-z-.031)*d
                p.box(x+.002,q,u-.002,q+.031,.011,.025,"濃藍")
            else:
                q=x+(u-x-.031)*d
                p.box(q,z+.002,q+.031,v-.002,.011,.025,"濃藍")
    p.bevel=.0015


def rubble(p):
    p.box(-1,0,1,2,-.13,-.05,"目地")
    rng=random.Random(9824)
    seeds=[(-.9+i*.36+rng.uniform(-.105,.105),.10+j*.265+rng.uniform(-.085,.085))
           for j in range(8) for i in range(6)]
    for x,z in seeds:
        poly=[(-1,0),(1,0),(1,2),(-1,2)]
        for u,v in seeds:
            if (x,z)==(u,v) or not poly:continue
            nx,ny=u-x,v-z; mx,my=(u+x)*.5,(v+z)*.5
            result=[]; a=poly[-1]
            for b in poly:
                va=(a[0]-mx)*nx+(a[1]-my)*ny
                vb=(b[0]-mx)*nx+(b[1]-my)*ny
                if (va<0)!=(vb<0):
                    t=va/(va-vb)
                    result.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
                if vb<=0:result.append(b)
                a=b
            poly=result
        if not poly:continue
        ox=sum(q[0] for q in poly)/len(poly); oz=sum(q[1] for q in poly)/len(poly)
        poly=[(ox+.947*(u-ox),oz+.947*(v-oz)) for u,v in poly]
        slope=rng.uniform(-.18,.18); depth=rng.uniform(.004,.055)
        p.solid(poly,-.048,[depth+slope*(u-ox) for u,v in poly],rng.choice(("灰石","石灰岩","石英","粘板岩")))
    p.bevel=.009


def ceramic(p):
    p.box(-1,0,1,2,-.095,-.05,"目地")
    for j in range(5):
        for i in range(5):
            x=(i-2)*.4; z=(j+.5)*.4
            outline=[(x-.193,z-.193),(x+.193,z-.193),(x+.193,z+.193),(x-.193,z+.193)]
            p.solid(outline,-.05,-.004,"炻器")
            a=(i+j)*math.pi/2
            pt=(x+.082*math.cos(a),z+.082*math.sin(a),.101+.061*((i+2*j)%3))
            verts=[(u,v,-.004) for u,v in outline]+[pt]
            p.add(verts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],("青磁","乳白釉","深青釉")[(i//2+j//2)%3])
    p.bevel=.003


def railing(p):
    for x in (-.945,.945):
        p.box(x-.043,0,x+.043,1.65,-.055,.055,"黒鉄")
        p.box(x-.072,.016,x+.072,.075,-.085,.085,"黒鉄")
    p.box(-1,.165,1,.212,-.033,.033,"黒鉄")
    p.box(-1,1.44,1,1.495,-.044,.044,"黒鉄")
    p.box(-1,1.535,1,1.60,-.077,.077,"胡桃")
    for i in range(5):
        x=(i-2)*.363
        p.bar((x,.19),(x,1.47),.024,-.02,.018,"黒鉄")
        # Mirrored open scrolls attach at the centre of each upright.
        for s in (-1,1):
            path=[]
            for k in range(65):
                t=k/64; a=-math.pi/2+t*TAU*1.30
                r=(.190*(1-t)+.014*t)
                path.append((x+s*(.012+r*math.cos(a)),.84+s*(.32+1.47*r*math.sin(a)),.035))
            p.tube(path,.015,"黒鉄",8)
        rivet=[(x+.049*math.cos(k*TAU/14),.84+.049*math.sin(k*TAU/14)) for k in range(14)]
        p.solid(rivet,.02,.056,"真鍮")
    p.bevel=.003


BUILDERS=[kumiko,shippo,twists,shoji,chevron,miura,shingles,basket,mail,punched,
          expanded,breezeblock,louvers,stained,gabion,fan,honeycomb,membrane,cushion,
          corrugated,contour,tatami,rubble,ceramic,railing]


def build(n):
    if n not in range(76,101):
        raise ValueError(f"Expected panel ID 76–100, got {n}")
    p=Panel(n)
    BUILDERS[n-76](p)
    return p.object(f"{n:03d} ｜ {SPECS[n-76][0]}")
