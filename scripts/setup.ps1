$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
  if (!(Test-Path 'backend\.venv\Scripts\python.exe')) {
    py -3.12 -m venv backend\.venv
    if ($LASTEXITCODE) { throw 'Python 3.12 venv creation failed' }
  }
  & .\backend\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r backend\requirements-win312.lock
  if ($LASTEXITCODE) { throw 'Python install failed' }
  Set-Location frontend
  npm.cmd ci --no-fund
  if ($LASTEXITCODE) { throw 'npm install failed' }
  Write-Host 'Dependencies installed. Run .\scripts\start-dev.ps1'
} finally { Pop-Location }
