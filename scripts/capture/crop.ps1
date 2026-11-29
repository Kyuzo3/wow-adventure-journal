param([string]$In, [string]$Out, [int]$X, [int]$Y, [int]$W, [int]$H, [double]$Scale = 1)
# Crop a region of a screenshot (pixel coords of the source) and optionally scale it up.
# Used for companion reference pictures: companions/refs/<slug>.png.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore, WindowsBase
$bmp = New-Object Windows.Media.Imaging.BitmapImage
$bmp.BeginInit(); $bmp.CacheOption = 'OnLoad'; $bmp.UriSource = New-Object Uri((Resolve-Path $In).Path); $bmp.EndInit()
$crop = New-Object Windows.Media.Imaging.CroppedBitmap($bmp, (New-Object Windows.Int32Rect($X, $Y, $W, $H)))
$src = $crop
if ($Scale -ne 1) { $src = New-Object Windows.Media.Imaging.TransformedBitmap($crop, (New-Object Windows.Media.ScaleTransform($Scale, $Scale))) }
$enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
$enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($src))
$dir = Split-Path $Out; if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
$fs = [IO.File]::Create($Out); $enc.Save($fs); $fs.Close()
"saved $Out"
