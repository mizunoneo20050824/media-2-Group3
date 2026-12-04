import bpy

target_file = bpy.data.filepath
restore_file = target_file + '.codex-backup-20261130-171136'
bpy.ops.wm.open_mainfile(filepath=restore_file)
bpy.ops.wm.save_as_mainfile(filepath=target_file)
print('Restored seat.blend from the backup created immediately before the nine-block split.')
