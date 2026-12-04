import bpy
from collections import Counter
from mathutils import Vector

levels=[1.4500,1.7978,2.1456,2.4795,2.8273,3.1751,3.5229,3.8707,
        4.2046,4.5524,4.9002,5.2480,5.5958,5.9297,6.2775,6.6253,
        6.9731,7.3209,7.6547,8.0025,8.3503,8.6981,9.0459,9.3798]
for block in ('117','118','121','122','140','141','142','143','144','145','116','146','101','115'):
    obj=bpy.data.objects[f'Seats_Tier1_{block}']; pts=[obj.matrix_world@v.co for v in obj.data.vertices]
    start=19 if block in ('101','115') else 1
    rows=[]
    for row in range(start,25):
        z=levels[row-1]
        support=[p for p in pts if abs(p.z-z)<0.012]
        if support:
            c=sum(support,Vector())/len(support)
            rows.append((row,len(support),round(c.x,3),round(c.y,3),round((c.x*c.x+c.y*c.y)**0.5,3)))
        else:
            rows.append((row,0,None,None,None))
    print(block,rows)
