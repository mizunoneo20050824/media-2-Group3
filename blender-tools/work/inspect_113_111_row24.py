import bpy,re
from mathutils import Vector
for block,nums in [('113',range(341,361)),('111',range(281,305))]:
 print('BLOCK',block)
 for row in (23,24):
  entries=[]
  for obj in bpy.context.scene.objects:
   m=re.fullmatch(rf'{block}-{row}-(\d+)',obj.name)
   if m: entries.append((int(m.group(1)),obj))
  entries.sort()
  pts=[obj.matrix_world.translation.copy() for _,obj in entries]
  gaps=[(b-a).length for a,b in zip(pts,pts[1:])]
  print('ROW',row,'count',len(entries),'expected',len(nums),'nums',entries[0][0] if entries else None,entries[-1][0] if entries else None,'center',tuple(round(v,4) for v in sum(pts,Vector())/len(pts)) if pts else None,'axis',tuple(round(v,4) for v in (pts[-1]-pts[0]).normalized()) if pts else None,'gaps',round(min(gaps),4) if gaps else None,round(max(gaps),4) if gaps else None,'avg',round(sum(gaps)/len(gaps),4) if gaps else None)
  if row==24 and entries:
   for n,obj in (entries[0],entries[-1]):
    bottom=min((obj.matrix_world@v.co).z for v in obj.data.vertices)
    print(obj.name,tuple(round(v,4) for v in obj.matrix_world.translation),'bottom',round(bottom,4))
