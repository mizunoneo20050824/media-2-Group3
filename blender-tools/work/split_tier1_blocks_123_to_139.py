import bpy
import math
import re
from collections import Counter
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

BLOCKS = {
    '135': {'rows': [24] * 5 + [26] * 6 + [28] * 13, 'right': 311},
    '127': {'rows': [24] * 5 + [26] * 6 + [28] * 13, 'right': 71},
    '136': {'rows': [14] * 4 + [16] * 9 + [18] * 9 + [20] * 2, 'right': 341},
    '126': {'rows': [14] * 4 + [16] * 9 + [18] * 9 + [20] * 2, 'right': 51},
    '137': {'rows': [12] * 5 + [13] * 6 + [14] * 2 + [28] * 11, 'right': 361, 'front_left': 13},
    '138': {'rows': [14] * 14, 'right': 391},
    '124': {'rows': [14] * 14, 'right': 1},
    '139': {'rows': [12] * 4 + [13] * 6 + [14] * 14, 'left': 14},
    '123': {'rows': [12] * 4 + [13] * 6 + [14] * 14, 'right': 201},
}
PITCH = 0.45
source_pattern = re.compile(r'^(135|136|137|138|139|127|126|124|123)-\d+-\d+$')

prototype = bpy.data.objects.get('chair')
if prototype is None or prototype.type != 'MESH' or not prototype.data.polygons:
    raise RuntimeError("Required mesh prototype 'chair' is missing or empty")
prototype_mesh = prototype.data
prototype_bounds = [Vector(corner) for corner in prototype.bound_box]
prototype_center = Vector(tuple(
    (min(v[axis] for v in prototype_bounds) + max(v[axis] for v in prototype_bounds)) / 2.0
    for axis in range(3)
))
centered_vertices = [v.co.copy() - prototype_center for v in prototype_mesh.vertices]
lowest_z = min(v.z for v in centered_vertices)
bottom_vertices = [v for v in centered_vertices if v.z <= lowest_z + 1e-5]
bottom_center = sum(bottom_vertices, Vector()) / len(bottom_vertices)
chair_height = (max(v.z for v in centered_vertices) - lowest_z) * abs(prototype.scale.z)

def kmeans_1d(values, k):
    ordered = sorted(values)
    centers = [ordered[min(len(ordered) - 1, round((i + 0.5) * len(ordered) / k))] for i in range(k)]
    for _ in range(50):
        sums = [0.0] * k
        counts = [0] * k
        boundaries = [(centers[i] + centers[i + 1]) * 0.5 for i in range(k - 1)]
        cluster = 0
        for value in ordered:
            while cluster < k - 1 and value > boundaries[cluster]:
                cluster += 1
            sums[cluster] += value
            counts[cluster] += 1
        updated = [sums[i] / counts[i] if counts[i] else centers[i] for i in range(k)]
        if max(abs(a - b) for a, b in zip(centers, updated)) < 1e-7:
            centers = updated
            break
        centers = updated
    return centers

def principal_xy(points):
    mx = sum(p.x for p in points) / len(points)
    my = sum(p.y for p in points) / len(points)
    xx = sum((p.x - mx) ** 2 for p in points) / len(points)
    yy = sum((p.y - my) ** 2 for p in points) / len(points)
    xy = sum((p.x - mx) * (p.y - my) for p in points) / len(points)
    angle = 0.5 * math.atan2(2.0 * xy, xx - yy)
    return Vector((math.cos(angle), math.sin(angle), 0.0)).normalized()

