import bpy
import math
import re

FLOORS={
    9:4.2046,10:4.5524,11:4.9002,12:5.2480,13:5.5958,14:5.9297,
    15:6.2775,16:6.6253,17:6.9731,18:7.3209,19:7.6547,20:8.0025,
    21:8.3503,22:8.6981,23:9.0459,24:9.3798,
}

def row_objects(row):
    pattern=re.compile(rf'102-{row}-\d+')
    return sorted([obj for obj in bpy.context.scene.objects
                   if obj.type=='MESH' and pattern.fullmatch(obj.name)],
                  key=lambda obj:int(obj.name.split('-')[2]))

rows={row:row_objects(row) for row in range(9,25)}
expected={**{row:13 for row in range(9,12)},**{row:14 for row in range(12,19)},**{row:28 for row in range(19,25)}}
for row,count in expected.items():
    if len(rows[row])!=count:
        raise RuntimeError(f'Row {row}: expected {count} seats, found {len(rows[row])}')

def circular_mean(angles):
    return math.atan2(sum(math.sin(a) for a in angles),sum(math.cos(a) for a in angles))

angle_13_14=circular_mean([rows[12][0].rotation_euler.z,rows[15][0].rotation_euler.z])
angle_23_24=circular_mean([rows[21][0].rotation_euler.z,rows[22][0].rotation_euler.z])
targets={13:angle_13_14,14:angle_13_14,23:angle_23_24,24:angle_23_24}

for row,angle in targets.items():
    for seat in rows[row]:
        seat.rotation_mode='XYZ'
        seat.rotation_euler.z=angle

bpy.context.view_layer.update()
for row in targets:
    for seat in rows[row]:
        bottom=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
        if abs(bottom-FLOORS[row])>0.002:
            raise RuntimeError(f'{seat.name} moved off its row-{row} floor: {bottom:.4f}')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Aligned only block 102 rows 13, 14, 23, and 24 to adjacent good row directions; '
      'kept seat positions and tread contact unchanged; yaws=',{row:round(angle,4) for row,angle in targets.items()})
