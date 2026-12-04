import bpy
from mathutils import Vector
m=bpy.data.objects['chair'].data
vs=[v.co for v in m.vertices]
z0=min(v.z for v in vs); z1=max(v.z for v in vs)
for lo,hi in [(0,.15),(.15,.35),(.35,.55),(.55,.7),(.7,.83)]:
 arr=[v for v in vs if z0+lo<=v.z<=z0+hi]
 print('SLICE',lo,hi,'n',len(arr),'center',tuple(round(sum(v[a] for v in arr)/len(arr),4) for a in (0,1,2)) if arr else None,'bounds',[(round(min(v[a] for v in arr),4),round(max(v[a] for v in arr),4)) for a in (0,1)] if arr else None)
print('FACE_NORMALS',[(tuple(round(c,2) for c in p.normal),sum(1 for q in m.polygons if tuple(round(c,2) for c in q.normal)==tuple(round(c,2) for c in p.normal))) for p in list(m.polygons)[:12]])
