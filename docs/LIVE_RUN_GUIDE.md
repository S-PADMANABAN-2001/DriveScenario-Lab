# ACC live run guide

The supervisor runs paired CARLA cut-in scenarios, saves evidence, and stops its CARLA server during cooling breaks. The local dashboard reads those files. The six-hour target counts successful cycle time, excluding cooling and downtime; it is a project metric, not proof that Omega ran autonomous agents for six hours. The ACC stages use deterministic Omega tools. See [quality operations](TOOL_SETUP.md) for model-assisted repair.

## Integrated six-hour campaign

Close any manually started CARLA window and run this in PowerShell.

~~~powershell
powershell.exe -NoProfile -File G:\NightShift_H\DriveScenario-Lab\scripts\start_nightshift.ps1
~~~

The launcher opens http://127.0.0.1:8766 and prints a session folder. Append -ResumeSession followed by that full folder path to resume. Append -VerifyOnly on a fresh invocation to check the dashboard, provider and Sonar decisions without simulation or publication.

Omega runs an analyst, planner and quality agent through the signed-in Tirion provider before driving and after each two-cycle block and five-minute cooling break. They use the last three successful comparisons, RAM and current Sonar findings. The planner chooses 14, 15 or 16 km/h lead speed. The quality agent can request a validated UTC fix, defer, or pause. See [repair limits](TOOL_SETUP.md). Each block uses up to three decision calls plus eligible repairs. Provider limits or a pause can interrupt the run. Check agents-*/ for evidence, prompts, answers, scenario, Sonar and gate decisions. Each completed cycle contributes its wall duration to the six-hour target. Cooling, startup and separate decision calls add elapsed time. The supervisor uses a 3000 MB free RAM floor.

## Standalone simulator controls

Close any manually started CARLA window first. The supervisor needs port 2000 and manages its own CARLA process. Keep the external G: drive connected. The existing CARLA Python environment is on F:.

**PowerShell window 1:**

```powershell
Set-Location 'G:\NightShift_H\DriveScenario-Lab'
.\scripts\start_live_dashboard.ps1
```

Open [the local dashboard](http://127.0.0.1:8765). It shows the most recently saved camera and LiDAR views for each condition, the gap chart, memory, alerts and work history. Baseline and candidate run in sequence, so their frames may come from different simulation times. The camera overlay uses CARLA ground truth. Press Ctrl+C to stop the viewer.

**PowerShell window 2 — resume the interrupted session:**

```powershell
Set-Location 'G:\NightShift_H\DriveScenario-Lab'
.\scripts\run_acc_6h.ps1 -ResumeSession 'G:\NightShift_H\DriveScenario-Lab\runs\acc-soak-20261218T230148Z' -DurationHours 6 -PauseEveryCycles 3 -CooldownMinutes 3 -MinFreeMemoryMB 2400
```

For fresh qualification evidence omit the resume argument and keep the complete new log. The previous session has 46 passing cycles and about 1.87 hours of recorded cycle work. The supervisor continues after the last completed cycle. Cooling and restart time add to elapsed wall time. To start a separate session, omit `-ResumeSession`.

## If the run stops

If available RAM falls below the floor, the supervisor stops the active work and CARLA, preserves partial artifacts, and waits for memory to recover. If it does not recover, it exits with `paused_low_memory`. Close other applications or allow the machine to cool, then run the same command using the printed session directory. An interrupted cycle resumes from its last saved Omega step when available; completed cycles are kept. A failed acceptance check stops the run for inspection. A hard system hang can prevent a final log entry; on restart the supervisor records the incomplete cycle from the last logged start. Memory monitoring cannot guarantee protection from GPU, temperature or OS failures.

## Demonstrate recovery without launching CARLA

~~~powershell
powershell.exe -NoProfile -File .\scripts\recovery_drill.ps1 -Run acc-cutin-20261219T010408Z
~~~

Supply an existing recorded run name. The command copies its raw inputs, stops the Omega process after step 3, and starts a new process with the saved checkpoint. Inspect recovery.json and the two workflow logs in the printed directory. The recorded drill resumed requirements, security and packaging. The simulator was offline.

## Live interruption drill

To deliberately stop a separate run during its second cycle, use:

```powershell
.\scripts\run_acc_6h.ps1 -InterruptAtCycle 2 -InterruptAfterSeconds 30
```

The supervisor exits with code 75 and prints the session folder. Resume with `-ResumeSession 'THE_PRINTED_FOLDER'` and omit the interruption flags. The log records the stop and retry; the first completed cycle is not repeated. Check omega_resume in the log for saved steps. An incomplete simulation starts again. It does not prove recovery inside an individual CARLA tick or Omega step. This demonstration launches CARLA.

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
