param([string]$In, [string]$Out, [int]$Margin = 24)
# Cut the empty border around a picture (white or transparent), e.g. an Armory character picture,
# so the character fills the reference. Writes a PNG on a white background.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore, WindowsBase
$bmp = New-Object Windows.Media.Imaging.BitmapImage
$bmp.BeginInit(); $bmp.CacheOption = 'OnLoad'; $bmp.UriSource = New-Object Uri((Resolve-Path $In).Path); $bmp.EndInit()
$src = New-Object Windows.Media.Imaging.FormatConvertedBitmap($bmp, [Windows.Media.PixelFormats]::Bgra32, $null, 0)
$w = $src.PixelWidth; $h = $src.PixelHeight; $stride = $w * 4
$px = New-Object byte[] ($stride * $h); $src.CopyPixels($px, $stride, 0)
$minX = $w; $minY = $h; $maxX = -1; $maxY = -1
for ($y = 0; $y -lt $h; $y += 2) {
  $row = $y * $stride
  for ($x = 0; $x -lt $w; $x += 2) {
    $i = $row + $x * 4
    $a = $px[$i + 3]
    if ($a -gt 16 -and -not ($px[$i] -gt 245 -and $px[$i + 1] -gt 245 -and $px[$i + 2] -gt 245)) {
      if ($x -lt $minX) { $minX = $x }; if ($x -gt $maxX) { $maxX = $x }
      if ($y -lt $minY) { $minY = $y }; if ($y -gt $maxY) { $maxY = $y }
    }
  }
}
if ($maxX -lt 0) { throw "empty picture" }
$x0 = [Math]::Max(0, $minX - $Margin); $y0 = [Math]::Max(0, $minY - $Margin)
$x1 = [Math]::Min($w, $maxX + $Margin); $y1 = [Math]::Min($h, $maxY + $Margin)
$crop = New-Object Windows.Media.Imaging.CroppedBitmap($src, (New-Object Windows.Int32Rect($x0, $y0, ($x1 - $x0), ($y1 - $y0))))
# white background under transparent parts
$dv = New-Object Windows.Media.DrawingVisual
$dc = $dv.RenderOpen()
$dc.DrawRectangle([Windows.Media.Brushes]::White, $null, (New-Object Windows.Rect(0, 0, $crop.PixelWidth, $crop.PixelHeight)))
$dc.DrawImage($crop, (New-Object Windows.Rect(0, 0, $crop.PixelWidth, $crop.PixelHeight)))
$dc.Close()
$rt = New-Object Windows.Media.Imaging.RenderTargetBitmap($crop.PixelWidth, $crop.PixelHeight, 96, 96, [Windows.Media.PixelFormats]::Pbgra32)
$rt.Render($dv)
$enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
$enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($rt))
$fs = [IO.File]::Create($Out); $enc.Save($fs); $fs.Close()
"saved $Out ($($crop.PixelWidth)x$($crop.PixelHeight))"
