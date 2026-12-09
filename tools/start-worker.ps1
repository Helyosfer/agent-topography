# Starts the script worker (api-worker.py) in a hidden window, in its standing loop.
# Does nothing if one is already running for that lane.
# Example: .\tools\start-worker.ps1 -Config .\topography.toml
param([string]$Config = (Join-Path $PSScriptRoot '..\topography.toml'), [string]$Lane = '')
$f = Join-Path $PSScriptRoot 'api-worker.py'
$Config = (Resolve-Path $Config).Path
$running = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -like '*api-worker.py*' -and $_.CommandLine -like "*$Lane*" }
if ($running) { "Worker already running (PID $($running.ProcessId -join ','))"; exit 0 }
$argv = "`"$f`" --config `"$Config`""
if ($Lane) { $argv += " --lane $Lane" }
$p = Start-Process python -ArgumentList $argv -WindowStyle Hidden -PassThru
"Worker started (PID $($p.Id))"
