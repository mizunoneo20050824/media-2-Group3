import bpy,math
m=bpy.data.objects['Seats_Tier1_125'].data
for row in range(24):
 base=1.45+.345*row
 pts=[(v.co.x,v.co.y) for v in m.vertices if abs(v.co.z-base)<=.006]
 mx=sum(x for x,y in pts)/len(pts);my=sum(y for x,y in pts)/len(pts)
 xx=sum((x-mx)**2 for x,y in pts)/len(pts); yy=sum((y-my)**2 for x,y in pts)/len(pts);xy=sum((x-mx)*(y-my) for x,y in pts)/len(pts)
 angle=.5*math.atan2(2*xy,xx-yy); u=(math.cos(angle),math.sin(angle))
 right=(-my, mx); norm=math.hypot(*right); right=(right[0]/norm,right[1]/norm)
 if u[0]*right[0]+u[1]*right[1]<0:u=(-u[0],-u[1])
 eig1=(xx+yy+math.sqrt((xx-yy)**2+4*xy**2))/2; eig2=(xx+yy-math.sqrt((xx-yy)**2+4*xy**2))/2
 print(row+1,'count',len(pts),'center',round(mx,3),round(my,3),'axis',tuple(round(a,4) for a in u),'angle',round(math.degrees(math.atan2(u[1],u[0])),2),'ratio',round(eig1/max(eig2,1e-9),1),'radial_right',round(u[0]*right[0]+u[1]*right[1],3))
