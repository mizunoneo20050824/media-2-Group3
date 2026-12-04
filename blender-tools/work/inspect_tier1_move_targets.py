import bpy, re
from mathutils import Vector

for name in ('Seats_Tier1_135', 'Seats_Tier1_127'):
    obj = bpy.data.objects.get(name)
    if obj is None:
        print('MISSING', name)
    else:
        points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
        center = sum(points, Vector()) / len(points)
        print('TARGET', name, 'center', tuple(round(v, 4) for v in center))

for block in ('132', '133', '134', '130', '129', '128', '131'):
    seats=[]
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and re.fullmatch(rf'{block}-\d+-\d+', obj.name):
            seats.append(obj)
    center = sum((obj.location for obj in seats), Vector()) / len(seats) if seats else Vector()
    print('BLOCK', block, 'count', len(seats), 'center', tuple(round(v, 4) for v in center))
