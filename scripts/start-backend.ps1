$ErrorActionPreference = 'Stop'
& node (Join-Path $PSScriptRoot 'launch.mjs') backend
if ($LASTEXITCODE -ne 0) { throw 'Local startup failed. Check dependencies and ports above.' }
