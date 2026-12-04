import bpy
import re
import statistics
from collections import defaultdict
from mathutils import Vector

# Keep the two outer blocks unchanged so their wide gaps to the unseparated
# seating remain as they are. Regularize each intermediate block by giving
# every row the same overall seat-center span; seat count then determines pitch.
name_pattern = re.compile(r"^(\d+)-(\d+)-(\d+)$")
rows = defaultdict(list)
for obj in bpy.data.objects:
    match = name_pattern.match(obj.name)
    if match:
        block, row, seat = map(int, match.groups())
        if 124 <= block <= 138:
            rows[(block, row)].append((seat, obj))

by_block = defaultdict(list)
for key, items in rows.items():
    items.sort(key=lambda item: item[0])
    if len(items) >= 2:
        points = [obj.location.copy() for _, obj in items]
        span = (points[-1] - points[0]).length
        by_block[key[0]].append((key[1], items, span))

for block, block_rows in by_block.items():
    target_span = statistics.median(span for _, _, span in block_rows)
    for row_number, items, current_span in block_rows:
        if current_span < 1e-6:
            continue
        ordered = [obj for _, obj in items]
        positions = [obj.location.copy() for obj in ordered]
        axis = (positions[-1] - positions[0]).normalized()
        center = sum(positions, Vector((0, 0, 0))) / len(positions)
        count = len(ordered)
        for index, obj in enumerate(ordered):
            offset = (index / (count - 1) - 0.5) * target_span
            obj.location = center + axis * offset

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
