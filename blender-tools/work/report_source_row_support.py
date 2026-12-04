import bpy

for block in ('138','124'):
    obj=bpy.data.objects[f'Seats_Tier1_{block}']
    z=[(obj.matrix_world @ v.co).z for v in obj.data.vertices]
    base=min(z)
    print('BLOCK',block,'base',round(base,4),'max',round(max(z),4))
    for rise in (.265,.31,.33,.337,.34,.345):
        counts=[]
        for row in range(14):
            level=base+row*rise
            counts.append(sum(abs(v-level)<=.02 for v in z))
        print('RISE',rise,'COUNTS',counts)
