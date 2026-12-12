from studio import *

def make(i,a,b):
    if i==67:
        rod('Axle',(0,0,0),(0,0,1.12),.055,4)
        pivot=empty('Pinwheel axle',(0,-.05,1.11))
        for j in range(a):
            ang=tau*j/a
            pts=[(0,0),(.94,0),(.74,.46),(.22,.46)]
            o=plate('Folded vane',[(x*cos(ang)-z*sin(ang),1.11+x*sin(ang)+z*cos(ang)) for x,z in pts],[2,4,3,1][j%4],-.10,.04)
            link_shape(o,pivot)
        disk('Pin',(0,-.17,1.11),.10,.11,0)
        keys(pivot,'rotation_euler',1,[(1,0),(49,b*tau)])
    elif i==68:
        for k in range(a):
            x=-1.05+k*2.1/max(a-1,1)
            pivot=empty('Tile hinge',(x,0,.05))
            tile=cube('Domino',(x,0,.52),(.13,.43,.94),[3,4,2][k%3]);link_shape(tile,pivot)
            for z in [.34,.66]: link_shape(ball('Pip',(x,-.22,z),(.045,.02,.045),1),pivot)
            keys(pivot,'rotation_euler',1,[(1,0),(4+k*b,0),(12+k*b,1.12),(49,1.12)])
    elif i==69:
        rod('Support',(-1.12,0,0),(-1.12,0,1.88),.055,0);rod('Beam',(-1.12,0,1.87),(1.12,0,1.87),.055,0)
        for j in range(a):
            x=-.86+1.72*j/max(1,a-1); length=.66+j*.13
            p=empty('Pendulum pivot',(x,0,1.83))
            for o in [rod('Cord',(x,0,1.83),(x,0,1.83-length),.012,0),ball('Bob',(x,0,1.83-length),(.15,.15,.15),[2,4,3][j%3])]:link_shape(o,p)
            keys(p,'rotation_euler',1,[(f,b*sin((f-1)*tau/48+j*.8)) for f in range(1,50,4)])
    elif i==70:
        pivot=empty('Shutter hub',(0,0,1.04))
        ring('Housing',(0,0,1.04),1.06,.11,0,'Y')
        for j in range(a):
            u=j*tau/a
            x,z=cos(u),sin(u)
            p=empty('Leaf pivot',(x*.85,0,1.04+z*.85))
            pts=[(.85,0),(.8,.36),(.15,.56),(-.12,.26),(.22,-.03)]
            o=plate('Aperture leaf',[(xx*x-zz*z,1.04+xx*z+zz*x) for xx,zz in pts],[3,7,5][j%3],j*.018,.022)
            link_shape(o,p);keys(p,'rotation_euler',1,[(1,-.2),(25,b),(49,-.2)])
    elif i==71:
        for s in (-1,1):
            rod('Frame',(s*1.25,0,0),(s*1.25,0,2.05),.055,0)
        rod('Lintel',(-1.35,0,2.04),(1.35,0,2.04),.055,4)
        for j in range(a):
            x=-1.12+2.24*(j+.5)/a
            o=cube('Blind slat',(x,0,1.02),(2.24/a-.025,.055,1.82),[3,1,5][j%3])
            keys(o,'rotation_euler',2,[(1,0),(6+j*2,0),(25+j*2,b),(49,0)])
    elif i==72:
        rod('Stand',(0,0,0),(0,0,1.12),.09,0)
        pivot=empty('Seesaw fulcrum',(0,0,1.0))
        beam=cube('Beam',(0,0,1),(2.52,.27,.10),4);link_shape(beam,pivot)
        for s in (-1,1):
            link_shape(cube('Pan',(s*1.03,0,1.12),(.50,.55,.11),3),pivot)
            for k in range(a if s==1 else 1):link_shape(cube('Weight',(s*1.03,0,1.24+k*.13),(.34,.34,.12),2),pivot)
        keys(pivot,'rotation_euler',1,[(1,-b),(15,b),(27,-b*.45),(37,b*.20),(49,0)])
    elif i==73:
        # A faceted curtain parts along its centre seam.
        rod('Rail',(-1.37,0,1.95),(1.37,0,1.95),.055,4)
        for s in (-1,1):
            for j in range(a):
                x=s*(j+.5)*1.23/a
                o=cube('Curtain pleat',(x,.06*(j%2),1.03),(1.30/a,.12,1.74-.045*(j%2)),2 if j%2 else 6)
                keys(o,'location',0,[(1,x),(25,s*(b+j*.045)),(49,x)])
    elif i==74:
        lathe('Turntable',(0,0,0),[(.96,0),(1,.11),(.91,.17)],3)
        pivot=empty('Carousel shaft',(0,0,.16))
        rod('Pole',(0,0,.12),(0,0,1.58),.07,4)
        lathe('Canopy',(0,0,1.60),[(1.13,0),(1.14,.1),(.14,.47)],2,a*2)
        for j in range(a):
            x,y=.76*cos(j*tau/a),.76*sin(j*tau/a)
            for o in [rod('Brass pole',(x,y,.22),(x,y,1.62),.024,4),ball('Seat',(x,y,.69),(.20,.12,.09),1)]:link_shape(o,pivot)
        keys(pivot,'rotation_euler',2,[(1,0),(49,b*tau)])
    elif i==75:
        plate('Metronome case',[(-.63,0),(.63,0),(.26,1.68),(-.26,1.68)],4,depth=.62)
        plate('Dial',[(-.4,.35),(.4,.35),(.16,1.48),(-.16,1.48)],0,-.34)
        p=empty('Pendulum hinge',(0,-.44,.33))
        for o in [rod('Arm',(0,-.43,.33),(0,-.43,1.49),.034,1),cube('Sliding weight',(0,-.43,b),(.21,.10,.17),2)]:link_shape(o,p)
        keys(p,'rotation_euler',1,[(f,radians(a)*cos((f-1)*tau/24)) for f in range(1,50,4)])
    elif i==76:
        cube('Conveyor',(0,0,.4),(2.84,.75,.30),7,bevel=.11)
        for k in range(a):
            x=-1.2+2.4*k/max(1,a-1);disk('Roller',(x,-.38,.41),.12,.06,4)
        for j in range(2):
            o=cube('Parcel',(0,0,.78),(.5,.5,.47),2 if j else 1)
            tape=cube('Parcel tape',(0,0,1.025),(.10,.49,.02),0);link_shape(tape,o)
            keys(o,'location',0,[(1,-1.02+j*.64),(49,-1.02+j*.64+b)])
    elif i==77:
        disk('Clock surround',(0,0,1.09),1.03,.24,0);disk('Face',(0,-.15,1.09),.92,.09,1)
        for j in range(a):
            u=tau*j/a;zig('Tick',[(.77*sin(u),1.09+.77*cos(u)),(.86*sin(u),1.09+.86*cos(u))],0,-.24,.025)
        for length,col,speed in [(.48,0,1/12),(.75,2,1)]:
            p=empty('Hand arbor',(0,-.28,1.09));link_shape(rod('Clock hand',(0,-.28,1.09),(0,-.28,1.09+length),.042,col),p)
            keys(p,'rotation_euler',1,[(1,0),(49,b*tau*speed)])
    elif i==78:
        ring('Signal head',(0,0,1.37),.68,.09,0,'Y');rod('Pole',(0,0,0),(0,0,.76),.08,7)
        for j in range(a):
            u=j*tau/a
            o=disk('Signal lamp',(.48*cos(u),-.04,1.37+.48*sin(u)),.105,.12,4)
            lit=[(f,.35+.65*(.5+.5*cos((f-1)*tau/48*b-u))) for f in range(1,50,4)]
            for axis in (0,1):keys(o,'scale',axis,lit)
    elif i==79:
        cube('Book cover',(0,0,.20),(2.23,1.47,.12),3)
        for j in range(a):
            p=empty('Page spine',(0,0,.27+j*.009));o=cube('Page',(.50,0,.27+j*.009),(1,1.29,.025),1 if j%2 else 4);link_shape(o,p)
            keys(p,'rotation_euler',1,[(1,0),(3+j*2,0),(22+j*2,-b),(49,-b)])
        rod('Binding',(0,-.69,.26),(0,.69,.26),.04,0)
    elif i==80:
        cube('Spring foot',(0,0,.09),(.92,.92,.18),3)
        pts=[]
        for k in range(a*32+1):
            ang=k*tau/32;pts.append((.34*cos(ang),.34*sin(ang),1.48*k/(a*32)))
        spring=tube('Coil',pts,.055,0);spring.location.z=.16
        cap=lathe('Plunger',(0,0,1.64),[(.51,0),(.54,.09),(.49,.15)],2)
        states=[(1,1),(16,b),(25,1.13),(35,.92),(49,1)]
        keys(spring,'scale',2,states);keys(cap,'location',2,[(f,.16+1.48*v) for f,v in states])
    elif i==81:
        disk('Reel cheek',(0,0,1),.91,.16,3)
        p=empty('Spool axle',(0,-.13,1))
        for j in range(a):
            u=j*tau/a;link_shape(disk('Spool window',(.60*cos(u),-.17,1+.60*sin(u)),.145,.03,0),p)
        disk('Axle',(0,-.22,1),.13,.12,4)
        zig('Film tail',[(.34,.19),(.75,.06),(1.18,.09),(1.36,.31)],0,-.08,.045)
        keys(p,'rotation_euler',1,[(1,0),(49,b*tau)])
    elif i==82:
        for j in range(a):
            x=-1.1+2.2*j/max(1,a-1)
            o=ball('Bouncing bead',(x,0,0),(.14,.14,.15),[2,3,4][j%3])
            keys(o,'location',2,[(f,.18+b*abs(sin((f-1)*pi/24+j*.59))) for f in range(1,50,3)])
            disk('Beat marker',(x,-.04,.085),.07,.11,0)
        cube('Track',(0,.02,.012),(2.64,.3,.024),5)

