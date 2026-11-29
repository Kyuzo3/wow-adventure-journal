param([Parameter(Mandatory)][string]$List, [Parameter(Mandatory)][string]$Out, [int]$Cols = 3, [int]$CellW = 640)
# Contact sheet: a grid of screenshots with a number + time label under each. Reads .webp too (WPF/WIC).
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore, System.Drawing
function Load-Bitmap($path) {
  $fs = [IO.File]::OpenRead($path)
  try { $f = [Windows.Media.Imaging.BitmapDecoder]::Create($fs, 'PreservePixelFormat', 'OnLoad').Frames[0] } finally { $fs.Dispose() }
  $enc = New-Object Windows.Media.Imaging.PngBitmapEncoder; $enc.Frames.Add($f)
  $ms = New-Object IO.MemoryStream; $enc.Save($ms); $ms.Position = 0
  return [System.Drawing.Image]::FromStream($ms)
}
$items = @(Get-Content $List -Encoding UTF8 | Where-Object { $_ } | ForEach-Object { $p = $_.Split('|', 2); [pscustomobject]@{ Path = $p[0]; Label = $p[1] } })
$Cols = [Math]::Max(1, [Math]::Min($Cols, $items.Count)); $cellH = [int]($CellW * 9 / 16); $lab = 30
$rows = [Math]::Ceiling($items.Count / $Cols)
$bmp = New-Object System.Drawing.Bitmap ($Cols * $CellW), ($rows * ($cellH + $lab))
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::FromArgb(24, 18, 12))
$g.InterpolationMode = 'HighQualityBicubic'
$font = New-Object System.Drawing.Font 'Segoe UI', 13, ([System.Drawing.FontStyle]::Bold)
for ($i = 0; $i -lt $items.Count; $i++) {
  $x = ($i % $Cols) * $CellW; $y = [Math]::Floor($i / $Cols) * ($cellH + $lab)
  $img = Load-Bitmap $items[$i].Path
  $s = [Math]::Min($CellW / $img.Width, $cellH / $img.Height); $w = [int]($img.Width * $s); $h = [int]($img.Height * $s)
  $g.DrawImage($img, $x + [int](($CellW - $w) / 2), $y + [int](($cellH - $h) / 2), $w, $h); $img.Dispose()
  $g.DrawString($items[$i].Label, $font, [System.Drawing.Brushes]::Gold, $x + 6, $y + $cellH + 3)
}
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
