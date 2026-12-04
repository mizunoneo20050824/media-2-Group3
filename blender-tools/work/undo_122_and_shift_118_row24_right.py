import bpy
import re
from mathutils import Vector

PITCH=0.45
SEAT_COUNT=28
FLOOR_Z=9.3798

def get_row(block,row):
    found=[]
    pattern=re.compile(rf'{block}-{row}-(\d+)')
    for obj in bpy.context.scene.objects:
        match=pattern.fullmatch(obj.name)
        if obj.type=='MESH' and match:
            found.append((int(match.group(1)),obj))
    return sorted(found)

def row_axis(row):
    axis=row[-1][1].matrix_world.translation-row[0][1].matrix_world.translation
    axis.z=0.0
    axis.normalize() # the seat number increases from right to left
    return axis

rows={}
for block in ('122','118'):
    rows[(block,23)]=get_row(block,23)
    rows[(block,24)]=get_row(block,24)
    if any(len(rows[(block,row)])!=SEAT_COUNT for row in (23,24)):
        raise RuntimeError(f'Block {block} rows 23 and 24 must each contain 28 seats')

if [n for n,_ in rows[('122',24)]]!=list(range(171,199)):
    raise RuntimeError('Unexpected seat numbering in block 122 row 24')
if [n for n,_ in rows[('118',24)]]!=list(range(51,79)):
    raise RuntimeError('Unexpected seat numbering in block 118 row 24')

shifts={
    '122': row_axis(rows[('122',23)])*(PITCH*2), # undo the previous rightward move
    '118': -row_axis(rows[('118',23)])*(PITCH*2), # move rightward
}

bpy.context.view_layer.update()
for block,shift in shifts.items():
    for _,seat in rows[(block,24)]:
        seat.location.x+=shift.x
        seat.location.y+=shift.y

bpy.context.view_layer.update()
for block in ('122','118'):
    row=rows[(block,24)]
    gaps=[(b[1].matrix_world.translation-a[1].matrix_world.translation).length for a,b in zip(row,row[1:])]
    if max(abs(gap-PITCH) for gap in gaps)>0.002:
        raise RuntimeError(f'Block {block} row 24 spacing changed: {min(gaps):.4f}..{max(gaps):.4f}')
    for _,seat in row:
        bottom=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
        if abs(bottom-FLOOR_Z)>0.002:
            raise RuntimeError(f'{seat.name} is not on the row-24 tread: {bottom:.4f}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Restored block 122 row 24 and shifted block 118 row 24 right by 0.90 m; '
      'both 28-seat rows retain 0.45 m pitch and floor contact.')
