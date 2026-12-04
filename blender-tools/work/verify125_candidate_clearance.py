import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
seats=[o for o in bpy.data.objects if o.name.startswith('125-') and o.type=='MESH']
# rightward shift vector based on front row endpoints
direction=(bpy.data.objects['125-1-48'].location-bpy.data.objects['125-1-37'].location).normalized(); delta=2.0
neighbors=[]
for nm in ['Seats_Tier1_124','Seats_Tier1_126','Stand_Aisle_and_Front_Handrails','Stand_Tier1_Shell']:
 o=bpy.data.objects.get(nm)
 if o and o.type=='MESH': neighbors.append((nm,BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get(),epsilon=0)))
for o in seats:o.location+=direction*delta
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
results={nm:[] for nm,_ in neighbors}
for o in seats:
 st=BVHTree.FromObject(o,dg,epsilon=0)
 for nm,tree in neighbors:
  if st.overlap(tree):results[nm].append(o.name)
for nm,hits in results.items():print(nm,'overlaps',len(hits),hits[:6])
