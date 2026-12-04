import bpy
import math
import re
from collections import Counter
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

BLOCKS = {
    '135': {'rightmost': 311},
    '127': {'rightmost': 71},
}
ROW_COUNTS = [24] * 5 + [26] * 6 + [28] * 13
ROW_COUNT = 24
SEAT_PITCH = 0.45
ROW_RISE = 0.345
source_pattern = re.compile(r'^(135|127)-\d+-\d+$')

prototype = bpy.data.objects.get('chair')
if prototype is None or prototype.type != 'MESH':
    raise RuntimeError("Chair prototype 'chair' is missing")
prototype_mesh = prototype.data
prototype_bounds = [Vector(corner) for corner in prototype.bound_box]
prototype_center = Vector(tuple(
    (min(point[axis] for point in prototype_bounds) + max(point[axis] for point in prototype_bounds)) / 2.0
    for axis in range(3)
))
prototype_height = prototype.dimensions.z
prototype_vertices = [vertex.co.copy() - prototype_center for vertex in prototype_mesh.vertices]
lowest_local_z = min(vertex.z for vertex in prototype_vertices)
bottom_vertices = [vertex for vertex in prototype_vertices if vertex.z <= lowest_local_z + 1e-5]
bottom_center = sum(bottom_vertices, Vector()) / len(bottom_vertices)

data_by_block = {}
for block, config in BLOCKS.items():
    source = bpy.data.objects.get(f'Seats_Tier1_{block}')
    if source is None or source.type != 'MESH':
        raise RuntimeError(f'Missing aggregate source Seats_Tier1_{block}')
    existing = [obj.name for obj in bpy.data.objects if source_pattern.fullmatch(obj.name)]
    if existing:
        raise RuntimeError(f'Block {block} already has {len(existing)} individual seats')

    world_vertices = [source.matrix_world @ vertex.co for vertex in source.data.vertices]
    base_z = min(point.z for point in world_vertices)
    row_points = []
    row_centers = []
    for row_index in range(ROW_COUNT):
        level = base_z + row_index * ROW_RISE
        points = [point for point in world_vertices if abs(point.z - level) <= 0.006]
        if len(points) < 100:
            raise RuntimeError(f'Block {block}, row {row_index + 1}: only {len(points)} tread vertices at z={level:.4f}')
        row_points.append(points)
        row_centers.append(Vector((
            sum(point.x for point in points) / len(points),
            sum(point.y for point in points) / len(points),
            level + prototype_height / 2.0,
        )))

    color_faces = []
    for poly in source.data.polygons:
        if poly.material_index not in (1, 2, 3, 4, 5):
            continue
        local_center = sum((source.data.vertices[i].co for i in poly.vertices), Vector()) / len(poly.vertices)
        color_faces.append((source.matrix_world @ local_center, poly.material_index))
    if not color_faces:
        raise RuntimeError(f'Block {block} has no seat-color faces')
    color_tree = KDTree(len(color_faces))
    for index, (point, _) in enumerate(color_faces):
        color_tree.insert(point, index)
    color_tree.balance()

    data_by_block[block] = {
        'source': source,
        'source_mesh': source.data,
        'collections': list(source.users_collection),
        'base_z': base_z,
        'row_points': row_points,
        'row_centers': row_centers,
        'color_faces': color_faces,
        'color_tree': color_tree,
    }

created = {block: [] for block in BLOCKS}
up = Vector((0.0, 0.0, 1.0))
for block, config in BLOCKS.items():
    info = data_by_block[block]
    for row_index, seat_count in enumerate(ROW_COUNTS):
        points = info['row_points'][row_index]
        mean_x = sum(point.x for point in points) / len(points)
        mean_y = sum(point.y for point in points) / len(points)
        xx = sum((point.x - mean_x) ** 2 for point in points) / len(points)
        yy = sum((point.y - mean_y) ** 2 for point in points) / len(points)
        xy = sum((point.x - mean_x) * (point.y - mean_y) for point in points) / len(points)
        pca_angle = 0.5 * math.atan2(2.0 * xy, xx - yy)
        row_axis = Vector((math.cos(pca_angle), math.sin(pca_angle), 0.0)).normalized()

        previous = info['row_centers'][max(0, row_index - 1)]
        following = info['row_centers'][min(ROW_COUNT - 1, row_index + 1)]
        outward = following - previous
        outward.z = 0.0
        if outward.length < 1e-6:
            raise RuntimeError(f'Block {block}, row {row_index + 1}: could not determine row progression')
        outward.normalize()
        front = -outward
        viewer_right = up.cross(front).normalized()
        if row_axis.dot(viewer_right) < 0.0:
            row_axis.negate()

        # Same chair orientation as block 125: local -X faces the field.
        angle = math.atan2(front.y, front.x) - math.pi
        angle = math.atan2(math.sin(angle), math.cos(angle))
        rotation = Matrix.Rotation(angle, 3, 'Z')
        center = info['row_centers'][row_index]

        # Iterate in diagram order, left to right. Seat numbers rise toward the left.
        for column_left_to_right in range(seat_count):
            number = config['rightmost'] + seat_count - 1 - column_left_to_right
            lateral = (column_left_to_right - (seat_count - 1) / 2.0) * SEAT_PITCH
            foot_center = center + row_axis * lateral
            foot_center.z = info['base_z'] + row_index * ROW_RISE
            seat_origin = foot_center - rotation @ Vector((
                bottom_center.x * prototype.scale.x,
                bottom_center.y * prototype.scale.y,
                bottom_center.z * prototype.scale.z,
            ))

            color_index = info['color_faces'][info['color_tree'].find(foot_center)[1]][1]
            seat_name = f'{block}-{row_index + 1}-{number}'
            seat_mesh = prototype_mesh.copy()
            seat_mesh.name = f'{seat_name}_Mesh'
            for vertex in seat_mesh.vertices:
                vertex.co -= prototype_center
            for poly in seat_mesh.polygons:
                if poly.material_index == 3:
                    poly.material_index = color_index
            seat_mesh.update()

            seat = bpy.data.objects.new(seat_name, seat_mesh)
            seat.location = seat_origin
            seat.rotation_mode = 'XYZ'
            seat.rotation_euler = (0.0, 0.0, angle)
            seat.scale = prototype.scale.copy()
            seat.color = prototype.color
            for collection in info['collections']:
                collection.objects.link(seat)
            created[block].append(seat)

expected_row_counts = Counter({row + 1: count for row, count in enumerate(ROW_COUNTS)})
for block, seats in created.items():
    if len(seats) != sum(ROW_COUNTS):
        raise RuntimeError(f'Block {block}: created {len(seats)} seats, expected {sum(ROW_COUNTS)}')
    actual = Counter(int(seat.name.split('-')[1]) for seat in seats)
    if actual != expected_row_counts:
        raise RuntimeError(f'Block {block}: row seat counts do not match request')
    if any(len(seat.data.vertices) != len(prototype_mesh.vertices)
           or len(seat.data.polygons) != len(prototype_mesh.polygons) for seat in seats):
        raise RuntimeError(f'Block {block}: generated seat differs from chair prototype')

for info in data_by_block.values():
    source = info['source']
    source_mesh = info['source_mesh']
    bpy.data.objects.remove(source, do_unlink=True)
    if source_mesh.users == 0:
        bpy.data.meshes.remove(source_mesh)

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Created 135 and 127 as individual chair objects:',
      {block: len(seats) for block, seats in created.items()},
      'row counts=', ROW_COUNTS, 'pitch=', SEAT_PITCH)
