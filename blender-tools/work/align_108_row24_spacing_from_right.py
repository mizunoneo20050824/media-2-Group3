import bpy
import re
from mathutils import Vector

BLOCK='108'
PITCH=0.45
FLOOR_Z=9.3798

def row_objects(row_number):
    result=[]
    pattern=re.compile(rf'108-{row_number}-(\d+)')
    for obj in bpy.context.scene.objects:
        match=pattern.fullmatch(obj.name)
        if obj.type=='MESH' and match:
            result.append((int(match.group(1)),obj))
    return sorted(result)

row23=row_objects(23)
row24=row_objects(24)
expected=list(range(191,215))
if len(row23)!=24 or len(row24)!=24:
    raise RuntimeError(f'Expected 24 seats in rows 23 and 24; got {len(row23)} and {len(row24)}')
if [number for number,_ in row23]!=expected or [number for number,_ in row24]!=expected:
    raise RuntimeError('Unexpected seat numbering in block 108 rows 23 or 24')

axis=row23[-1][1].matrix_world.translation-row23[0][1].matrix_world.translation
axis.z=0.0
axis.normalize()  # increasing seat numbers run from right to left
anchor=row24[0][1].matrix_world.translation.copy()

for index,(_,seat) in enumerate(row24):
    target=anchor+axis*(index*PITCH)
    seat.location.x=target.x
    seat.location.y=target.y

bpy.context.view_layer.update()
positions=[seat.matrix_world.translation.copy() for _,seat in row24]
gaps=[(b-a).length for a,b in zip(positions,positions[1:])]
if (positions[0]-anchor).length>1e-5:
    raise RuntimeError('The rightmost seat moved unexpectedly')
if max(abs(gap-PITCH) for gap in gaps)>0.002:
    raise RuntimeError(f'Row 24 spacing is not uniform: {min(gaps):.4f}..{max(gaps):.4f} m')
for _,seat in row24:
    bottom=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
    if abs(bottom-FLOOR_Z)>0.002:
        raise RuntimeError(f'{seat.name} is no longer on the row-24 floor: {bottom:.4f}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Aligned block 108 row 24 from its fixed rightmost seat; 24 seats at {PITCH:.2f} m spacing; '
      f'floor z={FLOOR_Z:.4f} m preserved.')
