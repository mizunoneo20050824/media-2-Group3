import bpy
import hashlib
import re
import struct
from collections import defaultdict

seat_pattern = re.compile(r"^\d{3}-\d+-\d+$")
groups = defaultdict(list)
for obj in bpy.data.objects:
    if obj.type != "MESH" or not seat_pattern.match(obj.name):
        continue
    mesh = obj.data
    digest = hashlib.sha1()
    digest.update(struct.pack("<III", len(mesh.vertices), len(mesh.edges), len(mesh.polygons)))
    for vertex in mesh.vertices:
        digest.update(struct.pack("<3f", *vertex.co))
    for poly in mesh.polygons:
        digest.update(struct.pack("<I", poly.material_index))
        digest.update(struct.pack("<I", len(poly.vertices)))
        digest.update(struct.pack("<" + "I" * len(poly.vertices), *poly.vertices))
    for slot in obj.material_slots:
        digest.update((slot.material.name if slot.material else "<none>").encode("utf-8"))
        digest.update(b"\0")
    for layer in mesh.uv_layers:
        digest.update(layer.name.encode("utf-8"))
        for item in layer.data:
            digest.update(struct.pack("<2f", *item.uv))
    groups[digest.hexdigest()].append(obj)

dupe_groups = [items for items in groups.values() if len(items) > 1]
dupe_objects = sum(len(items) for items in dupe_groups)
saved_mesh_objects = sum(len(items) - 1 for items in dupe_groups)
print("seat_object_count", sum(len(items) for items in groups.values()))
print("unique_geometry_material_groups", len(groups))
print("duplicate_groups", len(dupe_groups))
print("objects_with_reusable_mesh", dupe_objects)
print("potential_mesh_data_links", saved_mesh_objects)
for items in sorted(dupe_groups, key=len, reverse=True)[:20]:
    print("duplicate_group", len(items), items[0].name, "examples", [obj.name for obj in items[:8]])

