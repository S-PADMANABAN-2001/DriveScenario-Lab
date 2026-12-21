# Campaign evidence

The supervisor completed session acc-soak-20261220T195330Z with 151 accepted pairs and 21,626.1 seconds of credited cycle work. The wall-clock interval was 27,652.2 seconds. Cooling and agent review time are outside the credited cycle total. The run included interruptions and resumptions, recorded in the logs.

- [Result](result.json), [checkpoint](checkpoint.json), [full event log](soak.jsonl), [recovery actions](recovery-actions.jsonl)
- [Morning report](morning-report.md) and [machine-readable summary](morning-report.json)
- [Final CARLA comparison](visual/report.html), [acceptance checks](visual/acceptance.json), [paired measurements](measurements/)
- [Omega workflow trace](agents/workflow-result.json), [analyst](agents/Analyst-decision.json), [planner](agents/Planner-decision.json), [quality decision](agents/Quality-decision.json), [publication decision](agents/gate-decision.json)
- [Controlled recovery drill](recovery/recovery.json) and its [resumed workflow](recovery/workflow-2026-12-21T03-36-06-351Z.jsonl)
- Dashboard viewport recordings [1](demo/live-dashboard-1.mp4), [2](demo/live-dashboard-2.mp4), [3](demo/live-dashboard-3.mp4) and [capture timestamps](demo/recordings.jsonl)

The recordings show the dashboard at three points during the campaign. The recovery drill uses a copy of recorded evidence and resumes after the report stage. The campaign also contains a real checkpoint-write interruption and recovery. The latest Sonar review held publication with zero eligible repairs. No campaign PR was merged. Full sensor captures and all 12 review directories remain in the local runs folder.