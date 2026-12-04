import bpy
from collections import Counter

print("=== FILE ===")
print("filepath", bpy.data.filepath)
print("objects", len(bpy.data.objects))
print("scene_objects", len(bpy.context.scene.objects))
print("meshes", len(bpy.data.meshes))
print("materials", len(bpy.data.materials))
print("images", len(bpy.data.images))

types = Counter(obj.type for obj in bpy.data.objects)
print("object_types", dict(types))

mesh_rows = []
total_vertices = 0
total_polygons = 0
total_material_slots = 0
modifier_rows = []
for obj in bpy.data.objects:
    if obj.type != "MESH":
        continue
    mesh = obj.data
    verts = len(mesh.vertices)
    polys = len(mesh.polygons)
    total_vertices += verts
    total_polygons += polys
    total_material_slots += len(obj.material_slots)
    mesh_rows.append((verts, polys, obj.name, mesh.name, len(obj.material_slots)))
    for mod in obj.modifiers:
        modifier_rows.append((obj.name, mod.name, mod.type))

print("mesh_vertices_total", total_vertices)
print("mesh_polygons_total", total_polygons)
print("mesh_material_slots_total", total_material_slots)
print("modifier_count", len(modifier_rows))
for row in sorted(mesh_rows, reverse=True)[:30]:
    print("largest_mesh", row)
for row in modifier_rows[:60]:
    print("modifier", row)

print("=== MATERIAL / TEXTURE ===")
for mat in bpy.data.materials:
    print("material", mat.name, "nodes", mat.use_nodes, "slots", len(mat.texture_paint_images))
for image in bpy.data.images:
    print("image", image.name, "size", tuple(image.size), "packed", image.packed_file is not None, "filepath", image.filepath)

print("=== DATA-BLOCK COUNTS ===")
for name in ("curves", "armatures", "cameras", "lights", "collections", "actions", "node_groups"):
    datablocks = getattr(bpy.data, name, None)
    if datablocks is not None:
        print(name, len(datablocks))

