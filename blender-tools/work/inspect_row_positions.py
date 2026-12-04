import bpy,collections
ss=[o for o in bpy.context.scene.objects if o.name.startswith('131-')]
for row in range(1,25):
 items=[o for o in ss if int(o.name.split('-')[1])==row]
 xs=[o.location.x for o in items]; zs=[o.location.z for o in items]
 print(row,len(items),round(sorted(xs)[len(xs)//2],4),round(sorted(zs)[len(zs)//2],4), 'xrange',round(min(xs),4),round(max(xs),4),'zrange',round(min(zs),4),round(max(zs),4))
