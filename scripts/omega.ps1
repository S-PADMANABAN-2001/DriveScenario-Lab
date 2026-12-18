$ErrorActionPreference = 'Stop'
$nhRoot = 'G:\NightShift_H'
$env:OMEGA_HOME = Join-Path $nhRoot 'state\omega'
$env:TEMP = Join-Path $nhRoot 'temp'
$env:TMP = Join-Path $nhRoot 'temp'
$nodeDir = Join-Path $nhRoot 'tools\node-v22.23.5-win-x64'
$omegaBin = Join-Path $nhRoot 'tools\omega-cli\node_modules\.bin'
$env:PATH = "$nodeDir;$omegaBin;$env:PATH"
$omegaCommand = Join-Path $omegaBin 'omega.cmd'
& $omegaCommand @args
exit $LASTEXITCODE
