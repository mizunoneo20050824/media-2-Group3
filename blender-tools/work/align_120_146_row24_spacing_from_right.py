import bpy
import re

PITCH=0.45
FLOOR_Z=9.3798
CONFIG={
    '120': list(range(111,139)),  # ascending numbers run from the right end toward the left
    '146': list(range(201,215)),
}

def row_objects(block,row):
    pattern=re.compile(rf'{block}-{row}-(\d+)')
    items=[]
    for obj in bpy.context.scene.objects:
        match=pattern.fullmatch(obj.name)
        if obj.type=='MESH' and match:
            items.append((int(match.group(1)),obj))
    return sorted(items)

for block,expected in CONFIG.items():
    reference=row_objects(block,23)
    target=row_objects(block,24)
    if [n for n,_ in reference]!=expected or [n for n,_ in target]!=expected:
        raise RuntimeError(f'Block {block}: unexpected row 23/24 seat count or numbering')

    # Sorted IDs start at the rightmost seat for both blocks.
    axis=reference[-1][1].matrix_world.translation-reference[0][1].matrix_world.translation
    axis.z=0.0
    axis.normalize()
    anchor=target[0][1].matrix_world.translation.copy()

    for index,(_,seat) in enumerate(target):
        point=anchor+axis*(index*PITCH)
        seat.location.x=point.x
        seat.location.y=point.y

    bpy.context.view_layer.update()
    positions=[seat.matrix_world.translation.copy() for _,seat in target]
    gaps=[(b-a).length for a,b in zip(positions,positions[1:])]
    if (positions[0]-anchor).length>1e-5:
        raise RuntimeError(f'Block {block}: rightmost seat moved')
    if max(abs(gap-PITCH) for gap in gaps)>0.002:
        raise RuntimeError(f'Block {block}: uneven row 24 gaps {min(gaps):.4f}..{max(gaps):.4f}')
    for _,seat in target:
        bottom=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
        if abs(bottom-FLOOR_Z)>0.002:
            raise RuntimeError(f'{seat.name} no longer rests at row 24 floor: {bottom:.4f}')
    print(f'Block {block}: fixed rightmost seat {target[0][1].name}; {len(target)} seats spaced at {PITCH:.2f} m; floor preserved.')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
