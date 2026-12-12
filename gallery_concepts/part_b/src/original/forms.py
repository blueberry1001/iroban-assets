from studio import *
import studio

def node_modifier(obj,label,scalar,default,unit='NONE'):
    g=bpy.data.node_groups.new(label,'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    k=g.interface.new_socket(name=scalar,in_out='INPUT',socket_type='NodeSocketFloat')
    k.default_value=default;k.min_value=.001;k.max_value=5;k.subtype=unit
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    obj.modifiers.new(label,'NODES').node_group=g
    a=g.nodes.new('NodeGroupInput');a.location=(-620,180)
    out=g.nodes.new('NodeGroupOutput');out.location=(520,180)
    return g,a,out

def wire(label,paths,r,col):
    d=bpy.data.curves.new(label,'CURVE');d.dimensions='3D'
    for coords,closed in paths:
        s=d.splines.new('POLY');s.points.add(len(coords)-1)
        for point,p in zip(s.points,coords):point.co=(*p,1)
        s.use_cyclic_u=closed
    o=bpy.data.objects.new(label,d);bpy.context.collection.objects.link(o)
    g,a,out=node_modifier(o,'輪郭を丸棒にする','線半径',r,'DISTANCE')
    circle=g.nodes.new('GeometryNodeCurvePrimitiveCircle');circle.location=(-360,-90);circle.inputs['Resolution'].default_value=8
    pipe=g.nodes.new('GeometryNodeCurveToMesh');pipe.location=(-130,160);pipe.inputs['Fill Caps'].default_value=True
    color=g.nodes.new('GeometryNodeSetMaterial');color.location=(180,160);color.inputs['Material'].default_value=studio.palette[col]
    for src,dst in [(a.outputs['線半径'],circle.inputs['Radius']),(a.outputs['Geometry'],pipe.inputs['Curve']),(circle.outputs['Curve'],pipe.inputs['Profile Curve']),(pipe.outputs['Mesh'],color.inputs['Geometry']),(color.outputs[0],out.inputs[0])]:g.links.new(src,dst)
    return o

def scatter(label,items,col,kind='cube'):
    # Point attributes carry each piece's dimensions and Euler rotation.
    o=mesh(label,[p for p,s,r in items],[],col)
    for name,index in [('piece_size',1),('piece_euler',2)]:
        attr=o.data.attributes.new(name,'FLOAT_VECTOR','POINT')
        for v,data in zip(attr.data,items):v.vector=data[index]
    g,a,out=node_modifier(o,'点から部品を組む','部品倍率',1)
    shape=g.nodes.new('GeometryNodeMeshCube' if kind=='cube' else 'GeometryNodeMeshIcoSphere');shape.location=(-620,-80)
    if kind!='cube':shape.inputs['Radius'].default_value=1;shape.inputs['Subdivisions'].default_value=1
    color=g.nodes.new('GeometryNodeSetMaterial');color.location=(-380,-30);color.inputs['Material'].default_value=studio.palette[col]
    attrs=[]
    for j,name in enumerate(['piece_size','piece_euler']):
        att=g.nodes.new('GeometryNodeInputNamedAttribute');att.data_type='FLOAT_VECTOR';att.inputs['Name'].default_value=name;att.location=(-620,-300-j*180);attrs.append(att)
    mult=g.nodes.new('ShaderNodeVectorMath');mult.operation='SCALE';mult.location=(-340,-300)
    ins=g.nodes.new('GeometryNodeInstanceOnPoints');ins.location=(70,170)
    for src,dst in [(shape.outputs[0],color.inputs[0]),(color.outputs[0],ins.inputs['Instance']),(a.outputs['Geometry'],ins.inputs['Points']),(attrs[0].outputs['Attribute'],mult.inputs[0]),(a.outputs['部品倍率'],mult.inputs['Scale']),(mult.outputs[0],ins.inputs['Scale']),(attrs[1].outputs['Attribute'],ins.inputs['Rotation']),(ins.outputs[0],out.inputs[0])]:g.links.new(src,dst)
    return o

def skin(label,vs,fs,m):
    o=mesh(label,vs,fs,m)
    g,a,out=node_modifier(o,'一枚の面に厚みをつける','厚み',.041,'DISTANCE')
    ex=g.nodes.new('GeometryNodeExtrudeMesh');ex.mode='FACES';ex.location=(-230,150);ex.inputs['Individual'].default_value=False
    col=g.nodes.new('GeometryNodeSetMaterial');col.location=(70,140);col.inputs['Material'].default_value=studio.palette[m]
    for src,dst in [(a.outputs['Geometry'],ex.inputs['Mesh']),(a.outputs['厚み'],ex.inputs['Offset Scale']),(ex.outputs['Mesh'],col.inputs[0]),(col.outputs[0],out.inputs[0])]:g.links.new(src,dst)
    return o

def bands(n,m,func,wrap=False):
    vs=[func(i/n,j/m) for i in range(n+1) for j in range(m+1)]
    fs=[(i*(m+1)+j,(i+1)*(m+1)+j,(i+1)*(m+1)+j+1,i*(m+1)+j+1) for i in range(n) for j in range(m)]
    return vs,fs

def make(i,a,b):
    if i==83:
        paths=[]
        for j in range(a):
            ang=j*tau/a
            paths.append(([(r*cos(ang),r*sin(ang),z) for r,z in [(.45,0),(.83,.19),(b,.78),(.87,1.22),(.59,1.42)]],False))
        for r,z in [(.45,0),(.87,1.22),(.59,1.42)]:paths.append(([(r*cos(k*tau/64),r*sin(k*tau/64),z) for k in range(64)],True))
        wire('Fish-trap ribs',paths,.037,4)
    elif i==84:
        paths=[]
        for j in range(a):
            t=j/max(1,a-1)
            coords=[]
            for k in range(100):
                ang=tau*k/100;radius=.23+t*.91+.13*t*cos(3*ang+.63)+.11*t*sin(5*ang)
                coords.append((radius*cos(ang)*(1+b),radius*sin(ang)*.77,(1-t)*.77))
            paths.append((coords,True))
        wire('Relief contour lines',paths,.031,3)
    elif i==85:
        paths=[]
        for j in range(a):
            ang=j*tau/a
            pts=[]
            for k in range(91):
                t=k/90;u=ang+t*tau*b;r=.42+.18*sin(pi*t)
                pts.append((r*cos(u),r*sin(u),t*1.75))
            paths.append((pts,False))
        wire('Braided cable',paths,.062,2)
        for z in [0,1.69]:lathe('Ferrule',(0,0,z),[(.5,0),(.5,.12)],0)
    elif i==86:
        paths=[]
        for j in range(a):
            y=-.72+1.44*j/max(1,a-1)
            pts=[(1.16*cos(k*pi/48),y,b*sin(k*pi/48)) for k in range(49)]
            paths.append((pts,False))
        for side in (-1,1):paths.append(([(side*1.16,-.87,0),(side*1.16,.87,0)],False))
        wire('Tunnel hoops',paths,.047,7)
    elif i==87:
        rng=random.Random(87);paths=[]
        def fork(p,d,L,depth):
            x,y,z=p;q=(x+sin(d)*L,y+rng.uniform(-.12,.12)*L,z+cos(d)*L)
            paths.append(([p,q],False))
            if depth:
                fork(q,d-b,L*.69,depth-1);fork(q,d+b*.86,L*.72,depth-1)
            else:ball('Bud',q,(.048,.048,.068),2)
        fork((0,0,0),0,.67,a);wire('Coral skeleton',paths,.031,1)
    elif i==88:
        paths=[]
        for j in range(a):
            u=j*tau/a
            pts=[(b*cos(u+t*tau/144)*sin(t*pi/72),.73*sin(u+t*tau/144)*sin(t*pi/72),1.78*t/72) for t in range(73)]
            paths.append((pts,False))
        wire('Balloon meridians',paths,.033,4)
        cube('Gondola',(0,0,-.20),(.38,.32,.29),2)
    elif i==89:
        items=[]
        for j in range(a):
            u=(j/(a-1))*b*tau;items.append(((.60*cos(u),.60*sin(u),j*1.58/(a-1)),(1.01,.30,.095),(0,0,u)))
        scatter('Spiral stair treads',items,4);rod('Newel',(0,0,-.06),(0,0,1.76),.09,0)
    elif i==90:
        items=[]
        for j in range(a):
            t=j/(a-1);x=-1.22+2.44*t
            items.append(((x,0,.55),(.18,.88+.45*sin(t*pi),.10),(.18*sin(t*tau),0,b*(t-.5))))
            rod('Bar pin',(x,-.26,.60),(x,-.26,.67),.021,0)
        scatter('Xylophone keys',items,4);cube('Felt rail',(0,0,.42),(2.7,.30,.15),3)
    elif i==91:
        items=[]
        for j in range(a):
            u=tau*j/a;h=.42+b*(.5+.5*cos(3*u+.4))
            items.append(((.62*cos(u),.62*sin(u),h/2),(.30,.28,h),(0,.16,u)))
        scatter('Basalt cluster',items,7);lathe('Rock base',(0,0,0),[(.84,0),(.78,.16)],0,8)
    elif i==92:
        items=[]
        for j in range(a):
            t=(j+.5)/a;u=j*2.399963; r=1.11*sqrt(t)
            items.append(((r*cos(u),r*sin(u),.10+b*(1-t)),(.13,.073,.083),(0,.35,u)))
        scatter('Seed head',items,4,'ico');lathe('Calyx',(0,0,-.10),[(.67,0),(1.03,.14),(.84,.21)],5)
    elif i==93:
        items=[]
        for j in range(a):
            u=pi*j/(a-1);items.append(((1.01*cos(u),0,.31+b*sin(u)),(.25,.58,.36),(0,-u,0)))
        scatter('Arch voussoirs',items,1)
        for x in (-1,1):cube('Pier',(x,0,.16),(.44,.65,.32),7)
    elif i==94:
        items=[]
        for j in range(a):
            t=j/(a-1);u=.12+b*t
            items.append(((.62*sin(u)-.3, .54*t, .64*cos(u)),(.065,.82,1.28),(0,u,0)))
        scatter('Fan of sample cards',items,2);rod('Rivet',(-.30,-.44,.07),(-.30,.79,.07),.075,4)
    elif i==95:
        def shell(u,v):
            phi=pi*u;r=(.86+.19*cos(a*tau*v))*(.34+.70*sin(phi*.82))
            return (r*cos(tau*v),r*sin(tau*v),b*u)
        vs,fs=bands(16,a*5,shell);skin('Fluted cup',vs,[f[::-1] for f in fs],3)
        ring('Foot',(0,0,0),.29,.045,0)
    elif i==96:
        def shell(u,v):
            ang=(u-.5)*b;rad=.22+1.15*v
            return (rad*sin(ang),.12*cos(pi*a*u)*v,rad*cos(ang))
        vs,fs=bands(a*2,6,shell);skin('Scallop shell',vs,fs,1)
    elif i==97:
        def shell(u,v):
            ang=tau*u;w=(v-.5)*b
            return ((.84+w*cos(ang/2))*cos(ang),(.84+w*cos(ang/2))*sin(ang),.64+w*sin(ang/2))
        vs,fs=bands(a,6,shell);skin('Half-twist strip',vs,fs,2)
    elif i==98:
        def shell(u,v):
            x=(u-.5)*2.5;y=(v-.5)*1.5
            return (x,y,.42+b*(x*x*.45-y*y*.9)+.09*cos(u*pi*a))
        vs,fs=bands(a*2,10,shell);skin('Saddle canopy',vs,fs,5)
        for x in [-1.2,1.2]:
            for y in [-.73,.73]:rod('Canopy post',(x,y,-.12),(x,y,.42+b*(x*x*.45-y*y*.9)),.035,0)
    elif i==99:
        def shell(u,v):
            ang=pi*(v-.5);x=-1.21+2.42*u;r=.09+.56*sin(pi*u)**.7
            return (x,r*sin(ang),.52+r*cos(ang)+b*cos(u*tau*a)*cos(ang))
        vs,fs=bands(6*a,16,shell);skin('Ridged seed pod',vs,fs,4)
        tube('Stem',[(1.19,0,.56),(1.33,0,.62),(1.40,0,.84)],.043,0)
    elif i==100:
        def shell(u,v):
            ang=tau*u;r=.29+b*v*(.75+.25*cos(a*ang))
            return (r*cos(ang),r*sin(ang),.16+v*v*(.36+.31*cos(a*ang)))
        vs,fs=bands(a*8,8,shell);skin('Lobed dish',vs,fs,6)
        lathe('Center well',(0,0,.1),[(.30,0),(.30,.08)],4)

