import bpy
import random
import re
from collections import defaultdict, Counter

TARGET_BLOCKS = ('132', '133', '130', '129', '128')
NAME_RE = re.compile(r'^(132|133|130|129|128)-(\d+)-(\d+)$')

# Combined color balance sampled from blocks 131 and 134.
COLOR_QUOTAS = {1: 120, 2: 141, 3: 113, 4: 106, 5: 92}
EXPECTED_SEATS = 572
by_block = defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue
    match = NAME_RE.fullmatch(obj.name)
    if match:
        block, row, number = match.groups()
        by_block[block].append((int(row), int(number), obj))

for block in TARGET_BLOCKS:
    seats = sorted(by_block[block], key=lambda item: (item[0], item[1]))
    if len(seats) != EXPECTED_SEATS:
        raise RuntimeError(f'Block {block}: expected {EXPECTED_SEATS} seats, found {len(seats)}')

    palette = [slot for slot, count in COLOR_QUOTAS.items() for _ in range(count)]
    rng = random.Random(131134 + int(block))
    rng.shuffle(palette)
    assigned = Counter()
    for (_, _, obj), color_slot in zip(seats, palette):
        body_faces = [poly for poly in obj.data.polygons if poly.material_index in (1, 2, 3, 4, 5)]
        pedestal_faces = [poly for poly in obj.data.polygons if poly.material_index == 0]
        if len(body_faces) != 24 or len(pedestal_faces) != 8:
            raise RuntimeError(f'{obj.name}: unexpected chair material layout')
        for poly in body_faces:
            poly.material_index = color_slot
        obj.data.update()
        assigned[color_slot] += 1
    print(f'Block {block}: assigned seat colors by palette slots 1-5:', dict(sorted(assigned.items())))

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Randomized seat colors in blocks', TARGET_BLOCKS,
      'using the combined palette balance from blocks 131 and 134.')