source_info = {}
for block, cfg in BLOCKS.items():
    source = bpy.data.objects.get(f'Seats_Tier1_{block}')
    if source is None or source.type != 'MESH':
        raise RuntimeError(f"Required source mesh Seats_Tier1_{block} is missing")
    existing = [o.name for o in bpy.data.objects if source_pattern.fullmatch(o.name) and o.name.startswith(block + '-')]
    if existing:
        raise RuntimeError(f'Block {block} already has {len(existing)} individual seat objects')

    rows = len(cfg['rows'])
    points = [source.matrix_world @ vertex.co for vertex in source.data.vertices]
    mean = sum(points, Vector()) / len(points)
    major = principal_xy(points)
    minor = Vector((-major.y, major.x, 0.0))
    projections = [(point.x - mean.x) * minor.x + (point.y - mean.y) * minor.y for point in points]
    centers = kmeans_1d(projections, rows)
    row_groups = [[] for _ in range(rows)]
    for point, projection in zip(points, projections):
        row_index = min(range(rows), key=lambda i: abs(projection - centers[i]))
        row_groups[row_index].append(point)
    row_centers = [sum(group, Vector()) / len(group) for group in row_groups]

    outward = Vector((mean.x, mean.y, 0.0)).normalized()
    row_order = sorted(range(rows), key=lambda i: row_centers[i].dot(outward))
    row_centers = [row_centers[i] for i in row_order]
    row_groups = [row_groups[i] for i in row_order]

    min_z = min(point.z for point in points)
    max_z = max(point.z for point in points)
    row_rise = (max_z - min_z - chair_height) / max(rows - 1, 1)
    if row_rise <= 0:
        raise RuntimeError(f'Invalid row rise for block {block}: {row_rise}')

    color_faces = []
    for poly in source.data.polygons:
        if poly.material_index not in (1, 2, 3, 4, 5):
            continue
        local_center = sum((source.data.vertices[i].co for i in poly.vertices), Vector()) / len(poly.vertices)
        color_faces.append((source.matrix_world @ local_center, poly.material_index))
    color_tree = None
    if color_faces:
        color_tree = KDTree(len(color_faces))
        for i, (position, _) in enumerate(color_faces):
            color_tree.insert(position, i)
        color_tree.balance()

    source_info[block] = {
        'source': source,
        'base_z': min_z,
        'row_rise': row_rise,
        'row_centers': row_centers,
        'row_groups': row_groups,
        'color_faces': color_faces,
        'color_tree': color_tree,
        'collections': list(source.users_collection),
    }

created = {block: [] for block in BLOCKS}
up = Vector((0.0, 0.0, 1.0))
for block, cfg in BLOCKS.items():
    info = source_info[block]
    max_count = max(cfg['rows'])
    for row_index, seat_count in enumerate(cfg['rows']):
        row_points = info['row_groups'][row_index]
        row_axis = principal_xy(row_points)
        previous = info['row_centers'][max(0, row_index - 1)]
        following = info['row_centers'][min(len(cfg['rows']) - 1, row_index + 1)]
        outward = following - previous
        outward.z = 0.0
        if outward.length < 1e-6:
            outward = Vector((info['row_centers'][row_index].x,
                              info['row_centers'][row_index].y, 0.0))
        outward.normalize()
        front = -outward
        viewer_right = up.cross(front).normalized()
        if row_axis.dot(viewer_right) < 0:
            row_axis.negate()
        angle = math.atan2(front.y, front.x) - math.pi
        angle = math.atan2(math.sin(angle), math.cos(angle))
        rotation = Matrix.Rotation(angle, 3, 'Z')

        # Block 137's first 13 rows mirror block 125 by sitting toward the left.
        alignment_shift = 0.0
        if row_index < cfg.get('front_left', 0):
            alignment_shift = -((max_count - seat_count) * PITCH) / 2.0

        for column_from_right in range(seat_count):
            lateral = ((seat_count - 1) / 2.0 - column_from_right) * PITCH + alignment_shift
            foot_center = info['row_centers'][row_index] + row_axis * lateral
            foot_center.z = info['base_z'] + row_index * info['row_rise']
            seat_origin = foot_center - rotation @ Vector((
                bottom_center.x * prototype.scale.x,
                bottom_center.y * prototype.scale.y,
                bottom_center.z * prototype.scale.z,
            ))

            if 'left' in cfg:
                seat_number = cfg['left'] - (seat_count - 1 - column_from_right)
            else:
                seat_number = cfg['right'] + column_from_right
            seat_name = f'{block}-{row_index + 1}-{seat_number}'
            mesh = prototype_mesh.copy()
            mesh.name = f'{seat_name}_Mesh'
            for vertex in mesh.vertices:
                vertex.co -= prototype_center
            color_index = 3
            if info['color_tree']:
                color_index = info['color_faces'][info['color_tree'].find(foot_center)[1]][1]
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
            created[block].append(seat)

for block, seats in created.items():
    expected = sum(BLOCKS[block]['rows'])
    if len(seats) != expected:
        raise RuntimeError(f'Block {block}: created {len(seats)} seats, expected {expected}')
    names = [seat.name for seat in seats]
    if len(set(names)) != expected:
        raise RuntimeError(f'Block {block}: duplicate seat object names')
    counts = Counter(int(name.split('-')[1]) for name in names)
    expected_counts = Counter({row + 1: count for row, count in enumerate(BLOCKS[block]['rows'])})
    if counts != expected_counts:
        raise RuntimeError(f'Block {block}: row counts do not match requested counts')

# Replace aggregate sources only after all requested individual seat objects exist.
for info in source_info.values():
    source = info['source']
    mesh = source.data
    bpy.data.objects.remove(source, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Created independent seat objects by block:',
      {block: len(seats) for block, seats in created.items()},
      '; total=', sum(len(seats) for seats in created.values()),
      '; pitch=', PITCH, '; row heights fitted to each source block; block positions unchanged.')
