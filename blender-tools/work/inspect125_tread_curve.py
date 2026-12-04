import bpy,collections
obj=bpy.data.objects['Stand_Tier1_Shell']; m=obj.data
for row in [1,8,13,14,18,24]:
 base=1.45+.345*(row-1)
 polys=[]
 for p in m.polygons:
  if abs(p.normal.z)<.9:continue
  c=sum((m.vertices[i].co for i in p.vertices),start=__import__('mathutils').Vector())/len(p.vertices)
  if abs(c.z-base)<.015 and 35<c.x<70 and -85<c.y<-50:polys.append(c)
 print('ROW',row,'faces',len(polys))
 if polys:
  xs=[p.x for p in polys];ys=[p.y for p in polys]
  print('  bounds',tuple(round(a,3) for a in (min(xs),max(xs),min(ys),max(ys))))
  # mean y in bins of x
  for b in range(5):
   lo=min(xs)+(max(xs)-min(xs))*b/5;hi=min(xs)+(max(xs)-min(xs))*(b+1)/5
   q=[p for p in polys if lo<=p.x<hi]
   if q:print('  bin',b,'x',round(lo,2),round(hi,2),'center',round(sum(p.x for p in q)/len(q),3),round(sum(p.y for p in q)/len(q),3),'yspan',round(min(p.y for p in q),3),round(max(p.y for p in q),3))
