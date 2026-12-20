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

The candidate requested braking 0.3 seconds earlier and retained 2.751 meters more space at the minimum positive gap. These are final-pair observations from acc-cutin-20261220T100604Z. Vehicle positions came from CARLA. Camera and LiDAR captures support visual inspection.

## Campaign evidence

Session acc-soak-20261219T123928Z logged 172 accepted pairs at 16 km/h. Successful cycle time totaled 6 h 00 min 19 s across 21 h 29 min elapsed. Two failed attempts and manual interventions remain recorded. This result measures repeatability. Independent unattended operation for six consecutive hours remains unverified.

Omega coordinates simulation, reporting, requirement checks, local security review and packaging. Local Qwen roles assess evidence and select bounded actions between windows. The updated planner tracks recent lead speeds. The revised rotation still needs live verification.

All 17 saved main gate responses were OK and all 17 publication decisions were held. [PR #2](https://github.com/S-PADMANABAN-2001/DriveScenario-Lab/pull/2) documents the earlier UTC change. Tirion repair support is limited to that approved transformation. [Sonar dashboard](https://sonarcloud.io/dashboard?id=S-PADMANABAN-2001_DriveScenario-Lab)

## Start on the configured workstation

~~~powershell
G:\NightShift_H\DriveScenario-Lab\scripts\start_nightshift.ps1 -DurationHours 6
~~~

The dashboard opens locally. Raw captures stay on G:. See [model configuration](docs/local-agents.md) and [sources](docs/REFERENCE_REGISTER.md).
