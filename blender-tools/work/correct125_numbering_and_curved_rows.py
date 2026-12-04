import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PITCH = 0.45
HALF_SEAT_HEIGHT = 0.8236 / 2
shell_obj = bpy.data.objects['Stand_Tier1_Shell']
shell_mesh = shell_obj.data
shell_matrix = shell_obj.matrix_world
depsgraph = bpy.context.evaluated_depsgraph_get()
shell_tree = BVHTree.FromObject(shell_obj, depsgraph, epsilon=0.0)

seats = [
    obj for obj in bpy.data.objects
    if obj.type == 'MESH' and obj.name.startswith('125-')
]
if len(seats) != 474:
    raise RuntimeError(f'Expected 474 block 125 seats, found {len(seats)}')

def solve3(matrix, rhs):
    augmented = [matrix[index][:] + [rhs[index]] for index in range(3)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda row: abs(augmented[row][col]))
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        divisor = augmented[col][col]
        if abs(divisor) < 1e-12:
            raise RuntimeError('Could not fit a row curve to the stair surface')
        for index in range(col, 4):
            augmented[col][index] /= divisor
        for row in range(3):
            if row == col:
                continue
            factor = augmented[row][col]
            for index in range(col, 4):
                augmented[row][index] -= factor * augmented[col][index]
    return [augmented[index][3] for index in range(3)]

def arc_length(a, b, A, B, L):
    if a == b:
        return 0.0
    sign = 1.0 if b > a else -1.0
    lo, hi = (a, b) if b > a else (b, a)
    steps = max(20, int((hi - lo) / 0.025))
    if steps % 2:
        steps += 1
    step = (hi - lo) / steps
    def speed(t):
        slope = (2.0 * A * (t / L) + B) / L
        return math.sqrt(1.0 + slope * slope)
    total = speed(lo) + speed(hi)
    for index in range(1, steps):
        total += (4.0 if index % 2 else 2.0) * speed(lo + index * step)
    return sign * total * step / 3.0

def invert_arc_length(target, A, B, L):
    if abs(target) < 1e-10:
        return 0.0
    low, high = (-L, 0.0) if target < 0 else (0.0, L)
    for _ in range(32):
        mid = (low + high) / 2.0
        value = arc_length(0.0, mid, A, B, L)
        if value < target:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0

row_data = {}
for row in range(1, 25):
    row_seats = [obj for obj in seats if int(obj.name.split('-')[1]) == row]
    expected = 12 if row <= 5 else 13 if row <= 11 else 14 if row <= 13 else 28
    if len(row_seats) != expected:
        raise RuntimeError(f'Row {row} has {len(row_seats)} seats; expected {expected}')

    row_seats.sort(key=lambda obj: obj.location.x)
    center = sum((obj.location for obj in row_seats), Vector()) / len(row_seats)
    left = row_seats[0].location
    right = row_seats[-1].location
    axis = (right - left).normalized()
    axis.z = 0.0
    axis.normalize()
    normal = Vector((-axis.y, axis.x, 0.0))
    base_z = sum(obj.location.z - obj.dimensions.z / 2.0 for obj in row_seats) / len(row_seats)
    half_span = (len(row_seats) - 1) * PITCH / 2.0

    # Use horizontal faces on the matching stair tread to fit a gentle curve
    # perpendicular to the row's current straight baseline.
    samples = []
    for face in shell_mesh.polygons:
        world_normal = shell_matrix.to_3x3() @ face.normal
        if abs(world_normal.z) < 0.99:
            continue
        local_center = sum((shell_mesh.vertices[index].co for index in face.vertices), Vector()) / len(face.vertices)
        point = shell_matrix @ local_center
        if abs(point.z - base_z) > 0.025:
            continue
        offset = point - center
        t = offset.dot(axis)
        d = offset.dot(normal)
        if abs(t) <= half_span + 1.0 and abs(d) < 1.2:
            samples.append((t / half_span, d))
    if len(samples) < 3:
        raise RuntimeError(f'Not enough stair-surface samples to fit row {row}: {len(samples)}')

    sums = [sum(t ** power for t, _ in samples) for power in range(5)]
    rhs = [sum(d * t ** power for t, d in samples) for power in range(3)]
    A, B, C = solve3([[sums[i + j] for j in range(3)] for i in range(3)], rhs)

    row_data[row] = {
        'seats': row_seats,
        'center': center,
        'axis': axis,
        'normal': normal,
        'half_span': half_span,
        'curve': (A, B, C),
        'base_z': base_z,
    }

