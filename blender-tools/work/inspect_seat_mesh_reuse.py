import bpy
import re
from collections import Counter

samples = []
counts = Counter()
unique_mesh_names = set()
seat_pattern = re.compile(r"^(\d{3})-\d+-\d+$")
for obj in bpy.data.objects:
    if not seat_pattern.match(obj.name):
        continue
    counts["named_seat_objects"] += 1
    unique_mesh_names.add(obj.data.name)
    if len(samples) < 24 and obj.name.startswith(("125-", "128-", "129-", "130-", "131-", "132-", "133-", "134-")):
        samples.append(obj)

print("named_seat_objects", counts["named_seat_objects"])
print("named_seat_unique_meshes", len(unique_mesh_names))
for obj in samples:
    slots = [(slot.link, slot.material.name if slot.material else None) for slot in obj.material_slots]
    print("seat_sample", obj.name, "mesh", obj.data.name, "verts", len(obj.data.vertices), "polys", len(obj.data.polygons), "slots", slots)

for obj_name in ("Seats_Tier1_MAIN", "Seats_Tier1_BACK", "Seats_Tier1_NORTH", "Seats_Tier1_SOUTH"):
    obj = bpy.data.objects.get(obj_name)
    if obj:
        print("tier1_block", obj.name, obj.type, "verts", len(obj.data.vertices) if obj.type == "MESH" else None, "polys", len(obj.data.polygons) if obj.type == "MESH" else None)

