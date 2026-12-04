import bpy
import math
import re
import bisect
from collections import Counter, defaultdict
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

PITCH = 0.45
TREAD_Z = [
    1.4500, 1.7978, 2.1456, 2.4795, 2.8273, 3.1751, 3.5229, 3.8707,
    4.2046, 4.5524, 4.9002, 5.2480, 5.5958, 5.9297, 6.2775, 6.6253,
    6.9731, 7.3209, 7.6547, 8.0025, 8.3503, 8.6981, 9.0459, 9.3798,
]
BASE_COUNTS = [24] * 22
TARGETS = {
    '105': {'counts': BASE_COUNTS.copy(), 'right': 101},
    '106': {'counts': BASE_COUNTS.copy(), 'right': 131},
    '107': {'counts': BASE_COUNTS.copy(), 'right': 161},
    '109': {'counts': BASE_COUNTS.copy(), 'right': 221},
    '110': {'counts': BASE_COUNTS.copy(), 'right': 251},
    '111': {'counts': BASE_COUNTS.copy(), 'right': 281},
    '112': {'counts': [24] * 3 + [26] * 6 + [28] * 13, 'right': 311},
    '113': {'counts': [14] * 2 + [16] * 9 + [18] * 9 + [20] * 2, 'right': 341},
}
FIRST_ROW = 3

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
    raise RuntimeError('Could not determine the bottom of the chair prototype')
bottom_center = sum(bottom_vertices, Vector()) / len(bottom_vertices)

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
        raise RuntimeError(f'Source mesh for block {block} is empty')

    # Group source support vertices once by the explicitly named tread height.
    support_by_row = {row: [] for row in range(FIRST_ROW, 25)}
    for point in points:
        insertion = bisect.bisect_left(TREAD_Z, point.z)
        candidates = [index for index in (insertion - 1, insertion) if 0 <= index < len(TREAD_Z)]
        if candidates:
            level_index = min(candidates, key=lambda index: abs(point.z - TREAD_Z[index]))
            row_number = level_index + 1
            if row_number in support_by_row and abs(point.z - TREAD_Z[level_index]) <= 0.012:
                support_by_row[row_number].append(point)

    rows = []
    for row_number in range(FIRST_ROW, 25):
        support = support_by_row[row_number]
        if len(support) < 40:
            raise RuntimeError(f'Block {block}, row {row_number}: only {len(support)} support vertices at its named tread')
        rows.append({
            'number': row_number,
            'points': support,
            'center': sum(support, Vector()) / len(support),
            'floor_z': TREAD_Z[row_number - 1],
        })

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
        'counts': config['counts'],
        'right': config['right'],
        'rows': rows,
        'color_faces': color_faces,
        'color_tree': color_tree,
    }

created = defaultdict(list)
up = Vector((0.0, 0.0, 1.0))
for block, config in TARGETS.items():
    info = source_info[block]
    for row_index, seat_count in enumerate(config['counts']):
        row = info['rows'][row_index]
        previous = info['rows'][max(0, row_index - 1)]['center']
        following = info['rows'][min(len(info['rows']) - 1, row_index + 1)]['center']
        front = previous - following
        front.z = 0.0
        if front.length < 1e-6:
            front = Vector((-row['center'].x, -row['center'].y, 0.0))
        front.normalize()

        row_axis = principal_xy(row['points'])
        viewer_right = up.cross(front).normalized()
        if row_axis.dot(viewer_right) < 0.0:
            row_axis.negate()
        angle = math.atan2(front.y, front.x) - math.pi
        angle = math.atan2(math.sin(angle), math.cos(angle))
        rotation = Matrix.Rotation(angle, 3, 'Z')

        for column_from_right in range(seat_count):
            lateral = ((seat_count - 1) / 2.0 - column_from_right) * PITCH
            foot_center = row['center'] + row_axis * lateral
            # Object-name row number controls the actual tread height.
            foot_center.z = row['floor_z']
            number = config['right'] + column_from_right
            seat_name = f'{block}-{row["number"]}-{number}'

            mesh = prototype_mesh.copy()
            mesh.name = f'{seat_name}_Mesh'
            for vertex in mesh.vertices:
                vertex.co -= prototype_center
            color_index = 3
            if info['color_tree']:
                color_index = info['color_faces'][info['color_tree'].find(foot_center)[1]][1]
            if color_index >= len(mesh.materials):
                raise RuntimeError(f'Chair prototype lacks material slot {color_index} for {seat_name}')
            for poly in mesh.polygons:
                if poly.material_index == 3:
                    poly.material_index = color_index
            mesh.update()

            seat = bpy.data.objects.new(seat_name, mesh)
            seat.location = foot_center - rotation @ bottom_center
            seat.rotation_mode = 'XYZ'
            seat.rotation_euler = (0.0, 0.0, angle)
            seat.scale = prototype.scale.copy()
            seat.color = prototype.color
            for collection in info['collections']:
                collection.objects.link(seat)
            created[block].append(seat)

# Check exact row counts, names, and tread contact before replacing source meshes.
bpy.context.view_layer.update()
for block, seats in created.items():
    config = TARGETS[block]
    expected = sum(config['counts'])
    expected_rows = Counter({FIRST_ROW + i: count for i, count in enumerate(config['counts'])})
    actual_rows = Counter(int(seat.name.split('-')[1]) for seat in seats)
    if len(seats) != expected or len({seat.name for seat in seats}) != expected or actual_rows != expected_rows:
        raise RuntimeError(f'Block {block}: count, row distribution, or object names are incorrect')
    for seat in seats:
        row_number = int(seat.name.split('-')[1])
        matrix_world = seat.matrix_world
        bottom = min((matrix_world @ vertex.co).z for vertex in seat.data.vertices)
        if abs(bottom - TREAD_Z[row_number - 1]) > 0.002:
            raise RuntimeError(f'{seat.name} is not on the floor of its named row: {bottom:.4f}')

for info in source_info.values():
    source = info['source']
    mesh = source.data
    bpy.data.objects.remove(source, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Created named, independent seats for blocks:',
      {block: len(seats) for block, seats in created.items()},
      '; total=', sum(len(seats) for seats in created.values()),
      '; rows 3–24 placed at their matching tread heights; pitch=', PITCH)
