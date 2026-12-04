import bpy
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_render = not obj.name.startswith('131-')
cam_data=bpy.data.cameras.new('InspectSeat131Camera')
cam=bpy.data.objects.new('InspectSeat131Camera',cam_data)
scene.collection.objects.link(cam)
cam.location=(63.0,0.0,50.0)
cam.rotation_euler=(0,0,0)
cam.data.type='ORTHO'; cam.data.ortho_scale=24
scene.camera=cam
scene.render.resolution_x=1400; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=r'C:/Users/emina/OneDrive - NITech/ドキュメント/メディア演習2/media-2-Group3/blender-tools/work/seat131_split_preview.png'
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
scene.render.engine='BLENDER_EEVEE'
bpy.ops.render.render(write_still=True)
