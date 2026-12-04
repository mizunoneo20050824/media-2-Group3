import bpy
import math
import re
from mathutils import Vector
from mathutils.bvhtree import BVHTree


BLOCK_ID = 125
SOURCE_NAME = "Seats_Tier1_125"
PROTOTYPE_NAME = "chair"
ROW_COUNT = 24
SEAT_PITCH = 0.45
VERTICAL_ROW_PITCH = 0.345
FIRST_SEAT_AT_LEFT = 48
ROW_SEAT_COUNTS = [12] * 5 + [13] * 6 + [14] * 2 + [24] * 11

source = bpy.data.objects.get(SOURCE_NAME)
prototype = bpy.data.objects.get(PROTOTYPE_NAME)
if source is None or source.type != "MESH":
    raise RuntimeError(f"Source mesh not found: {SOURCE_NAME}")
if prototype is None or prototype.type != "MESH":
    raise RuntimeError(f"Chair prototype not found: {PROTOTYPE_NAME}")

existing = [obj.name for obj in bpy.context.scene.objects if re.fullmatch(r"125-\d+-\d+", obj.name)]
if existing:
    raise RuntimeError(f"Block 125 already has individual seat objects ({len(existing)})")

source_mesh = source.data
source_faces = list(source_mesh.polygons)
if not source_faces:
    raise RuntimeError("Source block mesh has no polygons")

prototype_mesh = prototype.data
prototype_bounds = [prototype.matrix_world.inverted() @ (prototype.matrix_world @ Vector(corner))
                    for corner in prototype.bound_box]
prototype_center = Vector(tuple(
    (min(point[axis] for point in prototype_bounds) + max(point[axis] for point in prototype_bounds)) / 2
    for axis in range(3)
))
prototype_height = prototype.dimensions.z

# The existing block mesh has 24 distinct row-base levels. Their bottom
# vertices provide the original row center and tangent, including the offset
# between the narrow first 13 rows and the wider back rows.
base_z = min(vertex.co.z for vertex in source_mesh.vertices)
row_points = []
row_centers = []
for row_index in range(ROW_COUNT):
    level = base_z + row_index * VERTICAL_ROW_PITCH
    points = [vertex.co.copy() for vertex in source_mesh.vertices
              if abs(vertex.co.z - level) <= 0.006]
    if len(points) < 100:
        raise RuntimeError(f"Could not locate row {row_index + 1} base geometry: {len(points)} vertices")
    row_points.append(points)
    row_centers.append(Vector((
        sum(point.x for point in points) / len(points),
        sum(point.y for point in points) / len(points),
        level + prototype_height / 2,
    )))

row_axes = []
for row_index, points in enumerate(row_points):
    mean_x = sum(point.x for point in points) / len(points)
    mean_y = sum(point.y for point in points) / len(points)
    xx = sum((point.x - mean_x) ** 2 for point in points) / len(points)
    yy = sum((point.y - mean_y) ** 2 for point in points) / len(points)
    xy = sum((point.x - mean_x) * (point.y - mean_y) for point in points) / len(points)
    angle = 0.5 * math.atan2(2 * xy, xx - yy)
    axis = Vector((math.cos(angle), math.sin(angle), 0)).normalized()

    # Row 13 transitions to the wider section, so use the progression within
    # each section to orient the left-to-right direction consistently.
    if row_index < 12:
        outward = row_centers[row_index + 1] - row_centers[row_index]
    elif row_index == 12:
        outward = row_centers[row_index] - row_centers[row_index - 1]
    elif row_index < ROW_COUNT - 1:
        outward = row_centers[row_index + 1] - row_centers[row_index]
    else:
        outward = row_centers[row_index] - row_centers[row_index - 1]
    right = Vector((-outward.y, outward.x, 0)).normalized()
    if axis.dot(right) < 0:
        axis.negate()
    row_axes.append(axis)

