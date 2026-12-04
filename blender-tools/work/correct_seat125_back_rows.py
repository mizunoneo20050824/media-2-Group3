import bpy
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

all_seats = [
    obj for obj in bpy.data.objects
    if obj.type == 'MESH' and obj.name.startswith('125-')
]
if len(all_seats) != 430:
    raise RuntimeError(f'Expected 430 seats before correction, found {len(all_seats)}')

# All seats were aligned along their rows but pointed 180 degrees away from
# the court. Flip them while preserving their row-parallel orientation.
for obj in all_seats:
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler.z += math.pi

# The last 11 rows (14-24) should have 28 chairs, evenly spaced at the same
# 0.45 pitch and centered on their existing row centers.
new_seats = []
for row in range(14, 25):
    row_seats = [obj for obj in all_seats if int(obj.name.split('-')[1]) == row]
    if len(row_seats) != 24:
        raise RuntimeError(f'Row {row} should have 24 existing seats, found {len(row_seats)}')

    center = sum((obj.location for obj in row_seats), Vector()) / len(row_seats)
    leftmost = min(row_seats, key=lambda obj: obj.location.x)
    rightmost = max(row_seats, key=lambda obj: obj.location.x)
    right_axis = (rightmost.location - leftmost.location).normalized()
    right_axis.z = 0.0
    right_axis.normalize()

    # Preserve all 24 existing chairs and add two at each end. The old
    # left-to-right order is x ascending in this top view, with the leftmost
    # seat assigned 48 and numbers decreasing toward the right.
    row_seats.sort(key=lambda obj: obj.location.x)
    template = min(row_seats, key=lambda obj: (obj.location - center).length)
    template_mesh = template.data
    template_rotation = template.rotation_euler.copy()
    template_scale = template.scale.copy()
    template_color = template.color[:]
    template_collections = list(template.users_collection)

    # Temporary names avoid collisions while the original labels are shifted.
    for index, obj in enumerate(row_seats):
        obj.name = f'__TEMP125_{row}_{index}'

    for index, obj in enumerate(row_seats):
        column = index + 2
        obj.name = f'125-{row}-{48 - column}'
        obj.location = center + right_axis * ((column - 13.5) * 0.45)

    for column in (0, 1, 26, 27):
        seat_name = f'125-{row}-{48 - column}'
        mesh = template_mesh.copy()
        mesh.name = f'{seat_name}_Mesh'
        obj = bpy.data.objects.new(seat_name, mesh)
        obj.location = center + right_axis * ((column - 13.5) * 0.45)
        obj.rotation_mode = 'XYZ'
        obj.rotation_euler = template_rotation
        obj.scale = template_scale
        obj.color = template_color
        for collection in template_collections:
            collection.objects.link(obj)
        new_seats.append(obj)

# Confirm row counts, naming, pitch, and clearances.
seats = [
    obj for obj in bpy.data.objects
    if obj.type == 'MESH' and obj.name.startswith('125-')
]
expected_rows = {row: (12 if row <= 5 else 13 if row <= 11 else 14 if row <= 13 else 28)
                 for row in range(1, 25)}
for row, expected in expected_rows.items():
    row_objs = [obj for obj in seats if int(obj.name.split('-')[1]) == row]
    if len(row_objs) != expected:
        raise RuntimeError(f'Row {row}: found {len(row_objs)} seats, expected {expected}')
    numbers = [int(obj.name.split('-')[2]) for obj in row_objs]
    if sorted(numbers, reverse=True) != list(range(48, 48 - expected, -1)):
        raise RuntimeError(f'Row {row} does not number from leftmost 48 down to the right')
    by_top_view_left_to_right = sorted(row_objs, key=lambda obj: obj.location.x)
    expected_order = list(range(48, 48 - expected, -1))
    actual_order = [int(obj.name.split('-')[2]) for obj in by_top_view_left_to_right]
    if actual_order != expected_order:
        raise RuntimeError(f'Row {row} object names do not decrease from left to right: {actual_order}')

if len(seats) != 474:
    raise RuntimeError(f'Expected 474 seats after correction, found {len(seats)}')

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()

# Confirm the widened rows still stay clear of neighboring blocks and structures.
for neighbor_name in (
    'Seats_Tier1_124', 'Seats_Tier1_126',
    'Tier1_Gates_1_to_5_and_108Players',
    'Stand_Aisle_and_Front_Handrails', 'Stand_Tier1_Shell',
):
    neighbor = bpy.data.objects.get(neighbor_name)
    if neighbor is None or neighbor.type != 'MESH':
        continue
    neighbor_tree = BVHTree.FromObject(neighbor, depsgraph, epsilon=0.0001)
    collisions = []
    for obj in seats:
        if BVHTree.FromObject(obj, depsgraph, epsilon=0.0001).overlap(neighbor_tree):
            collisions.append(obj.name)
            if len(collisions) == 5:
                break
    if collisions:
        raise RuntimeError(f'Seat overlap with {neighbor_name}: {collisions}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Corrected block 125: row counts=', [expected_rows[row] for row in range(1, 25)],
      'total=', len(seats), 'row pitch=0.45, names=48 downward left-to-right, facing flipped')
