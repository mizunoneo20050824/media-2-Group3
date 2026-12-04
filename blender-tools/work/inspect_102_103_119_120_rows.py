import bpy
import bisect

TREAD_Z=[1.4500,1.7978,2.1456,2.4795,2.8273,3.1751,3.5229,3.8707,
         4.2046,4.5524,4.9002,5.2480,5.5958,5.9297,6.2775,6.6253,
         6.9731,7.3209,7.6547,8.0025,8.3503,8.6981,9.0459,9.3798]
for block,first in [('103',3),('119',1),('120',1),('102',9)]:
    obj=bpy.data.objects.get(f'Seats_Tier1_{block}')
    if obj is None:
        print('BLOCK',block,'MISSING'); continue
    rows={r:0 for r in range(first,25)}
    for vertex in obj.data.vertices:
        z=(obj.matrix_world@vertex.co).z
        insertion=bisect.bisect_left(TREAD_Z,z)
        candidates=[i for i in (insertion-1,insertion) if 0<=i<len(TREAD_Z)]
        if candidates:
            idx=min(candidates,key=lambda i:abs(z-TREAD_Z[i]))
            row=idx+1
            if row in rows and abs(z-TREAD_Z[idx])<=0.012:
                rows[row]+=1
    print('BLOCK',block,'verts',len(obj.data.vertices),'rows',[(r,rows[r]) for r in rows])
