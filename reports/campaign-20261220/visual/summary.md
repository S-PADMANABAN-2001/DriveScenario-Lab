# ACC cut-in run acc-cutin-20261221T033155Z

## Plain-language finding

A slower vehicle entered the ego car's lane. The 1.8 s time-gap candidate requested braking 0.3 seconds earlier than the 1.2 s baseline in this CARLA run.

| Measure | Baseline | Candidate |
|---|---:|---:|
| Configured simulation time gap | 1.2 s | 1.8 s |
| First brake request | 0.9 s | 0.6 s |
| Minimum positive gap | 7.17 m | 9.93 m |
| Minimum measured headway | 1.37 s | 1.64 s |
| In-lane samples | 134 | 134 |

## Provenance and limits

CARLA 0.9.11, Town03, fixed 0.1 s steps, seed 7. Ego vehicle used CARLA physics and longitudinal `VehicleControl`. The target followed a deterministic kinematic trajectory. Positions and lane occupancy came from CARLA actor/map ground truth; camera and LiDAR captured supplementary evidence. The controller used actor/map ground truth. These settings are simulation parameters, not OEM or regulatory limits. This run does not establish real-world safety or production readiness.

Scenario/pipeline acceptance: 9 of 9 checks passed (`acceptance.json`). This checks that the demo scenario and response occurred; it is not a safety assessment.

Reference: [IIHS road and track testing of driver-assistance features](https://www.iihs.org/news/detail/iihs-examines-driver-assistance-features-in-road-track-tests).

See `report.html`, `report.json`, raw CSVs, per-run `scenario.json`, `metadata.json`, and top-level `run.log` for the complete evidence trail.
