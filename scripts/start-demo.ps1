$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
  npm.cmd --prefix frontend run build:demo
  if ($LASTEXITCODE) {throw 'Could not build the demonstration'}
  node scripts/launch.mjs demo
  if ($LASTEXITCODE) {throw 'Demonstration stopped with an error'}
} finally {Pop-Location}
