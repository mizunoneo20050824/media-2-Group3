import bpy, math
from mathutils import Vector
shell=bpy.data.objects['Stand_Tier1_Shell'].data
for row in [1,13,14,18,24]:
 arr=[o for o in bpy.data.objects if o.name.startswith(f'125-{row}-')]
 center=sum((o.location for o in arr),Vector())/len(arr)
 lo=min(arr,key=lambda o:o.location.x).location;hi=max(arr,key=lambda o:o.location.x).location;u=(hi-lo).normalized();u.z=0;u.normalize();n=Vector((-u.y,u.x,0))
 base=1.45+.345*(row-1)
 cand=[]
 for p in shell.polygons:
  if abs(p.normal.z)<.99:continue
  c=sum((shell.vertices[i].co for i in p.vertices),Vector())/len(p.vertices)
  if abs(c.z-(base-.0053))>.012:continue
  d=(c-center).dot(n); t=(c-center).dot(u)
  if abs(d)<2 and abs(t)<len(arr)*.225+1:cand.append((t,d,c))
 print('ROW',row,'seat center',tuple(round(a,3) for a in center),'dir',tuple(round(a,3) for a in u),'candidates',len(cand))
 bins={}
 for t,d,c in cand:
  k=round(t/.75)
  bins.setdefault(k,[]).append(d)
 for k in sorted(bins):
  vals=bins[k];print(' ',round(k*.75,2),round(sum(vals)/len(vals),3),(round(min(vals),2),round(max(vals),2)),len(vals))
