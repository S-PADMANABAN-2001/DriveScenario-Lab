# DriveScenario Lab

**Create driving scenarios. Run vehicle systems. Review the evidence.**

DriveScenario Lab is a simulation-based workspace for evaluating driving systems and models. The product is intended to grow across ADAS functions, automated-driving policies, and eventually Vision-Language-Action (VLA) systems. The first implemented vertical slice is an ACC cut-in case in CARLA; VLA adapters and validation are future work, not part of the current demo.

## The first working case: ACC cut-in

A slower vehicle moves into the ego car's lane. The project compares two project-authored ACC following-gap settings: a 1.2 s baseline and a 1.8 s candidate. It captures vehicle traces, CARLA RGB camera frames, LiDAR frames, and simulator ground truth, then builds an offline, plain-language report.

The latest verified pair is `runs/acc-cutin-20261218T220918Z/`: the candidate requested braking at 0.6 s versus 0.9 s for the baseline, with a 10.960 m versus 8.242 m minimum positive measured gap. Each condition recorded 140 samples, 34 camera frames, and 170 LiDAR frames; no sensor callback errors occurred. Nine of nine scenario/pipeline checks passed. These are results from a CARLA proof of concept, not road testing or a production safety claim.

Open the [ACC report](reports/acc-current/report.html). The yellow camera box is projected from CARLA simulator truth; it is not an object detector. See [scenario configuration](data/scenarios/acc_cutin_v1.json) and [requirements traceability](requirements/acc_traceability.json).

## Run the complete workflow

Start CARLA 0.9.11 if it is not already running, then run the Omega tool workflow:

```powershell
G:\NightShift_H\tools\node-v22.23.5-win-x64\node.exe G:\NightShift_H\DriveScenario-Lab\scripts\run_omega_acc.mjs
```

Omega runs six deterministic tool roles in sequence: scenario and provenance, CARLA execution, evidence/report analysis, requirements traceability, bounded static security review, and artifact hashing. Workflow events and checkpoints are saved under `runs/omega-orchestrations/`. A checkpoint can be resumed with `--resume <checkpoint-file>`. These roles are script-driven and do not make LLM judgments.

To run the six-hour soak after a short run:

```powershell
powershell -ExecutionPolicy Bypass -File G:\NightShift_H\DriveScenario-Lab\scripts\run_acc_6h.ps1 -DurationHours 6
```

The first soak attempt recorded four passing cycles; cycle five ended with a CARLA RPC timeout. The soak is not complete and must not be reported as a six-hour pass. Its logs are preserved under `runs/acc-soak-20261218T221741Z/`.

## Tirion and SonarQube Cloud

Tirion is installed, and `scripts/tirion.ps1` keeps its home/settings and Git tooling on G:. A local provider login is still needed before it can perform a model-backed code task. The workspace includes a bounded ACC review prompt under `prompts/`.

A SonarQube Cloud GitHub Actions workflow is prepared in `.github/workflows/sonarqube-cloud.yml`. First import this GitHub repository into your SonarQube Cloud account. Then configure repository variables `SONAR_ORGANIZATION` and `SONAR_PROJECT_KEY`, and add the repository secret `SONAR_TOKEN`. The workflow runs a scan and waits for the quality gate; it skips cleanly while the Sonar project variables are not set. Do not send the token in chat.

## Hardware and storage

- Repository, environments, caches, logs, and run artifacts: `G:\NightShift_H\DriveScenario-Lab` and `G:\NightShift_H`.
- CARLA 0.9.11 and its supplied Python 3.7.9 environment remain at the user-provided F: paths.
- The workflow is designed for 16 GB RAM and 4 GB GPU; no perception model or local LLM is required for the ACC slice.
- This project does not claim ISO 26262/SOTIF compliance or vehicle safety validation.

See [milestones](docs/MILESTONES.md) and [tool setup](docs/TOOL_SETUP.md) for the current implementation and remaining work.
