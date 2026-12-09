# Reads an API key with hidden input and stores it as a USER environment variable.
# It never appears on screen, in a file or in a chat.
# The name ANTHROPIC_API_KEY is deliberately avoided: if set, Claude Code itself may switch to API billing.
param([string]$Name = 'CHANNEL_WORKER_KEY')
$s = Read-Host 'Paste the API key (hidden) and press Enter' -AsSecureString
$b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
try { $k = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
if ([string]::IsNullOrWhiteSpace($k)) { Write-Host 'Empty input. Nothing saved.'; exit 1 }
[Environment]::SetEnvironmentVariable($Name, $k, 'User'); $k = $null
Write-Host "Saved: $Name. New shells will see it."
