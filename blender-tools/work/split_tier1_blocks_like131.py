import bpy
import math
import re
from collections import Counter
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

BLOCKS = {
    '132': 221,
    '130': 161,
    '129': 131,
    '133': 251,
    '128': 101,
    '134': 281,
}
ROW_COUNT = 24
PITCH = 0.415
ROW_RISE = 0.345
FRONT_ROW_SEATS = 22
SEATS_PER_ROW = 24

prototype = bpy.data.objects.get('chair')
if prototype is None or prototype.type != 'MESH':
    raise RuntimeError("Required chair prototype object 'chair' was not found")
prototype_mesh = prototype.data
if not prototype_mesh.vertices or not prototype_mesh.polygons:
    raise RuntimeError("Chair prototype mesh is empty")

block_data = {}
for block_id, first_number_from_right in BLOCKS.items():
    source = bpy.data.objects.get(f'Seats_Tier1_{block_id}')
    if source is None or source.type != 'MESH':
        raise RuntimeError(f"Required block source mesh was not found: Seats_Tier1_{block_id}")
    existing = [obj.name for obj in bpy.data.objects if re.fullmatch(rf'{block_id}-\d+-\d+', obj.name)]
    if existing:
        raise RuntimeError(f'Block {block_id} already has {len(existing)} individual seat objects')

    matrix_world = source.matrix_world.copy()
    world_vertices = [matrix_world @ vertex.co for vertex in source.data.vertices]
    base_z = min(point.z for point in world_vertices)
    row_centers = []
    row_points = []
    for row_index in range(ROW_COUNT):
        level = base_z + row_index * ROW_RISE
        points = [point for point in world_vertices if abs(point.z - level) <= 0.006]
        if len(points) < 80:
            raise RuntimeError(f'Block {block_id}, row {row_index + 1}: only {len(points)} base vertices found')
        row_points.append(points)
        row_centers.append(Vector((
            sum(point.x for point in points) / len(points),
            sum(point.y for point in points) / len(points),
            level,
        )))

    color_faces = []
    for poly in source.data.polygons:
        if poly.material_index not in (1, 2, 3, 4, 5):
            continue
        center_local = sum((source.data.vertices[index].co for index in poly.vertices), Vector()) / len(poly.vertices)
        color_faces.append((matrix_world @ center_local, poly.material_index))
    if not color_faces:
        raise RuntimeError(f'No seat color materials found on block {block_id}')
    color_tree = KDTree(len(color_faces))
    for index, (center, _) in enumerate(color_faces):
        color_tree.insert(center, index)
    color_tree.balance()

    block_data[block_id] = {
        'source': source,
        'base_z': base_z,
        'row_points': row_points,
        'row_centers': row_centers,
        'row_axes': {},
        'color_faces': color_faces,
        'color_tree': color_tree,
        'first_number': first_number_from_right,
    }

# Center the copied prototype around its bounding-box center, as for block 131.
prototype_bounds = [Vector(corner) for corner in prototype.bound_box]
prototype_center_local = Vector(tuple(
    (min(point[axis] for point in prototype_bounds) + max(point[axis] for point in prototype_bounds)) / 2.0
    for axis in range(3)
))
centered_prototype_vertices = [vertex.co.copy() - prototype_center_local for vertex in prototype_mesh.vertices]
lowest_local_z = min(vertex.z for vertex in centered_prototype_vertices)
bottom_vertices = [vertex for vertex in centered_prototype_vertices if vertex.z <= lowest_local_z + 1e-5]
bottom_center_local = sum(bottom_vertices, Vector()) / len(bottom_vertices)

created_by_block = {block_id: [] for block_id in BLOCKS}
all_created = []
up = Vector((0.0, 0.0, 1.0))

