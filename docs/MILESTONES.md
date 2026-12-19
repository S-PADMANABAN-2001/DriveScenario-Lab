# Product and engineering milestones

DriveScenario Lab is the broader product. ACC cut-in is the first completed implementation slice; LDWS, other ADAS functions, and VLA evaluation remain future slices until given concrete scenarios, requirements, and adapters.

## M0 â€” Local project and runtime setup: complete

- GitHub repository: `https://github.com/S-PADMANABAN-2001/DriveScenario-Lab`.
- Local project: `G:\NightShift_H\DriveScenario-Lab`; CARLA 0.9.11 and its existing Python 3.7.9 environment remain on F:.
- Node 22, Omega, Tirion, and MinGit are on G:.

## M1 â€” ACC scenario and evidence: complete

- CARLA Town03 same-direction slower-car cut-in; compare 1.2 s and 1.8 s project-authored time-gap settings.
- Versioned scenario configuration drives map, seed, speed, cut-in timing, controller gaps, and camera/LiDAR configuration.
- Save synchronized samples, RGB camera images, LiDAR point returns, timestamps, metadata, events, and derived metrics.
- Latest complete run `runs/acc-cutin-20261218T220918Z/`: 140 samples, 34 camera frames, 170 LiDAR frames per condition, no sensor callback errors, nine of nine acceptance checks passed.
- Plain-language offline report shows the cut-in, braking response, baseline/candidate metrics, selected sensor evidence, provenance, and limitations.

## M2 â€” Repeatability and measurement: complete for the current demo case

- Multiple paired runs observed earlier braking and a larger measured minimum positive gap for the candidate in the tested scenario.
- Raw records, configurations, logs, and hashes are retained per run. Small numeric variation is preserved in reports.
- This is simulator evidence and does not establish road performance or safety.

## M3 â€” Requirements and provenance: implemented

- Project requirements map to scenario inputs and evidence paths in `requirements/acc_traceability.json`.
- `scripts/validate_acc_requirements.mjs` checks evidence presence and scenario acceptance.
- IIHS provides motivation/context; the scenario thresholds and settings are project-authored, not copied from a standard or OEM requirement.

## M4 â€” Agent and quality workflow: partly integrated

- Omega successfully ran six checkpointed deterministic tool roles and resumed from a saved checkpoint after report generation.
- A bounded local static credential/whitespace review runs in the pipeline. It is not a penetration test or complete dependency audit.
- Tirion wrapper/settings and an ACC review prompt are prepared; ChatGPT sign-in is complete. **Pending:** a recorded Tirion-assisted code task and an Omega-to-Tirion handoff.
- SonarQube Cloud public project is connected on the Free plan; GitHub variables and `SONAR_TOKEN` are configured. A GitHub Actions scan completed successfully with quality-gate waiting enabled. Next: preserve that gate while triaging and fixing findings.
- Omega currently runs a checkpointed deterministic pipeline. Real issue-driven autonomous handoffs remain to be implemented; the existing role labels do not by themselves constitute LLM agents.

## M5 â€” Six-hour reliability run: incomplete

- Six-hour runner logs each Omega/CARLA cycle, memory level, and checkpoints; it stops on a failed cycle or low-memory condition.
- First attempt: four cycles passed, then cycle five hit a CARLA RPC timeout. The runner stopped and preserved logs.
- Recovery attempt `runs/acc-soak-20261218T230148Z/` is active; 24 cycles had passed by 2026-12-19 00:09 UTC. **No six-hour pass is claimed until its final result says `completed`.**
- CARLA client timeout is 30 seconds, and the runner restarts its own server every three passing cycles.

## M6 â€” Expand to additional driving systems: future work

- Define an adapter contract for scenario setup, system/controller invocation, sensor/evidence capture, and result reporting.
- Add LDWS and other ADAS cases after their requirements and observable acceptance criteria are agreed.
- Add VLA support through a specific model/runtime adapter, input/output contract, and scenario-based evaluation plan. No VLA implementation or result exists yet.
- Improve nontechnical visualization and support additional simulators only where a real use case and evidence plan justify them.

## External setup still needed

- Tirion is authenticated locally. Running its model-backed task and wiring it into Omega remain.
- SonarQube Cloud project and GitHub settings are configured; a successful quality-gate workflow run is recorded in GitHub Actions.
- The local repo is connected to the supplied GitHub remote; the remote starter commit is merged and the current integration changes have been pushed.
