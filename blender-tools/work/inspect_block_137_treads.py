import bpy
import re
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree

shell = bpy.data.objects['Stand_Tier1_Shell']
verts = [shell.matrix_world @ v.co for v in shell.data.vertices]
faces = [list(p.vertices) for p in shell.data.polygons]
tree = BVHTree.FromPolygons(verts, faces, all_triangles=False)
top_faces = []
for poly in shell.data.polygons:
    normal = shell.matrix_world.to_3x3() @ poly.normal
    if normal.z > 0.9:
        top_faces.append(list(poly.vertices))
top_tree = BVHTree.FromPolygons(verts, top_faces, all_triangles=False)
rows = defaultdict(list)
for obj in bpy.context.scene.objects:
    m = re.fullmatch(r'137-(\d+)-\d+', obj.name)
    if not m:
        continue
    row = int(m.group(1))
    p = obj.matrix_world.translation
    hit = tree.ray_cast(Vector((p.x, p.y, 100.0)), Vector((0, 0, -1)), 200.0)
    rows[row].append((obj, p.z, hit[0].z if hit[0] else None))

for row in sorted(rows):
    values = rows[row]
    floors = [f for _, _, f in values if f is not None]
    zs = [z for _, z, _ in values]
    if floors:
        floor_text = f'{min(floors):.3f}..{max(floors):.3f} ({len(floors)}/{len(values)} hits)'
    else:
        floor_text = f'NO HITS (0/{len(values)})'
    print(f'ROW {row}: n={len(values)} seat_z={min(zs):.3f}..{max(zs):.3f} floor_z={floor_text}')

print('ROW 1 SAMPLE POSITIONS AND NEARBY RAY HITS')
for obj, z, _ in rows[1][:4]:
    p = obj.matrix_world.translation
    nearest = top_tree.find_nearest(Vector((p.x, p.y, p.z)))
    point, normal, face_index, distance = nearest
    print(obj.name, tuple(round(v, 3) for v in p), 'nearest tread', tuple(round(v, 3) for v in point) if point else None, 'distance', round(distance, 3) if distance is not None else None)