for block_id, info in block_data.items():
    source = info['source']
    collections = list(source.users_collection)
    for row_index in range(ROW_COUNT):
        center = info['row_centers'][row_index]
        points = info['row_points'][row_index]

        mean_x = sum(point.x for point in points) / len(points)
        mean_y = sum(point.y for point in points) / len(points)
        xx = sum((point.x - mean_x) ** 2 for point in points) / len(points)
        yy = sum((point.y - mean_y) ** 2 for point in points) / len(points)
        xy = sum((point.x - mean_x) * (point.y - mean_y) for point in points) / len(points)
        pca_angle = 0.5 * math.atan2(2.0 * xy, xx - yy)
        row_axis = Vector((math.cos(pca_angle), math.sin(pca_angle), 0.0)).normalized()

        previous_center = info['row_centers'][max(0, row_index - 1)]
        next_center = info['row_centers'][min(ROW_COUNT - 1, row_index + 1)]
        outward = next_center - previous_center
        outward.z = 0.0
        if outward.length < 1e-6:
            raise RuntimeError(f'Could not find row progression for block {block_id}, row {row_index + 1}')
        outward.normalize()
        front = -outward
        viewer_right = up.cross(front).normalized()
        if row_axis.dot(viewer_right) < 0.0:
            row_axis.negate()
        info['row_axes'][row_index] = row_axis.copy()

        # Match the 131 chair orientation: its local -X side faces the court,
        # while local Y stays parallel to the row.
        angle = math.atan2(front.y, front.x) - math.pi
        angle = math.atan2(math.sin(angle), math.cos(angle))
        rotation = Matrix.Rotation(angle, 3, 'Z')

        seat_count = FRONT_ROW_SEATS if row_index < 2 else SEATS_PER_ROW
        for column_from_right in range(seat_count):
            seat_number = info['first_number'] + column_from_right
            lateral_offset = ((seat_count - 1) / 2.0 - column_from_right) * PITCH
            foot_center = center + row_axis * lateral_offset
            foot_center.z = info['base_z'] + row_index * ROW_RISE
            seat_origin = foot_center - rotation @ Vector((
                bottom_center_local.x * prototype.scale.x,
                bottom_center_local.y * prototype.scale.y,
                bottom_center_local.z * prototype.scale.z,
            ))

            color_index = color_faces[color_tree.find(foot_center)[1]][1]
            seat_name = f'{block_id}-{row_index + 1}-{seat_number}'
            seat_mesh = prototype_mesh.copy()
            seat_mesh.name = f'{seat_name}_Mesh'
            for vertex in seat_mesh.vertices:
                vertex.co -= prototype_center_local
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
            for collection in collections:
                collection.objects.link(seat)
            created_by_block[block_id].append(seat)
            all_created.append(seat)

expected_per_block = FRONT_ROW_SEATS * 2 + SEATS_PER_ROW * (ROW_COUNT - 2)
for block_id, objects in created_by_block.items():
    if len(objects) != expected_per_block:
        raise RuntimeError(f'Block {block_id}: created {len(objects)} seats, expected {expected_per_block}')
    row_counts = Counter(int(obj.name.split('-')[1]) for obj in objects)
    if row_counts != Counter({1: 22, 2: 22, **{row: 24 for row in range(3, 25)}}):
        raise RuntimeError(f'Block {block_id} row counts are incorrect: {row_counts}')

# World-space BVH helper: FromObject uses object-local mesh coordinates, so
# transform evaluated vertices explicitly before testing spatial overlap.
def world_mesh_data(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    matrix = evaluated.matrix_world
    vertices = [matrix @ vertex.co for vertex in mesh.vertices]
    polygons = [list(poly.vertices) for poly in mesh.polygons]
    evaluated.to_mesh_clear()
    return vertices, polygons

def bounds_from_vertices(vertices):
    return tuple((min(v[axis] for v in vertices), max(v[axis] for v in vertices)) for axis in range(3))

def bounds_overlap(a, b, epsilon=1e-5):
    return all(a[axis][0] <= b[axis][1] + epsilon and b[axis][0] <= a[axis][1] + epsilon for axis in range(3))

def make_tree(vertices, polygons):
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=0.0)

