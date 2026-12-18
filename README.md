# ODD Sentinel

**From requirements to a defensible ADAS validation result.**

ODD Sentinel is a resource-conscious ADAS validation POC. It ingests engineering requirements and CARLA 0.9.11 evidence, analyzes one carefully scoped LDWS and one ACC use case, and presents the result as an evidence-linked visual story: scenario → expected behavior → observed evidence → finding → proposed engineering response → verification status.

This is a validation and evidence workflow, not a production ADAS controller. It does not claim safety certification or infer safety from a passing software check.

## Hardware and storage contract
- Project root: `G:\NightShift_H\ODD-Sentinel`.
- Keep repository, application environment, caches, generated assets and run evidence under `G:\NightShift_H`.
- Existing CARLA install: `F:\CARLA_0.9.11`; existing CARLA Python environment: `F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env`. Treat these as external dependencies and do not modify them.
- Target 16 GB RAM and 4 GB GPU: begin with one CARLA client, low resolution, one scenario at a time, synchronous stepping, short runs, compressed evidence, and no local large language/vision model. Prefer deterministic calculations and lightweight charts; GPU visualization is optional.

## Demo use cases
1. **LDWS:** unintended lane departure on a curve with reduced lane-marking visibility. Show warning timing and an explicitly experimental visibility proxy only when supported by the evidence. CARLA's built-in lane-invasion sensor uses map/OpenDRIVE geometry; it is ground-truth lane-crossing evidence, not camera perception.
2. **ACC:** an adjacent vehicle cuts into the host vehicle's following gap. Show relative distance, relative speed, time headway, braking/deceleration response and configured assessment. Criteria are POC parameters, not OEM or regulatory thresholds.

## First vertical slice — implemented replay mode
A single local command reads the versioned fixture, computes deterministic ACC headway and LDWS warning-lead metrics, creates side-by-side visual traces, and exports HTML, JSON and Markdown. The report includes linked sources, caveats and explicit synthetic-fixture provenance. Candidate values are illustrative transformations; they do not represent a real rectification or controller result.

### Run it
The project virtual environment is on G: and uses only the Python standard library:

```powershell
G:\NightShift_H\ODD-Sentinel\.venv\Scripts\python.exe G:\NightShift_H\ODD-Sentinel\src\build_replay_report.py
```

Open `G:\NightShift_H\ODD-Sentinel\reports\demo-replay\report.html` in a browser to view the visual report. Outputs remain in the repository under `reports/demo-replay/`.

## Planned next slices
See `docs/MILESTONES.md`: first add real CARLA collection for LDWS and ACC, then evidence-backed before/after analysis; after the ADAS POC is stable, complete the hackathon-mandated Omega, Tirion and SonarQube integration, reliability evidence and submission. Do not leave those event requirements optional. Avoid heavyweight packages until the pipeline needs them.

