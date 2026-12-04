import bpy
import re
from mathutils import Vector

def get_row(row):
    items=[]
    pattern=re.compile(rf'118-{row}-(\d+)')
    for obj in bpy.context.scene.objects:
        match=pattern.fullmatch(obj.name)
        if obj.type=='MESH' and match:
            items.append((int(match.group(1)),obj))
    return sorted(items)

row23=get_row(23)
row24=get_row(24)
expected_numbers=list(range(51,79))
if len(row23)!=28 or len(row24)!=28:
    raise RuntimeError(f'Expected 28 seats in rows 23 and 24; got {len(row23)} and {len(row24)}')
if [n for n,_ in row23]!=expected_numbers or [n for n,_ in row24]!=expected_numbers:
    raise RuntimeError('Rows 23 or 24 have unexpected seat numbers')

center=sum((obj.matrix_world.translation.copy() for _,obj in row24),Vector())/len(row24)
axis=row23[-1][1].matrix_world.translation-row23[0][1].matrix_world.translation
axis.z=0.0
axis.normalize()  # seat numbers increase from right to left

bpy.context.view_layer.update()
for index,(_,seat) in enumerate(row24):
    lateral=(index-(len(row24)-1)/2.0)*0.45
    point=center+axis*lateral
    seat.location.x=point.x
    seat.location.y=point.y
    seat.rotation_mode='XYZ'
    seat.rotation_euler=row23[index][1].rotation_euler.copy()

bpy.context.view_layer.update()
positions=[seat.matrix_world.translation.copy() for _,seat in row24]
gaps=[(b-a).length for a,b in zip(positions,positions[1:])]
if max(abs(gap-0.45) for gap in gaps)>0.002:
    raise RuntimeError(f'Row 24 seat spacing is not uniform: {min(gaps):.4f}..{max(gaps):.4f} m')
for _,seat in row24:
    bottom=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
    if abs(bottom-9.3798)>0.002:
        raise RuntimeError(f'{seat.name} no longer rests on row 24: bottom={bottom:.4f}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Aligned 28 seats in block 118 row 24 to row 23 direction at 0.45 m spacing; '
      f'row center and floor height 9.3798 m preserved; actual gap range {min(gaps):.4f}..{max(gaps):.4f} m.')
