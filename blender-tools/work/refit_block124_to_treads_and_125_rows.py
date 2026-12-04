import bpy
import math
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PITCH = 0.45
ROWS = range(14, 25)
HALF_SEAT_HEIGHT = 0.8236 / 2.0
COURT_CENTER = Vector((0.0, 0.0, 0.0))

shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None or shell.type != 'MESH':
    raise RuntimeError('Stand_Tier1_Shell is missing')
depsgraph = bpy.context.evaluated_depsgraph_get()
shell_mesh = shell.data
shell_matrix = shell.matrix_world
shell_normal_matrix = shell_matrix.to_3x3()

world_vertices = [shell_matrix @ vertex.co for vertex in shell_mesh.vertices]
world_faces = [list(poly.vertices) for poly in shell_mesh.polygons]
shell_tree = BVHTree.FromPolygons(world_vertices, world_faces, all_triangles=False, epsilon=0.0)

def solve3(matrix, rhs):
    augmented = [matrix[i][:] + [rhs[i]] for i in range(3)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda row: abs(augmented[row][col]))
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        divisor = augmented[col][col]
        if abs(divisor) < 1e-12:
            raise RuntimeError('Could not fit a curve to the tread surface')
        for index in range(col, 4):
            augmented[col][index] /= divisor
        for row in range(3):
            if row == col:
                continue
            factor = augmented[row][col]
            for index in range(col, 4):
                augmented[row][index] -= factor * augmented[col][index]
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

by_row = defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type == 'MESH' and obj.name.startswith('124-'):
        parts = obj.name.split('-')
        if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            by_row[int(parts[1])].append((int(parts[2]), obj))

if sum(len(by_row[row]) for row in ROWS) != 154:
    raise RuntimeError('Block 124 must contain 154 seats in rows 14-24')

# The last 1.5 m shift toward block 123 moved row 14 off its matching tread.
# Restore that shift so the seats remain on block 124's stair section.
seats124_all = [obj for row in ROWS for _, obj in by_row[row]]
seats123 = [obj for obj in bpy.context.scene.objects
            if obj.type == 'MESH' and obj.name.startswith('123-')]
if not seats123:
    raise RuntimeError('Could not find block 123 seat objects')
center124 = sum((obj.location.copy() for obj in seats124_all), Vector()) / len(seats124_all)
center123 = sum((obj.location.copy() for obj in seats123), Vector()) / len(seats123)
restore = center124 - center123
restore.z = 0.0
if restore.length < 1e-6:
    raise RuntimeError('Could not restore block 124 away from block 123')
restore.normalize()
restore *= 1.5
for obj in seats124_all:
    obj.location += restore
print('Restored block 124 from the previous 1.5 m shift toward 123:',
      tuple(round(v, 3) for v in restore))

reference_z = {}
for row in ROWS:
    peers = [obj for obj in bpy.context.scene.objects
             if obj.type == 'MESH' and obj.name.startswith(f'125-{row}-')]
    if not peers:
        raise RuntimeError(f'Missing matching block 125 row {row}')
    reference_z[row] = sum(obj.location.z for obj in peers) / len(peers)

row_fits = {}
for row in ROWS:
    numbered = sorted(by_row[row], key=lambda item: item[0])
    if len(numbered) != 14 or [number for number, _ in numbered] != list(range(1, 15)):
        raise RuntimeError(f'Block 124 row {row} does not contain seats 1-14')
    seats = [obj for _, obj in numbered]
    center = sum((obj.location.copy() for obj in seats), Vector()) / len(seats)
    # Seat numbers increase from right to left, matching block 125's row axis.
    axis = seats[-1].location - seats[0].location
    axis.z = 0.0
    if axis.length < 1e-6:
        raise RuntimeError(f'Could not find row axis for block 124 row {row}')
    axis.normalize()
    normal = Vector((-axis.y, axis.x, 0.0))
    base_z = reference_z[row] - HALF_SEAT_HEIGHT
    half_span = (len(seats) - 1) * PITCH / 2.0

    samples = []
    for poly in shell_mesh.polygons:
        world_normal = shell_normal_matrix @ poly.normal
        if abs(world_normal.z) < 0.99:
            continue
        local_center = sum((shell_mesh.vertices[i].co for i in poly.vertices), Vector()) / len(poly.vertices)
        point = shell_matrix @ local_center
        if abs(point.z - base_z) > 0.025:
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
    row_fits[row] = (seats, center, axis, normal, half_span, A, B, C, base_z)

# Put every numbered seat back on the same smooth tread curve and align its yaw
# to the local curve tangent, then verify its feet hit the corresponding tread.
pending = []
for row, fit in row_fits.items():
    seats, center, axis, normal, half_span, A, B, C, base_z = fit
    L = half_span
    for number, obj in sorted(by_row[row], key=lambda item: item[0]):
        target_arc = (number - 7.5) * PITCH
        t = invert_arc_length(target_arc, A, B, L)
        q = t / L
        d = A * q * q + B * q + C
        position = center + axis * t + normal * d
        slope = (2.0 * A * q + B) / L
        tangent = (axis + normal * slope).normalized()
        yaw = math.atan2(tangent.y, tangent.x) - math.pi / 2.0
        inward = Vector((COURT_CENTER.x - position.x, COURT_CENTER.y - position.y, 0.0)).normalized()
        front = Vector((-math.cos(yaw), -math.sin(yaw), 0.0))
        if front.dot(inward) < 0.0:
            yaw += math.pi

        hit = shell_tree.ray_cast(Vector((position.x, position.y, base_z + 15.0)),
                                  Vector((0.0, 0.0, -1.0)), 30.0)
        if hit[0] is None or abs(hit[0].z - base_z) > 0.04:
            raise RuntimeError(f'{obj.name} misses its matching tread: expected z={base_z:.4f}, hit={hit[0]}')
        pending.append((obj, position, yaw, hit[0].z + HALF_SEAT_HEIGHT, row))

for obj, position, yaw, z, row in pending:
    obj.location = Vector((position.x, position.y, z))
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler = (0.0, 0.0, yaw)

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Refitted block 124 rows 14-24 to curved tread surfaces; heights matched corresponding block 125 rows; '
      'seat counts and 0.45 m arc spacing preserved; all feet ray-cast onto their matching treads.')