# Temporarily rename every seat to avoid collisions while numbering each row
# in the opposite left/right direction.
for index, obj in enumerate(seats):
    obj.name = f'__TEMP125_SEAT_{index:03d}'

for row, info in row_data.items():
    row_seats = info['seats']
    center, axis, normal = info['center'], info['axis'], info['normal']
    A, B, C = info['curve']
    half_span = info['half_span']
    count = len(row_seats)
    step_tree = []

    for column, obj in enumerate(row_seats):
        target_arc = (column - (count - 1) / 2.0) * PITCH
        t = invert_arc_length(target_arc, A, B, half_span)
        q = t / half_span
        d = A * q * q + B * q + C
        position = center + axis * t + normal * d
        slope = (2.0 * A * q + B) / half_span
        tangent = (axis + normal * slope).normalized()

        obj.location.x = position.x
        obj.location.y = position.y
        obj.rotation_mode = 'XYZ'
        # The chair's local -X is its front. This keeps it facing inward while
        # aligning its width to the local tangent of the curved stair row.
        obj.rotation_euler = (0.0, 0.0, math.atan2(tangent.y, tangent.x) - math.pi / 2.0)

        origin = Vector((position.x, position.y, max(position.z, info['base_z']) + 15.0))
        hit = shell_tree.ray_cast(origin, Vector((0.0, 0.0, -1.0)), 30.0)
        if hit[0] is None or abs(hit[0].z - info['base_z']) > 0.03:
            raise RuntimeError(f'{obj.name} would not sit on its row tread: {hit[0]} expected z={info["base_z"]:.4f}')
        obj.location.z = hit[0].z + obj.dimensions.z / 2.0

        # Leftmost gets the highest number, descending toward the right.
        obj.name = f'125-{row}-{49 - count + column}'

bpy.context.view_layer.update()

# Confirm row labels, equal spacing, and that the fitted curves still rest on
# the matching step surfaces.
depsgraph = bpy.context.evaluated_depsgraph_get()
shell_tree = BVHTree.FromObject(shell_obj, depsgraph, epsilon=0.0)
for row, info in row_data.items():
    row_seats = sorted(info['seats'], key=lambda obj: obj.location.x)
    expected = list(range(49 - len(row_seats), 49))
    actual = [int(obj.name.split('-')[2]) for obj in row_seats]
    if actual != expected:
        raise RuntimeError(f'Row {row} left-to-right numbering mismatch: {actual}')
    gaps = [(b.location - a.location).length for a, b in zip(row_seats, row_seats[1:])]
    if max(abs(gap - PITCH) for gap in gaps) > 0.015:
        raise RuntimeError(f'Row {row} spacing deviates from {PITCH}: {min(gaps):.4f}..{max(gaps):.4f}')
    for obj in row_seats:
        foot_z = obj.location.z - obj.dimensions.z / 2.0
        origin = Vector((obj.location.x, obj.location.y, foot_z + 15.0))
        hit = shell_tree.ray_cast(origin, Vector((0.0, 0.0, -1.0)), 30.0)
        if hit[0] is None or abs(hit[0].z - foot_z) > 0.015:
            raise RuntimeError(f'{obj.name} is not resting on the tread surface')

if len([obj for obj in bpy.data.objects if obj.type == 'MESH' and obj.name.startswith('125-')]) != 474:
    raise RuntimeError('Seat count changed unexpectedly')

# Preserve clearance from adjacent blocks and venue structures.
for neighbor_name in (
    'Seats_Tier1_124', 'Seats_Tier1_126',
    'Tier1_Gates_1_to_5_and_108Players',
    'Stand_Aisle_and_Front_Handrails', 'Stand_Tier1_Shell',
):
    neighbor = bpy.data.objects.get(neighbor_name)
    if neighbor is None or neighbor.type != 'MESH':
        continue
    neighbor_tree = BVHTree.FromObject(neighbor, depsgraph, epsilon=0.0001)
    for obj in seats:
        if BVHTree.FromObject(obj, depsgraph, epsilon=0.0001).overlap(neighbor_tree):
            raise RuntimeError(f'{obj.name} overlaps {neighbor_name}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Updated block 125 labels and curved seat rows; row seat counts=',
      [len(row_data[row]['seats']) for row in range(1, 25)], 'total=', len(seats))