# Use the source block's nearest seat color for each new placement, while
# keeping the exact geometry and pedestal material from the chair prototype.
color_faces = []
for poly in source_faces:
    if poly.material_index not in (1, 2, 3, 4, 5):
        continue
    center = sum((source_mesh.vertices[index].co for index in poly.vertices), start=Vector()) / len(poly.vertices)
    color_faces.append((center, poly.material_index))
if not color_faces:
    raise RuntimeError("No seat color materials found in the source block")

created = []
for row_index, seat_count in enumerate(ROW_SEAT_COUNTS):
    center = row_centers[row_index]
    axis = row_axes[row_index]
    angle = math.atan2(axis.y, axis.x) - math.pi / 2
    for column in range(seat_count):
        seat_number = FIRST_SEAT_AT_LEFT - column
        offset = (column - (seat_count - 1) / 2) * SEAT_PITCH
        position = center + axis * offset
        position.z = base_z + row_index * VERTICAL_ROW_PITCH + prototype_height / 2

        nearest_color = min(
            color_faces,
            key=lambda item: ((item[0].x - position.x) ** 2
                              + (item[0].y - position.y) ** 2
                              + 0.5 * (item[0].z - position.z) ** 2),
        )[1]

        seat_name = f"{BLOCK_ID}-{row_index + 1}-{seat_number}"
        seat_mesh = prototype_mesh.copy()
        seat_mesh.name = f"{seat_name}_Mesh"
        for vertex in seat_mesh.vertices:
            vertex.co -= prototype_center
        for poly in seat_mesh.polygons:
            if poly.material_index == 3:
                poly.material_index = nearest_color
        seat_mesh.update()

        seat = bpy.data.objects.new(seat_name, seat_mesh)
        seat.location = position
        seat.rotation_mode = prototype.rotation_mode
        if prototype.rotation_mode == "QUATERNION":
            seat.rotation_quaternion = prototype.rotation_quaternion.copy()
        elif prototype.rotation_mode == "AXIS_ANGLE":
            seat.rotation_axis_angle = prototype.rotation_axis_angle[:]
        else:
            seat.rotation_euler = prototype.rotation_euler.copy()
            seat.rotation_euler.z += angle
        seat.scale = prototype.scale.copy()
        seat.color = prototype.color
        for collection in source.users_collection:
            collection.objects.link(seat)
        created.append(seat)

expected_count = sum(ROW_SEAT_COUNTS)
if expected_count != 430 or len(created) != expected_count:
    raise RuntimeError(f"Created {len(created)} seats; expected {expected_count}")

if len({obj.name for obj in created}) != expected_count:
    raise RuntimeError("Generated seat object names are not unique")

if any(len(obj.data.vertices) != len(prototype_mesh.vertices)
       or len(obj.data.polygons) != len(prototype_mesh.polygons) for obj in created):
    raise RuntimeError("Not every seat matches the chair prototype mesh")

neighbors = [bpy.data.objects.get(name) for name in ("Seats_Tier1_124", "Seats_Tier1_126")]
if any(obj is None for obj in neighbors):
    raise RuntimeError("Could not find both neighboring seat blocks")
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
neighbor_trees = [(obj.name, BVHTree.FromObject(obj, depsgraph, epsilon=0.0001)) for obj in neighbors]
overlaps = []
for seat in created:
    seat_tree = BVHTree.FromObject(seat, depsgraph, epsilon=0.0001)
    for neighbor_name, neighbor_tree in neighbor_trees:
        if seat_tree.overlap(neighbor_tree):
            overlaps.append((seat.name, neighbor_name))
            if len(overlaps) >= 10:
                break
    if len(overlaps) >= 10:
        break
if overlaps:
    raise RuntimeError(f"New block 125 seats overlap neighboring blocks: {overlaps}")

bpy.data.objects.remove(source, do_unlink=True)
if source_mesh.users == 0:
    bpy.data.meshes.remove(source_mesh)

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f"Created {len(created)} independent chairs for block {BLOCK_ID}; row counts={ROW_SEAT_COUNTS}; pitch={SEAT_PITCH:.2f}")
