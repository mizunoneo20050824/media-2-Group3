import bpy,re,math
from collections import defaultdict
from mathutils import Vector
pat=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$'); g=defaultdict(list); cap=defaultdict(int)
for o in bpy.context.scene.objects:
 m=pat.fullmatch(o.name)
 if m and o.type=='MESH':
  b,r=int(m[1]),int(m[2]); g[(b,r)].append(o); cap[b]=max(cap[b],len(g[(b,r)]))
width=sum(max(0,n-1)*.45 for n in cap.values())
print('CAPACITY_WIDTH',width,'sumSeats',sum(cap.values()),'blocks',len(cap))
for row in range(1,25):
 ps=[o.matrix_world.translation for (b,r),os in g.items() if r==row for o in os]
 if not ps:continue
 rx=max(abs(p.x) for p in ps); ry=max(abs(p.y) for p in ps)
 # Ramanujan circumference
 h=((rx-ry)/(rx+ry))**2
 P=math.pi*(rx+ry)*(1+3*h/(10+math.sqrt(4-3*h)))
 active=sum(1 for b in cap if g.get((b,row)))
 nseat=sum(len(g[(b,row)]) for b in cap if g.get((b,row)))
 pitchwidth=sum(max(0,len(g[(b,row)])-1)*.45 for b in cap if g.get((b,row)))
 print('ROW',row,'rxry',round(rx,1),round(ry,1),'P',round(P,1),'active',active,'seats',nseat,'usedpitch',round(pitchwidth,1),'freeIfActual',round(P-pitchwidth,1),'gapAvgActual',round((P-pitchwidth)/max(active,1),2),'gapIfMaxCaps',round((P-width)/46,2))
