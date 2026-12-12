"""Native photographic supports scaled for the fabrication process of each material."""
import math

import bpy

from mathutils import Vector


def folded_cloth(mat):
    nx, ny = 96, 58
    verts, faces = [], []
    for j in range(ny+1):
        v = j/ny*2-1
        for i in range(nx+1):
            u = i/nx*2-1
            a = u + .11*v + .045*math.sin(2.5*v)
            crease = (.46*math.exp(-((a+.32)/.22)**2)
                      + .23*math.exp(-((a-.23)/.14)**2))
            z = .03 + crease*(.9+.13*math.cos(1.7*v)) + .038*(math.sin(4*u+1.8*v)+1)
            x = 1.22*u + .035*math.cos(2*v+u)
            y = .82*v - .07*math.sin(2.8*u+.7*v)
            verts.append((x,y,z))
            if i and j:
                q = j*(nx+1)+i
                faces.append((q-nx-2,q-nx-1,q,q-1))
    mesh=bpy.data.meshes.new("布の起伏")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new("撮影見本・折った布",mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth=True
    hem=obj.modifiers.new("布の厚み","SOLIDIFY")
    hem.thickness=.012
    return [obj]


def slab(name, pos, dim, turn, mat, bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    obj=bpy.context.object
    obj.name=name
    for v in obj.data.vertices:
        v.co=Vector(tuple(e*d for e,d in zip(v.co,dim)))
    obj.rotation_euler.z=turn
    obj.data.materials.append(mat)
    mod=obj.modifiers.new("縁の仕上げ","BEVEL")
    mod.width=bevel
    mod.segments=4
    obj.modifiers.new("面の法線","WEIGHTED_NORMAL")
    return obj


def samples(number, mat, lathe, vessel, pigment):
    if number in (1,2,3):
        return folded_cloth(mat)
    if number in (4,5,6,17,18,19,20):
        if number==5:
            return [lathe("撮影見本・木口",[(.76,0),(.795,.024),(.795,.48),(.77,.50)],
                          mat,(-.24,.10,.0)),
                    lathe("撮影見本・輪切り",[(.47,0),(.49,.016),(.49,.11),(.475,.126)],
                          mat,(.57,-.50,.0))]
        return [slab("撮影見本・小口",(0,.09,.15),(1.74,.88,.30),.11,mat),
                slab("撮影見本・上面",(-.13,.17,.405),(1.42,.76,.21),-.19,mat)]
    if number in (11,):
        return [vessel(mat)]
    if number in (12,13,16):
        return [lathe("撮影見本・カップリング",[(.43,0),(.48,.03),(.48,.16),(.41,.19),
                      (.41,.32),(.46,.35),(.46,.51),(.41,.56),(.19,.56),(.16,.53),
                      (.16,.04),(.19,.0)],mat,(-.30,.13,.0),hollow=True),
                lathe("撮影見本・座金",[(.36,0),(.38,.015),(.38,.07),(.36,.085),
                      (.17,.085),(.15,.068),(.15,.015),(.17,0)],mat,(.47,-.32,.002),hollow=True)]
    if number==24:
        return [slab("撮影見本・溶接板",(0,.07,.50),(1.55,.12,1.0),.12,mat,.028),
                slab("撮影見本・底板",(0,-.08,.045),(1.7,.55,.09),.12,mat,.024)]
    if number in (14,15,22,23,25):
        thick=.038 if number in (22,23) else .09
        first=slab("撮影見本・試験片",(0,.10,thick*.5),(1.72,1.03,thick),.13,mat,thick*.22)
        second=slab("撮影見本・断面",(-.15,.28,thick*1.5),(1.43,.79,thick),-.18,mat,thick*.22)
        return [first,second]
    if number==21:
        wick=pigment("撮影用・芯",(.045,.035,.025))
        result=[]
        for x,y,rad,tall in [(-.29,.15,.38,1.1),(.34,-.2,.30,.58)]:
            result.append(lathe("撮影見本・蝋",[(rad*.96,0),(rad,.025),(rad,tall-.025),
                (rad*.97,tall),(rad*.74,tall-.016),(rad*.35,tall-.055),(.025,tall-.06)],mat,(x,y,0)))
            result.append(lathe("撮影用・芯",[(.018,0),(.014,.12)],wick,(x,y,tall-.075),12))
        return result
    return []
