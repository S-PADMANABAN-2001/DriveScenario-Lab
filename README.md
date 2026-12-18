# ODD Sentinel

ODD Sentinel turns one real CARLA 0.9.11 ACC cut-in simulation into a visual, auditable engineering finding. The current slice compares a project-authored 1.2 s baseline time gap with a 1.8 s candidate time gap. It captures simulator RGB and LiDAR alongside CARLA actor/map truth, analyzes the paired traces, validates evidence links, performs a bounded local security review, and hashes each run's outputs.

## Current verified result

Open the offline [ACC evidence report](reports/acc-current/report.html). The latest manifest-driven pair is `runs/acc-cutin-20261218T220918Z/`: baseline first-brake request 0.9 s and minimum measured gap 8.242 m; candidate 0.6 s and 10.960 m. Each condition has 140 samples, 34 camera frames, 170 LiDAR frames, and zero sensor callback errors. Nine of nine scenario/pipeline checks passed. This is a controlled CARLA POC result, not a road-safety finding or production ACC validation.

The camera frame and point-cloud rendering are real CARLA sensor data. The yellow camera box is projected from simulator actor ground truth and is explicitly not a perception model. Published context and project-authored requirements are separated in `data/scenarios/acc_cutin_v1.json` and `requirements/acc_traceability.json`.

## Run the pipeline

1. Start CARLA 0.9.11 using the supplied build, or use `scripts/run_acc_6h.ps1` which starts CARLA if needed.
2. Run the Omega tool workflow with Node 22:

```powershell
G:\NightShift_H\tools\node-v22.23.5-win-x64\node.exe G:\NightShift_H\ODD-Sentinel\scripts\run_omega_acc.mjs
```

Omega executes six auditable tool roles: scenario/provenance, CARLA simulation, evidence analysis, requirements traceability, security review, and artifact packaging. Checkpoints and event logs are written under `runs/omega-orchestrations/`; run evidence stays under `runs/`. These are deterministic tool roles, not model-generated agents. No provider credential is configured, so no LLM judgment is claimed or used.

To run only the collector or rebuild a report:

```powershell
F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env\Scripts\python.exe G:\NightShift_H\ODD-Sentinel\src\run_carla_acc.py --scenario-config G:\NightShift_H\ODD-Sentinel\data\scenarios\acc_cutin_v1.json
F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env\Scripts\python.exe G:\NightShift_H\ODD-Sentinel\src\build_acc_report.py --run-dir G:\NightShift_H\ODD-Sentinel\runs\<run-id>
```

The bounded standalone local security check is `security/review.ps1`. It checks for credential patterns in project source/scripts and runs `git diff --check`; it is not a penetration test or dependency audit.

## Six-hour run

After a successful short pipeline run, start the unattended soak with:

```powershell
powershell -ExecutionPolicy Bypass -File G:\NightShift_H\ODD-Sentinel\scripts\run_acc_6h.ps1 -DurationHours 6
```

It runs complete Omega/CARLA cycles, checks acceptance and evidence files, logs memory checkpoints, stops on a failed cycle or low available memory, and stores JSONL logs/checkpoints on G:. The six-hour soak is implemented but has not yet been executed. Do not describe it as passed until its final `result.json` says `completed`.

## Storage and limits

Repository and project tooling stay on `G:\NightShift_H`; CARLA and its supplied Python 3.7.9 environment stay on `F:\CARLA_0.9.11`. Node 22, Omega, Tirion, and MinGit are installed on G:. Local Git repository has no remote, so the workflow records that remote publishing was skipped. SonarQube Cloud remains blocked on connecting a GitHub repository. Tirion is installed but its LLM coding role is unavailable until a provider is locally configured. Keep secrets out of chat and out of Git.

See [milestones](docs/MILESTONES.md) for completed work and remaining hackathon tasks.
