import bpy
import math
from mathutils import Vector

seats = [
    obj for obj in bpy.data.objects
    if obj.type == 'MESH' and obj.name.startswith('125-')
]
if len(seats) != 430:
    raise RuntimeError(f'Expected 430 block 125 seats, found {len(seats)}')

# Translate every seat by one identical vector, preserving all seat spacing.
right_direction = (
    bpy.data.objects['125-1-48'].location
    - bpy.data.objects['125-1-37'].location
).normalized()
translation = right_direction * 2.0

# Match each chair's local Y axis to the row direction. The local -X side of
# the chair is its front, so this angle points that side toward the court.
row_angles = {}
for row in range(1, 25):
    row_seats = [obj for obj in seats if int(obj.name.split('-')[1]) == row]
    seat_numbers = [int(obj.name.split('-')[2]) for obj in row_seats]
    leftmost_number = max(seat_numbers)
    rightmost_number = min(seat_numbers)
    leftmost = bpy.data.objects[f'125-{row}-{leftmost_number}']
    rightmost = bpy.data.objects[f'125-{row}-{rightmost_number}']
    row_right = (rightmost.location - leftmost.location).normalized()
    row_angles[row] = math.atan2(row_right.y, row_right.x) + math.pi / 2

for obj in seats:
    row = int(obj.name.split('-')[1])
    obj.location += translation
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler = (0.0, 0.0, row_angles[row])

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
