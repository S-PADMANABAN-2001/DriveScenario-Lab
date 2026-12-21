param(
  [switch]$Agents,
  [switch]$VerifyOnly,
  [ValidateRange(1,24)][int]$DurationHours = 6,
  [int]$Port = 2000,
  [ValidateRange(1,12)][int]$PauseEveryCycles = 3,
  [ValidateRange(0,120)][int]$WorkWindowMinutes = 0,
  [ValidateRange(1,60)][int]$CooldownMinutes = 3,
  [ValidateRange(1024,8192)][int]$MinFreeMemoryMB = 2400,
  [string]$ResumeSession = '',
  [ValidateRange(0,100000)][int]$InterruptAtCycle = 0,
  [ValidateRange(20,300)][int]$InterruptAfterSeconds = 30
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$repoParent = Split-Path -Parent $repo
$projectRoot = if ((Split-Path -Leaf $repoParent) -eq 'worktrees') { Split-Path -Parent $repoParent } else { $repo }
$runs = Join-Path $projectRoot 'runs'
$env:DRIVE_SCENARIO_RUNS_ROOT = $runs
$node = 'G:\NightShift_H\tools\node-v22.23.5-win-x64\node.exe'
$python = 'F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env\Scripts\python.exe'
$carlaExe = 'F:\CARLA_0.9.11\WindowsNoEditor\CarlaUE4.exe'
$ownedServer = $null
$cycle = 0
$activeWorkSeconds = 0.0
$overall = 'interrupted'
$pendingIndex = $null
$resumeAttempt = 1
$windowCount = 0
$windowSeconds = 0.0

function Test-RpcPort([int]$PortNumber) {
  $client = New-Object System.Net.Sockets.TcpClient
  try { $task = $client.BeginConnect('127.0.0.1',$PortNumber,$null,$null); if (-not $task.AsyncWaitHandle.WaitOne(300)) { return $false }; $client.EndConnect($task); return $true }
  catch { return $false } finally { $client.Close() }
}
function Get-FreeMemoryMB { [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024,0) }
function Write-Record($Value) { ($Value | ConvertTo-Json -Compress -Depth 8) | Add-Content -LiteralPath $log -Encoding UTF8 }
function Write-Checkpoint([string]$State, $PendingCycle = $null) {
  $obj = @{session=$session;status=$State;started_utc=$startedUtc;duration_hours=$DurationHours;target_work_seconds=($DurationHours*3600);active_work_seconds=[math]::Round($activeWorkSeconds,1);last_completed_cycle=$cycle;pending_cycle=$PendingCycle;run_dir=$lastRunDir;free_memory_mb=(Get-FreeMemoryMB);carla_pid=if($ownedServer){$ownedServer.Id}else{$null};updated_utc=[DateTime]::UtcNow.ToString('o')}
  # Publish a complete checkpoint atomically. Readers may briefly hold the old file.
  $temp = $checkpoint + '.' + [guid]::NewGuid().ToString('N') + '.tmp'
  try {
    $obj | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $temp -Encoding UTF8
    for ($retry = 0; ; $retry++) {
      try {
        if ([IO.File]::Exists($checkpoint)) {
          [IO.File]::Replace($temp, $checkpoint, [System.Management.Automation.Language.NullString]::Value)
        } else {
          [IO.File]::Move($temp, $checkpoint)
        }
        break
      } catch [IO.IOException] {
        if ($retry -ge 19) { throw }
        Start-Sleep -Milliseconds (100 + 50 * $retry)
      }
    }
  } finally {
    if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
  }
}
function Stop-OwnedCarla {
  if ($script:ownedServer) {
    if ($script:ownedServer.HasExited) {
      Write-Record @{event='carla_exited';utc=[DateTime]::UtcNow.ToString('o');pid=$script:ownedServer.Id}
      $script:ownedServer = $null
      return
    }
    $pidToStop = $script:ownedServer.Id
    & "$env:SystemRoot\System32\taskkill.exe" /PID $pidToStop /T /F 2>&1 | Out-Null
    $killExit = $LASTEXITCODE
    Start-Sleep -Seconds 4
    if (!$script:ownedServer.HasExited -or (Test-RpcPort $Port)) {
      Write-Record @{event='carla_shutdown_failed';pid=$pidToStop;exit_code=$killExit;utc=[DateTime]::UtcNow.ToString('o')}
      throw 'CARLA shutdown could not be verified; operator review required.'
    }
    Write-Record @{event='carla_stopped';pid=$pidToStop;rpc_closed=$true;utc=[DateTime]::UtcNow.ToString('o')}
    $script:ownedServer = $null
    Write-Checkpoint 'cooldown'
  }
}
function Start-OwnedCarla {
  if (Test-RpcPort $Port) { throw "CARLA RPC port $Port is already in use. Close any manually started CARLA window so this supervisor can stop and cool CARLA between work blocks." }
  $process = Start-Process -FilePath $carlaExe -ArgumentList @("-carla-rpc-port=$Port",'-quality-level=Low','-windowed','-ResX=640','-ResY=480','-nosound') -PassThru -WindowStyle Hidden
  $script:ownedServer = $process
  Write-Record @{event='carla_started';pid=$process.Id;utc=[DateTime]::UtcNow.ToString('o')}
  Write-Checkpoint 'starting'
  $readyUntil = [DateTime]::UtcNow.AddMinutes(3)
  while ([DateTime]::UtcNow -lt $readyUntil -and -not (Test-RpcPort $Port)) { Start-Sleep -Seconds 3; if ($process.HasExited) { throw "CARLA exited with $($process.ExitCode)" } }
  if (-not (Test-RpcPort $Port)) { throw 'CARLA RPC did not become ready within 3 minutes.' }
}
function Wait-ForCooldown([string]$Reason) {
  $deadline = [DateTime]::UtcNow.AddMinutes($CooldownMinutes)
  Write-Record @{event='cooldown_start';reason=$Reason;cooldown_minutes=$CooldownMinutes;utc=[DateTime]::UtcNow.ToString('o');active_work_seconds=[math]::Round($activeWorkSeconds,1)}
  Write-Checkpoint 'cooldown'
  while ([DateTime]::UtcNow -lt $deadline) {
    $mem = Get-FreeMemoryMB
    Write-Record @{event='heartbeat';stage='cooldown';utc=[DateTime]::UtcNow.ToString('o');free_memory_mb=$mem;active_work_seconds=[math]::Round($activeWorkSeconds,1)}
    Start-Sleep -Seconds ([int][math]::Ceiling([math]::Min(20,[math]::Max(1,($deadline-[DateTime]::UtcNow).TotalSeconds))))
  }
  $recovered = 0
  $recoveryLimit = [DateTime]::UtcNow.AddMinutes(10)
  while ([DateTime]::UtcNow -lt $recoveryLimit -and $recovered -lt 2) {
    $mem = Get-FreeMemoryMB
    if ($mem -ge $MinFreeMemoryMB) { $recovered++ } else { $recovered=0 }
    Write-Record @{event='memory_check';stage='cooldown';free_memory_mb=$mem;required_free_memory_mb=$MinFreeMemoryMB;recovered_samples=$recovered;utc=[DateTime]::UtcNow.ToString('o')}
    if ($recovered -lt 2) { Start-Sleep -Seconds 30 }
  }
  if ($recovered -lt 2) {
    Write-Record @{event='low_memory_pause';free_memory_mb=(Get-FreeMemoryMB);required_free_memory_mb=$MinFreeMemoryMB;utc=[DateTime]::UtcNow.ToString('o');resume_required=$true}
    Write-Checkpoint 'paused_low_memory'
    return $false
  }
  Write-Record @{event='cooldown_end';free_memory_mb=(Get-FreeMemoryMB);utc=[DateTime]::UtcNow.ToString('o')}
  return $true
}

function Invoke-NightAgents {
  if (!$Agents) { return }
  if ($pendingIndex) {
    $previous = Get-ChildItem $root -Directory -Filter 'agents-*' | Sort-Object Name -Descending | Select-Object -First 1
    if ($previous -and (Test-Path (Join-Path $previous.FullName 'complete.json'))) {
      $env:ACC_SCENARIO = Join-Path $previous.FullName 'scenario.json'
      return
    }
  }
  $block = Join-Path $root ("agents-{0:D4}" -f $cycle)
  New-Item -ItemType Directory -Force -Path $block | Out-Null
  $env:NIGHT_AGENT_DIR = $block
  $env:ACC_SCENARIO = Join-Path $block 'scenario.json'
  $history = @()
  $prior = Get-Content -LiteralPath $log | ForEach-Object { try { $_ | ConvertFrom-Json } catch {} } | Where-Object { $_.event -eq 'cycle' -and $_.status -eq 'passed' } | Select-Object -Last 3
  foreach ($item in $prior) {
    $trace = Join-Path $item.run_dir 'comparison.json'
    $settings = Join-Path $item.run_dir 'baseline\scenario.json'
    if (Test-Path $trace) {
      $pair = Get-Content $trace -Raw | ConvertFrom-Json
      $config = Get-Content $settings -Raw | ConvertFrom-Json
      $history += @{cycle=$item.index;lead_kmh=$config.lead_speed_kmh;metrics=$pair.runs.metrics}
    }
  }
  $done = Join-Path $block 'complete.json'
  if (!(Test-Path $done)) {
    @{history=$history;free_mb=(Get-FreeMemoryMB)} | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $block 'evidence.json') -Encoding UTF8
    Write-Record @{event='agent';stage='agents';utc=[DateTime]::UtcNow.ToString('o');message='Omega collecting Sonar findings and ACC evidence'}
    $qualityMode = if ($VerifyOnly) { '--verify-agents' } else { '--repair' }
    $llm = 'G:\NightShift_H\tools\local-llm'
    if (Get-NetTCPConnection -LocalPort 9931 -State Listen -ErrorAction SilentlyContinue) { throw 'Local inference port 9931 is already in use.' }
    $server = Start-Process -FilePath "$llm\runtime\llama-server.exe" -ArgumentList @('-m',"$llm\models\qwen2.5-1.5b-instruct-q4_k_m.gguf",'--host','127.0.0.1','--port','9931','-ngl','0','-t','2','-c','16384','-np','1','--jinja') -PassThru -WindowStyle Hidden -RedirectStandardOutput (Join-Path $block 'llm.out.log') -RedirectStandardError (Join-Path $block 'llm.err.log')
    try {
      $ready = $false
      for ($i=0; $i -lt 90; $i++) {
        if ($server.HasExited) { throw 'Local inference server exited' }
        try { $null=Invoke-RestMethod 'http://127.0.0.1:9931/health' -TimeoutSec 2; $ready=$true; break } catch { Start-Sleep 1 }
      }
      if (!$ready) { throw 'Local inference server did not become ready' }
      & $node (Join-Path $repo 'scripts\run_omega_quality.mjs') --project S-PADMANABAN-2001_DriveScenario-Lab $qualityMode | Tee-Object -FilePath (Join-Path $block 'agents.log') | Out-Host
      $agentExit = $LASTEXITCODE
    } finally { if (!$server.HasExited) { Stop-Process -Id $server.Id } }
    $global:LASTEXITCODE = $agentExit
    if ($LASTEXITCODE -ne 0 -or !(Test-Path $env:ACC_SCENARIO)) { throw "Agent workflow stopped. Inspect $block" }
    Copy-Item (Join-Path $block 'gate-decision.json') $done
  }
  if ((Get-FreeMemoryMB) -lt $MinFreeMemoryMB) { throw 'Low RAM after agent review. Resume when memory recovers.' }
}

