# Invoke only after separately approving local monitoring. Does not activate a channel.
$ErrorActionPreference='Stop'
$bytes=New-Object byte[] 24
$generator=[Security.Cryptography.RandomNumberGenerator]::Create()
try {$generator.GetBytes($bytes)} finally {$generator.Dispose()}
$env:AEGIS_ENDPOINT_SESSION=[Convert]::ToBase64String($bytes)
try {
 Write-Host 'Private local endpoint session code. Keep this terminal private.'
 Write-Host $env:AEGIS_ENDPOINT_SESSION
 & "$PSScriptRoot\start-dev.ps1"
} finally {Remove-Item Env:\AEGIS_ENDPOINT_SESSION -ErrorAction SilentlyContinue}
