# POC pipeline and critical use cases

## Why these two cases
The demo needs two recognizable ADAS behaviors that can be expressed as observable, replayable signals. Use the following source-grounded hypotheses, and do not present either as a universal failure mode:

- **LDWS curved lane + degraded marking visibility:** NTSB's HIR-24-08 states that faded markings, poor lighting, glare, fog and obstacles can affect lane-departure system reliability when the camera cannot consistently detect markings. Euro NCAP's lateral support protocol describes lane departure warning behavior and test context. CARLA 0.9.11's lane-invasion sensor is based on OpenDRIVE geometry, so ground-truth lane crossing must be distinguished from the simulated camera/visibility signal. Demonstrate an observable warning-delay / missed-warning hypothesis only if the POC's perception proxy supports it; otherwise demonstrate evidence gap and scenario coverage, not a simulated warning failure.
- **ACC adjacent-lane cut-in:** EU road-safety thematic review discusses limitations and context dependence of ACC/LC on curved roads and driver understanding. IIHS describes ACC following-distance behavior and reports test findings that systems are not ready for speed control in all traffic situations. Use a controlled CARLA cut-in to visualize relative distance/speed and response. Do not call it a crash reconstruction or claim source research proves this exact trajectory.

## Full pipeline (thin vertical slice)
1. **Scenario manifest:** stable scenario ID, feature, ODD/config, intended question, source citations, provenance class, run seed and configured assessment parameters.
2. **Evidence acquisition:** replay fixture mode first; CARLA 0.9.11 collection mode as a second adapter. Record CARLA version, map, weather, scenario parameters, sim time, actor IDs, sensor/API source and run ID. Fail visibly when metadata is missing.
3. **Normalization:** validate typed input; normalize units; preserve raw source files and hashes; reject invalid time ordering and missing metrics.
4. **Deterministic analysis:** compute clearly-defined values (ACC relative gap/time headway and response timing; LDWS lane event / warning timing / confidence only where measured). Compare against versioned demo parameters; classify `PASS`, `INVESTIGATE`, `FAIL`, or `NOT EVALUATED` without silent defaults.
5. **Finding and proposed response:** link every finding to evidence and source; present a proposed engineering action with rationale and uncertainty. Don't assert that the change is validated until a before/after run supports it.
6. **Visualization:** one polished dashboard/report with scenario storyboard, synchronized traces, baseline/after overlay, finding cards, source references, caveats, and run provenance. Lightweight browser rendering; no 3D visualization requirement for the first slice.
7. **Export:** JSON machine record, Markdown engineering report, compact static images if needed, and reproducibility metadata. Keep outputs on G:.
8. **Verification:** replay determinism, schema validation, metric spot checks, CARLA smoke collection, and report-output audit. Record only actual command outcomes.

## Demo narrative
- **Problem:** two sourced ADAS edge cases, stated carefully.
- **Setup:** present ODD and controlled scenario parameters; identify what is a standard/source statement versus POC parameter.
- **Evidence:** replay/real CARLA timeline and raw signals.
- **Finding:** show precisely which measured signal crossed which configured criterion, including uncertainty and missing data.
- **Proposed rectification:** for LDWS, test warning strategy/visibility-quality gating or an engineer-authored calibration change; for ACC, test a more conservative cut-in response or gap-control calibration. These are candidate software behaviors, not production fixes.
- **Before/after:** rerun identical seed/config, overlay traces, and show whether configured measures improved and what regressions remain.
- **Boundary:** simulation result is a POC, not road validation or safety certification.

## Runtime approach
Keep the existing CARLA 0.9.11 installation and its supplied Python environment untouched. Create the project's own small environment under `G:\NightShift_H\ODD-Sentinel\.venv` only after confirming compatibility. CARLA runs one scenario at a time in synchronous mode and reduced resolution; use no training, no large model downloads and no full-resolution video by default. Investigate disk quotas/cleanup for generated logs and frames.
