import bpy
import re
from mathutils import Vector

PATTERN=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$')
seat_objects={}
for obj in bpy.context.scene.objects:
    match=PATTERN.fullmatch(obj.name)
    if match and obj.type=='MESH' and 101<=int(match.group(1))<=146:
        seat_objects[obj.name]=obj

scene_object_count=len(bpy.context.scene.objects)
name_snapshot=set(obj.name for obj in bpy.context.scene.objects)
seat_name_snapshot=set(seat_objects)
if len(seat_objects)!=22212:
    raise RuntimeError(f'Expected 22,212 first-tier seat objects; found {len(seat_objects)}')

# Build the proposed layout from the current scene without changing object data,
# counts, names, seat heights, or rotations.
preview_path=bpy.path.abspath('//blender-tools/work/preview_regularized_ring.py')
with open(preview_path,'r',encoding='utf-8') as script_file:
    preview_code=compile(script_file.read(),preview_path,'exec')
preview_scope={}
exec(preview_code,preview_scope,preview_scope)
targets=preview_scope.get('targets',{})
if set(targets)!=seat_name_snapshot:
    missing=sorted(seat_name_snapshot-set(targets))[:5]
    extra=sorted(set(targets)-seat_name_snapshot)[:5]
    raise RuntimeError(f'Target seat name set differs from scene; missing={missing}, extra={extra}')

before_bottom={}
for name,obj in seat_objects.items():
    before_bottom[name]=min((obj.matrix_world@vertex.co).z for vertex in obj.data.vertices)

for name,obj in seat_objects.items():
    x,y,_=targets[name]
    world=obj.matrix_world.copy()
    world.translation=Vector((x,y,world.translation.z))
    obj.matrix_world=world

bpy.context.view_layer.update()
for name,obj in seat_objects.items():
    after_bottom=min((obj.matrix_world@vertex.co).z for vertex in obj.data.vertices)
    if abs(after_bottom-before_bottom[name])>1e-5:
        raise RuntimeError(f'{name}: row-floor height changed by {after_bottom-before_bottom[name]:.6f} m')

if len(bpy.context.scene.objects)!=scene_object_count:
    raise RuntimeError('Scene object count changed unexpectedly')
if set(obj.name for obj in bpy.context.scene.objects)!=name_snapshot:
    raise RuntimeError('Scene object names changed unexpectedly')
if set(name for name,obj in seat_objects.items() if obj.type=='MESH')!=seat_name_snapshot:
    raise RuntimeError('First-tier seat object set changed unexpectedly')

bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print(f'Regularized {len(seat_objects)} first-tier seats in blocks 101-146. '
      'Names, object counts, rotations, and all seat floor heights were preserved.')
