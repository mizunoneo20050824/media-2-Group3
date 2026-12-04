import bpy,re
from mathutils import Vector
for row in (23,24):
 entries=[]
 for obj in bpy.context.scene.objects:
  m=re.fullmatch(rf'108-{row}-(\d+)',obj.name)
  if m: entries.append((int(m.group(1)),obj))
 entries.sort()
 pts=[o.matrix_world.translation.copy() for _,o in entries]
 gaps=[(b-a).length for a,b in zip(pts,pts[1:])]
 print('ROW',row,'n',len(entries),'numbers',entries[0][0] if entries else None,entries[-1][0] if entries else None,'axis',tuple(round(v,4) for v in (pts[-1]-pts[0]).normalized()) if pts else None,'gaps',round(min(gaps),4) if gaps else None,round(max(gaps),4) if gaps else None,'bottom',round(min((o.matrix_world@v.co).z for _,o in entries for v in o.data.vertices),4) if entries else None)
 if entries:
  for n,o in (entries[0],entries[-1]): print(o.name,tuple(round(v,4) for v in o.matrix_world.translation))
