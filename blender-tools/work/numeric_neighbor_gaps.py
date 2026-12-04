import bpy,re
from collections import defaultdict
pat=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$'); g=defaultdict(list)
for o in bpy.context.scene.objects:
 m=pat.fullmatch(o.name)
 if m and o.type=='MESH': g[(int(m[1]),int(m[2]))].append((int(m[3]),o))
for row in (1,2,3,10,14,18,22,24):
 data=[]
 for b in range(101,147):
  it=sorted(g.get((b,row),[]))
  if not it: continue
  ps=[o.matrix_world.translation.copy() for _,o in it]
  data.append((b,ps[0],ps[-1],ps))
 gaps=[]
 for b,p0,p1,ps in data:
  nxt=147 if b==146 else b+1
  other=next((x for x in data if x[0]==nxt),None)
  if other:
   _,q0,q1,qs=other
   dist,pa,pb=min(((p-q).length,p,q) for p in (p0,p1) for q in (q0,q1))
   gaps.append((b,nxt,dist,pa,pb))
 print('ROW',row,'N',len(gaps),'mean',round(sum(x[2] for x in gaps)/len(gaps),2) if gaps else None)
 print(' '.join(f'{a}-{b}:{d:.2f}' for a,b,d,_,_ in gaps))
