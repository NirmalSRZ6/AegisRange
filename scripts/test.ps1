$ErrorActionPreference = 'Stop'
function Invoke-CheckedCommand {
  $program = $args[0]
  $parameters = $args[1..($args.Length - 1)]
  & $program @parameters
  if ($LASTEXITCODE) { throw "Failed: $program $parameters" }
}
Push-Location (Split-Path $PSScriptRoot)
try {
  Set-Location backend
  $python = '.\.venv\Scripts\python.exe'
  Invoke-CheckedCommand $python -m pip check
  Invoke-CheckedCommand $python -m pytest -q
  Invoke-CheckedCommand $python -m ruff check .
  Invoke-CheckedCommand $python -m ruff format --check .
  Invoke-CheckedCommand $python -m mypy
  Invoke-CheckedCommand $python -m ruff check ../demo
  Invoke-CheckedCommand $python -m ruff format --check ../demo
  Invoke-CheckedCommand $python -m mypy --strict ../demo/viewer.py
  Set-Location ..\frontend
  Invoke-CheckedCommand npm.cmd ls --depth=0
  Invoke-CheckedCommand npm.cmd run lint
  Invoke-CheckedCommand npm.cmd test '--' '--maxWorkers=2'
  Invoke-CheckedCommand npm.cmd run build
  Invoke-CheckedCommand npm.cmd run build:demo
} finally { Pop-Location }
