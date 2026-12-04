import bpy
from mathutils import Vector

for block in ('138','124'):
    obj=bpy.data.objects[f'Seats_Tier1_{block}']
    z=[(obj.matrix_world @ v.co).z for v in obj.data.vertices]
    base=min(z)
    print('BLOCK',block,'min',base)
    for rise in (0.265,0.337,0.345):
        print('rise',rise,[(i+1, round(base+i*rise,3), sum(abs(v-(base+i*rise))<0.006 for v in z)) for i in range(14)])
