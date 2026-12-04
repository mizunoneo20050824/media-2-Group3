import bpy, math
from collections import Counter,defaultdict
from mathutils import Vector

for block in ('117','118','121','122','140','141','142','143','144','145','116','146','101','115'):
    obj=bpy.data.objects[f'Seats_Tier1_{block}']; mesh=obj.data
    chunks=[]
    for start in range(0,len(mesh.vertices)-63,64):
        coords=[obj.matrix_world@mesh.vertices[i].co for i in range(start,start+64)]
        c=sum(coords,Vector())/64
        chunks.append((c,min(p.z for p in coords),max(p.z for p in coords)))
    levels=Counter(round(bottom,3) for _,bottom,_ in chunks)
    byrow=defaultdict(list)
    for c,bottom,top in chunks: byrow[round(bottom,2)].append((math.hypot(c.x,c.y),c.z,c.x,c.y))
    print('BLOCK',block,'chunkCount',len(chunks),'remainderv',len(mesh.vertices)%64,'bottomLevels',sorted(levels.items()))
    print(' rows:',[(z,len(vals),tuple(round(sum(v[i] for v in vals)/len(vals),3) for i in range(4)),(round(min(v[0] for v in vals),3),round(max(v[0] for v in vals),3))) for z,vals in sorted(byrow.items())])
