param([Parameter(Mandatory)][string]$In, [Parameter(Mandatory)][string]$Out, [int]$Max = 1600, [int]$Quality = 85)
# Make a web-sized JPEG copy of an image (Windows built-in, no extra installs).
# Uses WPF/WIC, which also reads .webp (Windows 10/11 WebP codec). Fails loudly on error.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore
$path = (Resolve-Path $In).Path
$fs = [IO.File]::OpenRead($path)
try {
  $dec = [Windows.Media.Imaging.BitmapDecoder]::Create($fs, [Windows.Media.Imaging.BitmapCreateOptions]::PreservePixelFormat, [Windows.Media.Imaging.BitmapCacheOption]::OnLoad)
  $frame = $dec.Frames[0]
} finally { $fs.Dispose() }
$scale = [Math]::Min(1.0, $Max / [Math]::Max($frame.PixelWidth, $frame.PixelHeight))
$src = $frame
if ($scale -lt 1.0) { $src = New-Object Windows.Media.Imaging.TransformedBitmap($frame, (New-Object Windows.Media.ScaleTransform($scale, $scale))) }
$enc = New-Object Windows.Media.Imaging.JpegBitmapEncoder
$enc.QualityLevel = $Quality
$enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($src))
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$os = [IO.File]::Create($Out)
try { $enc.Save($os) } finally { $os.Dispose() }
"$Out $($src.PixelWidth)x$($src.PixelHeight)"
