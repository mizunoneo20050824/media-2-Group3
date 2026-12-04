import bpy
import os
import re
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

backup_path = os.path.join(
    os.path.dirname(bpy.data.filepath),
    'seat.blend.codex-backup-20261128-014133',
)
if not os.path.isfile(backup_path):
    raise RuntimeError(f'Could not find the pre-curve backup: {backup_path}')

pattern = re.compile(r'^125-(\d+)-(\d+)$')
backup_names = []
with bpy.data.libraries.load(backup_path, link=False) as (data_from, data_to):
    for name in data_from.objects:
        match = pattern.fullmatch(name)
        if match and int(match.group(1)) <= 13:
            backup_names.append(name)
    data_to.objects = backup_names

backup_seats = [obj for obj in data_to.objects if obj is not None]
if len(backup_seats) != 166:
    raise RuntimeError(f'Expected 166 straight-layout reference seats, found {len(backup_seats)}')

current_seats = [
    obj for obj in bpy.data.objects
    if obj.type == 'MESH' and (match := pattern.fullmatch(obj.name)) and int(match.group(1)) <= 13
]
if len(current_seats) != 166:
    raise RuntimeError(f'Expected 166 current seats in rows 1-13, found {len(current_seats)}')

for row in range(1, 14):
    refs = sorted(
        (obj for obj in backup_seats if int(pattern.fullmatch(obj.name.split('.')[0]).group(1)) == row),
        key=lambda obj: obj.location.x,
    )
    targets = sorted(
        (obj for obj in current_seats if int(pattern.fullmatch(obj.name).group(1)) == row),
        key=lambda obj: obj.location.x,
    )
    if len(refs) != len(targets):
        raise RuntimeError(f'Row {row}: reference/current seat counts differ ({len(refs)} vs {len(targets)})')
    for target, ref in zip(targets, refs):
        target.location = ref.location.copy()
        target.rotation_mode = ref.rotation_mode
        if ref.rotation_mode == 'QUATERNION':
            target.rotation_quaternion = ref.rotation_quaternion.copy()
        elif ref.rotation_mode == 'AXIS_ANGLE':
            target.rotation_axis_angle = ref.rotation_axis_angle[:]
        else:
            target.rotation_euler = ref.rotation_euler.copy()

# Remove temporary library objects and their copied meshes after transferring
# only the earlier straight positions and orientations.
for obj in backup_seats:
    mesh = obj.data if obj.type == 'MESH' else None
    bpy.data.objects.remove(obj, do_unlink=True)
    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)

bpy.context.view_layer.update()

# Keep the requested reversed numbering and confirm the upper 11 rows remain curved.
for row in range(1, 25):
    row_seats = sorted(
        (obj for obj in bpy.data.objects
         if obj.type == 'MESH' and (match := pattern.fullmatch(obj.name)) and int(match.group(1)) == row),
        key=lambda obj: obj.location.x,
    )
    expected_count = 12 if row <= 5 else 13 if row <= 11 else 14 if row <= 13 else 28
    if len(row_seats) != expected_count:
        raise RuntimeError(f'Row {row} has {len(row_seats)} seats; expected {expected_count}')
    expected_names = list(range(49 - expected_count, 49))
    actual_names = [int(obj.name.split('-')[2]) for obj in row_seats]
    if actual_names != expected_names:
        raise RuntimeError(f'Row {row} numbering is not reversed left-to-right: {actual_names}')
    gaps = [(b.location - a.location).length for a, b in zip(row_seats, row_seats[1:])]
    if max(abs(gap - 0.45) for gap in gaps) > 0.015:
        raise RuntimeError(f'Row {row} spacing is not uniform: {min(gaps):.4f}..{max(gaps):.4f}')

shell = bpy.data.objects['Stand_Tier1_Shell']
depsgraph = bpy.context.evaluated_depsgraph_get()
shell_tree = BVHTree.FromObject(shell, depsgraph, epsilon=0.0)
for row in range(1, 25):
    row_seats = [obj for obj in bpy.data.objects if obj.type == 'MESH' and obj.name.startswith(f'125-{row}-')]
    for obj in row_seats:
        foot_z = obj.location.z - obj.dimensions.z / 2.0
        hit = shell_tree.ray_cast(Vector((obj.location.x, obj.location.y, foot_z + 15)), Vector((0, 0, -1)), 30)
        if hit[0] is None or abs(hit[0].z - foot_z) > 0.015:
            raise RuntimeError(f'{obj.name} is not resting on the stair surface')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Restored rows 1-13 to straight layout; rows 14-24 retain the gentle tread-following curve; reversed numbering preserved.')
