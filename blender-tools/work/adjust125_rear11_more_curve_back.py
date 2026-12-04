import bpy
import math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

CURVE_FACTOR = 2.5
BACK_SHIFT = 0.10
PITCH = 0.45

shell = bpy.data.objects['Stand_Tier1_Shell']
depsgraph = bpy.context.evaluated_depsgraph_get()
shell_tree = BVHTree.FromObject(shell, depsgraph, epsilon=0.0)

for row in range(14, 25):
    row_seats = sorted(
        (obj for obj in bpy.data.objects
         if obj.type == 'MESH' and obj.name.startswith(f'125-{row}-')),
        key=lambda obj: obj.location.x,
    )
    if len(row_seats) != 28:
        raise RuntimeError(f'Row {row} should have 28 seats, found {len(row_seats)}')

    p0 = row_seats[0].location.copy()
    p1 = row_seats[-1].location.copy()
    axis = (p1 - p0).normalized()
    axis.z = 0.0
    axis.normalize()
    normal = Vector((-axis.y, axis.x, 0.0))

    # Move each seat a small amount toward the back of its chair.
    back_dirs = [
        Vector((math.cos(obj.rotation_euler.z), math.sin(obj.rotation_euler.z), 0.0))
        for obj in row_seats
    ]
    points = []
    for obj, back_dir in zip(row_seats, back_dirs):
        p = obj.location.copy()
        t = (p - p0).dot(axis)
        d = (p - (p0 + axis * t)).dot(normal)
        points.append(p0 + axis * t + normal * (d * CURVE_FACTOR) + back_dir * BACK_SHIFT)

    # Rotate each chair to follow its local curved-row tangent.
    for index, (obj, point) in enumerate(zip(row_seats, points)):
        before = points[max(0, index - 1)]
        after = points[min(len(points) - 1, index + 1)]
        tangent = (after - before).normalized()
        angle = math.atan2(tangent.y, tangent.x) - math.pi / 2.0
        obj.rotation_mode = 'XYZ'
        obj.rotation_euler = (0.0, 0.0, angle)
        obj.location.x = point.x
        obj.location.y = point.y

        old_foot_z = obj.location.z - obj.dimensions.z / 2.0
        ray_origin = Vector((point.x, point.y, old_foot_z + 15.0))
        hit = shell_tree.ray_cast(ray_origin, Vector((0.0, 0.0, -1.0)), 30.0)
        if hit[0] is None or abs(hit[0].z - old_foot_z) > 0.015:
            raise RuntimeError(f'{obj.name} would leave its step after the back shift')
        obj.location.z = hit[0].z + obj.dimensions.z / 2.0

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
shell_tree = BVHTree.FromObject(shell, depsgraph, epsilon=0.0)

# Check spacing and that the lowest chair feet still meet the same tread.
for row in range(14, 25):
    row_seats = sorted(
        (obj for obj in bpy.data.objects
         if obj.type == 'MESH' and obj.name.startswith(f'125-{row}-')),
        key=lambda obj: obj.location.x,
    )
    gaps = [(b.location - a.location).length for a, b in zip(row_seats, row_seats[1:])]
    if max(abs(gap - PITCH) for gap in gaps) > 0.01:
        raise RuntimeError(f'Row {row} spacing changed too much: {min(gaps):.4f}..{max(gaps):.4f}')

    for obj in row_seats:
        lowest_z = min(vertex.co.z for vertex in obj.data.vertices)
        feet = [vertex.co.copy() for vertex in obj.data.vertices if vertex.co.z <= lowest_z + 1e-5]
        rotation = Matrix.Rotation(obj.rotation_euler.z, 3, 'Z')
        for vertex in feet:
            local = Vector((vertex.x * obj.scale.x, vertex.y * obj.scale.y, vertex.z * obj.scale.z))
            world = obj.location + rotation @ local
            hit = shell_tree.ray_cast(Vector((world.x, world.y, world.z + 15.0)), Vector((0.0, 0.0, -1.0)), 30.0)
            if hit[0] is None or abs(hit[0].z - world.z) > 0.015:
                raise RuntimeError(f'{obj.name} has a foot off its tread after adjustment')

# Check that widened rows retain clearance from adjacent blocks and venue structures.
for other_name in (
    'Seats_Tier1_124', 'Seats_Tier1_126',
    'Tier1_Gates_1_to_5_and_108Players',
    'Stand_Aisle_and_Front_Handrails', 'Stand_Tier1_Shell',
):
    other = bpy.data.objects.get(other_name)
    if other is None or other.type != 'MESH':
        continue
    other_tree = BVHTree.FromObject(other, depsgraph, epsilon=0.0001)
    for row in range(14, 25):
        for obj in bpy.data.objects:
            if obj.type == 'MESH' and obj.name.startswith(f'125-{row}-'):
                if BVHTree.FromObject(obj, depsgraph, epsilon=0.0001).overlap(other_tree):
                    raise RuntimeError(f'{obj.name} overlaps {other_name}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Adjusted rows 14-24: curve factor={CURVE_FACTOR}, rearward shift={BACK_SHIFT}, equal spacing and tread-foot checks passed.')
