param([ValidateRange(1,24)][int]$DurationHours=6,[string]$ResumeSession='',[switch]$VerifyOnly)
$ErrorActionPreference='Stop'
$repo=Split-Path -Parent $PSScriptRoot
$runs=Join-Path $repo 'runs'
$runner=Join-Path $PSScriptRoot 'run_acc_6h.ps1'
if ($VerifyOnly) { & $runner -Agents -VerifyOnly -DurationHours $DurationHours; exit $LASTEXITCODE }
$session=$ResumeSession
if ($session) {
  $resolved=Get-Item -LiteralPath $session
  if ($resolved.Parent.FullName -ne $runs -or $resolved.Name -notmatch '^acc-soak-[0-9]{8}T[0-9]{6}Z$') { throw 'Select a campaign directory in runs.' }
  $session=$resolved.FullName
}
function Read-Result([string]$dir) {
  if (!$dir -or !(Test-Path (Join-Path $dir 'result.json'))) { return $null }
  try { Get-Content (Join-Path $dir 'result.json') -Raw | ConvertFrom-Json } catch { $null }
}
function Write-Recovery([string]$event,$detail) {
  if (!$session) { Write-Host "$event $detail"; return }
  @{utc=[DateTime]::UtcNow.ToString('o');event=$event;detail=$detail} | ConvertTo-Json -Compress -Depth 5 | Add-Content -LiteralPath (Join-Path $session 'recovery-actions.jsonl') -Encoding UTF8
}
function Get-RecoveryKind([string]$dir,$result) {
  if ($result.status -eq 'paused_low_memory') { return 'memory' }
  $lines=@(Get-Content (Join-Path $dir 'soak.jsonl') -Tail 30 | ForEach-Object { try { $_ | ConvertFrom-Json } catch {} })
  $exception=$lines | Where-Object event -eq 'exception' | Select-Object -Last 1
  $interrupted=$lines | Where-Object event -eq 'cycle_interrupted' | Select-Object -Last 1
  if ($result.status -eq 'failed') {
    $state=Get-Content (Join-Path $dir 'checkpoint.json') -Raw | ConvertFrom-Json
    if ($state.pending_cycle) {
      $checkpoint=Join-Path $dir ("omega-{0:D4}.json" -f [int]$state.pending_cycle)
      if (Test-Path $checkpoint) {
        $omega=Get-Content $checkpoint -Raw | ConvertFrom-Json
        $errors=@($omega.checkpoint.state.steps | Where-Object {$_.error -match 'indeterminate'})
        if ($errors.Count -and $omega.checkpoint.completedNodeIds -notcontains 'stage_2_simulate') { return 'checkpoint' }
      }
    }
  }
  if (($exception -and $exception.message -match 'CARLA became unavailable') -or ($interrupted -and $interrupted.reason -match 'CARLA process or RPC lost')) {
    $since=([datetime]$result.ended_utc).ToLocalTime().AddMinutes(-5)
    $gpu=@(Get-WinEvent -FilterHashtable @{LogName='System';StartTime=$since;Id=153,4101,14,13} -ErrorAction SilentlyContinue | Where-Object {$_.ProviderName -match 'nvlddmkm|Display|dxgkrnl'})
    if ($gpu.Count) { return 'driver' }
    return 'carla'
  }
  if ($exception -and $exception.message -match 'Cannot create a file when that file already exists' -and $null -eq $exception.pending_cycle) { return 'checkpoint_io' }
  if ($exception -and $exception.message -match 'Sonar connection failed|fetch failed') { return 'network' }
  if ($exception -and $exception.message -match 'Agent workflow stopped') {
    $agent=Get-ChildItem $dir -Directory -Filter 'agents-*' | Sort-Object Name -Descending | Select-Object -First 1
    if ($agent -and (Test-Path (Join-Path $agent.FullName 'workflow-result.json'))) {
      $workflow=Get-Content (Join-Path $agent.FullName 'workflow-result.json') -Raw | ConvertFrom-Json
      if ($workflow.output.error -match 'Sonar connection failed|fetch failed|HTTP 5\d\d|HTTP 429') { return 'network' }
    }
  }
  return 'review'
}
function Wait-ForRecovery([string]$kind) {
  $history=Join-Path $session 'recovery-actions.jsonl'
  $recent=@()
  if (Test-Path $history) {
    $recent=@(Get-Content $history | ForEach-Object {try {$_|ConvertFrom-Json} catch {}} | Where-Object {$_.event -eq 'retry' -and $_.detail.kind -eq $kind -and ([datetime]$_.utc).ToUniversalTime() -gt [DateTime]::UtcNow.AddHours(-2)})
  }
  $limit=if ($kind -eq 'driver') { 1 } elseif ($kind -eq 'memory') { 5 } else { 3 }
  if ($kind -eq 'review' -or $recent.Count -ge $limit) {
    Write-Recovery 'operator_review_required' @{kind=$kind;recent_retries=$recent.Count}
    Write-Host "Operator review required: $kind. Check recovery-actions.jsonl and soak.jsonl."
    return $false
  }
  $minutes=if ($kind -eq 'driver') { 10 } else { 5 }
  Write-Recovery 'cooldown' @{kind=$kind;minutes=$minutes}
  $previous=Read-Result $session
  $remaining=if ($previous -and $previous.ended_utc) { [math]::Max(0,($minutes*60)-([DateTime]::UtcNow-([datetime]$previous.ended_utc).ToUniversalTime()).TotalSeconds) } else { $minutes*60 }
  if ($remaining -gt 0) { Start-Sleep -Seconds ([int][math]::Ceiling($remaining)) }
  $stable=0
  while ($stable -lt 2) {
    $os=Get-CimInstance Win32_OperatingSystem
    $mb=[math]::Round($os.FreePhysicalMemory/1024)
    $gpu=& nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits 2>$null
    $gpuOK=($LASTEXITCODE -eq 0 -and $gpu -match '^\d+$' -and [int]$gpu -lt 80)
    Write-Recovery 'recovery_check' @{kind=$kind;free_mb=$mb;gpu_ok=$gpuOK}
    if ($mb -ge 3500 -and $gpuOK) { $stable++ } else { $stable=0 }
    if ($stable -lt 2) { Start-Sleep 60 }
  }
  Write-Recovery 'retry' @{kind=$kind;number=$recent.Count+1}
  return $true
}
if ($session) {
  $initial=Read-Result $session
  if ($initial -and $initial.status -eq 'completed') { Write-Host 'Session already completed'; exit 0 }
  if ($initial -and $initial.status -ne 'running') {
    $kind=Get-RecoveryKind $session $initial
    if (!(Wait-ForRecovery $kind)) { exit 2 }
  }
}
while ($true) {
  $started=[DateTime]::UtcNow
  if (!$session) {
    $sessionName='acc-soak-'+$started.ToString('yyyyMMddTHHmmssZ')
    $env:DRIVE_NEW_SESSION=$sessionName
  }
  $code=0
  try {
    & $runner -Agents -DurationHours $DurationHours -WorkWindowMinutes 30 -CooldownMinutes 5 -MinFreeMemoryMB 3000 -ResumeSession $session
    $code=$LASTEXITCODE
  } catch { $code=1; Write-Recovery 'supervisor_exception' $_.Exception.Message }
  if (!$session) {
    $candidate=Get-ChildItem $runs -Directory -Filter $sessionName | Where-Object {$_.CreationTimeUtc -ge $started.AddSeconds(-2) -and (Test-Path (Join-Path $_.FullName 'soak.jsonl'))} | Sort-Object CreationTimeUtc -Descending | Select-Object -First 1
    if (!$candidate) { Write-Host 'No session was created; inspect launcher output.'; exit 2 }
    $session=$candidate.FullName
  }
  $result=Read-Result $session
  if ($result -and $result.status -eq 'completed') { Write-Recovery 'completed' $result.active_work_seconds; exit 0 }
  if (!$result) { Write-Recovery 'operator_review_required' @{reason='missing_result';exit_code=$code}; exit 2 }
  $kind=Get-RecoveryKind $session $result
  if (!(Wait-ForRecovery $kind)) { exit 2 }
}
