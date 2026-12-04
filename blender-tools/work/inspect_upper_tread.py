import bpy
from collections import defaultdict

shell = bpy.data.objects['Stand_Tier1_Shell']
zs = sorted(set(round((shell.matrix_world @ v.co).z, 4) for v in shell.data.vertices))
print('SHELL TOP Z LEVELS', zs[-30:])
for block in ('135', '136'):
    bottoms = defaultdict(int)
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and obj.name.startswith(block + '-24-'):
            bottoms[round(obj.matrix_world.translation.z - obj.dimensions.z / 2, 4)] += 1
    print(block, 'row24 bottoms', sorted(bottoms.items()))
