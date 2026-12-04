import bpy, re, statistics
ss=[o for o in bpy.context.scene.objects if re.fullmatch(r'131-(\d+)-(\d+)',o.name)]
for r in (1,2,3,24):
 print('ROW',r)
 for o in sorted((o for o in ss if int(o.name.split('-')[1])==r),key=lambda o:int(o.name.split('-')[2])):
  vs=[v.co for v in o.data.vertices]
  means=[statistics.mean(v[i] for v in vs) for i in range(3)]
  meds=[statistics.median(v[i] for v in vs) for i in range(3)]
  print(o.name,'n',len(vs),'dim',tuple(round(x,3) for x in o.dimensions),'mean',tuple(round(x,3) for x in means),'median',tuple(round(x,3) for x in meds))
