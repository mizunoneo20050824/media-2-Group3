import bpy,bisect
TREAD_Z=[1.4500,1.7978,2.1456,2.4795,2.8273,3.1751,3.5229,3.8707,
         4.2046,4.5524,4.9002,5.2480,5.5958,5.9297,6.2775,6.6253,
         6.9731,7.3209,7.6547,8.0025,8.3503,8.6981,9.0459,9.3798]
obj=bpy.data.objects.get('Seats_Tier1_114')
if obj is None:
 print('MISSING Seats_Tier1_114')
else:
 counts={row:0 for row in range(3,25)}
 for vertex in obj.data.vertices:
  z=(obj.matrix_world@vertex.co).z
  index=bisect.bisect_left(TREAD_Z,z)
  near=[i for i in (index-1,index) if 0<=i<len(TREAD_Z)]
  if near:
   i=min(near,key=lambda j:abs(z-TREAD_Z[j]))
   row=i+1
   if row in counts and abs(z-TREAD_Z[i])<=.012: counts[row]+=1
 print('vertices',len(obj.data.vertices),'faces',len(obj.data.polygons),'row support',[(r,counts[r]) for r in counts])
