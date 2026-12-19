param([string]$Run='acc-cutin-20261219T010408Z')
$ErrorActionPreference='Stop'
if ($Run -notmatch '^acc-cutin-[0-9]{8}T[0-9]{6}Z$') { throw 'Use a recorded ACC run name' }
$runs='G:\NightShift_H\DriveScenario-Lab\runs'
$source=Join-Path $runs $Run
$drill=Join-Path $runs ('recovery-'+[guid]::NewGuid().ToString('N'))
$copy=Join-Path $drill 'acc-cutin-recorded'
New-Item -ItemType Directory -Path $copy -Force | Out-Null
foreach ($name in 'baseline','candidate','comparison.json','acceptance.json','run.log') {
  Copy-Item -LiteralPath (Join-Path $source $name) -Destination $copy -Recurse
}
$node='G:\NightShift_H\tools\node-v22.23.5-win-x64\node.exe'
$script=Join-Path $PSScriptRoot 'run_omega_acc.mjs'
$env:DRIVE_SCENARIO_RUNS_ROOT=$drill
$env:ACC_CHECKPOINT=Join-Path $drill 'before-stop.json'
Write-Host "Recorded evidence drill in $drill"
& $node $script --recorded --stop-after-report
if ($LASTEXITCODE -ne 75) { throw 'Expected a controlled stop after report generation' }
$before=$env:ACC_CHECKPOINT
$env:ACC_CHECKPOINT=Join-Path $drill 'after-resume.json'
& $node $script --recorded --resume $before
if ($LASTEXITCODE -ne 0) { throw 'Resume failed' }
$logs=Get-ChildItem (Join-Path $drill 'omega-orchestrations') -Filter 'workflow-*.jsonl' | Sort-Object Name
$steps=@(Get-Content -LiteralPath $logs[-1].FullName | ForEach-Object { $_ | ConvertFrom-Json } | Where-Object kind -eq 'workflow.step.started' | Select-Object -ExpandProperty nodeId)
if (($steps -match '^stage_[123]_') -or !($steps -contains 'stage_6_package')) { throw 'Unexpected replay of completed steps or missing package' }
@{source=$Run;mode='offline';resumed_steps=$steps;status='passed'} | ConvertTo-Json | Set-Content (Join-Path $drill 'recovery.json')
Write-Host "Resumed steps $steps"
