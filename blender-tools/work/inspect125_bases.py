import bpy
m=bpy.data.objects['Seats_Tier1_125'].data
for row in range(24):
 base=1.45+0.345*row
 for tol in [0.01,0.03,0.06]:
  vv=[v.co for v in m.vertices if abs(v.co.z-base)<=tol]
  if tol==0.03:
   print('ROW',row+1,'base',round(base,3),'verts',len(vv),'xyCenter',tuple(round(sum(v[a] for v in vv)/len(vv),3) for a in (0,1)) if vv else None,'xyBounds',[(round(min(v[a] for v in vv),2),round(max(v[a] for v in vv),2)) for a in (0,1)] if vv else None)
