import bpy
import math
import re
from collections import Counter
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

RESTORE_BLEND = bpy.data.filepath + '.codex-backup-20261130-172946'
BLOCKS = {
    '138': {'rightmost': 391},
    '124': {'rightmost': 1},
}
ROW_RISE = 0.345
ROW_COUNT = 11
FIRST_ROW_NUMBER = 14
SEATS_PER_ROW = 14
PITCH = 0.45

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
centered_vertices = [vertex.co.copy() - prototype_center for vertex in prototype_mesh.vertices]
lowest_local_z = min(vertex.z for vertex in centered_vertices)
bottom_vertices = [vertex for vertex in centered_vertices if vertex.z <= lowest_local_z + 1e-5]
bottom_center = sum(bottom_vertices, Vector()) / len(bottom_vertices)

# Re-introduce the original combined source meshes from the pre-split backup.
with bpy.data.libraries.load(RESTORE_BLEND, link=False) as (data_from, data_to):
    wanted = [f'Seats_Tier1_{block}' for block in BLOCKS]
    missing = [name for name in wanted if name not in data_from.objects]
    if missing:
        raise RuntimeError(f'Original source objects missing from backup: {missing}')
    data_to.objects = wanted
sources = {obj.name: obj for obj in data_to.objects if obj is not None}
for source in sources.values():
    if not source.users_collection:
        bpy.context.scene.collection.objects.link(source)

# Remove the incorrectly-created 14-row versions of these two blocks.
old_seat_re = re.compile(r'^(138|124)-\d+-\d+$')
for obj in list(bpy.data.objects):
    if old_seat_re.fullmatch(obj.name):
        mesh = obj.data if obj.type == 'MESH' else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)

# Match the center height of each row exactly to block 131.
row_z = {}
for row in range(FIRST_ROW_NUMBER, FIRST_ROW_NUMBER + ROW_COUNT):
    peers = [obj for obj in bpy.context.scene.objects
             if obj.type == 'MESH' and obj.name.startswith(f'131-{row}-')]
    if not peers:
        raise RuntimeError(f'Could not find block 131 row {row} for height reference')
    row_z[row] = sum(obj.location.z for obj in peers) / len(peers)

created = {block: [] for block in BLOCKS}
up = Vector((0.0, 0.0, 1.0))
for block, config in BLOCKS.items():
    source = sources[f'Seats_Tier1_{block}']
    source_mesh = source.data
    source_vertices = [source.matrix_world @ vertex.co for vertex in source_mesh.vertices]
    base_z = min(point.z for point in source_vertices)
    row_points = []
    row_centers = []

    for row_index in range(ROW_COUNT):
        level = base_z + row_index * ROW_RISE
        points = [point for point in source_vertices if abs(point.z - level) <= 0.02]
        if len(points) < 32:
            raise RuntimeError(f'Block {block}, row {FIRST_ROW_NUMBER + row_index}: source tread points not found')
        row_points.append(points)
        row_centers.append(Vector((
            sum(point.x for point in points) / len(points),
            sum(point.y for point in points) / len(points),
            row_z[FIRST_ROW_NUMBER + row_index],
        )))

    color_faces = []
    for poly in source_mesh.polygons:
        if poly.material_index not in (1, 2, 3, 4, 5):
            continue
        local_center = sum((source_mesh.vertices[i].co for i in poly.vertices), Vector()) / len(poly.vertices)
        color_faces.append((source.matrix_world @ local_center, poly.material_index))
    color_tree = None
    if color_faces:
        color_tree = KDTree(len(color_faces))
        for index, (point, _) in enumerate(color_faces):
            color_tree.insert(point, index)
        color_tree.balance()

    for row_index in range(ROW_COUNT):
        points = row_points[row_index]
        mean_x = sum(point.x for point in points) / len(points)
        mean_y = sum(point.y for point in points) / len(points)
        xx = sum((point.x - mean_x) ** 2 for point in points) / len(points)
        yy = sum((point.y - mean_y) ** 2 for point in points) / len(points)
        xy = sum((point.x - mean_x) * (point.y - mean_y) for point in points) / len(points)
        angle_axis = 0.5 * math.atan2(2.0 * xy, xx - yy)
        row_axis = Vector((math.cos(angle_axis), math.sin(angle_axis), 0.0)).normalized()

        before = row_centers[max(0, row_index - 1)]
        after = row_centers[min(ROW_COUNT - 1, row_index + 1)]
        outward = after - before
        outward.z = 0.0
        if outward.length < 1e-6:
            raise RuntimeError(f'Block {block}, row {FIRST_ROW_NUMBER + row_index}: row direction not found')
        outward.normalize()
        front = -outward
        viewer_right = up.cross(front).normalized()
        if row_axis.dot(viewer_right) < 0.0:
            row_axis.negate()

        angle = math.atan2(front.y, front.x) - math.pi
        angle = math.atan2(math.sin(angle), math.cos(angle))
        rotation = Matrix.Rotation(angle, 3, 'Z')
        row_number = FIRST_ROW_NUMBER + row_index

        for column_left_to_right in range(SEATS_PER_ROW):
            number = config['rightmost'] + SEATS_PER_ROW - 1 - column_left_to_right
            lateral = (column_left_to_right - (SEATS_PER_ROW - 1) / 2.0) * PITCH
            foot_center = row_centers[row_index] + row_axis * lateral
            foot_center.z = row_z[row_number] - prototype_height / 2.0
            seat_origin = foot_center - rotation @ Vector((
                bottom_center.x * prototype.scale.x,
                bottom_center.y * prototype.scale.y,
                bottom_center.z * prototype.scale.z,
            ))
            color_index = color_faces[color_tree.find(foot_center)[1]][1] if color_tree else 3
            seat_name = f'{block}-{row_number}-{number}'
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
            for collection in source.users_collection:
                collection.objects.link(seat)
            created[block].append(seat)

for block, seats in created.items():
    if len(seats) != ROW_COUNT * SEATS_PER_ROW:
        raise RuntimeError(f'Block {block}: expected {ROW_COUNT * SEATS_PER_ROW} seats, found {len(seats)}')
    rows = Counter(int(obj.name.split('-')[1]) for obj in seats)
    if rows != Counter({row: SEATS_PER_ROW for row in range(14, 25)}):
        raise RuntimeError(f'Block {block}: row numbering or counts are incorrect: {rows}')
    if any(abs(obj.location.z - row_z[int(obj.name.split('-')[1])]) > 1e-5 for obj in seats):
        raise RuntimeError(f'Block {block}: a seat height differs from its matching block 131 row')

for source in sources.values():
    mesh = source.data
    bpy.data.objects.remove(source, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Rebuilt blocks 138 and 124 with 14 seats in rows 14-24, heights matched to block 131:',
      {block: len(seats) for block, seats in created.items()}, '; pitch=', PITCH)
