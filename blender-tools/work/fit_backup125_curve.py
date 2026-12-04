import bpy, collections, math
from mathutils import Vector
m=bpy.data.objects['Seats_Tier1_125'].data
chunks=[]
for k in range(len(m.vertices)//64):
 vs=[m.vertices[i].co for i in range(k*64,(k+1)*64)]
 c=Vector(tuple(sum(v[a] for v in vs)/64 for a in range(3)))
 chunks.append(c)
# group approximate rows by nearest 0.345 z progression
for row in range(24):
 base=1.45+.345*row
 vals=[c for c in chunks if abs(c.z-(base+.412))<.12]
 print('ROW',row+1,'count',len(vals),'center',tuple(round(sum(c[a] for c in vals)/len(vals),3) for a in range(3)) if vals else None)
 if row in (0,12,13,23):
  vals.sort(key=lambda c:c.x)
  print('  first/mid/last',[(round(vals[i].x,3),round(vals[i].y,3),round(vals[i].z,3)) for i in [0,len(vals)//4,len(vals)//2,3*len(vals)//4,len(vals)-1]] if vals else [])