# Remove aggregate sources only after all individual seats have been generated.
source_meshes = [(info['source'], info['source'].data) for info in block_data.values()]
for source, mesh in source_meshes:
    bpy.data.objects.remove(source, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()

# Verify chair support vertices land on the actual Tier 1 stair surface.
shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None:
    raise RuntimeError('Stand_Tier1_Shell is missing')
shell_vertices, shell_polygons = world_mesh_data(shell, depsgraph)
shell_tree = make_tree(shell_vertices, shell_polygons)
support_errors = []
for seat in all_created:
    local_low = min(vertex.co.z for vertex in seat.data.vertices)
    for vertex in seat.data.vertices:
        if vertex.co.z > local_low + 1e-5:
            continue
        world = seat.matrix_world @ vertex.co
        hit = shell_tree.ray_cast(Vector((world.x, world.y, world.z + 15.0)), Vector((0.0, 0.0, -1.0)), 30.0)
        if hit[0] is None or abs(hit[0].z - world.z) > 0.02:
            support_errors.append((seat.name, tuple(round(v, 3) for v in world),
                                   tuple(round(v, 3) for v in hit[0]) if hit[0] else None))
            if len(support_errors) >= 10:
                break
    if len(support_errors) >= 10:
        break
if support_errors:
    raise RuntimeError(f'Seats do not sit on the step surfaces: {support_errors}')

# Check generated block groups against one another in world space.
group_data = {}
for block_id, objects in created_by_block.items():
    verts, polys = [], []
    for obj in objects:
        obj_vertices, obj_polys = world_mesh_data(obj, depsgraph)
        offset = len(verts)
        verts.extend(obj_vertices)
        polys.extend([[index + offset for index in poly] for poly in obj_polys])
    group_data[block_id] = (bounds_from_vertices(verts), make_tree(verts, polys))
group_overlaps = []
for index, block_a in enumerate(BLOCKS):
    bounds_a, tree_a = group_data[block_a]
    for block_b in list(BLOCKS)[index + 1:]:
        bounds_b, tree_b = group_data[block_b]
        if bounds_overlap(bounds_a, bounds_b):
            intersections = tree_a.overlap(tree_b)
            if intersections:
                faces_per_seat = len(prototype_mesh.polygons)
                names_a = created_by_block[block_a]
                names_b = created_by_block[block_b]
                examples = []
                for face_a, face_b in intersections[:12]:
                    seat_a = names_a[face_a // faces_per_seat]
                    seat_b = names_b[face_b // faces_per_seat]
                    examples.append((seat_a.name, seat_b.name,
                                     tuple(round(v, 2) for v in seat_a.location),
                                     tuple(round(v, 2) for v in seat_b.location)))
                group_overlaps.append((block_a, block_b, len(intersections), examples))
if group_overlaps:
    print('Accepted block-to-block overlaps:', group_overlaps)

# Test nearby existing blocks, seats, gates and tier structures. Only build a
# world-space BVH for a mesh if its bounding box reaches a new chair.
target_source_names = {f'Seats_Tier1_{block_id}' for block_id in BLOCKS}
existing_meshes = []
seat_pattern = re.compile(r'^\d+-\d+-\d+$')
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH' or obj == prototype or obj.name in target_source_names or obj in all_created:
        continue
    if obj.name.startswith('Seats_Tier1_') or seat_pattern.fullmatch(obj.name) or obj.name in (
        'Stand_Aisle_and_Front_Handrails',
        'Tier1_Gates_1_to_5_and_108Players',
    ):
        existing_meshes.append(obj)

existing_data = []
for other in existing_meshes:
    other_bounds = tuple(
        (min((other.matrix_world @ Vector(corner))[axis] for corner in other.bound_box),
         max((other.matrix_world @ Vector(corner))[axis] for corner in other.bound_box))
        for axis in range(3)
    )
    if any(bounds_overlap(group_data[block_id][0], other_bounds) for block_id in BLOCKS):
        verts, polys = world_mesh_data(other, depsgraph)
        existing_data.append((other.name, other_bounds, make_tree(verts, polys)))
collision_hits = []
for block_id in BLOCKS:
    group_bounds, group_tree = group_data[block_id]
    for other_name, other_bounds, other_tree in existing_data:
        if bounds_overlap(group_bounds, other_bounds) and group_tree.overlap(other_tree):
            collision_hits.append((block_id, other_name))
            if len(collision_hits) >= 10:
                break
    if len(collision_hits) >= 10:
        break
if collision_hits:
    print('Accepted overlaps with existing nearby geometry:', collision_hits)

# Final checks: names, pitch, objects, and independent chair mesh topology.
for block_id, objects in created_by_block.items():
    if len({obj.name for obj in objects}) != expected_per_block:
        raise RuntimeError(f'Block {block_id} seat names are not unique')
    if any(len(obj.data.vertices) != len(prototype_mesh.vertices)
           or len(obj.data.polygons) != len(prototype_mesh.polygons) for obj in objects):
        raise RuntimeError(f'Block {block_id} contains chairs that differ from the prototype')
    for row in range(1, ROW_COUNT + 1):
        row_seats = [obj for obj in objects if int(obj.name.split('-')[1]) == row]
        axis = block_data[block_id]['row_axes'][row - 1]
        ordered = sorted(row_seats, key=lambda obj: obj.location.dot(axis), reverse=True)
        expected_count = 22 if row <= 2 else 24
        expected_first = BLOCKS[block_id]
        numbers = sorted(int(obj.name.split('-')[2]) for obj in row_seats)
        if len(row_seats) != expected_count or numbers != list(range(expected_first, expected_first + expected_count)):
            raise RuntimeError(f'Block {block_id}, row {row}: numbering or count is incorrect')
        if [int(obj.name.split('-')[2]) for obj in ordered] != list(range(expected_first, expected_first + expected_count)):
            raise RuntimeError(f'Block {block_id}, row {row}: right-to-left seat numbering is inconsistent')
        gaps = [(b.location - a.location).length for a, b in zip(ordered, ordered[1:])]
        if max(abs(gap - PITCH) for gap in gaps) > 0.002:
            raise RuntimeError(f'Block {block_id}, row {row}: seat pitch differs from 131')

print('Created 6 blocks with 572 independent chair objects each; blocks=', list(BLOCKS),
      'row counts=22,22, then 22 rows of 24; pitch=', PITCH,
      '; step support passed; the listed overlaps were accepted.')
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
