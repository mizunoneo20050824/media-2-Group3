import bpy
import math
import re
import bisect
from collections import Counter, defaultdict
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

BACKUP = bpy.path.abspath('//seat.blend.codex-backup-20261203-165405')
PITCH = 0.45
TREAD_Z = [
    1.4500, 1.7978, 2.1456, 2.4795, 2.8273, 3.1751, 3.5229, 3.8707,
    4.2046, 4.5524, 4.9002, 5.2480, 5.5958, 5.9297, 6.2775, 6.6253,
    6.9731, 7.3209, 7.6547, 8.0025, 8.3503, 8.6981, 9.0459, 9.3798,
]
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

if not bpy.path.abspath(BACKUP):
    raise RuntimeError(f'Original seat layout backup is unavailable: {BACKUP}')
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
    raise RuntimeError('Could not determine the chair base')
bottom_center = sum(bottom_vertices, Vector()) / len(bottom_vertices)

# Bring back only the source aggregates from the automatic backup made before
# the first edit. Their support vertices identify the row centers accurately.
source_names = [f'Seats_Tier1_{block}' for block in TARGETS]
with bpy.data.libraries.load(BACKUP, link=False) as (data_from, data_to):
    available = set(data_from.objects)
    missing = [name for name in source_names if name not in available]
    if missing:
        raise RuntimeError(f'Original row source objects are missing from backup: {missing}')
    data_to.objects = source_names
sources = {obj.name.rsplit('_', 1)[-1]: obj for obj in data_to.objects if obj is not None}
if set(sources) != set(TARGETS):
    raise RuntimeError(f'Could not restore all original row sources: {sorted(sources)}')

# The current generated chairs were placed from mixed row bands. Keep their
# collections for the corrected chairs, then remove them before rebuilding.
seat_pattern = re.compile(r'^(117|118|121|122|140|141|142|143|144|145|116|146|101|115)-\d+-\d+$')
old_seats = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH' and seat_pattern.fullmatch(obj.name)]
if not old_seats:
    raise RuntimeError('The generated Tier 1 seats to be corrected were not found')
target_collections = list(old_seats[0].users_collection)
if not target_collections:
    target_collections = [bpy.context.scene.collection]
for obj in old_seats:
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)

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
    source = sources[block]
    points = [source.matrix_world @ vertex.co for vertex in source.data.vertices]
    first_row = config.get('first_row', 1)
    support_by_row = {first_row + i: [] for i in range(len(config['counts']))}
    for point in points:
        insertion = bisect.bisect_left(TREAD_Z, point.z)
        candidates = [i for i in (insertion - 1, insertion) if 0 <= i < len(TREAD_Z)]
        if candidates:
            nearest = min(candidates, key=lambda i: abs(point.z - TREAD_Z[i]))
            row_number = nearest + 1
            if row_number in support_by_row and abs(point.z - TREAD_Z[nearest]) <= 0.012:
                support_by_row[row_number].append(point)
    row_support = []
    for row_index, _ in enumerate(config['counts']):
        row_number = first_row + row_index
        floor_z = TREAD_Z[row_number - 1]
        support = support_by_row[row_number]
        if len(support) < 40:
            raise RuntimeError(f'Block {block}, named row {row_number}: only {len(support)} source support vertices at its tread')
        center = sum(support, Vector()) / len(support)
        row_support.append({'points': support, 'center': center, 'floor_z': floor_z})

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
        'rows': config['counts'],
        'first_row': first_row,
        'right': config.get('right'),
        'left': config.get('left'),
        'row_support': row_support,
        'color_faces': color_faces,
        'color_tree': color_tree,
    }

created = defaultdict(list)
up = Vector((0.0, 0.0, 1.0))
for block, config in TARGETS.items():
    info = source_info[block]
    for row_index, seat_count in enumerate(config['counts']):
        row = info['row_support'][row_index]
        row_axis = principal_xy(row['points'])
        previous = info['row_support'][max(0, row_index - 1)]['center']
        following = info['row_support'][min(len(config['counts']) - 1, row_index + 1)]['center']
        front = previous - following
        front.z = 0.0
        if front.length < 1e-6:
            front = Vector((-row['center'].x, -row['center'].y, 0.0))
        front.normalize()
        viewer_right = up.cross(front).normalized()
        if row_axis.dot(viewer_right) < 0.0:
            row_axis.negate()
        angle = math.atan2(front.y, front.x) - math.pi
        angle = math.atan2(math.sin(angle), math.cos(angle))
        rotation = Matrix.Rotation(angle, 3, 'Z')
        row_number = info['first_row'] + row_index

        for column_from_right in range(seat_count):
            lateral = ((seat_count - 1) / 2.0 - column_from_right) * PITCH
            foot_center = row['center'] + row_axis * lateral
            # The object's row number is authoritative: every chair in this row
            # rests at the height of that same numbered tread.
            foot_center.z = row['floor_z']
            if info['left'] is not None:
                number = info['left'] - (seat_count - 1 - column_from_right)
            else:
                number = info['right'] + column_from_right
            seat_name = f'{block}-{row_number}-{number}'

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
            for collection in target_collections:
                collection.objects.link(seat)
            created[block].append(seat)

# Verify every row name and row height before replacing the broken layout.
bpy.context.view_layer.update()
for block, seats in created.items():
    config = TARGETS[block]
    expected_rows = Counter({config.get('first_row', 1) + i: count for i, count in enumerate(config['counts'])})
    row_counts = Counter(int(seat.name.split('-')[1]) for seat in seats)
    if len(seats) != sum(config['counts']) or row_counts != expected_rows:
        raise RuntimeError(f'Block {block}: generated row counts do not match the instructions')
    for seat in seats:
        row_number = int(seat.name.split('-')[1])
        matrix_world = seat.matrix_world
        lowest = min((matrix_world @ vertex.co).z for vertex in seat.data.vertices)
        expected_floor = TREAD_Z[row_number - 1]
        if abs(lowest - expected_floor) > 0.002:
            raise RuntimeError(f'{seat.name} is not sitting on the floor for row {row_number}')

# Remove the temporary, unlinked aggregate objects imported from the backup.
for source in sources.values():
    mesh = source.data
    if source.users == 0:
        bpy.data.objects.remove(source)
    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Corrected row placement from named tread levels:',
      {block: len(seats) for block, seats in created.items()},
      '; total=', sum(len(seats) for seats in created.values()),
      '; all row Z values match their numbered tread; pitch=', PITCH)
