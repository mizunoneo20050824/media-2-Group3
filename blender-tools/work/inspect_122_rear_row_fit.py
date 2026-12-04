import bpy,re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
rows={}
for row in (21,22,23,24):
    items=[]
    for obj in bpy.context.scene.objects:
        m=re.fullmatch(rf'122-{row}-(\d+)',obj.name)
        if m: items.append((int(m.group(1)),obj))
    items.sort()
    rows[row]=items
    centers=[obj.matrix_world.translation.copy() for _,obj in items]
    c=sum(centers,Vector())/len(centers)
    axis=(centers[-1]-centers[0]).normalized() if len(centers)>1 else Vector()
    print('ROW',row,'n',len(items),'center',tuple(round(v,4) for v in c),'axis left',tuple(round(v,4) for v in axis),'zrange',min(min((o.matrix_world@v.co).z for v in o.data.vertices) for _,o in items),max(max((o.matrix_world@v.co).z for v in o.data.vertices) for _,o in items))

shell=bpy.data.objects['Stand_Tier1_Shell']
verts=[shell.matrix_world@v.co for v in shell.data.vertices]
faces=[list(p.vertices) for p in shell.data.polygons]
tree=BVHTree.FromPolygons(verts,faces,all_triangles=False)
c22=sum((o.matrix_world.translation.copy() for _,o in rows[22]),Vector())/len(rows[22])
c23=sum((o.matrix_world.translation.copy() for _,o in rows[23]),Vector())/len(rows[23])
d=c23-c22; d.z=0
cnew=c23+d
axis=(rows[23][-1][1].matrix_world.translation-rows[23][0][1].matrix_world.translation).normalized(); axis.z=0;axis.normalize()
print('C22->23',tuple(round(v,4) for v in d),'NEW CENTER',tuple(round(v,4) for v in cnew),'axis',tuple(round(v,4) for v in axis))
for i in range(28):
    lateral=((27/2)-i)*0.45
    p=cnew+axis*lateral
    hit=tree.ray_cast(Vector((p.x,p.y,100)),Vector((0,0,-1)),200)[0]
    print(i+171,tuple(round(v,3) for v in p),round(hit.z,3) if hit else None)
