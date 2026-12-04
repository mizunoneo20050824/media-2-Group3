import bpy
m=bpy.data.objects['Seats_Tier1_125'].data
pts=[]
for p in m.polygons:
 c=tuple(sum(m.vertices[v].co[a] for v in p.vertices)/len(p.vertices) for a in range(3))
 pts.append((p.index,c))
def km(vals,k):
 ordered=sorted(vals); cs=[ordered[round((i+.5)*len(ordered)/k)] for i in range(k)]
 for _ in range(100):
  gs=[[] for _ in cs]
  for v in ordered: gs[min(range(k),key=lambda j:abs(v-cs[j]))].append(v)
  ns=[sum(g)/len(g) if g else cs[i] for i,g in enumerate(gs)]
  if max(abs(a-b) for a,b in zip(cs,ns))<1e-7: break
  cs=ns
 return sorted(cs)
zs=km([c[2] for _,c in pts],24)
print('Z_CENTERS',[round(v,4) for v in zs])
for i,z in enumerate(zs):
 row=[c for _,c in pts if min(range(24),key=lambda j:abs(c[2]-zs[j]))==i]
 print('ROW',i+1,'faces',len(row),'seat_est',round(len(row)/32,2),'center',tuple(round(sum(c[a] for c in row)/len(row),3) for a in range(3)),'bounds',[(round(min(c[a] for c in row),2),round(max(c[a] for c in row),2)) for a in range(3)])
