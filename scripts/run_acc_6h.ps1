param([ValidateRange(1,6)][int]$DurationHours = 6, [int]$Port = 2000)
$ErrorActionPreference = 'Stop'
$repo = 'G:\NightShift_H\DriveScenario-Lab'
$node = 'G:\NightShift_H\tools\node-v22.23.5-win-x64\node.exe'
$carlaExe = 'F:\CARLA_0.9.11\WindowsNoEditor\CarlaUE4.exe'
$session = 'acc-soak-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
$root = Join-Path "$repo\runs" $session
New-Item -ItemType Directory -Force $root | Out-Null
$log = Join-Path $root 'soak.jsonl'
$checkpoint = Join-Path $root 'checkpoint.json'
$deadline = [DateTime]::UtcNow.AddHours($DurationHours)
$ownedServer = $null
$cycle = 0
$overall = 'passed'
function Test-RpcPort([int]$PortNumber) {
  $client = New-Object System.Net.Sockets.TcpClient
  try { $task = $client.BeginConnect('127.0.0.1',$PortNumber,$null,$null); if (-not $task.AsyncWaitHandle.WaitOne(300)) { return $false }; $client.EndConnect($task); return $true }
  catch { return $false } finally { $client.Close() }
}
function Write-Record($Value) { ($Value | ConvertTo-Json -Compress -Depth 8) | Add-Content -Encoding UTF8 $log }
Write-Record @{event='start';utc=[DateTime]::UtcNow.ToString('o');duration_hours=$DurationHours;port=$Port;repo=$repo}
try {
  if (-not (Test-RpcPort $Port)) {
    $ownedServer = Start-Process -FilePath $carlaExe -ArgumentList @("-carla-rpc-port=$Port",'-quality-level=Low','-windowed','-ResX=640','-ResY=480','-nosound') -PassThru -WindowStyle Hidden
    Write-Record @{event='carla_started';pid=$ownedServer.Id;utc=[DateTime]::UtcNow.ToString('o')}
    $readyUntil = [DateTime]::UtcNow.AddMinutes(3)
    while ([DateTime]::UtcNow -lt $readyUntil -and -not (Test-RpcPort $Port)) { Start-Sleep -Seconds 3; if ($ownedServer.HasExited) { throw "CARLA exited with $($ownedServer.ExitCode)" } }
    if (-not (Test-RpcPort $Port)) { throw 'CARLA RPC did not become ready within 3 minutes.' }
  } else { Write-Record @{event='carla_reused';utc=[DateTime]::UtcNow.ToString('o')} }
  while ([DateTime]::UtcNow -lt $deadline) {
    $cycle++; $started = [DateTime]::UtcNow
    $stdout = Join-Path $root ("cycle-{0:D4}.out.log" -f $cycle); $stderr = Join-Path $root ("cycle-{0:D4}.err.log" -f $cycle)
    $proc = Start-Process -FilePath $node -ArgumentList @("$repo\scripts\run_omega_acc.mjs") -WorkingDirectory $repo -Wait -PassThru -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    $latest = Get-ChildItem "$repo\runs" -Directory -Filter 'acc-cutin-*' | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
    $accept = 'missing'; $complete = $false
    if ($latest) {
      $acceptFile = Join-Path $latest.FullName 'acceptance.json'
      if (Test-Path $acceptFile) { $accept = (Get-Content $acceptFile -Raw | ConvertFrom-Json).status }
      $complete = (Test-Path (Join-Path $latest.FullName 'requirements-validation.json')) -and (Test-Path (Join-Path $latest.FullName 'security\security-review.json')) -and (Test-Path (Join-Path $latest.FullName 'artifact-manifest.json'))
    }
    $freeMB = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024,0)
    $status = if ($proc.ExitCode -eq 0 -and $accept -eq 'passed' -and $complete) { 'passed' } else { 'failed' }
    $record = @{event='cycle';index=$cycle;started_utc=$started.ToString('o');ended_utc=[DateTime]::UtcNow.ToString('o');exit_code=$proc.ExitCode;status=$status;acceptance=$accept;complete_evidence=$complete;free_memory_mb=$freeMB;run_dir=if($latest){$latest.FullName}else{$null}}
    Write-Record $record
    $record | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 $checkpoint
    if ($status -ne 'passed' -or $freeMB -lt 700) { $overall='failed'; Write-Record @{event='stop';reason=if($freeMB -lt 700){'low_memory'}else{'cycle_failed'};utc=[DateTime]::UtcNow.ToString('o')}; break }
    Write-Record @{event='heartbeat';cycle=$cycle;utc=[DateTime]::UtcNow.ToString('o');until_utc=$deadline.ToString('o')}
    if ([DateTime]::UtcNow -lt $deadline) { Start-Sleep -Seconds 10 }
  }
} catch { $overall='failed'; Write-Record @{event='exception';utc=[DateTime]::UtcNow.ToString('o');message=$_.Exception.Message} }
finally {
  if ($ownedServer) { & "$env:SystemRoot\System32\taskkill.exe" /PID $ownedServer.Id /T /F 2>&1 | Out-Null; Write-Record @{event='carla_stopped';pid=$ownedServer.Id;utc=[DateTime]::UtcNow.ToString('o')} }
  $result = @{session=$session;status=if([DateTime]::UtcNow -ge $deadline -and $overall -eq 'passed'){'completed'}else{$overall};cycles=$cycle;started_utc=(Get-Content $log -TotalCount 1 | ConvertFrom-Json).utc;ended_utc=[DateTime]::UtcNow.ToString('o');deadline_utc=$deadline.ToString('o')}
  $result | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $root 'result.json')
  Write-Record @{event='finish';status=$result.status;cycles=$cycle;utc=[DateTime]::UtcNow.ToString('o')}
}
if ($overall -ne 'passed' -or [DateTime]::UtcNow -lt $deadline) { exit 2 }
