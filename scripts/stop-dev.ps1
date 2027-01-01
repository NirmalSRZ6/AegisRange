$ErrorActionPreference = 'Stop'
& node (Join-Path $PSScriptRoot 'launch.mjs') stop
if ($LASTEXITCODE -ne 0) { throw 'Could not signal the local launcher.' }
