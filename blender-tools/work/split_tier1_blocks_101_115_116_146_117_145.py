import bpy
import math
import re
from collections import Counter, defaultdict
from statistics import median
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

PITCH = 0.45
TARGETS = {
    '117': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 21},
    '118': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 51},
    '121': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 141},
    '122': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 171},
    '140': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 21},
    '141': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 51},
    '142': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 81},
    '143': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 111},
    '144': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 141},
    '145': {'counts': [24] * 4 + [26] * 6 + [28] * 14, 'right': 171},
    '116': {'counts': [12] * 4 + [13] * 6 + [14] * 14, 'left': 14},
    '146': {'counts': [12] * 4 + [13] * 6 + [14] * 14, 'right': 201},
    '101': {'counts': [14] * 6, 'right': 1, 'first_row': 19},
    '115': {'counts': [14] * 6, 'right': 391, 'first_row': 19},
}

prototype = bpy.data.objects.get('chair')
if prototype is None or prototype.type != 'MESH' or not prototype.data.vertices or not prototype.data.polygons:
    raise RuntimeError("Required mesh prototype 'chair' is missing or empty")
prototype_mesh = prototype.data
prototype_center = Vector(tuple(
    (min(corner[axis] for corner in prototype.bound_box) + max(corner[axis] for corner in prototype.bound_box)) / 2.0
    for axis in range(3)
))
centered_vertices = [vertex.co.copy() - prototype_center for vertex in prototype_mesh.vertices]
lowest_z = min(vertex.z for vertex in centered_vertices)
bottom_vertices = [vertex for vertex in centered_vertices if vertex.z <= lowest_z + 1e-5]
if not bottom_vertices:
    raise RuntimeError('Could not find the bottom of the chair prototype')
bottom_center = sum(bottom_vertices, Vector()) / len(bottom_vertices)

shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None or shell.type != 'MESH':
    raise RuntimeError('Stand_Tier1_Shell is missing')
shell_matrix = shell.matrix_world
shell_vertices = [shell_matrix @ vertex.co for vertex in shell.data.vertices]
shell_faces = [list(poly.vertices) for poly in shell.data.polygons]
shell_tree = BVHTree.FromPolygons(shell_vertices, shell_faces, all_triangles=False, epsilon=0.0)

def kmeans_1d(values, k):
    ordered = sorted(values)
    centers = [ordered[min(len(ordered) - 1, round((i + 0.5) * len(ordered) / k))] for i in range(k)]
    for _ in range(60):
        sums = [0.0] * k
        counts = [0] * k
        boundaries = [(centers[i] + centers[i + 1]) * 0.5 for i in range(k - 1)]
        group = 0
        for value in ordered:
            while group < k - 1 and value > boundaries[group]:
                group += 1
            sums[group] += value
            counts[group] += 1
        updated = [sums[i] / counts[i] if counts[i] else centers[i] for i in range(k)]
        if max(abs(a - b) for a, b in zip(centers, updated)) < 1e-7:
            centers = updated
            break
        centers = updated
    return centers

def principal_xy(points):
    mx = sum(point.x for point in points) / len(points)
    my = sum(point.y for point in points) / len(points)
    xx = sum((point.x - mx) ** 2 for point in points) / len(points)
    yy = sum((point.y - my) ** 2 for point in points) / len(points)
    xy = sum((point.x - mx) * (point.y - my) for point in points) / len(points)
    angle = 0.5 * math.atan2(2.0 * xy, xx - yy)
    return Vector((math.cos(angle), math.sin(angle), 0.0)).normalized()

source_info = {}
for block, config in TARGETS.items():
    source = bpy.data.objects.get(f'Seats_Tier1_{block}')
    if source is None or source.type != 'MESH':
        raise RuntimeError(f'Required source mesh Seats_Tier1_{block} is missing')
    if any(re.fullmatch(rf'{block}-\d+-\d+', obj.name) for obj in bpy.context.scene.objects):
        raise RuntimeError(f'Block {block} already has individual seat objects')
    points = [source.matrix_world @ vertex.co for vertex in source.data.vertices]
    if not points:
        raise RuntimeError(f'Source block {block} has no vertices')

    # These Tier 1 blocks follow concentric row bands around the field.
    radii = [math.hypot(point.x, point.y) for point in points]
    centers = kmeans_1d(radii, len(config['counts']))
    row_groups = [[] for _ in centers]
    for point, radius in zip(points, radii):
        row_index = min(range(len(centers)), key=lambda index: abs(radius - centers[index]))
        row_groups[row_index].append(point)
    row_centers = [sum(group, Vector()) / len(group) for group in row_groups]
    order = sorted(range(len(row_groups)), key=lambda index: math.hypot(row_centers[index].x, row_centers[index].y))
    row_groups = [row_groups[index] for index in order]
    row_centers = [row_centers[index] for index in order]
    if any(not group for group in row_groups):
        raise RuntimeError(f'Could not separate all rows in block {block}')

    color_faces = []
    for poly in source.data.polygons:
        if poly.material_index not in (1, 2, 3, 4, 5):
            continue
        local_center = sum((source.data.vertices[index].co for index in poly.vertices), Vector()) / len(poly.vertices)
        color_faces.append((source.matrix_world @ local_center, poly.material_index))
    color_tree = None
    if color_faces:
        color_tree = KDTree(len(color_faces))
        for index, (position, _) in enumerate(color_faces):
            color_tree.insert(position, index)
        color_tree.balance()

    source_info[block] = {
        'source': source,
        'collections': list(source.users_collection),
        'rows': config['counts'],
        'row_groups': row_groups,
        'row_centers': row_centers,
        'color_faces': color_faces,
        'color_tree': color_tree,
        'first_row': config.get('first_row', 1),
    }

