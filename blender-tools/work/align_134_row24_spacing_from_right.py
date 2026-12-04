import bpy
import re
from mathutils import Vector

def get_row(row_number):
    entries=[]
    pattern=re.compile(rf'134-{row_number}-(\d+)')
    for obj in bpy.context.scene.objects:
        match=pattern.fullmatch(obj.name)
        if obj.type=='MESH' and match:
            entries.append((int(match.group(1)),obj))
    return sorted(entries)

row23=get_row(23)
row24=get_row(24)
expected=list(range(281,305))
if len(row23)!=24 or len(row24)!=24:
    raise RuntimeError(f'Expected 24 seats in rows 23 and 24; got {len(row23)} and {len(row24)}')
if [n for n,_ in row23]!=expected or [n for n,_ in row24]!=expected:
    raise RuntimeError('Unexpected seat numbering in block 134 rows 23 or 24')

axis=row23[-1][1].matrix_world.translation-row23[0][1].matrix_world.translation
axis.z=0.0
axis.normalize() # number increases from the right edge toward the left
anchor=row24[0][1].matrix_world.translation.copy() # keep rightmost seat fixed

for index,(_,seat) in enumerate(row24):
    point=anchor+axis*(index*0.45)
    seat.location.x=point.x
    seat.location.y=point.y

bpy.context.view_layer.update()
positions=[obj.matrix_world.translation.copy() for _,obj in row24]
gaps=[(b-a).length for a,b in zip(positions,positions[1:])]
if max(abs(gap-0.45) for gap in gaps)>0.002:
    raise RuntimeError(f'Row 24 spacing is not uniform: {min(gaps):.4f}..{max(gaps):.4f} m')
if (positions[0]-anchor).length>1e-5:
    raise RuntimeError('Rightmost seat moved unexpectedly')
for _,seat in row24:
    bottom=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
    if abs(bottom-9.3798)>0.002:
        raise RuntimeError(f'{seat.name} is no longer on row-24 floor: {bottom:.4f}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Aligned block 134 row 24 from the fixed rightmost seat: 24 seats at 0.45 m spacing; '
      f'floor z=9.3798 m preserved; gap range {min(gaps):.4f}..{max(gaps):.4f} m.')
