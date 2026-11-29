param([string]$Out, [int]$W, [int]$H, [double]$TW, [double]$TH, [double[]]$X, [double[]]$Y, [string[]]$Tiles)
# Tiles in row-major order, X.Count columns: tile i shows the source area starting at
# (X[i % nx], Y[floor(i / nx)]), TW x TH source pixels. Later tiles overlap earlier ones.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore, WindowsBase
$nx = $X.Count
$dv = New-Object Windows.Media.DrawingVisual
$dc = $dv.RenderOpen()
$dc.DrawRectangle([Windows.Media.Brushes]::Black, $null, (New-Object Windows.Rect(0, 0, $W, $H)))
for ($i = 0; $i -lt $Tiles.Count; $i++) {
  $cx = $i % $nx; $cy = [Math]::Floor($i / $nx)
  $bmp = New-Object Windows.Media.Imaging.BitmapImage
  $bmp.BeginInit(); $bmp.CacheOption = 'OnLoad'; $bmp.UriSource = New-Object Uri($Tiles[$i]); $bmp.EndInit()
  $dc.DrawImage($bmp, (New-Object Windows.Rect($X[$cx], $Y[$cy], $TW, $TH)))
}
$dc.Close()
$rtb = New-Object Windows.Media.Imaging.RenderTargetBitmap($W, $H, 96, 96, [Windows.Media.PixelFormats]::Pbgra32)
$rtb.Render($dv)
$enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
$enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($rtb))
$fs = [IO.File]::Create($Out); $enc.Save($fs); $fs.Close()
"saved $Out"
