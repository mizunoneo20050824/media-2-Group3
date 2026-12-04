import bpy,bisect
TREAD_Z=[1.4500,1.7978,2.1456,2.4795,2.8273,3.1751,3.5229,3.8707,
         4.2046,4.5524,4.9002,5.2480,5.5958,5.9297,6.2775,6.6253,
         6.9731,7.3209,7.6547,8.0025,8.3503,8.6981,9.0459,9.3798]
for block in ('104','108'):
 obj=bpy.data.objects.get(f'Seats_Tier1_{block}')
 if obj is None:
  print('BLOCK',block,'MISSING');continue
 first=3
 counts={r:0 for r in range(first,25)}
 points=[obj.matrix_world@v.co for v in obj.data.vertices]
 for p in points:
  i=bisect.bisect_left(TREAD_Z,p.z)
  candidates=[j for j in (i-1,i) if 0<=j<len(TREAD_Z)]
  if candidates:
   k=min(candidates,key=lambda j:abs(p.z-TREAD_Z[j]))
   row=k+1
   if row in counts and abs(p.z-TREAD_Z[k])<=.012: counts[row]+=1
 print('BLOCK',block,'verts',len(points),'faces',len(obj.data.polygons),'rows',[(r,counts[r]) for r in counts])
