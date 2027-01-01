# Backend only. Keep the temporary operator credential out of Vite, files and command history.
$ErrorActionPreference = 'Stop'
$previousPort = $env:BACKEND_PORT
$previousShield = $env:SHIELD
$agentId = Read-Host 'AgentShield local agent ID (32 lowercase hexadecimal characters)'
if ($agentId -cnotmatch '^[a-f0-9]{32}$') { throw 'Invalid local agent ID' }
$operatorCode = Read-Host 'Private code from this AgentShield launch' -AsSecureString
try {
    $plain = [System.Net.NetworkCredential]::new('', $operatorCode).Password
    if ($plain -cnotmatch '^[a-zA-Z0-9_-]{43}$') { throw 'Unexpected code format' }
    $env:BACKEND_PORT = '8001'
    $env:SHIELD = ConvertTo-Json -Compress -InputObject @{agent=$agentId; code=$plain}
    $plain = $null
    & (Join-Path $PSScriptRoot 'start-backend.ps1')
} finally {
    $plain = $null
    $operatorCode.Dispose()
    $env:SHIELD = $previousShield
    $env:BACKEND_PORT = $previousPort
}
