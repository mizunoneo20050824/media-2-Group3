import bpy, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree

rows={23:[],24:[]}
for obj in bpy.context.scene.objects:
    m=re.fullmatch(r'122-(23|24)-(\d+)',obj.name)
    if m:
        rows[int(m.group(1))].append((int(m.group(2)),obj))
shell=bpy.data.objects['Stand_Tier1_Shell']
verts=[shell.matrix_world@v.co for v in shell.data.vertices]
faces=[list(p.vertices) for p in shell.data.polygons]
tree=BVHTree.FromPolygons(verts,faces,all_triangles=False)
for row,items in rows.items():
    items.sort()
    print('ROW',row,'COUNT',len(items))
    for number,obj in items:
        p=obj.matrix_world.translation
        bottom=min((obj.matrix_world@v.co).z for v in obj.data.vertices)
        hit=tree.ray_cast(Vector((p.x,p.y,100)),Vector((0,0,-1)),200)[0]
        print(obj.name, tuple(round(v,3) for v in p), 'bottom',round(bottom,3),'floor',round(hit.z,3) if hit else None)
