param(
    [Parameter(Mandatory = $true)]
    [string]$BlendFile,

    [Parameter(Mandatory = $true)]
    [string]$PythonScript
)

$ErrorActionPreference = "Stop"
$BlenderExe = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

if (-not (Test-Path -LiteralPath $BlenderExe -PathType Leaf)) {
    throw "Blender executable not found: $BlenderExe"
}
if (-not (Test-Path -LiteralPath $BlendFile -PathType Leaf)) {
    throw "Blend file not found: $BlendFile"
}
if (-not (Test-Path -LiteralPath $PythonScript -PathType Leaf)) {
    throw "Python script not found: $PythonScript"
}

$BlendFile = (Resolve-Path -LiteralPath $BlendFile).Path
$PythonScript = (Resolve-Path -LiteralPath $PythonScript).Path
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backup = "$BlendFile.codex-backup-$stamp"
Copy-Item -LiteralPath $BlendFile -Destination $backup
Write-Output "Backup: $backup"

& $BlenderExe --background $BlendFile --python $PythonScript
if ($LASTEXITCODE -ne 0) {
    throw "Blender exited with code $LASTEXITCODE. The original backup is at: $backup"
}
