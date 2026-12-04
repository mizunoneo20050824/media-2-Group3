import bpy
import re
from collections import defaultdict
from statistics import median
from mathutils import Vector
from mathutils.bvhtree import BVHTree

seat_re = re.compile(r'^137-(\d+)-\d+$')
seats_by_row = defaultdict(list)
for obj in bpy.context.scene.objects:
    match = seat_re.fullmatch(obj.name)
    if obj.type == 'MESH' and match:
        seats_by_row[int(match.group(1))].append(obj)

expected_counts = [12] * 5 + [13] * 6 + [14] * 2 + [28] * 11
if [len(seats_by_row[row]) for row in range(1, 25)] != expected_counts:
    raise RuntimeError('Block 137 does not have the expected 474 seats in rows 1–24')

shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None or shell.type != 'MESH':
    raise RuntimeError('Stand_Tier1_Shell is missing')
vertices = [shell.matrix_world @ v.co for v in shell.data.vertices]
faces = [list(poly.vertices) for poly in shell.data.polygons]
tree = BVHTree.FromPolygons(vertices, faces, all_triangles=False, epsilon=0.0)

# Determine each numbered row's current tread elevation from the stand below it.
row_samples = defaultdict(list)
seat_floor_hits = {}
for row, seats in seats_by_row.items():
    for seat in seats:
        p = seat.matrix_world.translation
        hit = tree.ray_cast(Vector((p.x, p.y, 100.0)), Vector((0, 0, -1)), 200.0)[0]
        z = hit.z if hit is not None else None
        seat_floor_hits[seat.name] = z
        if z is not None:
            row_samples[row].append(z)

row_floor = {row: median(samples) for row, samples in row_samples.items() if samples}
for row, samples in row_samples.items():
    if max(samples) - min(samples) > 0.02:
        raise RuntimeError(f'Row {row} maps to multiple tread heights')
if any(row not in row_floor for row in range(2, 25)):
    missing = [row for row in range(2, 25) if row not in row_floor]
    raise RuntimeError(f'Cannot identify tread levels for rows {missing}')

# The floor behind row 24 is the upper landing. Use the already grounded
# row-24 seats in adjacent Tier 1 blocks as a measured reference.
upper_levels = []
for block in ('135', '136'):
    bottoms = [obj.matrix_world.translation.z - obj.dimensions.z / 2.0
               for obj in bpy.context.scene.objects
               if obj.type == 'MESH' and re.fullmatch(block + r'-24-\d+', obj.name)]
    if not bottoms:
        raise RuntimeError(f'No grounded row-24 reference seats found in block {block}')
    upper_levels.append(median(bottoms))
if max(upper_levels) - min(upper_levels) > 0.01:
    raise RuntimeError(f'Adjacent block upper landing heights disagree: {upper_levels}')
upper_landing = median(upper_levels)

adjustments = defaultdict(list)
for row in range(1, 25):
    target_floor = row_floor[row + 1] if row < 24 else upper_landing
    for seat in seats_by_row[row]:
        old = seat.matrix_world.translation.copy()
        previous_hit = seat_floor_hits[seat.name]
        # The target is the rear neighbor's row level; row 24 uses the upper landing.
        new = old.copy()
        new.z = target_floor + seat.dimensions.z / 2.0
        seat.matrix_world.translation = new
        adjustments[row].append((old.z, new.z, previous_hit is None))

bpy.context.view_layer.update()
for row in range(1, 25):
    records = adjustments[row]
    dz = [new - old for old, new, _ in records]
    inferred = sum(1 for _, _, missing in records if missing)
    target = row_floor[row + 1] if row < 24 else upper_landing
    print(f'Row {row}: {len(records)} seats -> rear tread z={target:.4f}; '
          f'floor-hit fallback seats={inferred}; shift={min(dz):.4f}..{max(dz):.4f} m')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Moved all 474 block 137 seats vertically onto the floor of the next rear row; XY positions and rotations preserved.')
