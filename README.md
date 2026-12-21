# DriveScenario Lab

**Would a longer following interval give a car more room when another driver cuts in?**

DriveScenario Lab connects an automotive requirement to a repeatable CARLA maneuver, paired measurements and reviewable evidence. The implemented adapter tests adaptive cruise control in Town03. A new function needs its own signal adapter, scenario, acceptance criteria and tests.

[System guide (Word)](docs/DriveScenario-Lab.docx) · [Run and recover](docs/LIVE_RUN_GUIDE.md) · [Demo script](docs/DEMO.md) · [Requirements](requirements/acc_traceability.json)

## What the last pair showed

| Measure | Baseline | Candidate |
|---|---:|---:|
| Requested following interval | 1.2 s | 1.8 s |
| First brake request | 0.9 s | 0.6 s |
| Smallest positive gap | 7.175 m | 9.926 m |

The candidate requested braking 0.3 seconds earlier and retained 2.751 meters more space at the minimum positive gap. These are final-pair observations from acc-cutin-20261221T033155Z. Vehicle positions came from CARLA. Camera and LiDAR captures support visual inspection.

## Campaign evidence

Session acc-soak-20261220T195330Z completed 151 accepted pairs. Credited cycle work totaled 6 h 00 min 26 s across 7 h 40 min elapsed. The log records scheduled cooling, a CARLA interruption and a checkpoint-write interruption followed by recovery. Active cycle time excludes cooling and agent review time.

The 12 saved Omega reviews read Sonar findings and local model decisions. The latest main gate was OK, with 41 open findings and zero eligible automated repairs. Publication was held; no code changes were merged during this campaign. Earlier [PR #2](https://github.com/S-PADMANABAN-2001/DriveScenario-Lab/pull/2) records a UTC repair.

[Campaign evidence](reports/campaign-20261220/README.md) · [Final visual report](reports/campaign-20261220/visual/report.html) · [Sonar dashboard](https://sonarcloud.io/dashboard?id=S-PADMANABAN-2001_DriveScenario-Lab)
## Start on the configured workstation

~~~powershell
G:\NightShift_H\DriveScenario-Lab\scripts\start_nightshift.ps1 -DurationHours 6
~~~

The dashboard opens locally. Raw captures stay on G:. See [model configuration](docs/local-agents.md) and [sources](docs/REFERENCE_REGISTER.md).
