# API anahtarını gizli girişle alır ve KULLANICI ortam değişkenine yazar. Ekrana, dosyaya ve sohbete yansımaz.
# Bilerek ANTHROPIC_API_KEY adı kullanılmaz: o ad ortamda durursa Claude Code da API'den ücretlenebilir.
param([string]$Ad = 'KANAL_ISCI_KEY')
$g = Read-Host 'API anahtarini yapistir (gorunmez) ve Enter' -AsSecureString
$b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($g)
try { $a = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
if ([string]::IsNullOrWhiteSpace($a)) { Write-Host 'Bos giris. Kaydedilmedi.'; exit 1 }
[Environment]::SetEnvironmentVariable($Ad, $a, 'User'); $a = $null
Write-Host "Kaydedildi: $Ad. Yeni acilan kabuklarda gecerli."
