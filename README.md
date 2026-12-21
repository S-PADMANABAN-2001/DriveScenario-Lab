# DriveScenario Lab

**Automated scenario testing for automotive software**

DriveScenario Lab helps engineers answer a release question. When a controller or driving policy changes, which driving conditions improve, which regress, and what evidence explains the difference?

A campaign starts with a requirement, a driving maneuver, and a set of allowed variations. Agents select the next test conditions from recent results. The simulator runs the current implementation (**baseline**) and the proposed change (**candidate**) under matching conditions. Each comparison links the requirement to measured behavior, sensor recordings, and a decision.

[Architecture](#architecture) · [Screen recordings](#screen-recordings) · [Campaign evidence](reports/campaign-20261220/) · [Operations](docs/operations.md) · [SonarQube](https://sonarcloud.io/dashboard?id=S-PADMANABAN-2001_DriveScenario-Lab)

## Screen recordings

[**▶ Watch the completed campaign walkthrough · 1:27**](reports/campaign-20261220/demo/post-run.mp4)

[![Selected excerpts from the recorded dashboard showing the gap chart, camera and LiDAR comparisons, and morning report](docs/post-run.gif)](reports/campaign-20261220/demo/post-run.mp4)

The preview shows accelerated excerpts. Open the full recording to inspect the agent decisions, distance plot (0:29), camera and LiDAR comparison (0:44), and supervisor history and morning report (1:04).

### Live recovery drill

These two recordings follow a separate ten-minute CARLA drill. Four completed cycles stayed on record when the fifth was interrupted. On restart, the runner retried cycle 5 and passed.

| Recording | What to watch |
| --- | --- |
| [▶ Live simulation · 2:08](reports/campaign-20261220/demo/live-sensors.mp4) | Camera and LiDAR updates at 0:16, supervisor history at 0:38, and the changing vehicle gap at 1:00. |
| [▶ Interruption and restart · 2:54](reports/campaign-20261220/demo/interrupt-resume.mp4) | Interrupted state at 0:08, retry at 0:38, resumed sensor capture at 0:53, and five completed cycles at 2:52. |

[Checkpoint before interruption recovery](reports/campaign-20261220/demo/before.json) · [Final checkpoint](reports/campaign-20261220/demo/after.json) · [Drill event log](reports/campaign-20261220/demo/drill.jsonl)

## Architecture

```mermaid
flowchart TD
    R["Requirement and scenario template"] --> P
    subgraph O["Omega workflow"]
        A["Analyst · assess recent runs"] --> P["Planner · choose test conditions"]
        P --> S["CARLA · run baseline and candidate"]
        S --> V["Measure response and validate requirements"]
        V --> E["Save evidence and checkpoint"]
        E -->|Next window| A
        Q["Quality agent · triage findings"] -->|Eligible repair| T["Tirion · propose patch"]
        Q -->|Hold| H["Record review decision"]
    end
    E --> D["Live dashboard and morning report"]
    E --> Q
    M["SonarQube · main branch"] --> Q
    T --> B["Validate patch and open pull request"]
    B --> G{"GitHub and Sonar checks pass?"}
    G -->|Yes| C["Verify commit and merge eligibility"]
    G -->|No| H
    H --> D
```

### Agents and responsibilities

[Omega](scripts/run_omega_quality.mjs) coordinates the handoffs. Three [local Qwen roles](scripts/night_agents.mjs) make decisions between simulation windows. The simulator, requirement checks, and packaging run as [workflow steps](scripts/run_omega_acc.mjs).

| Role | Decision | Recorded output |
| --- | --- | --- |
| Analyst | Assess recent measurements and sensor errors. Continue with a reference case, explore another condition, or pause for unreliable evidence. | [Assessment](reports/campaign-20261220/agents/Analyst-decision.json) |
| Planner | Select a permitted parameter value using the assessment and recent coverage. Write the next scenario configuration. | [Scenario](reports/campaign-20261220/agents/scenario.json) |
| Quality | Read the main quality gate and open findings. Prioritize a rule for review or request a supported repair. | [Decision](reports/campaign-20261220/agents/Quality-decision.json) |

[Omega execution trace](reports/campaign-20261220/agents/workflow-result.json) · [Checkpoint recovery](reports/campaign-20261220/recovery/recovery.json)

### How Tirion and SonarQube work together

When the Quality agent selects an eligible finding, [the repair workflow](scripts/repair.mjs) sends Tirion the affected source and a constrained edit request. The current policy permits a UTC timestamp correction in the replay reporter. The publisher verifies the proposed change, opens a pull request, and checks the proposed commit, base revision, Sonar findings, and CI results before merging.

[PR #2](https://github.com/S-PADMANABAN-2001/DriveScenario-Lab/pull/2) records the earlier timestamp change. During the recorded campaign, all 12 reviews held publication. The [last review](reports/campaign-20261220/agents/gate-decision.json) found no eligible repair among 41 open findings. The code quality gate and the vehicle behavior checks answer separate questions.

## Application scope

Dynamic test generation currently varies parameters within a defined maneuver. Adding a new driving function requires a scenario template, an adapter that exchanges signals with the system under test, and measurable acceptance criteria.

| Application | Conditions to vary | Measurements | Status |
| --- | --- | --- | --- |
| Adaptive cruise control | Lead speed during a cut-in | Brake timing, gap, headway | Implemented in CARLA |
| Lane departure warning | Lane curvature, drift rate | Warning timing relative to lane crossing | Proposed adapter |
| Vision-language-action (VLA) driving policy | Route instruction, traffic layout, visual context | Instruction completion, trajectory deviation, interventions | Proposed adapter |

A VLA comparison would feed timestamped camera observations and a route instruction to two policy versions. An adapter would translate their actions into simulator controls and log model versions, inputs, actions, and resulting trajectories for comparison.

## Case study · Adaptive cruise control

The [ACC requirements](requirements/acc_traceability.json) define a paired test. Across 151 comparisons, the planner selected lead speeds of 14 km/h (63 pairs), 15 km/h (14 pairs), and 16 km/h (74 pairs). The following measurements are from the final pair.

A slower vehicle moves into the test car’s lane in Town03. The baseline controller targets a 1.2-second following interval. The candidate uses 1.8 seconds. In the final recorded pair, the candidate requested braking **0.3 seconds earlier** and retained **2.751 metres more space** at the smallest positive gap.

| Baseline · 1.2 s | Candidate · 1.8 s |
| --- | --- |
| ![Baseline front camera at brake request](reports/campaign-20261220/visual/report-assets/baseline-camera-brake.png) | ![Candidate front camera at brake request](reports/campaign-20261220/visual/report-assets/candidate-camera-brake.png) |
| First brake request at 0.9 s | First brake request at 0.6 s |
| Minimum positive gap of 7.175 m | Minimum positive gap of 9.926 m |

[Paired measurements](reports/campaign-20261220/measurements/) · [Acceptance checks](reports/campaign-20261220/visual/acceptance.json)

The controller uses CARLA vehicle positions and lane geometry. Camera and LiDAR captures support inspection. These measurements describe the simulated maneuver. Road performance requires separate validation.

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
