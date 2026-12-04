import bpy,re
from mathutils import Vector

groups={}
for block in ('123','124','125'):
 groups[block]=[o for o in bpy.context.scene.objects if o.type=='MESH' and re.fullmatch(rf'{block}-\d+-\d+',o.name)]
 center=sum((o.location for o in groups[block]),Vector())/len(groups[block]) if groups[block] else Vector()
 print('GROUP',block,'count',len(groups[block]),'center',tuple(round(v,3) for v in center))

for row in (14,15,18,21,24):
 ss=sorted([o for o in groups['124'] if int(o.name.split('-')[1])==row],key=lambda o:int(o.name.split('-')[2]))
 if ss:
  print('ROW124',row,'center',tuple(round(v,3) for v in (sum((o.location for o in ss),Vector())/len(ss))),
        'id1',tuple(round(v,3) for v in ss[0].location),'id14',tuple(round(v,3) for v in ss[-1].location),
        'yaw',round(ss[0].rotation_euler.z,3))

if groups['124'] and groups['125']:
 a=min(groups['124'],key=lambda x:min((x.location-y.location).length for y in groups['125']))
 b=min(groups['125'],key=lambda y:(a.location-y.location).length)
 print('NEAREST125',a.name,tuple(round(v,3) for v in a.location),'yaw',round(a.rotation_euler.z,3),
       'to',b.name,tuple(round(v,3) for v in b.location),'yaw',round(b.rotation_euler.z,3),'dist',round((a.location-b.location).length,3))
if groups['124'] and groups['123']:
 a,b=min(((x,y) for x in groups['124'] for y in groups['123']),key=lambda pair:(pair[0].location-pair[1].location).length)
 print('NEAREST123',a.name,tuple(round(v,3) for v in a.location),'to',b.name,tuple(round(v,3) for v in b.location),'dist',round((a.location-b.location).length,3))

for row in (14,18,24):
 ss=sorted([o for o in groups['125'] if int(o.name.split('-')[1])==row],key=lambda o:int(o.name.split('-')[2]))
 if ss:
  print('ROW125',row,'id48',tuple(round(v,3) for v in ss[0].location),'id25',tuple(round(v,3) for v in ss[-1].location),'yaw',round(ss[0].rotation_euler.z,3))

for row in range(14,25):
 ss=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(f'131-{row}-')]
 print('131Z',row,round(sum(o.location.z for o in ss)/len(ss),5))
