# ACC live run guide

The supervisor runs paired CARLA cut-in scenarios, saves evidence, and stops its CARLA server during cooling breaks. The local dashboard reads those files. The six-hour target counts successful cycle time, excluding cooling and downtime; it is a project metric, not proof that Omega ran autonomous agents for six hours. The current workflow uses deterministic Omega steps.

## Start

Close any manually started CARLA window first. The supervisor needs port 2000 and manages its own CARLA process. Keep the external G: drive connected. The existing CARLA Python environment is on F:.

**PowerShell window 1:**

```powershell
Set-Location 'G:\NightShift_H\DriveScenario-Lab\worktrees\sensor-callback-fix'
.\scripts\start_live_dashboard.ps1
```

Open [the local dashboard](http://127.0.0.1:8765). It shows the most recently saved camera and LiDAR views for each condition, the gap chart, memory, alerts and work history. Baseline and candidate run in sequence, so their frames may come from different simulation times. The camera overlay uses CARLA ground truth. Press Ctrl+C to stop the viewer.

**PowerShell window 2 — resume the interrupted session:**

```powershell
Set-Location 'G:\NightShift_H\DriveScenario-Lab\worktrees\sensor-callback-fix'
.\scripts\run_acc_6h.ps1 -ResumeSession 'G:\NightShift_H\DriveScenario-Lab\runs\acc-soak-20261218T230148Z' -DurationHours 6 -PauseEveryCycles 3 -CooldownMinutes 3 -MinFreeMemoryMB 2400
```

The previous session has 46 passing cycles and about 1.87 hours of recorded cycle work. The supervisor continues after the last completed cycle. Cooling and restart time add to elapsed wall time. To start a separate session, omit `-ResumeSession`.

## If the run stops

If available RAM falls below the floor, the supervisor stops the active work and CARLA, preserves partial artifacts, and waits for memory to recover. If it does not recover, it exits with `paused_low_memory`. Close other applications or allow the machine to cool, then run the same command using the printed session directory. An interrupted cycle is retried; completed cycles are kept. A failed acceptance check stops the run for inspection. A hard system hang can prevent a final log entry; on restart the supervisor records the incomplete cycle from the last logged start. Memory monitoring cannot guarantee protection from GPU, temperature or OS failures.

## Optional recovery demonstration

To deliberately stop a separate run during its second cycle, use:

```powershell
.\scripts\run_acc_6h.ps1 -InterruptAtCycle 2 -InterruptAfterSeconds 30
```

The supervisor exits with code 75 and prints the session folder. Resume with `-ResumeSession 'THE_PRINTED_FOLDER'` and omit the interruption flags. The log records the stop and retry; the first completed cycle is not repeated. This demonstrates recovery at the **cycle boundary**: the interrupted cycle starts again. It does not prove recovery inside an individual CARLA tick or Omega step. This demonstration launches CARLA.

## Evidence

Open the session folder under `G:\NightShift_H\DriveScenario-Lab\runs\acc-soak-*`:

- `soak.jsonl`: timestamped cycle, memory, interruption and cooling events.
- `checkpoint.json` and `result.json`: latest supervisor state and outcome.
- `cycle-*.log`: per-attempt stdout and stderr.
- `morning-report.html`, `.md`, `.json`: summary generated when the supervisor exits. Rebuild after a hard stop with the command below.
- `acc-cutin-*` sibling folders: raw samples, sensor frames, acceptance, reports, requirements and security results. `omega-orchestrations` holds workflow logs and checkpoints.

```powershell
& 'F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env\Scripts\python.exe' .\scripts\build_morning_report.py --session-dir 'G:\NightShift_H\DriveScenario-Lab\runs\acc-soak-20261218T230148Z'
```

The reports describe simulator evidence only. Check `result.json` for `status: completed` and `six_hour_work_requirement_met: true` before claiming the target was met.

## Sonar and Tirion review

The optional Omega review workflow reads the public Sonar findings and gate for a PR, then asks the signed-in Tirion CLI to review up to five findings. It saves the handoff, workflow events and gate decision under `runs/quality-reviews/`. It is a review workflow: it does not edit, push or merge code. A fix must receive a fresh passing CI analysis before merging.

From the worktree PowerShell window:

```powershell
& 'G:\NightShift_H\tools\node-v22.23.5-win-x64\node.exe' .\scripts\run_omega_quality.mjs --project S-PADMANABAN-2001_DriveScenario-Lab --pull-request 1 --collect-only
```

Remove `--collect-only` to request a Tirion review when findings exist. This uses your signed-in provider quota. Public project reads do not require a token. If authentication is needed, set `SONAR_TOKEN` in the terminal environment without placing it in files or command history.
