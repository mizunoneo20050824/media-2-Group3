import bpy, math
from mathutils import Vector
mesh=bpy.data.objects['Stand_Tier1_Shell'].data
# Solve least-squares coefficients using 3x3 Gaussian elimination.
def solve3(A,b):
 a=[A[i][:]+[b[i]] for i in range(3)]
 for i in range(3):
  p=max(range(i,3),key=lambda k:abs(a[k][i]));a[i],a[p]=a[p],a[i]
  q=a[i][i]
  if abs(q)<1e-12:raise ValueError('singular')
  for j in range(i,4):a[i][j]/=q
  for k in range(3):
   if k==i:continue
   q=a[k][i]
   for j in range(i,4):a[k][j]-=q*a[i][j]
 return [a[i][3] for i in range(3)]
for row in range(1,25):
 seats=[o for o in bpy.data.objects if o.name.startswith(f'125-{row}-')]
 center=sum((o.location for o in seats),Vector())/len(seats)
 a=min(seats,key=lambda o:o.location.x).location;b=max(seats,key=lambda o:o.location.x).location;u=(b-a).normalized();u.z=0;u.normalize();n=Vector((-u.y,u.x,0))
 base=sum(o.location.z for o in seats)/len(seats)-0.4118
 cand=[]
 for p in mesh.polygons:
  if abs(p.normal.z)<.99:continue
  c=sum((mesh.vertices[i].co for i in p.vertices),Vector())/len(p.vertices)
  if abs(c.z-base)>.025:continue
  q=c-center;t=q.dot(u);d=q.dot(n)
  if abs(t)<=len(seats)*.225+1 and abs(d)<1.2:cand.append((t,d))
 if len(cand)<3:print('ROW',row,'too_few',len(cand));continue
 # quadratic least-squares sums
 sums=[sum(t**k for t,d in cand) for k in range(5)]
 rhs=[sum(d*t**k for t,d in cand) for k in range(3)]
 A=[[sums[i+j] for j in range(3)] for i in range(3)]
 aa,bb,cc=solve3(A,rhs);L=(len(seats)-1)*.45/2
 sag=-aa*L*L
 print('ROW',row,'samples',len(cand),'d_end/center/end',tuple(round(aa*t*t+bb*t+cc,3) for t in (-L,0,L)),'sag',round(sag,3),'max_derivative',round(max(abs(-2*aa*L+bb),abs(2*aa*L+bb)),3))
