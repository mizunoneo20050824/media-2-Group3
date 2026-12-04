import bpy
import hashlib
import os
import re
import struct
import time
from collections import defaultdict

started = time.time()
seat_pattern = re.compile(r"^\d{3}-\d+-\d+$")
groups = defaultdict(list)

def hash_value(digest, value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        digest.update(repr(value).encode("utf-8"))
        digest.update(b"\0")
        return
    try:
        digest.update(repr(tuple(value)).encode("utf-8"))
        digest.update(b"\0")
    except TypeError:
        digest.update(repr(value).encode("utf-8"))
        digest.update(b"\0")

def mesh_signature(obj):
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
    for attr in mesh.attributes:
        digest.update(attr.name.encode("utf-8"))
        digest.update(attr.domain.encode("utf-8"))
        digest.update(attr.data_type.encode("utf-8"))
        digest.update(b"\0")
        for item in attr.data:
            if hasattr(item, "color"):
                value = item.color
            elif hasattr(item, "vector"):
                value = item.vector
            elif hasattr(item, "value"):
                value = item.value
            else:
                raise RuntimeError("Unknown mesh attribute storage: " + attr.name)
            hash_value(digest, value)
    return digest.hexdigest()

for obj in bpy.data.objects:
    if obj.type == "MESH" and seat_pattern.match(obj.name):
        groups[mesh_signature(obj)].append(obj)

reusable = 0
for objects in groups.values():
    if len(objects) < 2:
        continue
    source = objects[0].data
    for obj in objects[1:]:
        obj.data = source
        reusable += 1

print("Linked repeated seat mesh data:", reusable, "objects across", len(groups), "geometry/material variants", flush=True)
print("Objects preserved:", len(bpy.data.objects), flush=True)

output_path = os.path.abspath("blender-tools/work/seat-optimized.glb")
print("Starting GLB export:", output_path, flush=True)
result = bpy.ops.export_scene.gltf(filepath=output_path, export_format="GLB")
if "FINISHED" not in result:
    raise RuntimeError("glTF export did not finish: " + repr(result))

print("GLB bytes:", os.path.getsize(output_path), flush=True)
print("Elapsed seconds:", round(time.time() - started, 2), flush=True)

