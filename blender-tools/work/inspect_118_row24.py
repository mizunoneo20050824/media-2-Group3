import bpy,re
from mathutils import Vector
from mathutils.bvhtree import BVHTree

rows={}
for row in (22,23,24):
    vals=[]
    for obj in bpy.context.scene.objects:
        m=re.fullmatch(rf'118-{row}-(\d+)',obj.name)
        if m: vals.append((int(m.group(1)),obj))
    rows[row]=sorted(vals)
    pts=[o.matrix_world.translation.copy() for _,o in rows[row]]
    center=sum(pts,Vector())/len(pts)
    gaps=[(b[1].matrix_world.translation-a[1].matrix_world.translation).length for a,b in zip(rows[row],rows[row][1:])]
    print('ROW',row,'n',len(pts),'center',tuple(round(v,3) for v in center),'axis',tuple(round(v,3) for v in (pts[-1]-pts[0]).normalized()),'gaps',round(min(gaps),4),round(max(gaps),4),'gap_avg',round(sum(gaps)/len(gaps),4))
    for n,o in rows[row]:
        bottom=min((o.matrix_world@v.co).z for v in o.data.vertices)
        print(o.name,tuple(round(v,3) for v in o.matrix_world.translation),'bottom',round(bottom,4))
