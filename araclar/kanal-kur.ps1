<#
.SYNOPSIS
  Şablondan yeni bir KANAL klasörü kurar. Var olan hiçbir dosyanın üzerine yazmaz.

.EXAMPLE
  .\araclar\kanal-kur.ps1 -Hedef 'D:\projem-kanal' -Serit codex, arastirma, okuyucu
#>
param(
  [Parameter(Mandatory)] [string]   $Hedef,
  [Parameter(Mandatory)] [string[]] $Serit
)
$ErrorActionPreference = 'Stop'
$sablon = Join-Path $PSScriptRoot '..\sablon\KANAL' | Resolve-Path

function Kopyala-Yoksa([string]$kaynak, [string]$hedef) {
  if (Test-Path $hedef) { "atlandı (var): $hedef"; return }
  New-Item -ItemType Directory -Force (Split-Path $hedef) | Out-Null
  Copy-Item $kaynak $hedef
  "kuruldu: $hedef"
}

New-Item -ItemType Directory -Force $Hedef | Out-Null
Kopyala-Yoksa "$sablon\README.md"             "$Hedef\README.md"
Kopyala-Yoksa "$sablon\GUNLUK.md"             "$Hedef\GUNLUK.md"
Kopyala-Yoksa "$sablon\koordinator\devir.md"  "$Hedef\koordinator\devir.md"

foreach ($s in $Serit) {
  if ($s -notmatch '^[a-z0-9-]+$') { throw "Şerit adı yalnız küçük harf, rakam ve tire olabilir: $s" }
  foreach ($d in 'istek', 'isleniyor', 'sonuc', 'arsiv') {
    New-Item -ItemType Directory -Force "$Hedef\$s\$d" | Out-Null
  }
  $talimat = "$Hedef\$s\TALIMAT.md"
  if (Test-Path $talimat) { "atlandı (var): $talimat" }
  else {
    (Get-Content "$sablon\_serit\TALIMAT.md" -Raw -Encoding UTF8).Replace('<serit>', $s) |
      Set-Content $talimat -Encoding UTF8 -NoNewline
    "kuruldu: $talimat"
  }
  if (-not (Test-Path "$Hedef\$s\nabiz.txt")) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm') henuz baslamadi" | Set-Content "$Hedef\$s\nabiz.txt" -Encoding UTF8
  }
}

""
"Sıradaki adımlar:"
"  1. $Hedef\README.md içindeki rol tablosunu doldur."
"  2. Her şeridin TALIMAT.md'sindeki <...> yer tutucularını doldur."
"  3. Her ajana ornekler\baslatma-metni.md'deki metni bir kez ver."
