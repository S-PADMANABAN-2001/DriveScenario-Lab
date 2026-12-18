# ACC POC pipeline

## Use case

A slower vehicle moves from the adjacent lane into the ego vehicle's path. The validation question is: **does increasing the configured following-gap setting change when the ACC demonstrator asks the ego vehicle to brake, and what gap is measured afterward?**

IIHS road and track work describes the limits of current driver-assistance behavior in traffic situations. This source motivates testing a cut-in response; it does not establish that this exact scenario is a production failure. See [REF-ACC-01](REFERENCE_REGISTER.md#reference-register).

## Current implementation

1. Connect to CARLA 0.9.11 Town03 using the supplied Python 3.7.9 environment.
2. Select a straight road segment with a same-direction adjacent lane and spawn ego/target vehicles clear of existing actors.
3. Apply synchronous fixed-step simulation (`0.1 s`). Ego vehicle uses CARLA physics and longitudinal `VehicleControl`; target is a deterministic, kinematic CARLA actor that cuts into ego's lane.
4. Replay the same scenario seed/config twice: baseline `1.2 s` POC time gap and candidate `1.8 s` POC time gap.
5. Record CARLA actor positions, lane occupancy, vehicle speeds, relative speed, longitudinal gap, time headway, controller commands, brake events and simulation time in CSV.
6. Derive metrics directly from the stored trace and generate a static HTML visualization, JSON analysis, Markdown summary and SHA-256 file manifest.

## Evidence meaning

- **CARLA observations:** actor/map positions and speed values from the simulator.
- **Controller outputs:** commands from this project's simple ACC proof-of-concept logic.
- **Derived values:** gap and time headway calculated from synchronized CARLA trace rows.
- **POC settings:** speed targets, gap settings and deceleration logic authored for the demo; not OEM or regulatory thresholds.
- **Not evaluated:** camera images, sensor noise/delay, perception tracking, road-user behavior outside the scenario, and production-vehicle safety.

CARLA's actor state gives the controller perfect target information. This first slice validates scenario plumbing and a measured controller response, not sensor perception.

## Run evidence layout

Each collector invocation creates a unique `runs/<run-id>/` folder:

```text
run.log
comparison.json
report.html
report.json
summary.md
SHA256SUMS.txt
baseline/  samples.csv, events.json, metrics.json, scenario.json, metadata.json
candidate/ samples.csv, events.json, metrics.json, scenario.json, metadata.json
```

Failed setup attempts and diagnostics remain in their own run folders. Only a completed pair with an actual cut-in and response is used in a finding. Run evidence is ignored by Git due size; the compact report is tracked separately under `reports/acc-current/`.

## Next work

Add explicit acceptance checks for ego movement, completed lane entry, positive following gap, and expected brake response. Then rerun for repeatability and review the POC controller before adding variants. LDWS and camera/perception work remain deferred.
