from studio import *

def make(i,a,b):
    if i==51:
        lathe('Stoneware',(0,0,0),[(.45,0),(.54,.14),(1.18,.64),(1.32,1.12),(1.21,1.12),(.94,.65),(.44,.28)],3)
        ring('Lip',(0,0,1.12),1.27,.042,0)
        for k in range(a):
            ang=-pi/2+(k-(a-1)/2)*.56
            pts=[]
            for rad,z,shift in [(.55,.15,0),(.905,.42,.04),(1.115,.58,-.06),(1.240,.82,.06),(1.326,1.12,0)]:
                pts.append((rad*cos(ang+shift),rad*sin(ang+shift),z))
            tube('Gold seam',pts,b,4)
    elif i==52:
        pts=[(-1.12,1.83),(-.42,1.44),(0,1.54),(.42,1.44),(1.12,1.83),(.97,.77),(.68,.41),(0,.05),(-.68,.41),(-.97,.77)]
        plate('Fox mask',pts,1,depth=.28)
        for side in (-1,1):
            plate('Inner ear',[(side*.96,1.6),(side*.54,1.39),(side*.89,1.19)],2,-.16)
            zig('Eye',[(side*.21,.88),(side*.55,1.04),(side*.78,.98)],0,-.24,.044)
            for j in range(a): zig('Cheek paint',[(side*(.38+j*.13),.59),(side*(.55+j*.12),.69+b)],2,-.24)
        plate('Nose',[(-.16,.5),(.16,.5),(0,.37)],0,-.24)
    elif i==53:
        cube('Tin',(0,.05,.13),(2.8,1.55,.24),4,bevel=.12)
        cube('Oil',(0,.05,.27),(2.62,1.37,.08),3,bevel=.11)
        for j in range(a):
            y=-.43+j*.87/max(a-1,1)
            ball('Sardine',(-.1,y,.36),(.83,b,.1),1)
            flat('Forked tail',[(.54,y,.39),(1.15,y-.15,.39),(.99,y,.39),(1.15,y+.15,.39)],4)
            ball('Eye',(-.73,y-.025,.42),(.044,.044,.045),0)
            for k in range(4): tube('Herringbone',[(-.36+k*.18,y-.09,.43),(-.23+k*.18,y,.46),(-.36+k*.18,y+.09,.43)],.012,7)
        rod('Rolled lid',(-1.15,-.67,.5),(-1.15,.74,.5),.16,1)
    elif i==54:
        lathe('Enamel pot',(0,0,0),[(.62,0),(.7,.16),(.59,1.18),(.51,1.27)],3)
        lathe('Lid',(0,0,1.25),[(.62,0),(.61,.08),(.32,.21),(.12,.22)],1)
        ball('Knob',(0,0,1.54),(.13,.13,.12),0)
        plate('Pouring spout',[(-.53,.48),(-.94,.67),(-1.22,b),(-1.07,b+.04),(-.55,.91)],3,depth=.32)
        arc('Loop handle',(.54,.77),.53,-pi/2,pi/2,0,width=.072)
        for k in range(a): ring('Enamel band',(0,0,.19+k*.09),.687-k*.006,.02,1)
    elif i==55:
        cube('Stamp foot',(0,0,.22),(1.18,1.18,.42),2,bevel=.06)
        lathe('Turned grip',(0,0,.43),[(.50,0),(.38,.15),(.24,.35),(.20,.66),(.48,.92),(.47,1.14),(.29,1.29)],4)
        for k in range(a): ring('Grip grooves',(0,0,1.39+k*b),.475,.018,0)
        cube('Ink pad',(1.06,-.38,.07),(.74,.68,.13),0)
        cube('Ink surface',(1.06,-.38,.15),(.61,.55,.04),2)
    elif i==56:
        for j in range(a):
            z=j*.43
            cube('Paper window',(0,0,z+.22),(.85,.78,.42),1)
            for x in (-.43,.43):
                for y in (-.4,.4): cube('Frame',(x,y,z+.22),(.065,.065,.44),0)
            lathe('Square eave',(0,0,z+.4),[(b,0),(.56,.18)],3,4).rotation_euler.z=pi/4
        rod('Finial',(0,0,a*.43),(0,0,a*.43+.31),.049,4)
    elif i==57:
        for k in range(a):
            ang=.2+(pi-.4)*k/a
            end=.2+(pi-.4)*(k+1)/a
            pts=[(.18*cos(ang),.18*sin(ang)),(b*cos(ang),b*sin(ang)),((b+.06)*cos((ang+end)/2),(b+.06)*sin((ang+end)/2)),(b*cos(end),b*sin(end)),(.18*cos(end),.18*sin(end))]
            plate('Pleated paper',pts,2 if k%2==0 else 6,.025*(k%2),.024)
            zig('Bamboo rib',[(0,0),(b*cos(ang),b*sin(ang))],4,-.04,.016)
        disk('Pivot',(0,-.05,.12),.1,.13,0)
    elif i==58:
        cube('Match sleeve',(-.43,0,.27),(1.48,1.25,.49),2)
        cube('Printed panel',(-.43,0,.525),(1.27,1.04,.018),1)
        for j in range(3): flat('Mountain mark',[(-1+j*.24,-.25,.54),(-.7+j*.24,.30,.54),(-.39+j*.24,-.25,.54)],3)
        cube('Drawer',(b,0,.12),(1.25,1.15,.18),4)
        for k in range(a):
            y=-.41+.81*k/max(1,a-1)
            rod('Matchstick',(b-.6,y,.27),(b+.46,y,.27),.036,1)
            ball('Match head',(b+.48,y,.27),(.102,.06,.061),2)
    elif i==59:
        ball('Bell body',(0,0,.79),(1.02,.74,.77),4)
        ring('Crown loop',(0,0,1.64),.24,.063,2,'Y')
        arc('Mouth slit',(0,1.3),.73,pi*1.18,pi*1.82,0,-.65,.048)
        for side in (-1,1):
            disk('Mouth hole',(side*.6,-.53,.89),.09,.07,0)
            for j in range(a): zig('Tiger stripe',[(side*(.22+j*.16),1.43),(side*(.13+j*.18),1.1+b)],0,-.53,.042)
    elif i==60:
        cube('Carton',(0,0,.74),(1,1,1.48),1,bevel=.012)
        mesh('Gable',[(-.5,-.5,1.47),(.5,-.5,1.47),(.5,.5,1.47),(-.5,.5,1.47),(-.5,0,1.9),(.5,0,1.9)],[(0,1,5,4),(2,3,4,5),(0,4,3),(1,2,5)],7)
        cube('Folded seam',(0,0,1.94),(1.02,.06,.12),2)
        for j in range(a): cube('Printed rule',(0,-.506,.28+j*.09),(.85,.018,b),7)
        disk('Milk mark',(0,-.52,.98),.23,.025,2)
    elif i==61:
        # Bands of paper follow an asymmetric crest.
        for j in range(a):
            t=j/max(1,a-1); y=-j*.085
            coords=[(-1.38,.12),(-1.38,.40+t*.05),(-.86,.44),(-.42,.62+t*.12),(.04,1.08+t*.17),(.23,1.39+t*.12),(.61,1.61+t*.09),(1.04,1.58),(1.18,1.36),(1.01,1.49),(.77,1.41),(.57,1.17),(.59,.89),(.84,.65),(1.37,.50),(1.37,.12)]
            plate('Wave layer',[(x,z*(1-t*b)) for x,z in coords],[0,7,3,1][j%4],y,.06)
    elif i==62:
        cube('Platform',(-.1,0,.12),(2.35,.95,.22),3,bevel=.11)
        plate('Lever',[(-1.08,.28),(-.83,.27),(.99,b-.14),(1.12,b+.04),(.93,b+.15),(-.97,.54)],7,depth=.36)
        disk('Hinge',(-.9,-.24,.4),.12,.14,4)
        for j in range(a): rod('Punch',(-.12+j*.24,0,.26),(-.12+j*.24,0,.55+j*.04),.066,0)
        cube('Ticket',(.27,-.59,.24),(1.03,.70,.024),1)
    elif i==63:
        plate('Kite sail',[(0,2.18),(1.08,1.41),(.58,.74),(-.58,.74),(-1.08,1.41)],2,depth=.04)
        zig('Spar',[(-1.08,1.41),(0,1.47),(1.08,1.41)],0,-.04,.027)
        zig('Keel',[(0,2.16),(0,.75)],0,-.05,.025)
        for j in range(a):
            x=-.52+1.04*j/max(1,a-1)
            zig('Paper streamer',[(x,.76),(x+.09,.56),(x-.09,.32),(x+b,.06)],1 if j%2 else 4,-.06,.043)
        for s in (-1,1): disk('Eye',(s*.43,-.047,1.49),.12,.06,1);disk('Pupil',(s*.43,-.09,1.49),.064,.03,0)
    elif i==64:
        lathe('Plate',(0,0,0),[(.94,0),(1.35,.12),(1.43,.19),(1.34,.22),(1.07,.12)],3)
        for j in range(a):
            theta=.18+j*(tau-.5)/a; end=theta+(tau-.5)/a-b
            pts=[(0,0,.24)]+[(.95*cos(theta+(end-theta)*k/12),.95*sin(theta+(end-theta)*k/12),.24) for k in range(13)]
            flat('Citrus segment',pts,4)
            tube('Pith',[(x,y,z+.015) for x,y,z in pts],.028,1,True)
    elif i==65:
        for k in range(a):
            rng=random.Random(53+k);pts=[(-1.5,.1)]
            for j in range(11): pts.append((-1.5+.3*j,.45+k*.25+rng.uniform(0,b)+.16*cos(j*1.4+k)))
            pts.append((1.5,.1))
            plate('Mountain cut',pts,[0,3,5,7,1][k%5],k*.25,.06)
        disk('Sun',(.72,1.5,1.97),.32,.08,4)
    elif i==66:
        pts=[(0,.99),(-.46,1.27),(-1.42,1.78),(-1.17,1.19),(-.63,.77),(-.21,.69),(-.60,.12),(0,.36),(.54,.08),(.28,.72),(.71,1.01),(1.32,1.71),(.63,1.42),(.21,1.25),(.24,1.42),(.06,1.49),(-.07,1.37)]
        plate('Swallow patch',pts,7,depth=.14)
        for side in (-1,1):
            for j in range(a):
                x=.39+j*.12
                zig('Wing stitch',[(side*x,.96+j*.09),(side*(x+b),1+j*.09)],1,-.09,.019)
        disk('Bead eye',(.12,-.1,1.39),.031,.04,0)

