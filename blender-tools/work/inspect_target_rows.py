import bpy,math
from mathutils import Vector
blocks=['132','130','129','133','128','134']
for block in blocks:
 obj=bpy.data.objects[f'Seats_Tier1_{block}'];m=obj.data;base=min(v.co.z for v in m.vertices);centers=[];dirs=[];counts=[]
 for r in range(24):
  level=base+r*.345
  pts=[v.co.copy() for v in m.vertices if abs(v.co.z-level)<=.006]
  counts.append(len(pts))
  if len(pts)<30: centers.append(None);dirs.append(None);continue
  mx=sum(p.x for p in pts)/len(pts);my=sum(p.y for p in pts)/len(pts)
  xx=sum((p.x-mx)**2 for p in pts)/len(pts);yy=sum((p.y-my)**2 for p in pts)/len(pts);xy=sum((p.x-mx)*(p.y-my) for p in pts)/len(pts)
  a=.5*math.atan2(2*xy,xx-yy);u=Vector((math.cos(a),math.sin(a),0))
  centers.append(Vector((mx,my,level)));dirs.append(u)
 outward=(centers[-1]-centers[0]).normalized();front=-outward;right=Vector((-front.y,front.x,0))
 print('BLOCK',block,'base',round(base,4),'counts',min(counts),max(counts),'center first/mid/last',[tuple(round(v,3) for v in centers[i]) for i in [0,11,23]])
 for r in [0,1,11,23]:
  u=dirs[r]
  if u.dot(right)<0:u.negate()
  print(' row',r+1,'nV',counts[r],'axis+',tuple(round(v,3) for v in u),'right',tuple(round(v,3) for v in right),'dot',round(u.dot(right),3),'step',round((centers[min(r+1,23)]-centers[max(0,r-1)]).length/(2 if 0<r<23 else 1),3))
