import bpy
m=bpy.data.objects['Seats_Tier1_125'].data
for row in range(24):
 base=1.45+0.345*row
 vv=[v.co for v in m.vertices if abs(v.co.z-base)<=0.006]
 print(row+1,round(base,3),len(vv),tuple(round(sum(v[a] for v in vv)/len(vv),3) for a in (0,1)) if vv else None,[(round(min(v[a] for v in vv),2),round(max(v[a] for v in vv),2)) for a in (0,1)] if vv else None)
