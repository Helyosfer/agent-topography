# Betik işçiyi (haiku-isci.py) gizli pencerede sürekli döngüde başlatır; zaten çalışıyorsa ikincisini açmaz.
# Örnek: .\araclar\isci-baslat.ps1 -Ayar .\topografi.toml
param([string]$Ayar = (Join-Path $PSScriptRoot '..\topografi.toml'), [string]$Serit = '')
$f = Join-Path $PSScriptRoot 'haiku-isci.py'
$Ayar = (Resolve-Path $Ayar).Path
$var = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -like '*haiku-isci.py*' -and $_.CommandLine -like "*$Serit*" }
if ($var) { "Isci zaten calisiyor (PID $($var.ProcessId -join ','))"; exit 0 }
$argv = "`"$f`" --ayar `"$Ayar`""
if ($Serit) { $argv += " --serit $Serit" }
$p = Start-Process python -ArgumentList $argv -WindowStyle Hidden -PassThru
"Isci baslatildi (PID $($p.Id))"
