import bpy
from mathutils import Vector


SOURCE_BLEND = r"C:\Users\emina\OneDrive - NITech\ドキュメント\メディア演習2\media-2-Group3\seat.blend.codex-backup-20261127-233722"
TARGET_BLEND = r"C:\Users\emina\OneDrive - NITech\ドキュメント\メディア演習2\media-2-Group3\seat.blend"
BLOCK_ID = 131
SOURCE_NAME = "Seats_Tier1_131"
ROWS = 24
SEATS_PER_ROW = 24
FRONT_ROW_SEATS = 22
FIRST_SEAT_NUMBER_FROM_RIGHT = 191

# Re-open the untouched source backup so the corrected split starts from the
# original joined chair mesh, even though an earlier draft was already saved.
bpy.ops.wm.open_mainfile(filepath=SOURCE_BLEND)

source = bpy.data.objects.get(SOURCE_NAME)
if source is None or source.type != "MESH":
    raise RuntimeError(f"Required source mesh not found: {SOURCE_NAME}")

source_mesh = source.data
original_face_count = len(source_mesh.polygons)
if not original_face_count:
    raise RuntimeError("Source seat mesh has no polygons")

# Find the 24 row centers from polygon centers along local X. Within each row,
# split the ordered faces into 24 contiguous seat groups. Equal face-count
# groups follow the actual mesh spacing better than a guessed uniform grid.
face_centers = []
for poly in source_mesh.polygons:
    center = sum((source_mesh.vertices[index].co for index in poly.vertices), start=Vector()) / len(poly.vertices)
    face_centers.append((poly.index, center))


def one_dimensional_kmeans(values, cluster_count):
    ordered = sorted(values)
    centers = [ordered[round((index + 0.5) * len(ordered) / cluster_count)] for index in range(cluster_count)]
    for _ in range(100):
        groups = [[] for _ in centers]
        for value in ordered:
            nearest = min(range(cluster_count), key=lambda index: abs(value - centers[index]))
            groups[nearest].append(value)
        updated = [sum(group) / len(group) if group else centers[index]
                   for index, group in enumerate(groups)]
        if max(abs(a - b) for a, b in zip(centers, updated)) < 1e-7:
            centers = updated
            break
        centers = updated
    return sorted(centers)


row_centers = one_dimensional_kmeans([center.x for _, center in face_centers], ROWS)
if len(row_centers) != ROWS:
    raise RuntimeError(f"Could not identify all {ROWS} rows")

faces_by_row = [[] for _ in range(ROWS)]
for face_index, center in face_centers:
    row_index = min(range(ROWS), key=lambda index: abs(center.x - row_centers[index]))
    faces_by_row[row_index].append((center.y, face_index))

faces_by_seat = []
for row_faces in faces_by_row:
    ordered_faces = sorted(row_faces)
    base_count, remainder = divmod(len(ordered_faces), SEATS_PER_ROW)
    seat_groups = []
    offset = 0
    for seat_index in range(SEATS_PER_ROW):
        group_size = base_count + (1 if seat_index < remainder else 0)
        seat_groups.append([face_index for _, face_index in ordered_faces[offset:offset + group_size]])
        offset += group_size
    faces_by_seat.append(seat_groups)

for row_index, seats in enumerate(faces_by_seat):
    for seat_index, face_indices in enumerate(seats):
        if len(face_indices) < 20 or len(face_indices) > 30:
            raise RuntimeError(
                f"Seat geometry assignment looks incomplete at row {row_index + 1}, "
                f"seat column {seat_index + 1}: {len(face_indices)} faces"
            )

created = []
for row_index, seats in enumerate(faces_by_seat):
    # Keep rows 1 and 2 centered and clear of neighboring blocks by removing
    # the two outside chairs. Negative Y is the right side when facing this block.
    kept_seat_indices = range(1, 23) if row_index < 2 else range(SEATS_PER_ROW)
    for seat_index in kept_seat_indices:
        face_indices = seats[seat_index]
        used_vertex_indices = sorted({
            vertex_index
            for face_index in face_indices
            for vertex_index in source_mesh.polygons[face_index].vertices
        })
        vertex_lookup = {old_index: new_index for new_index, old_index in enumerate(used_vertex_indices)}
        vertices = [source_mesh.vertices[index].co[:] for index in used_vertex_indices]
        polygons = [
            [vertex_lookup[index] for index in source_mesh.polygons[face_index].vertices]
            for face_index in face_indices
        ]

        seat_number = FIRST_SEAT_NUMBER_FROM_RIGHT + (seat_index - 1 if row_index < 2 else seat_index)
        seat_name = f"{BLOCK_ID}-{row_index + 1}-{seat_number}"
        seat_mesh = bpy.data.meshes.new(f"{seat_name}_Mesh")
        seat_mesh.from_pydata(vertices, [], polygons)
        for material in source_mesh.materials:
            seat_mesh.materials.append(material)
        seat_mesh.update()
        for new_poly, old_face_index in zip(seat_mesh.polygons, face_indices):
            old_poly = source_mesh.polygons[old_face_index]
            new_poly.material_index = old_poly.material_index
            new_poly.use_smooth = old_poly.use_smooth

        seat_object = bpy.data.objects.new(seat_name, seat_mesh)
        seat_object.matrix_world = source.matrix_world.copy()
        seat_object.color = source.color
        for collection in source.users_collection:
            collection.objects.link(seat_object)
        created.append(seat_object)

expected_count = FRONT_ROW_SEATS * 2 + SEATS_PER_ROW * (ROWS - 2)
if len(created) != expected_count:
    raise RuntimeError(f"Created {len(created)} seat objects; expected {expected_count}")

if len({obj.name for obj in created}) != expected_count:
    raise RuntimeError("Generated seat object names are not unique")

bpy.data.objects.remove(source, do_unlink=True)
if source_mesh.users == 0:
    bpy.data.meshes.remove(source_mesh)

bpy.ops.wm.save_as_mainfile(filepath=TARGET_BLEND)
print(f"Created {len(created)} independent chairs for block {BLOCK_ID}; source faces={original_face_count}; kept faces={sum(len(obj.data.polygons) for obj in created)}")
