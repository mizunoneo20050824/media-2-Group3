import bpy
from mathutils import Vector
backup=r'C:\Users\emina\OneDrive - NITech\ドキュメント\メディア演習2\media-2-Group3\seat.blend.codex-backup-20261127-233722'
with bpy.data.libraries.load(backup,link=False) as (src,dst):dst.objects=['Seats_Tier1_131']
o=dst.objects[0];m=o.data;base=min(v.co.z for v in m.vertices)
for r in [0,1,2,23]:
 pts=[v.co for v in m.vertices if abs(v.co.z-(base+r*.345))<=.006]
 c=Vector(tuple(sum(p[i] for p in pts)/len(pts) for i in range(3)))
 arr=[x for x in bpy.data.objects if x.name.startswith(f'131-{r+1}-')]
 actual=sum((x.location for x in arr),Vector())/len(arr)
 print('row',r+1,'n',len(pts),'source',tuple(round(v,3) for v in c),'chairs',tuple(round(v,3) for v in actual),'delta',tuple(round(v,3) for v in actual-c))
