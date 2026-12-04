Add-Type -AssemblyName System.Drawing
$rows = Import-Csv -LiteralPath '.\blender-tools\work\seat_centers.csv'
$bmp = New-Object System.Drawing.Bitmap 1200, 1200
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::White)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$font = New-Object System.Drawing.Font('Arial', 8)
$brushes = @{}
foreach ($r in $rows) {
  $block = [int]$r.block
  if (-not $brushes.ContainsKey($block)) {
    $hue = (($block - 101) * 137.5) % 360
    $c = [System.Drawing.Color]::FromArgb(220, [int](120 + 110 * [Math]::Sin($hue * [Math]::PI / 180)), [int](120 + 110 * [Math]::Sin(($hue + 120) * [Math]::PI / 180)), [int](120 + 110 * [Math]::Sin(($hue + 240) * [Math]::PI / 180)))
    $brushes[$block] = New-Object System.Drawing.SolidBrush($c)
  }
  $x = 600 + [double]$r.x * 4.2
  $y = 600 - [double]$r.y * 4.2
  $g.FillEllipse($brushes[$block], [single]($x - 1.1), [single]($y - 1.1), 2.2, 2.2)
}
foreach ($b in (101..146)) {
  $subset = @($rows | Where-Object { [int]$_.block -eq $b })
  if ($subset.Count -gt 0) {
    $cx = ($subset | Measure-Object -Property x -Average).Average
    $cy = ($subset | Measure-Object -Property y -Average).Average
    $g.DrawString([string]$b, $font, [System.Drawing.Brushes]::Black, [single](600 + $cx * 4.2), [single](600 - $cy * 4.2))
  }
}
$out = '.\blender-tools\work\seat_map.png'
$bmp.Save((Join-Path (Get-Location) $out), [System.Drawing.Imaging.ImageFormat]::Png)
$font.Dispose(); $g.Dispose(); $bmp.Dispose(); foreach ($brush in $brushes.Values) { $brush.Dispose() }
Write-Output $out
