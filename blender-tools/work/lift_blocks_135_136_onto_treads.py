import bpy
import re
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TARGET_BLOCKS = ('135', '136')
SEAT_RE = re.compile(r'^(135|136)-(\d+)-(\d+)$')
seats_by_block = defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue
    match = SEAT_RE.fullmatch(obj.name)
    if match:
        seats_by_block[match.group(1)].append(obj)

expected_counts = {'135': 640, '136': 402}
for block in TARGET_BLOCKS:
    if len(seats_by_block[block]) != expected_counts[block]:
        raise RuntimeError(f'Block {block}: expected {expected_counts[block]} seats, found {len(seats_by_block[block])}')

shell = bpy.data.objects.get('Stand_Tier1_Shell')
if shell is None or shell.type != 'MESH':
    raise RuntimeError('Stand_Tier1_Shell is missing')
shell_matrix = shell.matrix_world
world_vertices = [shell_matrix @ vertex.co for vertex in shell.data.vertices]
world_faces = [list(poly.vertices) for poly in shell.data.polygons]
shell_tree = BVHTree.FromPolygons(world_vertices, world_faces, all_triangles=False, epsilon=0.0)

bpy.context.view_layer.update()
updates = defaultdict(list)
for block in TARGET_BLOCKS:
    for seat in seats_by_block[block]:
        matrix = seat.matrix_world.copy()
        x, y, old_z = matrix.translation
        # Cast from well above the stand to the top surface directly below the chair.
        hit = shell_tree.ray_cast(Vector((x, y, 100.0)), Vector((0.0, 0.0, -1.0)), 200.0)
        if hit[0] is None:
            raise RuntimeError(f'No tread surface found below {seat.name}')
        height = seat.dimensions.z
        new_z = hit[0].z + height / 2.0
        updates[block].append((seat, old_z, new_z, hit[0].z))

for block, records in updates.items():
    for seat, old_z, new_z, floor_z in records:
        seat.location.z = new_z
    deltas = [new_z - old_z for _, old_z, new_z, _ in records]
    print(f'Block {block}: {len(records)} seats grounded; vertical adjustment range '
          f'{min(deltas):.4f} to {max(deltas):.4f} m; tread elevations '
          f'{min(floor for _, _, _, floor in records):.4f} to {max(floor for _, _, _, floor in records):.4f} m')

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Adjusted only the Z positions of blocks 135 and 136; seat counts and XY spacing preserved.')
