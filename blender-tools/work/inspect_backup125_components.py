import bpy,bmesh,collections
obj=bpy.data.objects['Seats_Tier1_125']; bm=bmesh.new();bm.from_mesh(obj.data)
seen=set(); comps=[]
for v in bm.verts:
 if v.index in seen:continue
 seen.add(v.index); q=[v]; pts=[]
 while q:
  a=q.pop();pts.append(a.co.copy())
  for e in a.link_edges:
   b=e.other_vert(a)
   if b.index not in seen:seen.add(b.index);q.append(b)
 comps.append(pts)
print('components',len(comps),'sizes',collections.Counter(map(len,comps)).most_common(10))
for i,pts in enumerate(comps[:8]):
 print(i,len(pts),'center',tuple(round(sum(p[k] for p in pts)/len(pts),3) for k in range(3)),'zminmax',(round(min(p.z for p in pts),3),round(max(p.z for p in pts),3)))
