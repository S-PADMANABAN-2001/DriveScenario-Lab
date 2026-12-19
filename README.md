# DriveScenario Lab

DriveScenario Lab runs adaptive cruise control regressions in CARLA. When a slower vehicle enters the lane, how does a longer following interval affect braking?

[Operator guide](docs/LIVE_RUN_GUIDE.md) | [Measurements](docs/POC_PIPELINE.md) | [Automatic repairs](docs/TOOL_SETUP.md) | [Readiness](docs/MILESTONES.md)

## Town03 cut-in comparison

| 1.2 s following interval | 1.8 s following interval |
|---|---|
| ![Baseline camera at brake request](reports/acc-current/report-assets/baseline-camera-brake.png) | ![Candidate camera at brake request](reports/acc-current/report-assets/candidate-camera-brake.png) |
| ![Baseline LiDAR](reports/acc-current/report-assets/baseline-lidar-brake.svg) | ![Candidate LiDAR](reports/acc-current/report-assets/candidate-lidar-brake.svg) |
| Brake request at 0.9 s | Brake request at 0.6 s |
| Minimum positive gap 8.24 m | Minimum positive gap 10.96 m |

The longer interval requested braking **0.30 seconds earlier** and increased the minimum measured gap by **2.72 metres** in [this recorded comparison](reports/acc-current/summary.md). Each image shows its controller's braking event. Simulator positions drive the controller. Camera and LiDAR recordings help reviewers inspect the result. These measurements do not establish road safety.

## Run and review

1. Follow the [Windows setup and run instructions](docs/LIVE_RUN_GUIDE.md). Start the viewer and open [the local dashboard](http://127.0.0.1:8765).
2. Launch the supervisor in a second terminal. It manages CARLA, schedules cooling breaks and checkpoints Omega steps.
3. Read the morning report and inspect the raw evidence for failed attempts.
4. Use the [quality workflow](docs/TOOL_SETUP.md) to triage Sonar findings. [PR #2](https://github.com/S-PADMANABAN-2001/DriveScenario-Lab/pull/2) records a real automatic repair.

[Scenario settings](data/scenarios/acc_cutin_v1.json) · [Requirements](requirements/acc_traceability.json) · [Research](docs/REFERENCE_REGISTER.md) · [Source](src/) · [Operations](scripts/)

Full sensor captures, workflow logs and local tool results stay under runs/ outside version control.
