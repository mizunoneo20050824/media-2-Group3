import bpy
import re
from collections import defaultdict
from statistics import median
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SEAT_RE = re.compile(r'^137-(\d+)-\d+$')
seats_by_row = defaultdict(list)
for obj in bpy.context.scene.objects:
    match = SEAT_RE.fullmatch(obj.name)
    if obj.type == 'MESH' and match:
        seats_by_row[int(match.group(1))].append(obj)

expected = {row: count for row, count in enumerate(
    [12] * 5 + [13] * 6 + [14] * 2 + [28] * 11, start=1)}
if {row: len(seats_by_row[row]) for row in range(1, 25)} != expected:
    raise RuntimeError('137 seat count or row layout does not match the expected 474-seat layout')

shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None or shell.type != 'MESH':
    raise RuntimeError('Stand_Tier1_Shell is missing')
matrix = shell.matrix_world
vertices = [matrix @ v.co for v in shell.data.vertices]
faces = [list(poly.vertices) for poly in shell.data.polygons]
tree = BVHTree.FromPolygons(vertices, faces, all_triangles=False, epsilon=0.0)

# Read the actual tread height below each seat, grouped by its numbered row.
floor_samples = defaultdict(list)
hits_by_seat = {}
for row, seats in seats_by_row.items():
    for seat in seats:
        p = seat.matrix_world.translation
        hit = tree.ray_cast(Vector((p.x, p.y, 100.0)), Vector((0, 0, -1)), 200.0)
        floor_z = hit[0].z if hit[0] is not None else None
        hits_by_seat[seat.name] = floor_z
        if floor_z is not None:
            floor_samples[row].append(floor_z)

row_floor = {row: median(values) for row, values in floor_samples.items() if values}
if 2 not in row_floor or 3 not in row_floor:
    raise RuntimeError('Cannot infer the first row floor because rows 2 and 3 need valid tread hits')

# Fill seats outside the shell footprint from their own row's tread height.
# For row 1, extrapolate one tread rise from the directly measured rows 2 and 3.
for row in range(1, 25):
    if row not in row_floor:
        if row == 1:
            row_floor[row] = row_floor[2] - (row_floor[3] - row_floor[2])
        else:
            known = sorted(row_floor)
            lower = [r for r in known if r < row]
            upper = [r for r in known if r > row]
            if lower and upper:
                a, b = max(lower), min(upper)
                row_floor[row] = row_floor[a] + (row_floor[b] - row_floor[a]) * (row - a) / (b - a)
            elif lower:
                a, b = lower[-2:]
                row_floor[row] = row_floor[a] + (row_floor[b] - row_floor[a]) * (row - b)
            else:
                raise RuntimeError(f'No tread samples can determine row {row}')

# A row belongs to one tread; reject unexpected multi-level ray hits.
for row, samples in floor_samples.items():
    if max(samples) - min(samples) > 0.02:
        raise RuntimeError(f'Row {row} intersects multiple floor levels: {min(samples):.3f}..{max(samples):.3f}')

adjustments = []
for row in range(1, 25):
    target_floor = row_floor[row]
    for seat in seats_by_row[row]:
        p = seat.matrix_world.translation.copy()
        old_z = p.z
        # Use the measured point when present; use the row tread for seats just outside the mesh.
        floor_z = hits_by_seat[seat.name]
        if floor_z is None:
            floor_z = target_floor
        p.z = floor_z + seat.dimensions.z / 2.0
        seat.matrix_world.translation = p
        adjustments.append((row, old_z, p.z, floor_z, hits_by_seat[seat.name] is None))

bpy.context.view_layer.update()
for row in range(1, 25):
    records = [r for r in adjustments if r[0] == row]
    dz = [r[2] - r[1] for r in records]
    inferred = sum(1 for r in records if r[4])
    print(f'Row {row}: {len(records)} seats; tread z={row_floor[row]:.4f}; '
          f'inferred positions={inferred}; Z adjustment={min(dz):.4f}..{max(dz):.4f} m')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Grounded block 137 by numbered row; preserved all XY positions, rotations, and 474 seats.')
