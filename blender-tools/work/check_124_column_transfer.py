import bpy
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree

delta=Vector((-0.6317405701,-1.1819076538,0.0))
rows=defaultdict(dict)
for o in bpy.context.scene.objects:
 if o.type=='MESH' and o.name.startswith('124-'):
  _,r,n=o.name.split('-');rows[int(r)][int(n)]=o
ref={n:o.location.copy() for n,o in rows[14].items()}
center14=sum(ref.values(),Vector())/len(ref)
offsets={n:Vector((p.x-center14.x,p.y-center14.y,0)) for n,p in ref.items()}
shell=bpy.data.objects['Stand_Tier1_Shell'];mesh=shell.data;mw=shell.matrix_world
tree=BVHTree.FromPolygons([mw@v.co for v in mesh.vertices],[list(p.vertices) for p in mesh.polygons],all_triangles=False,epsilon=0)
for row in range(15,25):
 center=sum((o.location for o in rows[row].values()),Vector())/len(rows[row])
 center+=delta; errs=[]
 peers=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(f'125-{row}-')]
 target_z=sum(o.location.z for o in peers)/len(peers)-0.4118
 for number,o in rows[row].items():
  p=center+offsets[number]
  hit=tree.ray_cast(Vector((p.x,p.y,target_z+15)),Vector((0,0,-1)),30)
  errs.append(abs(hit[0].z-target_z) if hit[0] else 999)
 print('ROW',row,'target_floor',round(target_z,4),'floor_error',round(min(errs),4),round(max(errs),4),'bad>0.04',sum(e>0.04 for e in errs))
