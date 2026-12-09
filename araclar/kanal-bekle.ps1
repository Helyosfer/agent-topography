<#
.SYNOPSIS
  Koordinatörün izleyicisi. Arka planda koşar; şu durumlardan biri olunca çıkar ve ilk satırda nedeni söyler:
    - SONUC     : izlenen şeritlerden birine YENİ bir sonuç dosyası düştü (-Id verilirse yalnız o kimlikler)
    - NABIZ YOK : bir şeritte bekleyen iş var ama nabız -NabizDk dakikadır değişmedi ('limit' nabzı sayılmaz)
    - ZAMAN ASIMI

.EXAMPLE
  .\kanal-bekle.ps1 -Kanal 'D:\projem-kanal' -Serit codex, arastirma
  .\kanal-bekle.ps1 -Kanal 'D:\projem-kanal' -Serit codex -Id 20261209-1330-claude-p87 -Saat 6

.NOTES
  Çıkış kodları: 0 sonuç geldi · 2 nabız yok · 1 zaman aşımı
#>
param(
  [Parameter(Mandatory)] [string] $Kanal,
  [string[]] $Serit = @(),
  [string[]] $Id = @(),
  [int] $Saat = 12,
  [int] $NabizDk = 30
)
if (-not $Serit.Count) {
  $Serit = Get-ChildItem $Kanal -Directory | Where-Object { Test-Path "$($_.FullName)\istek" } | ForEach-Object Name
}
$bitis = (Get-Date).AddHours($Saat)

# Yalnız YENİ sonuç dosyası tetikler; eski raporun yeniden yazılması tetiklemez.
$onceki = @{}
foreach ($s in $Serit) {
  Get-ChildItem "$Kanal\$s\sonuc" -Filter '*.SONUC.md' -ErrorAction SilentlyContinue | ForEach-Object { $onceki[$_.FullName] = 1 }
}

while ((Get-Date) -lt $bitis) {
  foreach ($s in $Serit) {
    $yeni = Get-ChildItem "$Kanal\$s\sonuc" -Filter '*.SONUC.md' -ErrorAction SilentlyContinue |
      Where-Object {
        if ($Id.Count) { $n = $_.Name; @($Id | Where-Object { $n -like "$_*" }).Count -gt 0 }
        else { -not $onceki.ContainsKey($_.FullName) }
      } | Select-Object -First 1
    if ($yeni) {
      Start-Sleep 5   # ajan yazmayı bitirsin
      "SONUC [$s] $($yeni.FullName)"
      Get-Content $yeni.FullName -Encoding UTF8 -TotalCount 30
      exit 0
    }

    $nb = Get-Item "$Kanal\$s\nabiz.txt" -ErrorAction SilentlyContinue
    $bekleyen = @(Get-ChildItem "$Kanal\$s\istek", "$Kanal\$s\isleniyor" -Filter '*.md' -ErrorAction SilentlyContinue).Count
    if ($nb -and $bekleyen -gt 0 -and
        ((Get-Date) - $nb.LastWriteTime).TotalMinutes -gt $NabizDk -and
        ((Get-Content $nb.FullName -Raw) -notmatch 'henuz|limit')) {
      "NABIZ YOK [$s]: son nabız $($nb.LastWriteTime); bekleyen istek $bekleyen"
      exit 2
    }
  }
  Start-Sleep 30
}
"ZAMAN ASIMI: $Saat saat içinde sonuç yok"
exit 1
