$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
  if (!(Test-Path 'backend\.venv\Scripts\python.exe')) {
    py -3.12 -m venv backend\.venv
    if ($LASTEXITCODE) { throw 'Python 3.12 venv creation failed' }
  }
  & .\backend\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r backend\requirements-win312.lock
  if ($LASTEXITCODE) { throw 'Python install failed' }
  # pip install leaves obsolete dependencies in an existing virtual environment.
  & .\backend\.venv\Scripts\python.exe -I -c "from importlib.util import find_spec; import sys; sys.exit(int(any(find_spec(n) for n in ('PIL','reportlab'))))"
  if ($LASTEXITCODE) { throw 'Legacy PDF dependencies detected. Follow the Windows upgrade steps in docs/development/CLEAN_INSTALLATION.md.' }
  & .\backend\.venv\Scripts\python.exe -m pip check
  if ($LASTEXITCODE) { throw 'The installed environment has dependency conflicts' }
  Set-Location frontend
  npm.cmd ci --no-fund
  if ($LASTEXITCODE) { throw 'npm install failed' }
  Write-Host 'Dependencies installed. Run .\scripts\start-dev.ps1'
} finally { Pop-Location }