created_by_block = {block: [] for block in TARGETS}
up = Vector((0.0, 0.0, 1.0))
for block, config in TARGETS.items():
    info = source_info[block]
    for row_index, seat_count in enumerate(config['counts']):
        row_points = info['row_groups'][row_index]
        row_axis = principal_xy(row_points)
        previous = info['row_centers'][max(0, row_index - 1)]
        following = info['row_centers'][min(len(config['counts']) - 1, row_index + 1)]
        front = previous - following
        front.z = 0.0
        if front.length < 1e-6:
            center = info['row_centers'][row_index]
            front = Vector((-center.x, -center.y, 0.0))
        front.normalize()
        viewer_right = up.cross(front).normalized()
        if row_axis.dot(viewer_right) < 0:
            row_axis.negate()
        angle = math.atan2(front.y, front.x) - math.pi
        angle = math.atan2(math.sin(angle), math.cos(angle))
        rotation = Matrix.Rotation(angle, 3, 'Z')
        row_number = info['first_row'] + row_index
        row_center = info['row_centers'][row_index]
        row_floor_samples = []
        pending = []

        for column_from_right in range(seat_count):
            lateral = ((seat_count - 1) / 2.0 - column_from_right) * PITCH
            foot_center = row_center + row_axis * lateral
            hit = shell_tree.ray_cast(Vector((foot_center.x, foot_center.y, 100.0)), Vector((0.0, 0.0, -1.0)), 200.0)[0]
            floor_z = hit.z if hit is not None else None
            if floor_z is not None:
                row_floor_samples.append(floor_z)
            pending.append((column_from_right, foot_center, floor_z))

        if not row_floor_samples:
            raise RuntimeError(f'No tread surface found below any generated seat in block {block}, row {row_number}')
        row_floor = median(row_floor_samples)

        for column_from_right, foot_center, floor_z in pending:
            foot_center.z = floor_z if floor_z is not None else row_floor
            seat_origin = foot_center - rotation @ Vector((bottom_center.x, bottom_center.y, bottom_center.z))
            if 'left' in config:
                number = config['left'] - (seat_count - 1 - column_from_right)
            else:
                number = config['right'] + column_from_right
            seat_name = f'{block}-{row_number}-{number}'

            mesh = prototype_mesh.copy()
            mesh.name = f'{seat_name}_Mesh'
            for vertex in mesh.vertices:
                vertex.co -= prototype_center
            color_index = 3
            if info['color_tree']:
                color_index = info['color_faces'][info['color_tree'].find(foot_center)[1]][1]
            if color_index >= len(mesh.materials):
                raise RuntimeError(f'Chair prototype has no material slot {color_index} for {seat_name}')
            for poly in mesh.polygons:
                if poly.material_index == 3:
                    poly.material_index = color_index
            mesh.update()

            seat = bpy.data.objects.new(seat_name, mesh)
            seat.location = seat_origin
            seat.rotation_mode = 'XYZ'
            seat.rotation_euler = (0.0, 0.0, angle)
            seat.scale = prototype.scale.copy()
            seat.color = prototype.color
            for collection in info['collections']:
                collection.objects.link(seat)
            created_by_block[block].append(seat)

# Confirm the requested counts and naming before removing aggregate meshes.
for block, seats in created_by_block.items():
    config = TARGETS[block]
    expected = sum(config['counts'])
    if len(seats) != expected:
        raise RuntimeError(f'Block {block}: created {len(seats)} seats; expected {expected}')
    if len({seat.name for seat in seats}) != expected:
        raise RuntimeError(f'Block {block}: duplicate seat names')
    actual_rows = Counter(int(seat.name.split('-')[1]) for seat in seats)
    expected_rows = Counter({config.get('first_row', 1) + i: n for i, n in enumerate(config['counts'])})
    if actual_rows != expected_rows:
        raise RuntimeError(f'Block {block}: row counts do not match the requested pattern')

for info in source_info.values():
    source = info['source']
    source_mesh = source.data
    bpy.data.objects.remove(source, do_unlink=True)
    if source_mesh.users == 0:
        bpy.data.meshes.remove(source_mesh)

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Created independent chair objects by block:',
      {block: len(seats) for block, seats in created_by_block.items()},
      '; total=', sum(len(seats) for seats in created_by_block.values()),
      '; pitch=', PITCH, '; per-seat tread heights sampled; block placements unchanged.')
