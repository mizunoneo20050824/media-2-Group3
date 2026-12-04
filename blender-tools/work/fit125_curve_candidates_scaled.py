import bpy, math
from mathutils import Vector
mesh=bpy.data.objects['Stand_Tier1_Shell'].data
def solve3(A,b):
 a=[A[i][:]+[b[i]] for i in range(3)]
 for i in range(3):
  p=max(range(i,3),key=lambda k:abs(a[k][i]));a[i],a[p]=a[p],a[i]
  q=a[i][i]
  for j in range(i,4):a[i][j]/=q
  for k in range(3):
   if k==i:continue
   q=a[k][i]
   for j in range(i,4):a[k][j]-=q*a[i][j]
 return [a[i][3] for i in range(3)]
for row in range(1,25):
 seats=[o for o in bpy.data.objects if o.name.startswith(f'125-{row}-')]
 center=sum((o.location for o in seats),Vector())/len(seats)
 left=min(seats,key=lambda o:o.location.x).location;right=max(seats,key=lambda o:o.location.x).location
 u=(right-left).normalized();u.z=0;u.normalize();n=Vector((-u.y,u.x,0))
 base=sum(o.location.z for o in seats)/len(seats)-.4118
 L=(len(seats)-1)*.45/2
 cand=[]
 for p in mesh.polygons:
  if abs(p.normal.z)<.99:continue
  c=sum((mesh.vertices[i].co for i in p.vertices),Vector())/len(p.vertices)
  if abs(c.z-base)>.025:continue
  q=c-center;t=q.dot(u)/L;d=q.dot(n)
  if abs(t)<=1+1/L and abs(d)<1.2:cand.append((t,d))
 if len(cand)<3: print('ROW',row,'too_few',len(cand));continue
 sums=[sum(t**k for t,d in cand) for k in range(5)]
 rhs=[sum(d*t**k for t,d in cand) for k in range(3)]
 aa,bb,cc=solve3([[sums[i+j] for j in range(3)] for i in range(3)],rhs)
 print('ROW',row,'samples',len(cand),'d_end/center/end',tuple(round(aa*t*t+bb*t+cc,3) for t in (-1,0,1)),'sag',round(-aa,3),'slope',round(max(abs(-2*aa+bb),abs(2*aa+bb)),3))
