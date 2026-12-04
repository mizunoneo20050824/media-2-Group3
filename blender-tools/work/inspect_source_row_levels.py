import bpy
from collections import Counter

for block in ('135','136','137','138','139','127','126','124','123'):
    obj=bpy.data.objects[f'Seats_Tier1_{block}']
    zvals=[(obj.matrix_world @ v.co).z for v in obj.data.vertices]
    zmin=min(zvals)
    bins=Counter(round(z,2) for z in zvals if z < zmin + 5.0)
    peaks=sorted(((z,n) for z,n in bins.items() if n>=12), key=lambda x:x[0])
    print('BLOCK',block,'peaks',peaks[:80])
