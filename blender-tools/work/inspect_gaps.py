import bpy,re,statistics
ss=[o for o in bpy.context.scene.objects if re.fullmatch(r'131-(\d+)-(\d+)',o.name)]
for row in (1,2,3,10,18,24):
 seats=sorted((o for o in ss if int(o.name.split('-')[1])==row),key=lambda o:int(o.name.split('-')[2]))
 ys=[statistics.median(v.co.y for v in o.data.vertices) for o in seats]
 gaps=[b-a for a,b in zip(ys,ys[1:])]
 print(row,'n',len(seats),'min_gap',round(min(gaps),3),'max_gap',round(max(gaps),3),'monotonic',all(g>0 for g in gaps),'ys',[round(y,2) for y in ys])
