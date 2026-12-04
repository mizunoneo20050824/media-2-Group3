import bpy
import re
import statistics
from mathutils import Vector


SEAT_PITCH = 0.45
SEAT_WIDTH = 0.4316558838
SEAT_PATTERN = re.compile(r"131-(\d+)-(\d+)")

seats = [obj for obj in bpy.context.scene.objects if SEAT_PATTERN.fullmatch(obj.name)]
if len(seats) != 572:
    raise RuntimeError(f"Expected 572 seats in block 131, found {len(seats)}")

rows = {}
for obj in seats:
    match = SEAT_PATTERN.fullmatch(obj.name)
    row_number = int(match.group(1))
    seat_number = int(match.group(2))
    seats_in_row = 22 if row_number <= 2 else 24
    seat_index = seat_number - 191
    if not 0 <= seat_index < seats_in_row:
        raise RuntimeError(f"Unexpected seat number in {obj.name}")
    rows.setdefault(row_number, []).append((seat_index, obj))

if len(rows) != 24:
    raise RuntimeError(f"Expected 24 rows, found {len(rows)}")

# Keep the neighboring blocks fixed and make sure the widened, even rows fit
# between them before moving any seat.
neighbor_names = ("Seats_Tier1_130", "Seats_Tier1_132")
neighbors = [bpy.data.objects.get(name) for name in neighbor_names]
if any(obj is None for obj in neighbors):
    raise RuntimeError("Could not find both neighboring seat blocks")

neighbor_y_bounds = []
for obj in neighbors:
    world_bounds = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    neighbor_y_bounds.append((min(point.y for point in world_bounds), max(point.y for point in world_bounds)))

half_width = SEAT_WIDTH / 2
outer_extent = SEAT_PITCH * (24 - 1) / 2 + half_width
if -outer_extent <= neighbor_y_bounds[0][1] or outer_extent >= neighbor_y_bounds[1][0]:
    raise RuntimeError(
        f"Uniform seat pitch would overlap adjacent blocks: extent={outer_extent:.3f}, "
        f"neighbors={neighbor_y_bounds}"
    )

for row_number in range(1, 25):
    row_seats = sorted(rows[row_number], key=lambda entry: entry[0])
    expected_count = 22 if row_number <= 2 else 24
    if len(row_seats) != expected_count:
        raise RuntimeError(f"Row {row_number} has {len(row_seats)} seats, expected {expected_count}")

    row_x = statistics.median(obj.location.x for _, obj in row_seats)
    row_z = statistics.median(obj.location.z for _, obj in row_seats)
    center_index = (expected_count - 1) / 2
    for seat_index, obj in row_seats:
        obj.location.x = row_x
        obj.location.y = (seat_index - center_index) * SEAT_PITCH
        obj.location.z = row_z

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f"Spaced {len(seats)} seats at {SEAT_PITCH:.3f} units per seat; outer extent={outer_extent:.3f}")
