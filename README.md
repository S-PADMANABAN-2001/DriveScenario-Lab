# DriveScenario Lab

**Automated scenario testing for automotive software**

[**Watch the full demo on YouTube (2:59)**](https://youtu.be/e9ynS1q-5gQ) · Follow an ACC test in CARLA, see Tirion and SonarQube review a code change, and watch the agents resume an interrupted run.

DriveScenario Lab helps engineers answer a release question. When a controller or driving policy changes, which driving conditions improve, which regress, and what evidence explains the difference?

A campaign starts with a requirement, a driving maneuver, and a set of allowed variations. Agents select the next test conditions from recent results. The simulator runs the current implementation (**baseline**) and the proposed change (**candidate**) under matching conditions. Each comparison links the requirement to measured behavior, sensor recordings, and a decision.

[Architecture](#architecture) · [Screen recordings](#screen-recordings) · [Morning report](#morning-report) · [Campaign evidence](reports/campaign-20261220/) · [Operations](docs/operations.md) · [SonarQube](https://sonarcloud.io/dashboard?id=S-PADMANABAN-2001_DriveScenario-Lab)

## Screen recordings

[**▶ Watch the completed campaign walkthrough · 1:27**](reports/campaign-20261220/demo/post-run.mp4)

[![Selected excerpts from the recorded dashboard showing the gap chart, camera and LiDAR comparisons, and morning report](docs/post-run.gif)](reports/campaign-20261220/demo/post-run.mp4)

The preview shows accelerated excerpts. Open the full recording to inspect the agent decisions, distance plot (0:29), camera and LiDAR comparison (0:44), and supervisor history and morning report (1:04).

### Live simulation

[**▶ Watch the sensors update during a test · 2:08**](reports/campaign-20261220/demo/live-sensors.mp4)

[![Live CARLA camera frames, LiDAR scans and gap measurements](docs/live-sensors.gif)](reports/campaign-20261220/demo/live-sensors.mp4)

In this separate recovery drill, the front camera shows the cut-in while the roof LiDAR captures the scene from above (0:16). The supervisor history records each completed pair (0:38). Follow the two traces at 1:00 to see how the distance between vehicles changes under each following policy.

### Interruption and recovery

[**▶ Watch the fifth cycle recover · 2:54**](reports/campaign-20261220/demo/interrupt-resume.mp4)

[![The dashboard changes from interrupted to retry, resumes sensor capture and finishes with five passed cycles](docs/interrupt-resume.gif)](reports/campaign-20261220/demo/interrupt-resume.mp4)

After ten minutes, the test runner interrupts cycle 5 (0:08). The checkpoint retains four completed cycles and 514.1 seconds of accepted work. The runner retries the unfinished pair (0:38), sensor capture resumes (0:53), and the dashboard reaches five passed cycles (2:52).

Selected fields from the [drill log](reports/campaign-20261220/demo/drill.jsonl) show which work repeated.
~~~
{"exit_code":0,"free_memory_mb":4066.0,"started_utc":"2026-12-21T04:47:40.2582156Z","index":4,"status":"passed","ended_utc":"2026-12-21T04:49:46.1356378Z","complete_evidence":true,"duration_seconds":125.9,"event":"cycle","attempt":1,"run_dir":"G:\\NightShift_H\\DriveScenario-Lab\\runs\\acc-cutin-20261221T044742Z","acceptance":"passed"}
{"free_memory_mb":4067.0,"target_work_seconds":3600,"active_work_seconds":514.1,"utc":"2026-12-21T04:49:46.4877006Z","cycle":4,"event":"heartbeat","stage":"running"}
{"event":"cycle_start","attempt":1,"index":5,"started_utc":"2026-12-21T04:49:51.6540721Z","utc":"2026-12-21T04:49:51.6540721Z"}
{"free_memory_mb":3868.0,"active_work_seconds":514.1,"utc":"2026-12-21T04:50:12.0511715Z","attempt":1,"index":5,"event":"heartbeat","stage":"running"}
{"free_memory_mb":3797.0,"active_work_seconds":514.1,"utc":"2026-12-21T04:50:32.1963265Z","attempt":1,"index":5,"event":"heartbeat","stage":"running"}
{"free_memory_mb":3693.0,"active_work_seconds":514.1,"utc":"2026-12-21T04:50:52.3260911Z","attempt":1,"index":5,"event":"heartbeat","stage":"running"}
{"utc":"2026-12-21T04:50:52.3278341Z","attempt":1,"index":5,"partial_artifacts_preserved":true,"event":"cycle_interrupted","reason":"operator_recovery_drill"}
{"event":"carla_stopped","rpc_closed":true,"pid":6864,"utc":"2026-12-21T04:50:57.0608178Z"}
{"exit_code":1,"free_memory_mb":4712.0,"started_utc":"2026-12-21T04:49:51.6540721Z","index":5,"status":"interrupted","ended_utc":"2026-12-21T04:50:57.3222910Z","complete_evidence":false,"duration_seconds":65.7,"event":"cycle","attempt":1,"run_dir":"G:\\NightShift_H\\DriveScenario-Lab\\runs\\acc-cutin-20261221T044953Z","acceptance":"missing"}
{"utc":"2026-12-21T04:50:57.9602976Z","active_work_seconds":514.1,"resumable":true,"event":"finish","cycles":4,"status":"interrupted"}
{"last_completed_cycle":4,"pending_cycle":5,"resume_attempt":2,"event":"resume","utc":"2026-12-21T04:51:09.0683822Z","active_work_seconds":514.1}
{"pid":28736,"event":"carla_started","utc":"2026-12-21T04:51:10.1715255Z"}
{"attempt":2,"started_utc":"2026-12-21T04:51:17.5238901Z","index":5,"event":"cycle_start","utc":"2026-12-21T04:51:17.5238901Z"}
{"archive":"G:\\NightShift_H\\DriveScenario-Lab\\runs\\acc-soak-20261221T044047Z\\omega-0005.json.failed-82a367790a524b489884f0a35fdfeb8d","index":5,"event":"retry_simulation","utc":"2026-12-21T04:51:18.3053785Z"}
{"active_work_seconds":514.1,"event":"heartbeat","index":5,"utc":"2026-12-21T04:51:38.4507860Z","stage":"running","free_memory_mb":3541.0,"attempt":2}
{"active_work_seconds":514.1,"event":"heartbeat","index":5,"utc":"2026-12-21T04:51:58.5865896Z","stage":"running","free_memory_mb":3504.0,"attempt":2}
{"active_work_seconds":514.1,"event":"heartbeat","index":5,"utc":"2026-12-21T04:52:18.7303394Z","stage":"running","free_memory_mb":3499.0,"attempt":2}
{"active_work_seconds":514.1,"event":"heartbeat","index":5,"utc":"2026-12-21T04:52:38.8779962Z","stage":"running","free_memory_mb":3512.0,"attempt":2}
{"active_work_seconds":514.1,"event":"heartbeat","index":5,"utc":"2026-12-21T04:52:59.0045735Z","stage":"running","free_memory_mb":3495.0,"attempt":2}
{"active_work_seconds":514.1,"event":"heartbeat","index":5,"utc":"2026-12-21T04:53:19.1664359Z","stage":"running","free_memory_mb":3415.0,"attempt":2}
{"started_utc":"2026-12-21T04:51:17.5238901Z","free_memory_mb":3573.0,"exit_code":0,"complete_evidence":true,"index":5,"duration_seconds":128.2,"run_dir":"G:\\NightShift_H\\DriveScenario-Lab\\runs\\acc-cutin-20261221T045120Z","status":"passed","event":"cycle","ended_utc":"2026-12-21T04:53:25.7731022Z","acceptance":"passed","attempt":2}
{"pid":28736,"rpc_closed":true,"event":"carla_stopped","utc":"2026-12-21T04:53:30.7152579Z"}
~~~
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

### Omega execution log

The [final campaign review](reports/campaign-20261220/agents/workflow-result.json) completed all four workflow steps. Each row shows the recorded UTC start time, tool name, and execution status.

~~~text
21-12-2026 03:13:29  quality_collect    succeeded
21-12-2026 03:13:30  quality_plan       succeeded
21-12-2026 03:13:54  quality_review     succeeded
21-12-2026 03:13:58  quality_gate       succeeded
~~~

The planner selected 16 km/h. The quality review found 41 open findings and zero eligible repairs, so the gate step recorded a hold.

### Tirion repair log

The following fields come from the earlier Tirion execution for [PR #2](https://github.com/S-PADMANABAN-2001/DriveScenario-Lab/pull/2/files). Tirion proposed a timezone-aware UTC timestamp while preserving the report format. The publisher separately verified the checks and merged the change.

~~~json
{
  "outcome": {
    "status": "completed"
  },
  "exit_code": 0,
  "exit_classification": "success",
  "tools": {
    "calls": 4,
    "successes": 4,
    "errors": 0,
    "denials": 0
  }
}
~~~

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

## Morning report

In the final cut-in, the candidate requested braking **0.3 seconds earlier** and retained **2.751 m more space** at the closest measured approach. The report separates this result from campaign-wide totals and records the recovery and code review decisions.

[![Morning report with the baseline and candidate gap chart, 151 completed pairs and 12 code reviews](docs/morning-report.png)](reports/campaign-20261220/morning-report.md)

[Read the report](reports/campaign-20261220/morning-report.md) | [Inspect the measurements](reports/campaign-20261220/visual/comparison.json) | [Review the session log](runs/acc-soak-20261220T195330Z.jsonl)

## Recorded campaign

The [December 20–21 campaign](reports/campaign-20261220/morning-report.md) completed 151 paired tests across three lead speeds. Accepted cycles accounted for 6 h 00 min 26 s of a 7 h 40 min 52 s session. CARLA recovered automatically after an initial interruption.

## AI tools

Tirion proposed the UTC timestamp repair. Omega orchestrates the workflows. Qwen2.5 1.5B Instruct runs locally through llama.cpp for agent decisions. OpenAI ChatGPT and Codex assisted with project planning, implementation, debugging, testing, documentation, and campaign supervision.

## Development

Run the Python regression suite from the repository root.

~~~powershell
python -m unittest discover -s tests
~~~

[License](LICENSE)
