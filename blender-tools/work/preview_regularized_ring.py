import bpy,re,math
from collections import defaultdict

PITCH=.45
AISLE=1.2
pat=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$')
rows=defaultdict(lambda:defaultdict(list)); capacity=defaultdict(int); seat_ids=defaultdict(list)
for obj in bpy.context.scene.objects:
 m=pat.fullmatch(obj.name)
 if m and obj.type=='MESH':
  b,r,n=int(m[1]),int(m[2]),int(m[3]); rows[r][b].append((n,obj)); capacity[b]=max(capacity[b],len(rows[r][b])); seat_ids[b].append(n)

def ellipse_data(items):
 ps=[o.matrix_world.translation for b in items for _,o in items[b]]
 minx=min(p.x for p in ps); maxx=max(p.x for p in ps); miny=min(p.y for p in ps); maxy=max(p.y for p in ps)
 cx=(minx+maxx)/2; cy=(miny+maxy)/2; rx=(maxx-minx)/2; ry=(maxy-miny)/2
 N=16384; us=[2*math.pi*i/N for i in range(N+1)]; ss=[0.0]
 for i in range(1,N+1):
  u0=us[i-1]; u1=us[i]; um=(u0+u1)/2
  speed=math.sqrt((rx*math.sin(um))**2+(ry*math.cos(um))**2)
  ss.append(ss[-1]+speed*(u1-u0))
 return cx,cy,rx,ry,us,ss,ss[-1]

def arc_for_xy(x,y,d):
 cx,cy,rx,ry,us,ss,P=d
 u=math.atan2((y-cy)/ry,(x-cx)/rx)%(2*math.pi)
 i=min(len(us)-2,int(u/(2*math.pi)*(len(us)-1)))
 f=(u-us[i])/(us[i+1]-us[i]); return ss[i]+f*(ss[i+1]-ss[i])

def xy_for_arc(s,d):
 cx,cy,rx,ry,us,ss,P=d
 s%=P
 lo=0; hi=len(ss)-1
 while lo+1<hi:
  mid=(lo+hi)//2
  if ss[mid]<=s:lo=mid
  else:hi=mid
 f=(s-ss[lo])/(ss[hi]-ss[lo]) if ss[hi]>ss[lo] else 0
 u=us[lo]+f*(us[hi]-us[lo])
 return cx+rx*math.cos(u),cy+ry*math.sin(u)

# Use block 131 as the fixed angular reference. Rows that share the same active
# block set use one common sector layout, with sparse rows retaining empty slots.
sequence=list(range(131,147))+list(range(101,131))
ref_for_row={}
for r in rows:
 ref_for_row[r]=3 if r<=8 else 9 if r<=13 else 14 if r<=18 else 24

layouts={}
ref_data=ellipse_data(rows[24]); ref131=rows[24][131]
ref_center=sum((o.matrix_world.translation for _,o in ref131),ref131[0][1].matrix_world.translation*0)/len(ref131)
phase=arc_for_xy(ref_center.x,ref_center.y,ref_data)/ref_data[-1]
for ref in sorted(set(ref_for_row.values())):
 current=rows[ref]; active=[b for b in sequence if b in current]
 d=ellipse_data(current); P=d[-1]
 weights={b:max(1,capacity[b]-1,max(seat_ids[b])-min(seat_ids[b]))*PITCH for b in active}
 gap=(P-sum(weights.values()))/len(active)
 if gap<0.6: raise RuntimeError(f'Row layout {ref} has too little room between blocks: {gap:.3f} m')
 start=phase*P-weights[131]/2
 layouts[ref]=(d,P,active,weights,gap,start,phase)

targets={}; displacement=[]; summaries=[]
for r in sorted(rows):
 current=rows[r]
 d=ellipse_data(current); P=d[-1]
 ref=ref_for_row[r]; rd,rP,active,widths,ref_gap,ref_start,_=layouts[ref]
 gap=(P-sum(widths.values()))/len(active)
 # Keep the reference block centers fixed in normalized perimeter coordinates.
 start=phase*P-widths[131]/2
 cursor=start
 for b in sequence:
  if b not in active: continue
  span=widths[b]
  items=sorted(current.get(b,[]))
  if not items:
   cursor+=span+gap
   continue
  ascending_forward=False
  if len(items)>1:
   first=items[0][1].matrix_world.translation; last=items[-1][1].matrix_world.translation
   a0=math.atan2((first.y-d[1])/d[3],(first.x-d[0])/d[2])
   a1=math.atan2((last.y-d[1])/d[3],(last.x-d[0])/d[2])
   delta=(a1-a0+math.pi)%(2*math.pi)-math.pi
   ascending_forward=delta>0
  low=min(seat_ids[b]); high=max(seat_ids[b])
  for i,(num,obj) in enumerate(items):
   t=(num-low)/(high-low) if high>low else .5
   if not ascending_forward:t=1-t
   x,y=xy_for_arc(cursor+t*span,d)
   old=obj.matrix_world.translation
   # The front two rows are already sparse seat runs; keep their original
   # hand-placed locations instead of squeezing a full block layout into them.
   if r<=2:
    x,y=old.x,old.y
   targets[obj.name]=(x,y,old.z)
   displacement.append(math.hypot(x-old.x,y-old.y))
  cursor+=span+gap
 summaries.append((r,len(active),gap,None))

# Measure actual minimum seat-center clearances between neighboring occupied blocks.
for r in sorted(rows):
 current=rows[r]; gaps=[]
 occupied=[b for b in range(101,147) if b in current]
 for index,b in enumerate(occupied):
  nxt=occupied[(index+1)%len(occupied)]
  if nxt==b: continue
  pa=[targets[o.name][:2] for _,o in current[b]]
  pb=[targets[o.name][:2] for _,o in current[nxt]]
  dmin=min(math.hypot(ax-bx,ay-by) for ax,ay in pa for bx,by in pb)
  gaps.append(dmin)
 print('ACTUAL_NEIGHBOR_ROW',r,'min',round(min(gaps),3),'median',round(sorted(gaps)[len(gaps)//2],3),'max',round(max(gaps),3),'pairs',len(gaps))

path=bpy.path.abspath('//blender-tools/work/regularized_seat_targets.csv')
with open(path,'w',encoding='utf-8') as f:
 f.write('name,x,y,z,move\n')
 for name,(x,y,z) in targets.items():
  o=bpy.data.objects[name]; p=o.matrix_world.translation
  f.write(f'{name},{x:.7f},{y:.7f},{z:.7f},{math.hypot(x-p.x,y-p.y):.7f}\n')
print('PHASE',phase,'TARGETS',len(targets),'DISPLACEMENT mean',sum(displacement)/len(displacement),'median',sorted(displacement)[len(displacement)//2],'p95',sorted(displacement)[int(len(displacement)*.95)],'max',max(displacement))
for r,n,s,_ in summaries: print('ROW',r,'reference_blocks',n,'uniform_gap',round(s,3),'m')
