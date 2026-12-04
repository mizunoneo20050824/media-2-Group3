import bpy
import math
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PITCH = 0.45
ROWS = range(14, 25)
SEATS_PER_ROW = 14
HALF_SEAT_HEIGHT = 0.8236 / 2.0

def solve3(matrix, rhs):
    augmented = [matrix[i][:] + [rhs[i]] for i in range(3)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda row: abs(augmented[row][col]))
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        divisor = augmented[col][col]
        if abs(divisor) < 1e-12:
            raise RuntimeError('Could not fit the row to the tread curve')
        for j in range(col, 4):
            augmented[col][j] /= divisor
        for row in range(3):
            if row == col:
                continue
            factor = augmented[row][col]
            for j in range(col, 4):
                augmented[row][j] -= factor * augmented[col][j]
    return [augmented[i][3] for i in range(3)]

def arc_length(a, b, A, B, L):
    if abs(a - b) < 1e-12:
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
        if arc_length(0.0, mid, A, B, L) < target:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0

shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None or shell.type != 'MESH':
    raise RuntimeError('Stand_Tier1_Shell is missing')
shell_mesh = shell.data
shell_matrix = shell.matrix_world
normal_matrix = shell_matrix.to_3x3()
shell_tree = BVHTree.FromPolygons(
    [shell_matrix @ vertex.co for vertex in shell_mesh.vertices],
    [list(poly.vertices) for poly in shell_mesh.polygons],
    all_triangles=False,
    epsilon=0.0,
)

by_row = defaultdict(dict)
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH' and obj.name.startswith('124-'):
        parts = obj.name.split('-')
        if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            by_row[int(parts[1])][int(parts[2])] = obj

if any(len(by_row[row]) != SEATS_PER_ROW or set(by_row[row]) != set(range(1, 15)) for row in ROWS):
    raise RuntimeError('Block 124 must have seats 1-14 in each row 14-24')

# Use the manually positioned front row to define one shared column axis.
front_positions = {number: by_row[14][number].location.copy() for number in range(1, 15)}
axis = front_positions[14] - front_positions[1]
axis.z = 0.0
if axis.length < 1e-6:
    raise RuntimeError('Could not determine block 124 row direction from row 14')
axis.normalize()
normal = Vector((-axis.y, axis.x, 0.0))

row_floor_z = {}
for row in ROWS:
    reference_seats = [obj for obj in bpy.context.scene.objects
                       if obj.type == 'MESH' and obj.name.startswith(f'125-{row}-')]
    if not reference_seats:
        raise RuntimeError(f'Missing block 125 row {row} for the matching tread height')
    row_floor_z[row] = (sum(obj.location.z for obj in reference_seats) / len(reference_seats)) - HALF_SEAT_HEIGHT

fits = {}
for row in ROWS:
    seats = [by_row[row][number] for number in range(1, 15)]
    center = sum((seat.location.copy() for seat in seats), Vector()) / SEATS_PER_ROW
    center.z = row_floor_z[row] + HALF_SEAT_HEIGHT
    half_span = (SEATS_PER_ROW - 1) * PITCH / 2.0
    samples = []
    for poly in shell_mesh.polygons:
        if abs((normal_matrix @ poly.normal).z) < 0.99:
            continue
        local_center = sum((shell_mesh.vertices[i].co for i in poly.vertices), Vector()) / len(poly.vertices)
        point = shell_matrix @ local_center
        if abs(point.z - row_floor_z[row]) > 0.025:
            continue
        offset = point - center
        t = offset.dot(axis)
        d = offset.dot(normal)
        if abs(t) <= half_span + 1.0 and abs(d) < 1.2:
            samples.append((t / half_span, d))
    if len(samples) < 3:
        raise RuntimeError(f'Not enough tread samples for block 124 row {row}: {len(samples)}')
    sums = [sum(t ** power for t, _ in samples) for power in range(5)]
    rhs = [sum(d * t ** power for t, d in samples) for power in range(3)]
    matrix = [[sums[i + j] for j in range(3)] for i in range(3)]
    A, B, C = solve3(matrix, rhs)
    fits[row] = (seats, center, half_span, A, B, C)

pending = []
for row, (seats, center, half_span, A, B, C) in fits.items():
    for number, obj in enumerate(seats, start=1):
        target_arc = (number - 7.5) * PITCH
        t = invert_arc_length(target_arc, A, B, half_span)
        q = t / half_span
        d = A * q * q + B * q + C
        point = center + axis * t + normal * d
        slope = (2.0 * A * q + B) / half_span
        tangent = (axis + normal * slope).normalized()
        yaw = math.atan2(tangent.y, tangent.x) - math.pi / 2.0
        inward = Vector((-point.x, -point.y, 0.0)).normalized()
        front = Vector((-math.cos(yaw), -math.sin(yaw), 0.0))
        if front.dot(inward) < 0.0:
            yaw += math.pi

        hit = shell_tree.ray_cast(Vector((point.x, point.y, row_floor_z[row] + 15.0)),
                                  Vector((0.0, 0.0, -1.0)), 30.0)
        if hit[0] is None or abs(hit[0].z - row_floor_z[row]) > 0.04:
            raise RuntimeError(f'{obj.name} misses its row-{row} tread: {hit[0]}')
        pending.append((obj, Vector((point.x, point.y, hit[0].z + HALF_SEAT_HEIGHT)), yaw))

for obj, position, yaw in pending:
    obj.location = position
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler = (0.0, 0.0, yaw)

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Refitted block 124 rows 14-24 to the row-14 column axis and smooth tread curves; '
      f'pitch={PITCH:.2f} m; all rows seat on their matching steps and face the court.')
