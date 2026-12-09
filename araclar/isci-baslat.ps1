# Betik işçiyi gizli pencerede sürekli döngüde başlatır; zaten çalışıyorsa ikincisini açmaz.
param([Parameter(Mandatory)][string]$Kanal, [string]$Serit = 'haiku')
$f = Join-Path $PSScriptRoot 'haiku-isci.py'
$var = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -like '*haiku-isci.py*' -and $_.CommandLine -like "*$Serit*" }
if ($var) { "Isci zaten calisiyor (PID $($var.ProcessId -join ','))"; exit 0 }
$p = Start-Process python -ArgumentList "`"$f`" --kanal `"$Kanal`" --serit $Serit" -WindowStyle Hidden -PassThru
"Isci baslatildi (PID $($p.Id))"
