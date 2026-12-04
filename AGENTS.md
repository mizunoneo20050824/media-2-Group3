# Blender workflow

When the user asks to inspect or edit a `.blend` file, use the Blender CLI workflow in `blender-tools/README.md`.

- Blender is installed at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` on this computer.
- Create a focused Python script using Blender's `bpy` API, then run it with `blender-tools/run.ps1`.
- The runner makes a timestamped backup before opening the file. Save changes from the script with `bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)` only after the requested edits are complete.
- Keep generated edit scripts in `blender-tools/work/` and do not delete user files or backups.
- If the target `.blend` is outside the workspace, request the required write approval when executing the edit; do not copy or modify it through an alternate path.
- If the same file is open in the Blender GUI, tell the user to save and close it before a CLI edit to avoid conflicting versions.
