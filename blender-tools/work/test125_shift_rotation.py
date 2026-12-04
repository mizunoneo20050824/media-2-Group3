import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
seats=[o for o in bpy.data.objects if o.name.startswith('125-') and o.type=='MESH']
gate=bpy.data.objects['Tier1_Gates_1_to_5_and_108Players']
dg=bpy.context.evaluated_depsgraph_get(); gate_tree=BVHTree.FromObject(gate,dg,epsilon=0)
# row direction right inferred from row 1 numbered endpoints
left=bpy.data.objects['125-1-37'].location; right=bpy.data.objects['125-1-48'].location
shift_dir=(right-left).normalized(); print('shift_dir',tuple(round(v,4) for v in shift_dir))
angles={}
for row in range(1,25):
 a=bpy.data.objects[f'125-{row}-37'] if row<=5 else None
 # derive row axis from seat endpoints (seat with highest number is left, lowest is right)
 nums=sorted(int(o.name.split('-')[2]) for o in seats if int(o.name.split('-')[1])==row)
 lo,hi=min(nums),max(nums)
 pleft=bpy.data.objects[f'125-{row}-{hi}'].location
 pright=bpy.data.objects[f'125-{row}-{lo}'].location
 v=(pright-pleft).normalized()
 angles[row]=math.atan2(v.y,v.x)-math.pi/2
for row in range(1,25):
 for o in seats:
  if int(o.name.split('-')[1])==row:
   o.rotation_mode='XYZ'; o.rotation_euler=(0,0,angles[row])
for delta in [0,0.25,0.5,0.75,1.0,1.25,1.5,1.75,2.0,2.25,2.5]:
 for o in seats:o.location+=shift_dir*delta
 bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
 hits=[]
 # focus front 13 right ends plus rows14-24 right end, then all if any issues
 for row in range(1,25):
  low=min(int(o.name.split('-')[2]) for o in seats if int(o.name.split('-')[1])==row)
  o=bpy.data.objects[f'125-{row}-{low}']
  st=BVHTree.FromObject(o,dg,epsilon=0)
  if st.overlap(gate_tree): hits.append(o.name)
 for o in seats:o.location-=shift_dir*delta
 print('delta',delta,'right_edge_gate_overlap',hits[:5],len(hits))
