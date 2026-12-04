import bpy
import math
import re
import bisect
from collections import Counter
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

BLOCK='114'
FIRST_ROW=3
PITCH=0.45
RIGHTMOST=361
ROW_COUNTS=[12]*3+[13]*6+[14]*7+[28]*6
TREAD_Z=[
    1.4500,1.7978,2.1456,2.4795,2.8273,3.1751,3.5229,3.8707,
    4.2046,4.5524,4.9002,5.2480,5.5958,5.9297,6.2775,6.6253,
    6.9731,7.3209,7.6547,8.0025,8.3503,8.6981,9.0459,9.3798,
]

prototype=bpy.data.objects.get('chair')
if prototype is None or prototype.type!='MESH' or not prototype.data.vertices or not prototype.data.polygons:
    raise RuntimeError("Required mesh prototype 'chair' is missing or empty")
prototype_mesh=prototype.data
prototype_center=Vector(tuple(
    (min(corner[axis] for corner in prototype.bound_box)+max(corner[axis] for corner in prototype.bound_box))/2.0
    for axis in range(3)
))
centered_vertices=[vertex.co.copy()-prototype_center for vertex in prototype_mesh.vertices]
lowest_z=min(vertex.z for vertex in centered_vertices)
bottom_vertices=[vertex for vertex in centered_vertices if vertex.z<=lowest_z+1e-5]
if not bottom_vertices:
    raise RuntimeError('Could not determine chair base')
bottom_center=sum(bottom_vertices,Vector())/len(bottom_vertices)

source=bpy.data.objects.get(f'Seats_Tier1_{BLOCK}')
if source is None or source.type!='MESH':
    raise RuntimeError(f'Required source mesh Seats_Tier1_{BLOCK} is missing')
if any(re.fullmatch(rf'{BLOCK}-\d+-\d+',obj.name) for obj in bpy.context.scene.objects):
    raise RuntimeError('Block 114 already has individual seat objects')

points=[source.matrix_world@vertex.co for vertex in source.data.vertices]
support_by_row={row:[] for row in range(FIRST_ROW,25)}
for point in points:
    insertion=bisect.bisect_left(TREAD_Z,point.z)
    candidates=[index for index in (insertion-1,insertion) if 0<=index<len(TREAD_Z)]
    if candidates:
        idx=min(candidates,key=lambda index:abs(point.z-TREAD_Z[index]))
        row=idx+1
        if row in support_by_row and abs(point.z-TREAD_Z[idx])<=0.012:
            support_by_row[row].append(point)

rows=[]
for row_number in range(FIRST_ROW,25):
    support=support_by_row[row_number]
    if len(support)<40:
        raise RuntimeError(f'Row {row_number}: insufficient source support vertices ({len(support)})')
    rows.append({
        'number':row_number,
        'points':support,
        'center':sum(support,Vector())/len(support),
        'floor_z':TREAD_Z[row_number-1],
    })

def principal_xy(values):
    mx=sum(p.x for p in values)/len(values)
    my=sum(p.y for p in values)/len(values)
    xx=sum((p.x-mx)**2 for p in values)/len(values)
    yy=sum((p.y-my)**2 for p in values)/len(values)
    xy=sum((p.x-mx)*(p.y-my) for p in values)/len(values)
    angle=0.5*math.atan2(2.0*xy,xx-yy)
    return Vector((math.cos(angle),math.sin(angle),0.0)).normalized()

color_faces=[]
for poly in source.data.polygons:
    if poly.material_index not in (1,2,3,4,5):
        continue
    local_center=sum((source.data.vertices[index].co for index in poly.vertices),Vector())/len(poly.vertices)
    color_faces.append((source.matrix_world@local_center,poly.material_index))
color_tree=None
if color_faces:
    color_tree=KDTree(len(color_faces))
    for index,(position,_) in enumerate(color_faces):
        color_tree.insert(position,index)
    color_tree.balance()

up=Vector((0.0,0.0,1.0))
created=[]
for row_index,seat_count in enumerate(ROW_COUNTS):
    row=rows[row_index]
    previous=rows[max(0,row_index-1)]['center']
    following=rows[min(len(rows)-1,row_index+1)]['center']
    front=previous-following
    front.z=0.0
    if front.length<1e-6:
        front=Vector((-row['center'].x,-row['center'].y,0.0))
    front.normalize()
    row_axis=principal_xy(row['points'])
    viewer_right=up.cross(front).normalized()
    if row_axis.dot(viewer_right)<0.0:
        row_axis.negate()
    angle=math.atan2(front.y,front.x)-math.pi
    angle=math.atan2(math.sin(angle),math.cos(angle))
    rotation=Matrix.Rotation(angle,3,'Z')

    for column_from_right in range(seat_count):
        lateral=((seat_count-1)/2.0-column_from_right)*PITCH
        foot_center=row['center']+row_axis*lateral
        foot_center.z=row['floor_z']
        number=RIGHTMOST+column_from_right
        name=f'{BLOCK}-{row["number"]}-{number}'

        mesh=prototype_mesh.copy()
        mesh.name=f'{name}_Mesh'
        for vertex in mesh.vertices:
            vertex.co-=prototype_center
        color_index=3
        if color_tree:
            color_index=color_faces[color_tree.find(foot_center)[1]][1]
        if color_index>=len(mesh.materials):
            raise RuntimeError(f'Chair prototype lacks material slot {color_index} for {name}')
        for poly in mesh.polygons:
            if poly.material_index==3:
                poly.material_index=color_index
        mesh.update()

        seat=bpy.data.objects.new(name,mesh)
        seat.location=foot_center-rotation@bottom_center
        seat.rotation_mode='XYZ'
        seat.rotation_euler=(0.0,0.0,angle)
        seat.scale=prototype.scale.copy()
        seat.color=prototype.color
        for collection in source.users_collection:
            collection.objects.link(seat)
        created.append(seat)

bpy.context.view_layer.update()
expected_rows=Counter({FIRST_ROW+index:count for index,count in enumerate(ROW_COUNTS)})
actual_rows=Counter(int(seat.name.split('-')[1]) for seat in created)
if len(created)!=sum(ROW_COUNTS) or len({seat.name for seat in created})!=len(created) or actual_rows!=expected_rows:
    raise RuntimeError('Block 114 seat count, names, or row distribution is incorrect')
for seat in created:
    row_number=int(seat.name.split('-')[1])
    bottom=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
    if abs(bottom-TREAD_Z[row_number-1])>0.002:
        raise RuntimeError(f'{seat.name} is not on its named row floor: {bottom:.4f}')

source_mesh=source.data
bpy.data.objects.remove(source,do_unlink=True)
if source_mesh.users==0:
    bpy.data.meshes.remove(source_mesh)

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Created {len(created)} independent seats for block 114; row counts 3-24 verified, '
      f'all seat bottoms match their named tread; pitch={PITCH}; rightmost starts at {RIGHTMOST}.')
