import bpy,re
from mathutils import Vector
for row in (23,24):
 vals=[]
 for o in bpy.context.scene.objects:
  m=re.fullmatch(rf'134-{row}-(\d+)',o.name)
  if m: vals.append((int(m.group(1)),o))
 vals.sort()
 pts=[o.matrix_world.translation.copy() for _,o in vals]
 gaps=[(b-a).length for a,b in zip(pts,pts[1:])]
 print('ROW',row,'N',len(vals),'NUMBERS',vals[0][0] if vals else None,vals[-1][0] if vals else None,'CENTER',tuple(round(v,4) for v in sum(pts,Vector())/len(pts)) if pts else None,'AXIS',tuple(round(v,4) for v in (pts[-1]-pts[0]).normalized()) if pts else None,'GAPS',round(min(gaps),4) if gaps else None,round(max(gaps),4) if gaps else None)
 if vals:
  for n,o in (vals[:2]+vals[-2:]):
   bottom=min((o.matrix_world@v.co).z for v in o.data.vertices)
   print(o.name,tuple(round(v,4) for v in o.matrix_world.translation),'bottom',round(bottom,4))
