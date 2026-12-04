import bpy,re,math
from collections import defaultdict
pat=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$'); cnt=defaultdict(int); cap=defaultdict(int)
for o in bpy.context.scene.objects:
 m=pat.fullmatch(o.name)
 if m and o.type=='MESH': cnt[(int(m[1]),int(m[2]))]+=1
for (b,r),n in cnt.items(): cap[b]=max(cap[b],n)
for row in range(1,25):
 active=[b for b in sorted(cap) if cnt.get((b,row),0)]
 p=[o.matrix_world.translation for o in bpy.context.scene.objects if (m:=pat.fullmatch(o.name)) and int(m[2])==row and o.type=='MESH']
 if not p: continue
 rx=max(abs(v.x) for v in p); ry=max(abs(v.y) for v in p); h=((rx-ry)/(rx+ry))**2; P=math.pi*(rx+ry)*(1+3*h/(10+math.sqrt(4-3*h)))
 w=sum((cap[b]-1)*.45 for b in active)
 print(row,'active',len(active),'capacityW',round(w,1),'P',round(P,1),'gaps',round((P-w)/len(active),2))
