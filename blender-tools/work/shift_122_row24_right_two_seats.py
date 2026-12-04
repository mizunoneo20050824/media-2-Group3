import bpy
import re
from mathutils import Vector

def get_row(row):
    found=[]
    pattern=re.compile(rf'122-{row}-(\d+)')
    for obj in bpy.context.scene.objects:
        match=pattern.fullmatch(obj.name)
        if obj.type=='MESH' and match:
            found.append((int(match.group(1)),obj))
    return sorted(found)

row23=get_row(23)
row24=get_row(24)
expected=list(range(171,199))
if len(row23)!=28 or len(row24)!=28:
    raise RuntimeError(f'Expected 28 seats in rows 23 and 24; got {len(row23)} and {len(row24)}')
if [n for n,_ in row23]!=expected or [n for n,_ in row24]!=expected:
    raise RuntimeError('Unexpected seat numbering in block 122 rows 23 or 24')

# Seat numbers increase from right to left along row 23, so negate its axis.
row_axis=row23[-1][1].matrix_world.translation-row23[0][1].matrix_world.translation
row_axis.z=0.0
row_axis.normalize()
rightward=-row_axis
shift=rightward*(2*0.45)

bpy.context.view_layer.update()
before={obj.name:obj.matrix_world.translation.copy() for _,obj in row24}
for _,obj in row24:
    obj.location.x+=shift.x
    obj.location.y+=shift.y
bpy.context.view_layer.update()

for _,obj in row24:
    point=obj.matrix_world.translation
    old=before[obj.name]
    actual=point-old
    if abs(actual.x-shift.x)>1e-5 or abs(actual.y-shift.y)>1e-5 or abs(actual.z)>1e-5:
        raise RuntimeError(f'{obj.name} did not receive the same horizontal shift')
    bottom=min((obj.matrix_world@vertex.co).z for vertex in obj.data.vertices)
    if abs(bottom-9.3798)>0.002:
        raise RuntimeError(f'{obj.name} is no longer on row 24: bottom={bottom:.4f}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Shifted all 28 seats in block 122 row 24 rightward by {shift.length:.2f} m; '
      'preserved spacing, direction, and row-24 floor height.')
