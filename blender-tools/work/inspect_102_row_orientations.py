import bpy,re,math
from mathutils import Vector
for row in range(9,25):
 vals=[]
 for obj in bpy.context.scene.objects:
  m=re.fullmatch(rf'102-{row}-\d+',obj.name)
  if m: vals.append(obj)
 vals.sort(key=lambda o:int(o.name.split('-')[2]))
 if not vals: print('ROW',row,'missing');continue
 angles=[o.rotation_euler.z for o in vals]
 x=sum(math.cos(a) for a in angles)/len(angles);y=sum(math.sin(a) for a in angles)/len(angles)
 angle=math.atan2(y,x)
 # local -X is the chair's forward direction
 forward=Vector((-math.cos(angle),-math.sin(angle),0))
 axis=vals[-1].matrix_world.translation-vals[0].matrix_world.translation;axis.z=0;axis.normalize()
 print('ROW',row,'n',len(vals),'yaw',round(angle,4),'forward',tuple(round(v,3) for v in forward),'rowaxis',tuple(round(v,3) for v in axis),'center',tuple(round(v,3) for v in sum((o.matrix_world.translation.copy() for o in vals),Vector())/len(vals)))