if ($VerifyOnly -and $ResumeSession) { throw 'Verification needs a new session' }
if ($ResumeSession) {
  $resolvedRuns = [System.IO.Path]::GetFullPath($runs).TrimEnd('\') + '\'
  $resolvedSession = [System.IO.Path]::GetFullPath($ResumeSession).TrimEnd('\') + '\'
  if (-not $resolvedSession.StartsWith($resolvedRuns,[StringComparison]::OrdinalIgnoreCase)) { throw 'ResumeSession must point to a folder inside the project runs directory.' }
  $root = $resolvedSession.TrimEnd('\')
  if (-not (Test-Path (Join-Path $root 'soak.jsonl'))) { throw 'The selected resume folder has no soak.jsonl.' }
  $log = Join-Path $root 'soak.jsonl'; $checkpoint = Join-Path $root 'checkpoint.json'
  $oldResult = Join-Path $root 'result.json'
  if ((Test-Path $oldResult) -and ((Get-Content -LiteralPath $oldResult -Raw | ConvertFrom-Json).status -eq 'completed')) { throw 'This session is already complete and cannot be resumed.' }
  $records = @(Get-Content -LiteralPath $log | ForEach-Object { try { $_ | ConvertFrom-Json } catch { $null } } | Where-Object { $_ })
  $startEvent = $records | Where-Object { $_.event -eq 'start' } | Select-Object -First 1
  if (-not $startEvent) { throw 'The selected soak log has no start record.' }
  $session = Split-Path $root -Leaf
  $startedUtc = $startEvent.utc
  $checkpointState = if (Test-Path $checkpoint) { Get-Content -LiteralPath $checkpoint -Raw | ConvertFrom-Json } else { $null }
  $cycles = @($records | Where-Object { $_.event -eq 'cycle' })
  foreach ($entry in $cycles) { if ($entry.status -eq 'passed' -and $entry.started_utc -and $entry.ended_utc) { $activeWorkSeconds += (([datetime]$entry.ended_utc).ToUniversalTime() - ([datetime]$entry.started_utc).ToUniversalTime()).TotalSeconds } }
  $cycle = 0; if ($cycles.Count) { $cycle = [int](($cycles | Measure-Object -Property index -Maximum).Maximum) }
  $lastRunDir = $null; if ($checkpointState -and $checkpointState.run_dir) { $lastRunDir = $checkpointState.run_dir }
  $pendingStarts = @($records | Where-Object { $_.event -eq 'cycle_start' } | Sort-Object index -Descending)
  if ($pendingStarts.Count) {
    $candidate = $pendingStarts[0]
    $sameIndex = @($cycles | Where-Object { $_.index -eq $candidate.index })
    $terminal = @($sameIndex | Where-Object { $_.status -eq 'passed' })
    if (-not $terminal.Count) {
      $pendingIndex = [int]$candidate.index
      $resumeAttempt = [int](($pendingStarts | Where-Object index -eq $pendingIndex | Measure-Object -Property attempt -Maximum).Maximum) + 1
      if ($sameIndex | Where-Object { $_.status -eq 'failed' }) {
        Write-Record @{event='retry';index=$pendingIndex;attempt=$resumeAttempt;utc=[DateTime]::UtcNow.ToString('o');message='Retrying failed cycle with preserved logs'}
      } elseif (-not ($sameIndex | Where-Object { $_.status -eq 'interrupted' })) { Write-Record @{event='cycle_interrupted';index=$pendingIndex;previous_attempt=$candidate.attempt;observed_utc=[DateTime]::UtcNow.ToString('o');cause='Process ended before a complete cycle checkpoint; partial artifacts are preserved.'} }
      $cycle = $pendingIndex - 1
    }
  }
  Write-Record @{event='resume';utc=[DateTime]::UtcNow.ToString('o');last_completed_cycle=$cycle;pending_cycle=$pendingIndex;active_work_seconds=[math]::Round($activeWorkSeconds,1);resume_attempt=$resumeAttempt}
  if (Test-Path $oldResult) {
    $archive = Join-Path $root ('result-before-resume-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffffffZ') + '.json')
    Copy-Item -LiteralPath $oldResult -Destination $archive
    @{session=$session;status='running';started_utc=$startedUtc;duration_hours=$DurationHours;active_work_seconds=[math]::Round($activeWorkSeconds,1)} | ConvertTo-Json | Set-Content -LiteralPath $oldResult -Encoding UTF8
  }
  Write-Checkpoint 'running' $pendingIndex
} else {
  $session = 'acc-soak-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
  if ($env:DRIVE_NEW_SESSION -match '^acc-soak-[0-9]{8}T[0-9]{6}Z$') { $session=$env:DRIVE_NEW_SESSION }
  $root = Join-Path $runs $session
  New-Item -ItemType Directory -Path $root | Out-Null
  $log = Join-Path $root 'soak.jsonl'; $checkpoint = Join-Path $root 'checkpoint.json'
  $startedUtc = [DateTime]::UtcNow.ToString('o')
  Write-Record @{event='start';utc=$startedUtc;duration_hours=$DurationHours;target_work_seconds=($DurationHours*3600);port=$Port;repo=$repo;cooldown_minutes=$CooldownMinutes;work_window_minutes=$WorkWindowMinutes;pause_every_cycles=$PauseEveryCycles;min_free_memory_mb=$MinFreeMemoryMB}
  Write-Checkpoint 'starting'
}

Write-Host "Session $root"
$exitCode = 0
try {
  if ([string]$checkpointState.status -eq 'paused_low_memory') { Write-Record @{event='resume';utc=[DateTime]::UtcNow.ToString('o');reason='operator resumed after low-memory pause'} }
  $memory = Get-FreeMemoryMB
  if ($VerifyOnly) {
    Invoke-NightAgents
    $overall = 'verified_agents_only'
  } elseif ($memory -lt $MinFreeMemoryMB) {
    Write-Record @{event='low_memory_pause';free_memory_mb=$memory;required_free_memory_mb=$MinFreeMemoryMB;utc=[DateTime]::UtcNow.ToString('o');resume_required=$true}
    Write-Checkpoint 'paused_low_memory'
    $overall = 'paused_low_memory'; $exitCode = 2
  } elseif ($activeWorkSeconds -ge ($DurationHours*3600)) {
    $overall = 'completed'
  } else {
    if (Test-RpcPort $Port) {
      $savedPid = if ($checkpointState) { $checkpointState.carla_pid } else { $null }
      $ownedProcess = $null
      if ($savedPid) { $ownedProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $savedPid" -ErrorAction SilentlyContinue }
      if (-not $ownedProcess -or -not $ownedProcess.ExecutablePath -or -not [string]::Equals([System.IO.Path]::GetFullPath($ownedProcess.ExecutablePath),[System.IO.Path]::GetFullPath($carlaExe),[StringComparison]::OrdinalIgnoreCase)) { throw "CARLA RPC port $Port is already in use by a process this session cannot safely manage. Close that CARLA window and resume this session." }
      $ownedServer = Get-Process -Id ([int]$savedPid)
      Write-Record @{event='carla_reclaimed';pid=$savedPid;utc=[DateTime]::UtcNow.ToString('o')}
    }
    if ($Agents -and $ownedServer) { Stop-OwnedCarla }
    Invoke-NightAgents
    if (!$ownedServer) { Start-OwnedCarla }
    $overall = 'running'
    while ($activeWorkSeconds -lt ($DurationHours*3600)) {
      if (-not $ownedServer -or $ownedServer.HasExited -or -not (Test-RpcPort $Port)) {
        if ($ownedServer) { Stop-OwnedCarla }
        Start-OwnedCarla
      }
      $index = if ($null -ne $pendingIndex) { [int]$pendingIndex } else { $cycle + 1 }
      $attempt = if ($null -ne $pendingIndex) { $resumeAttempt } else { 1 }
      $pendingIndex = $index
      $cycleStarted = [DateTime]::UtcNow
      Write-Record @{event='cycle_start';index=$index;attempt=$attempt;started_utc=$cycleStarted.ToString('o');utc=$cycleStarted.ToString('o')}
      Write-Checkpoint 'running' $index
      $stdout = Join-Path $root ("cycle-{0:D4}-attempt-{1}.out.log" -f $index,$attempt)
      $stderr = Join-Path $root ("cycle-{0:D4}-attempt-{1}.err.log" -f $index,$attempt)
      $env:ACC_PORT = [string]$Port
      $env:ACC_CHECKPOINT = Join-Path $root ("omega-{0:D4}.json" -f $index)
      if (Test-Path -LiteralPath $env:ACC_CHECKPOINT) {
        $priorOmega = Get-Content -LiteralPath $env:ACC_CHECKPOINT -Raw | ConvertFrom-Json
        if ($priorOmega.checkpoint.completedNodeIds -notcontains 'stage_2_simulate') {
          $archivePath = $env:ACC_CHECKPOINT + '.failed-' + [guid]::NewGuid().ToString('N')
          Move-Item -LiteralPath $env:ACC_CHECKPOINT -Destination $archivePath
          Write-Record @{event='retry_simulation';index=$index;utc=[DateTime]::UtcNow.ToString('o');archive=$archivePath}
        }
      }
      $nodeArgs = @("scripts/run_omega_acc.mjs")
      $restoredRun = $null
      if (Test-Path -LiteralPath $env:ACC_CHECKPOINT) {
        $saved = Get-Content -LiteralPath $env:ACC_CHECKPOINT -Raw | ConvertFrom-Json
        $nodeArgs += @('--resume',$env:ACC_CHECKPOINT)
        if ($saved.checkpoint.completedNodeIds -contains 'stage_2_simulate') { $restoredRun = $saved.activeRun }
        Write-Record @{event='omega_resume';index=$index;completed=$saved.checkpoint.completedNodeIds;utc=[DateTime]::UtcNow.ToString('o')}
      }
      $proc = Start-Process -FilePath $node -ArgumentList $nodeArgs -WorkingDirectory $repo -PassThru -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr
      # Keep the process handle open so Windows PowerShell retains ExitCode.
      $null = $proc.Handle
      $memoryInterrupted = $false
      $drillInterrupted = $false
      while ($true) {
        $null = $proc.WaitForExit(20000)
        $proc.Refresh()
        if ($proc.HasExited) { break }
        if ($ownedServer.HasExited -or (!(Test-RpcPort $Port) -and !(Test-RpcPort $Port))) {
          Write-Record @{event='cycle_interrupted';reason='CARLA process or RPC lost';utc=[DateTime]::UtcNow.ToString('o');index=$index;attempt=$attempt}
          if (!$proc.HasExited) {
            Start-Process -FilePath "$env:SystemRoot\System32\taskkill.exe" -ArgumentList @('/PID',$proc.Id,'/T','/F') -Wait -WindowStyle Hidden
          }
          throw 'CARLA became unavailable. Check the driver and resume this session.'
        }
        $duringMB = Get-FreeMemoryMB
        Write-Record @{event='heartbeat';index=$index;attempt=$attempt;stage='running';utc=[DateTime]::UtcNow.ToString('o');free_memory_mb=$duringMB;active_work_seconds=[math]::Round($activeWorkSeconds,1)}
        if ($InterruptAtCycle -eq $index -and ([DateTime]::UtcNow - $cycleStarted).TotalSeconds -ge $InterruptAfterSeconds) {
          Write-Record @{event='cycle_interrupted';index=$index;attempt=$attempt;reason='operator_recovery_drill';utc=[DateTime]::UtcNow.ToString('o');partial_artifacts_preserved=$true}
          & "$env:SystemRoot\System32\taskkill.exe" /PID $proc.Id /T /F 2>&1 | Out-Null
          Stop-OwnedCarla
          $drillInterrupted = $true
          break
        }
        if ($duringMB -lt $MinFreeMemoryMB) {
          Write-Record @{event='cycle_interrupted';index=$index;attempt=$attempt;reason='memory_floor_reached';free_memory_mb=$duringMB;utc=[DateTime]::UtcNow.ToString('o');partial_artifacts_preserved=$true}
          & "$env:SystemRoot\System32\taskkill.exe" /PID $proc.Id /T /F 2>&1 | Out-Null
          Stop-OwnedCarla
          $memoryInterrupted = $true
          break
        }
      }
      if (-not $proc.WaitForExit(10000)) { throw 'The cycle process did not stop within 10 seconds.' }
      $proc.Refresh()
      $latest = Get-ChildItem -LiteralPath $runs -Directory -Filter 'acc-cutin-*' | Where-Object CreationTimeUtc -ge $cycleStarted | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
      if ($restoredRun) { $latest = Get-Item -LiteralPath $restoredRun }
      $accept = 'missing'; $complete = $false; $runDir = $null
      if ($latest) {
        $runDir = $latest.FullName
        $acceptFile = Join-Path $runDir 'acceptance.json'
        if (Test-Path $acceptFile) { $accept = (Get-Content -LiteralPath $acceptFile -Raw | ConvertFrom-Json).status }
        $complete = (Test-Path (Join-Path $runDir 'requirements-validation.json')) -and (Test-Path (Join-Path $runDir 'security\security-review.json')) -and (Test-Path (Join-Path $runDir 'artifact-manifest.json'))
      }
      $ended = [DateTime]::UtcNow; $duration = ($ended-$cycleStarted).TotalSeconds
      if (-not $memoryInterrupted -and -not $drillInterrupted -and $proc.ExitCode -eq 0 -and $accept -eq 'passed' -and $complete) { $activeWorkSeconds += $duration }
      $freeMB = Get-FreeMemoryMB
      $status = if ($memoryInterrupted -or $drillInterrupted) { 'interrupted' } elseif ($proc.ExitCode -eq 0 -and $accept -eq 'passed' -and $complete) { 'passed' } else { 'failed' }
      $record = @{event='cycle';index=$index;attempt=$attempt;started_utc=$cycleStarted.ToString('o');ended_utc=$ended.ToString('o');duration_seconds=[math]::Round($duration,1);exit_code=$proc.ExitCode;status=$status;acceptance=$accept;complete_evidence=$complete;free_memory_mb=$freeMB;run_dir=$runDir}
      Write-Record $record
      if ($status -eq 'passed') { $windowSeconds += $duration }
      $cycle = $index; $pendingIndex = $null; $resumeAttempt = 1; $lastRunDir = $runDir; $windowCount++
      Write-Checkpoint 'running'
      if ($status -eq 'interrupted') {
        $cycle = $index - 1; $pendingIndex = $index; $resumeAttempt = $attempt + 1
        if ($drillInterrupted) { $overall='interrupted'; $exitCode=75; Write-Checkpoint $overall $pendingIndex; break }
        Write-Checkpoint 'cooldown' $pendingIndex
        if (-not (Wait-ForCooldown 'memory_floor_reached_during_cycle')) { $overall='paused_low_memory'; $exitCode=2; break }
        Start-OwnedCarla
        continue
      }
      if ($status -ne 'passed') {
        $cycle = $index - 1; $pendingIndex = $index
        $overall = 'failed'; $exitCode = 2
        Write-Record @{event='stop';reason='cycle_failed';index=$index;utc=[DateTime]::UtcNow.ToString('o')}
        break
      }
      if ($activeWorkSeconds -ge ($DurationHours*3600)) { $overall='completed'; break }
      $memoryReason = $freeMB -lt $MinFreeMemoryMB
      $windowDue = if ($WorkWindowMinutes -gt 0) { $windowSeconds -ge ($WorkWindowMinutes * 60) } else { $windowCount -ge $PauseEveryCycles }
      if ($windowDue -or $memoryReason) {
        Stop-OwnedCarla
        $reason = if ($memoryReason) { 'memory_floor_reached' } else { 'scheduled_cooldown' }
        $windowCount = 0
        $windowSeconds = 0.0
        if (-not (Wait-ForCooldown $reason)) { $overall='paused_low_memory'; $exitCode=2; break }
        Invoke-NightAgents
        Start-OwnedCarla
      }
      Write-Record @{event='heartbeat';cycle=$cycle;stage='running';utc=[DateTime]::UtcNow.ToString('o');active_work_seconds=[math]::Round($activeWorkSeconds,1);target_work_seconds=($DurationHours*3600);free_memory_mb=(Get-FreeMemoryMB)}
      Start-Sleep -Seconds 5
    }
  }
} catch {
  $overall = 'interrupted'
  $exitCode = 2
  Write-Record @{event='exception';utc=[DateTime]::UtcNow.ToString('o');message=$_.Exception.Message;pending_cycle=$pendingIndex;last_completed_cycle=$cycle}
  Write-Checkpoint 'interrupted' $pendingIndex
} finally {
  try { Stop-OwnedCarla } catch {
    Write-Record @{event='cleanup_error';message=$_.Exception.Message;utc=[DateTime]::UtcNow.ToString('o')}
  }
  Write-Checkpoint $overall $pendingIndex
  $endUtc = [DateTime]::UtcNow.ToString('o')
  $result = @{session=$session;status=$overall;cycles=$cycle;started_utc=$startedUtc;ended_utc=$endUtc;duration_hours=$DurationHours;active_work_seconds=[math]::Round($activeWorkSeconds,1);active_work_hours=[math]::Round($activeWorkSeconds/3600,3);cooldown_minutes=$CooldownMinutes;min_free_memory_mb=$MinFreeMemoryMB;six_hour_work_requirement_met=($overall -eq 'completed' -and $activeWorkSeconds -ge 21600);resume_session=$root}
  $result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $root 'result.json') -Encoding UTF8
  Write-Record @{event='finish';status=$overall;cycles=$cycle;active_work_seconds=[math]::Round($activeWorkSeconds,1);utc=$endUtc;resumable=($overall -ne 'completed')}
  $reportPath = Join-Path $root 'morning-report.html'
  try { & $python (Join-Path $repo 'scripts\build_morning_report.py') '--session-dir' $root | Out-File -LiteralPath (Join-Path $root 'morning-report-build.log') -Encoding UTF8 } catch { Write-Record @{event='morning_report_error';utc=[DateTime]::UtcNow.ToString('o');message=$_.Exception.Message} }
  Write-Host "Session: $root"
  Write-Host "Status: $overall; completed cycles: $cycle; active work: $([math]::Round($activeWorkSeconds/3600,2)) hours"
  Write-Host "Morning report: $reportPath"
}
exit $exitCode
