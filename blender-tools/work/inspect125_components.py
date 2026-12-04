import bpy,bmesh,collections
obj=bpy.data.objects['Seats_Tier1_125']; bm=bmesh.new(); bm.from_mesh(obj.data)
seen=set(); sizes=[]; bounds=[]
for v in bm.verts:
 if v.index in seen:continue
 todo=[v]; seen.add(v.index); comp=[]
 while todo:
  q=todo.pop();comp.append(q)
  for e in q.link_edges:
   n=e.other_vert(q)
   if n.index not in seen:seen.add(n.index);todo.append(n)
 sizes.append(len(comp))
 if len(bounds)<5:
  bounds.append((len(comp),tuple(round(max(q.co[a] for q in comp)-min(q.co[a] for q in comp),3) for a in range(3))))
print('COMPONENTS',len(sizes),'SIZE_COUNTS',collections.Counter(sizes).most_common(12),'SAMPLES',bounds)
