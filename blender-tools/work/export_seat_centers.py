import bpy,re
pat=re.compile(r'^(\d{3})-(\d{1,2})-(\d+)$')
path=bpy.path.abspath('//blender-tools/work/seat_centers.csv')
with open(path,'w',encoding='utf-8') as f:
 f.write('block,row,x,y\n')
 for o in bpy.context.scene.objects:
  m=pat.fullmatch(o.name)
  if m and o.type=='MESH':
   p=o.matrix_world.translation
   f.write(f'{m[1]},{m[2]},{p.x},{p.y}\n')
print('Wrote',path)
