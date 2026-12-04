import bpy,re,math
from collections import defaultdict
pat=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$'); g=defaultdict(list)
for o in bpy.context.scene.objects:
 m=pat.fullmatch(o.name)
 if m and o.type=='MESH': g[(int(m[1]),int(m[2]))].append((int(m[3]),o))
for row in (3,10,14,18,22,24):
 items=[]
 for (b,r),seats in g.items():
  if r!=row: continue
  seats.sort(); ps=[o.matrix_world.translation.copy() for _,o in seats]
  center=sum(ps,ps[0].copy()*0)/len(ps)
  angle=math.atan2(center.y,center.x)
  items.append((angle,b,ps[0],ps[-1]))
 items.sort()
 gaps=[]
 for i,(a,b,p0,p1) in enumerate(items):
  an,c,q0,q1=items[(i+1)%len(items)]
  dist,pa,pb=min(((p-q).length,p,q) for p in (p0,p1) for q in (q0,q1))
  gaps.append((dist,b,c))
 print('ROW',row,'avg',round(sum(d for d,_,_ in gaps)/len(gaps),3),'minmax',round(min(d for d,_,_ in gaps),3),round(max(d for d,_,_ in gaps),3))
 print(' ', ' '.join(f'{b}-{c}:{d:.2f}' for d,b,c in gaps))
