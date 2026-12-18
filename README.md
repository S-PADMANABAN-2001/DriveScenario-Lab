# ODD Sentinel

**From a real CARLA scenario to a clear ACC finding.**

ODD Sentinel is a resource-conscious hackathon proof of concept for checking Advanced Driver Assistance Systems (ADAS). The current slice focuses on one Adaptive Cruise Control (ACC) situation: a slower car cuts into the lane ahead. It runs the scenario in CARLA 0.9.11, records what the ego car and target do, compares two following-gap settings, and makes the result understandable to a non-specialist.

## Current result

A real paired CARLA run is available in [the ACC report](reports/acc-current/report.html). The 1.8-second POC setting requested braking 0.3 seconds earlier than the 1.2-second baseline in that run; the candidate also kept a larger measured minimum gap. These are results from one repeatable simulation, not road-test or safety claims.

## Hardware and storage

- Project: `G:\NightShift_H\ODD-Sentinel`
- CARLA 0.9.11: `F:\CARLA_0.9.11`
- Existing CARLA Python 3.7.9 environment: `F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env`
- Keep environments, caches, logs, reports and simulation evidence on G:. The supplied CARLA install and environment are used as-is.
- Target: 16 GB RAM / 4 GB GPU. The ACC slice uses one short, synchronous, sensor-free run pair. It does not load vision models or record video.

## Run the ACC pipeline

Start CARLA with a low-quality window, then run the collector using the supplied CARLA environment:

```powershell
F:\CARLA_0.9.11\WindowsNoEditor\CarlaUE4.exe -carla-rpc-port=2000 -quality-level=Low -windowed -ResX=640 -ResY=480 -nosound
F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env\Scripts\python.exe G:\NightShift_H\ODD-Sentinel\src\run_carla_acc.py
```

The script writes a unique run folder under `runs/`, including synchronized raw samples, scenario/controller configuration, CARLA metadata, events, metrics, logs, a report, and SHA-256 checksums. To rebuild the report:

```powershell
F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env\Scripts\python.exe G:\NightShift_H\ODD-Sentinel\src\build_acc_report.py --run-dir G:\NightShift_H\ODD-Sentinel\runs\<run-id>
```

The report uses only the Python standard library and opens offline. CARLA actor/map state is ground truth here; no camera or perception behavior is evaluated. Scenario speeds, following gaps, and controller values are POC settings, not OEM or regulatory requirements.

## Milestones

See [docs/MILESTONES.md](docs/MILESTONES.md) for completed work and the next bounded slices. ACC is active; LDWS is deferred. Omega, Tirion, and SonarQube remain hackathon integration work.
