import bpy,re,math
from collections import defaultdict
from mathutils import Vector
pat=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$')
groups=defaultdict(list)
for o in bpy.context.scene.objects:
 m=pat.fullmatch(o.name)
 if m and o.type=='MESH': groups[(int(m.group(1)),int(m.group(2)))].append((int(m.group(3)),o))
blocks=sorted(set(b for b,r in groups))
print('BLOCKS',blocks)
for b in blocks:
 vals=[]
 for r in range(1,25):
  it=sorted(groups.get((b,r),[]))
  if len(it)>1:
   ps=[o.matrix_world.translation for _,o in it]
   d=[(ps[i+1]-ps[i]).length for i in range(len(ps)-1)]
   vals+=d
 print('PITCH',b,'count',len(vals),'avg',round(sum(vals)/len(vals),3) if vals else 0,'range',round(min(vals),3) if vals else 0,round(max(vals),3) if vals else 0)

# For representative rows, find nearest block edge to block edge, using segment endpoints.
for row in (3,10,14,18,22,24):
 segments=[]
 for b in blocks:
  it=sorted(groups.get((b,row),[]))
  if len(it)<2: continue
  ps=[o.matrix_world.translation.copy() for _,o in it]
  # endpoints are first/last named seats; collect both for adjacency inference
  segments.append((b,ps[0],ps[-1]))
 # each block joins at closest endpoint pair to another segment; deduplicate
 pairs={}
 for i,(b,a1,a2) in enumerate(segments):
  for c,b1,b2 in segments[i+1:]:
   ds=[((a1-b1).length,'a1','b1'),((a1-b2).length,'a1','b2'),((a2-b1).length,'a2','b1'),((a2-b2).length,'a2','b2')]
   dist,ea,eb=min(ds)
   pairs[(b,c)]=(dist,ea,eb)
 near=sorted((d,b,c,ea,eb) for (b,c),(d,ea,eb) in pairs.items() if d<8)
 print('AISLE_ROW',row,'closest endpoint gaps', ' '.join(f'{b}-{c}:{d:.2f}' for d,b,c,_,_ in near[:24]))
