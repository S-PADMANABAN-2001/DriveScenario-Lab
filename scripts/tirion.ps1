$ErrorActionPreference = 'Stop'
$nhRoot = 'G:\NightShift_H'
$projectRoot = Join-Path $nhRoot 'ODD-Sentinel'
$env:TIRION_HOME = Join-Path $nhRoot 'state\tirion'
$env:TEMP = Join-Path $nhRoot 'temp'
$env:TMP = Join-Path $nhRoot 'temp'
$gitCmd = Join-Path $nhRoot 'tools\mingit-2.56.1\cmd'
$env:PATH = "$gitCmd;$env:PATH"
Push-Location $projectRoot
try {
    & (Join-Path $nhRoot 'tools\tirion\tirion.exe') @args
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
