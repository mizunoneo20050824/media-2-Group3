import bpy
from collections import Counter

TREAD_Z=[1.4500,1.7978,2.1456,2.4795,2.8273,3.1751,3.5229,3.8707,
         4.2046,4.5524,4.9002,5.2480,5.5958,5.9297,6.2775,6.6253,
         6.9731,7.3209,7.6547,8.0025,8.3503,8.6981,9.0459,9.3798]
for block in ('105','106','107','109','110','111','112','113'):
    obj=bpy.data.objects.get(f'Seats_Tier1_{block}')
    if obj is None:
        print('BLOCK',block,'MISSING'); continue
    pts=[obj.matrix_world@v.co for v in obj.data.vertices]
    counts=[]
    for row in range(3,25):
        z=TREAD_Z[row-1]
        counts.append(sum(1 for p in pts if abs(p.z-z)<=0.012))
    print('BLOCK',block,'verts',len(pts),'faces',len(obj.data.polygons),'named rows 3-24 support counts',counts)
