import bpy
import re
import statistics
from mathutils import Vector


BLOCK_ID = 131
SEAT_NAME_PATTERN = re.compile(r"131-(\d+)-(\d+)")
PROTOTYPE_NAME = "chair"

prototype = bpy.data.objects.get(PROTOTYPE_NAME)
if prototype is None or prototype.type != "MESH":
    raise RuntimeError(f"Chair prototype not found: {PROTOTYPE_NAME}")

seats = [obj for obj in bpy.context.scene.objects if SEAT_NAME_PATTERN.fullmatch(obj.name)]
if len(seats) != 572:
    raise RuntimeError(f"Expected 572 block {BLOCK_ID} chairs; found {len(seats)}")

prototype_mesh = prototype.data
if len(prototype_mesh.vertices) == 0 or len(prototype_mesh.polygons) == 0:
    raise RuntimeError("Chair prototype mesh is empty")

# Normalize the prototype mesh around its bounding-box center so each seat
# object's origin can be placed at that seat's existing position.
prototype_bounds = [prototype.matrix_world @ Vector(corner) for corner in prototype.bound_box]
prototype_center_world = Vector(tuple(
    (min(point[axis] for point in prototype_bounds) + max(point[axis] for point in prototype_bounds)) / 2
    for axis in range(3)
))
prototype_center_local = prototype.matrix_world.inverted() @ prototype_center_world

seat_records = []
for obj in seats:
    source_mesh = obj.data
    world_vertices = [obj.matrix_world @ vertex.co for vertex in source_mesh.vertices]
    if not world_vertices:
        raise RuntimeError(f"Seat object has no geometry: {obj.name}")

    bounds = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    target = Vector((
        (min(point.x for point in bounds) + max(point.x for point in bounds)) / 2,
        statistics.median(point.y for point in world_vertices),
        (min(point.z for point in bounds) + max(point.z for point in bounds)) / 2,
    ))

    # Keep the seat color from the existing object where possible. Slot 0 is
    # the dark pedestal; the most common other seat material determines color.
    seat_material_counts = {}
    for poly in source_mesh.polygons:
        if poly.material_index != 0:
            seat_material_counts[poly.material_index] = seat_material_counts.get(poly.material_index, 0) + 1
    seat_material = max(seat_material_counts, key=seat_material_counts.get) if seat_material_counts else 3
    seat_records.append((obj, source_mesh, target, seat_material))

for obj, old_mesh, target, seat_material in seat_records:
    new_mesh = prototype_mesh.copy()
    new_mesh.name = f"{obj.name}_Mesh"
    for vertex in new_mesh.vertices:
        vertex.co -= prototype_center_local
    for poly in new_mesh.polygons:
        if poly.material_index == 3:
            poly.material_index = seat_material
    new_mesh.update()

    obj.data = new_mesh
    obj.location = target
    obj.rotation_mode = prototype.rotation_mode
    if prototype.rotation_mode == "QUATERNION":
        obj.rotation_quaternion = prototype.rotation_quaternion.copy()
    elif prototype.rotation_mode == "AXIS_ANGLE":
        obj.rotation_axis_angle = prototype.rotation_axis_angle[:]
    else:
        obj.rotation_euler = prototype.rotation_euler.copy()
    obj.scale = prototype.scale.copy()

    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)

if any(len(obj.data.vertices) != len(prototype_mesh.vertices) or len(obj.data.polygons) != len(prototype_mesh.polygons)
       for obj in seats):
    raise RuntimeError("Not all seats now match the chair prototype topology")

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f"Replaced geometry on {len(seats)} seats using '{PROTOTYPE_NAME}' ({len(prototype_mesh.vertices)} vertices, {len(prototype_mesh.polygons)} faces each)")
