# DriveScenario Lab

DriveScenario Lab tests adaptive cruise control (ACC) in CARLA. It runs the same cut-in maneuver with two following intervals, measures the response, and saves synchronized camera, LiDAR, and vehicle data for review.

[Campaign results](reports/campaign-20261220/) · [Operations](docs/operations.md) · [Requirements](requirements/acc_traceability.json) · [SonarQube](https://sonarcloud.io/dashboard?id=S-PADMANABAN-2001_DriveScenario-Lab)

## How much difference does a longer following interval make?

A slower vehicle moves into the test car’s lane in Town03. The baseline controller targets a 1.2-second following interval. The candidate uses 1.8 seconds. In the final recorded pair, the candidate requested braking **0.3 seconds earlier** and retained **2.751 metres more space** at the smallest positive gap.

| Baseline · 1.2 s | Candidate · 1.8 s |
| --- | --- |
| ![Baseline front camera at brake request](reports/campaign-20261220/visual/report-assets/baseline-camera-brake.png) | ![Candidate front camera at brake request](reports/campaign-20261220/visual/report-assets/candidate-camera-brake.png) |
| First brake request at 0.9 s | First brake request at 0.6 s |
| Minimum positive gap of 7.175 m | Minimum positive gap of 9.926 m |

[Paired measurements](reports/campaign-20261220/measurements/) · [Acceptance checks](reports/campaign-20261220/visual/acceptance.json)

The controller uses CARLA vehicle positions and lane geometry. Camera and LiDAR captures support inspection. These measurements describe the simulated maneuver. Road performance requires separate validation.

## Workflow

1. **Plan** — Omega passes recent measurements to a local Qwen analyst. The planner selects a lead speed of 14, 15, or 16 km/h.
2. **Simulate** — CARLA runs each controller setting with the same scenario parameters. The runner records commands, vehicle motion, and sensor frames.
3. **Validate** — Omega coordinates report generation, requirement checks, security review, and packaging. Each completed pair has a manifest and a checkpoint.
4. **Review** — The quality agent reads SonarQube findings. Tirion can propose a narrowly scoped UTC timestamp repair. The publisher checks the patch and requires passing GitHub and Sonar checks before merging an eligible change.

## Run on a configured Windows host

See [runtime requirements](docs/operations.md) before launching. The PowerShell scripts use fixed installation paths.

~~~powershell
.\scripts\start_nightshift.ps1 -VerifyOnly
.\scripts\start_nightshift.ps1 -DurationHours 6
~~~

The [local dashboard](http://127.0.0.1:8766/) shows current measurements, agent decisions, and accepted cycle time. Open the session’s morning-report.html for the final comparison and recovery history.

## Recorded campaign

The [December 20–21 campaign](reports/campaign-20261220/morning-report.md) completed 151 paired tests across three lead speeds. Accepted cycles accounted for 6 h 00 min 26 s of a 7 h 40 min 52 s session. CARLA recovered automatically after an initial interruption. A checkpoint write failure after cycle 65 required a code fix and supervised restart. The [event log](reports/campaign-20261220/soak.jsonl) preserves both interruptions.

## Development

Run the Python regression suite from the repository root.

~~~powershell
python -m unittest discover -s tests
~~~

[License](LICENSE)
