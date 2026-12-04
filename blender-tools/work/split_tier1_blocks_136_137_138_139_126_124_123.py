import bpy
import math
import re
from collections import Counter
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

BLOCKS = {
    '136': {'rows': [14] * 4 + [16] * 9 + [18] * 9 + [20] * 2, 'rightmost': 341, 'mode': 'tread24'},
    '126': {'rows': [14] * 4 + [16] * 9 + [18] * 9 + [20] * 2, 'rightmost': 51, 'mode': 'tread24'},
    '137': {'rows': [12] * 5 + [13] * 6 + [14] * 2 + [28] * 11, 'rightmost': 361, 'mode': 'tread24', 'front_left': 13},
    '139': {'rows': [12] * 4 + [13] * 6 + [14] * 14, 'leftmost': 14, 'mode': 'tread24'},
    '123': {'rows': [12] * 4 + [13] * 6 + [14] * 14, 'rightmost': 201, 'mode': 'tread24'},
    '138': {'rows': [14] * 14, 'rightmost': 391, 'mode': 'fit14'},
    '124': {'rows': [14] * 14, 'rightmost': 1, 'mode': 'fit14'},
}
SEAT_PITCH = 0.45
ROW_RISE = 0.345
source_name_pattern = re.compile(r'^(136|137|138|139|126|124|123)-\d+-\d+$')

prototype = bpy.data.objects.get('chair')
if prototype is None or prototype.type != 'MESH' or not prototype.data.polygons:
    raise RuntimeError("Required chair prototype 'chair' is missing or empty")
prototype_mesh = prototype.data
prototype_bounds = [Vector(corner) for corner in prototype.bound_box]
prototype_center = Vector(tuple(
    (min(point[axis] for point in prototype_bounds) + max(point[axis] for point in prototype_bounds)) / 2.0
    for axis in range(3)
))
prototype_height = prototype.dimensions.z
centered_vertices = [vertex.co.copy() - prototype_center for vertex in prototype_mesh.vertices]
lowest_local_z = min(vertex.z for vertex in centered_vertices)
bottom_vertices = [vertex for vertex in centered_vertices if vertex.z <= lowest_local_z + 1e-5]
bottom_center = sum(bottom_vertices, Vector()) / len(bottom_vertices)

def pca_axis(points):
    mean_x = sum(p.x for p in points) / len(points)
    mean_y = sum(p.y for p in points) / len(points)
    xx = sum((p.x - mean_x) ** 2 for p in points) / len(points)
    yy = sum((p.y - mean_y) ** 2 for p in points) / len(points)
    xy = sum((p.x - mean_x) * (p.y - mean_y) for p in points) / len(points)
    angle = 0.5 * math.atan2(2.0 * xy, xx - yy)
    return Vector((math.cos(angle), math.sin(angle), 0.0)).normalized()

def kmeans_1d(values, k):
    ordered = sorted(values)
    centers = [ordered[min(len(ordered) - 1, round((i + 0.5) * len(ordered) / k))] for i in range(k)]
    for _ in range(50):
        sums = [0.0] * k
        counts = [0] * k
        boundaries = [(centers[i] + centers[i + 1]) / 2.0 for i in range(k - 1)]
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

data = {}
for block, cfg in BLOCKS.items():
    source = bpy.data.objects.get(f'Seats_Tier1_{block}')
    if source is None or source.type != 'MESH':
        raise RuntimeError(f'Missing source mesh Seats_Tier1_{block}')
    if any(source_name_pattern.fullmatch(obj.name) for obj in bpy.data.objects):
        raise RuntimeError(f'At least one target block already has individual seat objects')

    world_vertices = [source.matrix_world @ vertex.co for vertex in source.data.vertices]
    row_count = len(cfg['rows'])
    min_z = min(point.z for point in world_vertices)
    row_centers = []
    row_points = []

    if cfg['mode'] == 'tread24':
        for row_index in range(row_count):
            level = min_z + row_index * ROW_RISE
            points = [point for point in world_vertices if abs(point.z - level) <= 0.006]
            if len(points) < 100:
                raise RuntimeError(f'Block {block}, row {row_index + 1}: could not locate tread base ({len(points)} vertices)')
            row_points.append(points)
            row_centers.append(Vector((sum(p.x for p in points) / len(points),
                                      sum(p.y for p in points) / len(points),
                                      level + prototype_height / 2.0)))
        row_rises = [ROW_RISE] * row_count
    else:
        # These two 14-row blocks are shorter. Find each row's horizontal
        # position from its source geometry, then fit equal row levels to its
        # existing vertical span using the chair height.
        overall_center = sum(world_vertices, Vector()) / len(world_vertices)
        major = pca_axis(world_vertices)
        minor = Vector((-major.y, major.x, 0.0))
        projected = [(p.x - overall_center.x) * minor.x + (p.y - overall_center.y) * minor.y
                     for p in world_vertices]
        centers_1d = kmeans_1d(projected, row_count)
        groups = [[] for _ in range(row_count)]
        for point, value in zip(world_vertices, projected):
            row_index = min(range(row_count), key=lambda i: abs(value - centers_1d[i]))
            groups[row_index].append(point)
        outward = Vector((overall_center.x, overall_center.y, 0.0)).normalized()
        groups.sort(key=lambda group: (sum(p.x for p in group) / len(group)) * outward.x
                                      + (sum(p.y for p in group) / len(group)) * outward.y)
        max_z = max(point.z for point in world_vertices)
        row_rise = (max_z - min_z - prototype_height) / max(row_count - 1, 1)
        if row_rise <= 0:
            raise RuntimeError(f'Block {block}: invalid fitted row rise {row_rise}')
        for row_index, points in enumerate(groups):
            row_points.append(points)
            row_centers.append(Vector((sum(p.x for p in points) / len(points),
                                      sum(p.y for p in points) / len(points),
                                      min_z + row_index * row_rise + prototype_height / 2.0)))
        row_rises = [row_rise] * row_count

    color_faces = []
    for poly in source.data.polygons:
        if poly.material_index not in (1, 2, 3, 4, 5):
            continue
        local_center = sum((source.data.vertices[i].co for i in poly.vertices), Vector()) / len(poly.vertices)
        color_faces.append((source.matrix_world @ local_center, poly.material_index))
    color_tree = None
    if color_faces:
        color_tree = KDTree(len(color_faces))
        for index, (point, _) in enumerate(color_faces):
            color_tree.insert(point, index)
        color_tree.balance()
    data[block] = {'source': source, 'source_mesh': source.data,
                   'collections': list(source.users_collection), 'min_z': min_z,
                   'row_centers': row_centers, 'row_points': row_points,
                   'row_rises': row_rises, 'color_faces': color_faces,
                   'color_tree': color_tree}

