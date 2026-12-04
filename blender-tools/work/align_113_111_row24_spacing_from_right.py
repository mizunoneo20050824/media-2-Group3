import bpy
import re
from mathutils import Vector

PITCH=0.45
FLOOR_Z=9.3798
BLOCKS={'113':(341,20),'111':(281,24)}

def get_row(block,row):
    entries=[]
    pattern=re.compile(rf'{block}-{row}-(\d+)')
    for obj in bpy.context.scene.objects:
        match=pattern.fullmatch(obj.name)
        if obj.type=='MESH' and match:
            entries.append((int(match.group(1)),obj))
    return sorted(entries)

rows={}
for block,(rightmost,count) in BLOCKS.items():
    for row_number in (23,24):
        entries=get_row(block,row_number)
        if len(entries)!=count:
            raise RuntimeError(f'Block {block}, row {row_number}: expected {count} seats, found {len(entries)}')
        if [number for number,_ in entries]!=list(range(rightmost,rightmost+count)):
            raise RuntimeError(f'Block {block}, row {row_number}: unexpected seat numbering')
        rows[(block,row_number)]=entries

anchors={}
axes={}
for block in BLOCKS:
    row23=rows[(block,23)]
    row24=rows[(block,24)]
    axis=row23[-1][1].matrix_world.translation-row23[0][1].matrix_world.translation
    axis.z=0.0
    axis.normalize() # increasing seat number runs from right to left
    axes[block]=axis
    anchors[block]=row24[0][1].matrix_world.translation.copy()

for block,(_,count) in BLOCKS.items():
    for index,(_,seat) in enumerate(rows[(block,24)]):
        target=anchors[block]+axes[block]*(index*PITCH)
        seat.location.x=target.x
        seat.location.y=target.y

bpy.context.view_layer.update()
for block,(_,count) in BLOCKS.items():
    entries=rows[(block,24)]
    positions=[seat.matrix_world.translation.copy() for _,seat in entries]
    gaps=[(b-a).length for a,b in zip(positions,positions[1:])]
    if (positions[0]-anchors[block]).length>1e-5:
        raise RuntimeError(f'Block {block}: rightmost seat moved')
    if max(abs(gap-PITCH) for gap in gaps)>0.002:
        raise RuntimeError(f'Block {block}: row 24 spacing is not uniform')
    for _,seat in entries:
        bottom=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
        if abs(bottom-FLOOR_Z)>0.002:
            raise RuntimeError(f'{seat.name} is no longer on the row-24 floor: {bottom:.4f}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Aligned row 24 in blocks 113 and 111 from each fixed rightmost seat; '
      'preserved their positions and tread heights with 0.45 m spacing.')
