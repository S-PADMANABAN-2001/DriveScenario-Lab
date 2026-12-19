# ACC evidence pipeline

Omega validates the [scenario](../data/scenarios/acc_cutin_v1.json), runs paired CARLA conditions, builds a report, validates traceability, performs a limited credential and whitespace check, and hashes the evidence.

## Reading a trace

The lead vehicle follows a scripted path. CARLA physics controls the following car. Each condition records 140 controller samples. The controller projects the distance between actor origins along the following car's forward direction. This differs from bumper clearance. It compares the result with standstill distance plus ego speed times the chosen interval. The first ACC_BRAKE_REQUEST records command time. Physical brake onset may differ.

The dashboard matches sensor frame IDs within each condition. The conditions execute sequentially. Compare simulation times, since wall time depends on hardware. The minimum gap uses positive in-lane samples only. Inspect raw traces for lane occupancy and nonpositive gaps.

## Evidence review

Open report.html beside comparison.json. Inspect acceptance.json for sample counts, movement, cut-in, camera and LiDAR capture, callback errors, brake requests and both directional comparisons. Follow requirements-validation.json to the evidence and inspect security/security-review.json separately. The manifest provides SHA-256 hashes.

A checkpoint after simulation binds remaining steps to its saved run directory. A stop inside simulation can require repeating the pair. The controller cannot restore a CARLA world mid-tick.
