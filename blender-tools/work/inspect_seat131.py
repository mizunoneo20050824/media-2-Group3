import bpy
m=bpy.data.objects['Seats_Tier1_131'].data
pts=[]
for p in m.polygons:
 c=tuple(sum(m.vertices[v].co[a] for v in p.vertices)/len(p.vertices) for a in range(3)); pts.append((p.index,c))
def km(vals,k):
 ordered=sorted(vals); cs=[ordered[round((i+.5)*len(ordered)/k)] for i in range(k)]
 for _ in range(100):
  gs=[[] for _ in cs]
  for v in ordered:gs[min(range(k),key=lambda j:abs(v-cs[j]))].append(v)
  ns=[sum(g)/len(g) if g else cs[i] for i,g in enumerate(gs)]
  if max(abs(a-b) for a,b in zip(cs,ns))<1e-7:break
  cs=ns
 return sorted(cs)
xc=km([c[0] for i,c in pts],24)
for r in [0,13,23]:
 row=sorted([(c[1],i,c[0]) for i,c in pts if min(range(24),key=lambda j:abs(c[0]-xc[j]))==r])
 base,rem=divmod(len(row),24); sizes=[base+(1 if i<rem else 0) for i in range(24)]
 out=[]; pos=0
 for n in sizes:
  part=row[pos:pos+n];pos+=n
  out.append((n,round(part[0][0],2),round(part[-1][0],2),round(sum(q[0] for q in part)/n,2)))
 print('ROW',r+1,'nfaces',len(row),'cells',out)
