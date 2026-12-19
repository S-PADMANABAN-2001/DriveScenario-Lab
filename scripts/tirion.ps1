$ErrorActionPreference = 'Stop'
$nhRoot = 'G:\NightShift_H'
$projectRoot = Join-Path $nhRoot 'DriveScenario-Lab'
$stateRoot = Join-Path $nhRoot 'state\tirion'
New-Item -ItemType Directory -Force $stateRoot,(Join-Path $nhRoot 'temp') | Out-Null
$env:TIRION_HOME = $stateRoot
$env:TIRION_SETTINGS_PATH = Join-Path $stateRoot 'user-settings.toml'
$env:TEMP = Join-Path $nhRoot 'temp'
$env:TMP = Join-Path $nhRoot 'temp'
$gitCmd = Join-Path $nhRoot 'tools\mingit-2.56.1\cmd'
$env:PATH = "$gitCmd;$env:PATH"
Push-Location $projectRoot
try {
    # PowerShell 5.1 promotes native stderr to NativeCommandError under Stop.
    # Tirion emits its session handle on stderr; Continue lets it finish while
    # preserving the actual native exit code for callers.
    $savedErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & (Join-Path $nhRoot 'tools\tirion\tirion.exe') @args
    $exitCode = $LASTEXITCODE
    $ErrorActionPreference = $savedErrorActionPreference
    exit $exitCode
}
finally {
    Pop-Location
}