created = {block: [] for block in BLOCKS}
up = Vector((0.0, 0.0, 1.0))
for block, cfg in BLOCKS.items():
    info = data[block]
    max_count = max(cfg['rows'])
    for row_index, seat_count in enumerate(cfg['rows']):
        points = info['row_points'][row_index]
        row_axis = pca_axis(points)
        before = info['row_centers'][max(0, row_index - 1)]
        after = info['row_centers'][min(len(cfg['rows']) - 1, row_index + 1)]
        outward = after - before
        outward.z = 0.0
        if outward.length < 1e-6:
            outward = Vector((info['row_centers'][row_index].x,
                              info['row_centers'][row_index].y, 0.0))
        outward.normalize()
        front = -outward
        viewer_right = up.cross(front).normalized()
        if row_axis.dot(viewer_right) < 0.0:
            row_axis.negate()
        angle = math.atan2(front.y, front.x) - math.pi
        angle = math.atan2(math.sin(angle), math.cos(angle))
        center = info['row_centers'][row_index]

        alignment_shift = 0.0
        if row_index < cfg.get('front_left', 0):
            alignment_shift = -((max_count - seat_count) * SEAT_PITCH) / 2.0

        for column_left_to_right in range(seat_count):
            if 'leftmost' in cfg:
                seat_number = cfg['leftmost'] - (seat_count - 1 - column_left_to_right)
            else:
                seat_number = cfg['rightmost'] + seat_count - 1 - column_left_to_right
            lateral = (column_left_to_right - (seat_count - 1) / 2.0) * SEAT_PITCH + alignment_shift
            foot_center = center + row_axis * lateral
            foot_center.z = info['min_z'] + row_index * info['row_rises'][row_index]
            seat_origin = foot_center - Matrix.Rotation(angle, 3, 'Z') @ Vector((
                bottom_center.x * prototype.scale.x,
                bottom_center.y * prototype.scale.y,
                bottom_center.z * prototype.scale.z,
            ))

            color_index = 3
            if info['color_tree']:
                color_index = info['color_faces'][info['color_tree'].find(foot_center)[1]][1]
            seat_name = f'{block}-{row_index + 1}-{seat_number}'
            mesh = prototype_mesh.copy()
            mesh.name = f'{seat_name}_Mesh'
            for vertex in mesh.vertices:
                vertex.co -= prototype_center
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
    counts = Counter(int(seat.name.split('-')[1]) for seat in seats)
    expected = Counter({row + 1: count for row, count in enumerate(BLOCKS[block]['rows'])})
    if counts != expected or len(seats) != sum(BLOCKS[block]['rows']):
        raise RuntimeError(f'Block {block}: generated row counts differ from the request')
    if any(len(seat.data.vertices) != len(prototype_mesh.vertices)
           or len(seat.data.polygons) != len(prototype_mesh.polygons) for seat in seats):
        raise RuntimeError(f'Block {block}: chair mesh does not match prototype')

for info in data.values():
    source = info['source']
    source_mesh = info['source_mesh']
    bpy.data.objects.remove(source, do_unlink=True)
    if source_mesh.users == 0:
        bpy.data.meshes.remove(source_mesh)

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Created requested independent seat objects:', {block: len(seats) for block, seats in created.items()},
      '; total=', sum(len(seats) for seats in created.values()),
      '; 137 front 13 rows shifted left; 139 numbering starts at leftmost 14.')
