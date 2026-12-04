import bpy
import math
import re
import bisect
from collections import Counter, defaultdict
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

PITCH=0.45
FIRST_ROW=3
TREAD_Z=[
    1.4500,1.7978,2.1456,2.4795,2.8273,3.1751,3.5229,3.8707,
    4.2046,4.5524,4.9002,5.2480,5.5958,5.9297,6.2775,6.6253,
    6.9731,7.3209,7.6547,8.0025,8.3503,8.6981,9.0459,9.3798,
]
TARGETS={
    '104': {
        'counts':[22]*3+[23]+[26]*5+[28]*13,
        'right_by_row':{3:73,4:73,5:73,6:74},
        'default_right':71,
    },
    '108': {
        'counts':[12]*6+[24]*16,
        'right':191,
    },
}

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

def principal_xy(points):
    mx=sum(point.x for point in points)/len(points)
    my=sum(point.y for point in points)/len(points)
    xx=sum((point.x-mx)**2 for point in points)/len(points)
    yy=sum((point.y-my)**2 for point in points)/len(points)
    xy=sum((point.x-mx)*(point.y-my) for point in points)/len(points)
    angle=0.5*math.atan2(2.0*xy,xx-yy)
    return Vector((math.cos(angle),math.sin(angle),0.0)).normalized()

source_info={}
for block,config in TARGETS.items():
    source=bpy.data.objects.get(f'Seats_Tier1_{block}')
    if source is None or source.type!='MESH':
        raise RuntimeError(f'Required source mesh Seats_Tier1_{block} is missing')
    if any(re.fullmatch(rf'{block}-\d+-\d+',obj.name) for obj in bpy.context.scene.objects):
        raise RuntimeError(f'Block {block} already has individual seat objects')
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
            raise RuntimeError(f'Block {block}, row {row_number}: insufficient source support vertices ({len(support)})')
        rows.append({
            'number':row_number,
            'points':support,
            'center':sum(support,Vector())/len(support),
            'floor_z':TREAD_Z[row_number-1],
        })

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
    source_info[block]={
        'source':source,
        'collections':list(source.users_collection),
        'rows':rows,
        'counts':config['counts'],
        'config':config,
        'color_faces':color_faces,
        'color_tree':color_tree,
    }

created=defaultdict(list)
up=Vector((0.0,0.0,1.0))
for block,config in TARGETS.items():
    info=source_info[block]
    for row_index,seat_count in enumerate(config['counts']):
        row=info['rows'][row_index]
        previous=info['rows'][max(0,row_index-1)]['center']
        following=info['rows'][min(len(info['rows'])-1,row_index+1)]['center']
        front=previous-following
        front.z=0.0
        if front.length<1e-6:
            front=Vector((-row['center'].x,-row['center'].y,0.0))
        front.normalize()
        row_axis=principal_xy(row['points'])
        viewer_right=up.cross(front).normalized()
        if row_axis.dot(viewer_right)<0:
            row_axis.negate()
        angle=math.atan2(front.y,front.x)-math.pi
        angle=math.atan2(math.sin(angle),math.cos(angle))
        rotation=Matrix.Rotation(angle,3,'Z')
        row_number=row['number']

        # Block 108 rows 3-8 retain the wheelchair aisle between six-seat groups.
        if block=='108' and row_number<=8:
            slot_indices=list(range(6))+list(range(18,24))
        else:
            slot_indices=list(range(seat_count))

        for column_from_right,slot_index in enumerate(slot_indices):
            if block=='108' and row_number<=8:
                lateral=((23/2.0)-slot_index)*PITCH
                seat_number=191+slot_index if slot_index<6 else 209+(slot_index-18)
            else:
                lateral=((seat_count-1)/2.0-column_from_right)*PITCH
                if block=='104':
                    right=info['config']['right_by_row'].get(row_number,info['config']['default_right'])
                    seat_number=right+column_from_right
                else:
                    seat_number=info['config']['right']+column_from_right

            foot_center=row['center']+row_axis*lateral
            foot_center.z=row['floor_z']
            name=f'{block}-{row_number}-{seat_number}'

            mesh=prototype_mesh.copy()
            mesh.name=f'{name}_Mesh'
            for vertex in mesh.vertices:
                vertex.co-=prototype_center
            color_index=3
            if info['color_tree']:
                color_index=info['color_faces'][info['color_tree'].find(foot_center)[1]][1]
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
            for collection in info['collections']:
                collection.objects.link(seat)
            created[block].append(seat)

bpy.context.view_layer.update()
for block,seats in created.items():
    info=source_info[block]
    expected_rows=Counter({FIRST_ROW+i:count for i,count in enumerate(info['counts'])})
    actual_rows=Counter(int(seat.name.split('-')[1]) for seat in seats)
    if len(seats)!=sum(info['counts']) or len({seat.name for seat in seats})!=len(seats) or actual_rows!=expected_rows:
        raise RuntimeError(f'Block {block}: seat counts, names, or row distribution are incorrect')
    for seat in seats:
        row_number=int(seat.name.split('-')[1])
        lowest=min((seat.matrix_world@vertex.co).z for vertex in seat.data.vertices)
        if abs(lowest-TREAD_Z[row_number-1])>0.002:
            raise RuntimeError(f'{seat.name} is not on its named row floor: {lowest:.4f}')

numbers_108_row3=sorted(int(seat.name.split('-')[2]) for seat in created['108'] if seat.name.startswith('108-3-'))
if numbers_108_row3!=list(range(191,197))+list(range(209,215)):
    raise RuntimeError(f'Block 108 row 3 numbering is incorrect: {numbers_108_row3}')

for info in source_info.values():
    source=info['source']
    mesh=source.data
    bpy.data.objects.remove(source,do_unlink=True)
    if mesh.users==0:
        bpy.data.meshes.remove(mesh)

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('Created individual seats:',{block:len(seats) for block,seats in created.items()},
      '; total=',sum(len(seats) for seats in created.values()),
      '; rows 3-24 placed on matching treads; block 108 rows 3-8 retain the number gap aisle; pitch=',PITCH)
