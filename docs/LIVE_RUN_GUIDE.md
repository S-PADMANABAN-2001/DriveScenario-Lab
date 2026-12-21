# Operating DriveScenario Lab

Use the configured Windows host with G: connected and CARLA 0.9.11 on F:. Close manually launched CARLA and leave ports 2000, 8766 and 9931 available. The dashboard can reuse its own listener. Keep the machine awake. Confirm adequate disk space, stable GPU operation and RAM for CARLA. Local Qwen and Tirion settings are machine dependencies. See [local inference](local-agents.md).

## Fresh campaign

~~~powershell
Set-Location G:\NightShift_H\DriveScenario-Lab
.\scripts\start_nightshift.ps1 -DurationHours 6
~~~

The launcher opens http://127.0.0.1:8766 and prints the new session folder. Keep that terminal open. A fresh campaign creates a separate directory. The supervisor counts accepted cycle time, finishes the pair after 30 minutes of work, closes CARLA, waits five minutes and checks memory. Model decisions and Sonar reads occur between windows. Verify actual lead speeds in baseline/scenario.json. The 14, 15 and 16 km/h rotation needs a new live campaign for validation.

## Recovery

Use the actual incomplete session path. Never reuse the completed evidence folder.

~~~powershell
.\scripts\start_nightshift.ps1 -ResumeSession 'G:\NightShift_H\DriveScenario-Lab\runs\acc-soak-YYYYMMDDTHHMMSSZ'
~~~

Keep soak.jsonl, checkpoint.json and the Omega files together. A failed simulation may need a fresh paired drive. Review recovery-actions.jsonl for the retry history. Driver recovery permits one retry in two hours after ten minutes and resource checks. A repeated reset or unrecognized failure requires review. The launcher must be reopened after a reboot. A paused supervisor can wait for resources indefinitely. Inspect GPU state before resuming. Never run two launchers together.

## Review

Read morning-report.html, then inspect the latest accepted run’s report.html, requirements-validation.json, acceptance.json and artifact-manifest.json. In agents-* inspect sonar.json for findings, gate-decision.json for the outcome and repair-pr.json when a proposal was published. A held decision creates no merge. Keep a local copy before deleting any session. Git excludes bulk captures.

Use -VerifyOnly for a separate agent preflight. It does not validate CARLA, create a repair or count toward six hours. See [the demo](DEMO.md) for the recorded recovery test.
