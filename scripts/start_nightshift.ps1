param(
  [switch]$VerifyOnly,
  [ValidateRange(1,24)][int]$DurationHours=6,
  [string]$ResumeSession=''
)
$ErrorActionPreference='Stop'
$env:TEMP='G:\NightShift_H\temp'
$env:TMP=$env:TEMP
$python='F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env\Scripts\python.exe'
$viewer=Join-Path $PSScriptRoot 'live_dashboard.py'
$mutex=New-Object System.Threading.Mutex($false,'Local\DriveScenarioNightShift')
try {
  try { $locked=$mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $locked=$true }
  if (!$locked) { throw 'NightShift is already running' }
  $port=8766
  $url="http://127.0.0.1:$port"
  if (!(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)) {
    Start-Process -FilePath $python -ArgumentList @($viewer,'--port',$port) -WindowStyle Hidden
    Start-Sleep -Seconds 2
  }
  $status=Invoke-RestMethod "$url/api/status" -TimeoutSec 15
  if (!$status.PSObject.Properties['conditions']) { throw 'Dashboard unavailable' }
  Write-Host "Live dashboard $url"
  if (!$VerifyOnly) { Start-Process $url }
  & (Join-Path $PSScriptRoot 'run_acc_6h.ps1') -Agents -VerifyOnly:$VerifyOnly -DurationHours $DurationHours -WorkWindowMinutes 30 -CooldownMinutes 5 -MinFreeMemoryMB 3000 -ResumeSession $ResumeSession
  exit $LASTEXITCODE
} finally {
  if ($locked) { $mutex.ReleaseMutex() }
  $mutex.Dispose()
}
