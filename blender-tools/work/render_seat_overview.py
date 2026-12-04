import bpy
from mathutils import Vector
s=bpy.context.scene
cam_data=bpy.data.cameras.new('_codex_overview_camera')
cam=bpy.data.objects.new('_codex_overview_camera',cam_data); s.collection.objects.link(cam)
cam.location=(0,0,220); cam.rotation_euler=(0,0,0); cam.rotation_euler[0]=0
# Camera local -Z points down after a 180-degree X rotation.
cam.rotation_euler=(3.14159265,0,0); cam_data.type='ORTHO'; cam_data.ortho_scale=260
s.camera=cam
light_data=bpy.data.lights.new('_codex_overview_light','AREA'); light_data.energy=180000; light_data.shape='DISK'; light_data.size=180
light=bpy.data.objects.new('_codex_overview_light',light_data); s.collection.objects.link(light); light.location=(0,0,200)
s.render.engine='BLENDER_EEVEE'; s.render.resolution_x=1400; s.render.resolution_y=1400; s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'; s.render.filepath=bpy.path.abspath('//blender-tools/work/seat_overview.png')
s.render.film_transparent=False
bpy.ops.render.render(write_still=True)
