# Blender CLI workflow for Codex

This project has a local runner for editing `.blend` files through Blender's bundled Python API (`bpy`). It does not require a Blender add-on, MCP server, Python package install, or network connection.

## Edit a file

1. Save and close the target file in the Blender GUI first.
2. Ask Codex for the desired scene change. Codex should write a small script in `blender-tools/work/` and end it by saving the currently opened file:

   ```python
   import bpy

   # Make the requested scene changes here.

   bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
   ```

3. Run the script and target file from the repository root:

   ```powershell
   .\blender-tools\run.ps1 -BlendFile "C:\path\to\scene.blend" -PythonScript ".\blender-tools\work\edit_scene.py"
   ```

The runner creates a timestamped `.codex-backup-...blend` copy beside the target before starting Blender in background mode. If Blender returns an error, the runner stops and reports it. Review the edited scene in Blender after the command finishes.

## Inspect without editing

Use Blender the same way with a script that only prints scene information and does not call `save_as_mainfile`. The runner still makes a backup, so for read-only inspection invoke Blender directly:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background "C:\path\to\scene.blend" --python-expr "import bpy; print([(o.name, o.type) for o in bpy.context.scene.objects])"
```

## Notes

- Blender 5.3 was found at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` when this workflow was prepared. Change `$BlenderExe` in `run.ps1` if Blender is moved or upgraded.
- This edits the file on disk in a separate background Blender process; it does not control a scene currently open in the GUI.
- Blender's official experimental MCP server can control a live session, but requires installing and enabling an add-on plus a separate MCP package. Blender warns that it executes model-generated Python without safeguards. The CLI workflow is the simpler fit here; use MCP only if live GUI session control becomes necessary.
