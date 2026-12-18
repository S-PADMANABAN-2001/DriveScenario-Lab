# Milestones and work plan

## M0 Ã¢â‚¬â€ Storage, repository, and runtime: complete

- Local Git repository at `G:\NightShift_H\ODD-Sentinel`; no remote configured, per the user's earlier instruction.
- CARLA 0.9.11 and supplied Python 3.7.9 environment are used as-is. Node 22, Omega, Tirion, and MinGit live on G:.
- Runs, checkpoints, security logs, reports, and raw sensor evidence are kept on G:.

## M1 Ã¢â‚¬â€ One client-readable ACC vertical slice: complete

- Scenario: slower same-direction vehicle cuts in ahead of the ACC ego car on Town03.
- Versioned manifest at `data/scenarios/acc_cutin_v1.json` drives map, seed, speeds, cut-in timing, time gaps, and sensor settings.
- Synchronous fixed 0.1-second simulation; compare 1.2 s baseline against 1.8 s candidate.
- Front RGB (640Ãƒâ€”360) and roof LiDAR (16 channels) are saved with frame/timestamp manifest. Camera truth boxes are labeled CARLA ground truth, never perception results.
- Latest verified run: `runs/acc-cutin-20261218T220918Z/`. Baseline first brake request 0.9 s / minimum positive gap 8.242 m; candidate 0.6 s / 10.960 m. 140 samples, 34 RGB frames, 170 LiDAR frames per condition; zero callback errors.
- Nine of nine observable scenario/pipeline checks passed. The offline report shows the cut-in story, measured metrics, camera evidence, point cloud, data origin, source context, and caveats.

## M2 Ã¢â‚¬â€ Repeatability and metrics: complete for the demo slice

- Multiple paired runs completed with the candidate braking earlier and retaining a larger measured minimum gap.
- Raw traces, events, metrics, CARLA/Python metadata, callback errors, scenario config, and hashes are retained per run.
- Small metric variation across runs is reported as measured; no bit-exact or safety claim is made.

## M3 Ã¢â‚¬â€ Requirement traceability and provenance: implemented

- `requirements/acc_traceability.json` maps project requirements to scenario inputs and evidence artifacts.
- `requirements-validation.json` is emitted per Omega run. Acceptance validates observable demo behavior and evidence presence; it does not make a safety or compliance decision.
- IIHS source is motivation/context only; numeric values and requirements are project-authored POC choices.

## M4 Ã¢â‚¬â€ Hackathon tools and quality workflow: working local slice

- Omega 1.5.0 successfully orchestrated six deterministic, checkpointed tool roles: scenario/provenance, CARLA execution, evidence analysis, requirement checking, static security review, and artifact hashing.
- Stage events/checkpoints are stored under `runs/omega-orchestrations/`; each run stores a SHA-256 artifact manifest.
- Local security review checks for likely embedded credentials and Git whitespace issues. It is intentionally bounded, not a penetration test or dependency audit.
- Tirion is installed, but its model-backed coding action needs a provider configured locally. It must not be described as an executing LLM agent until that is available.
- SonarQube Cloud integration is not configured: it requires binding a connected GitHub repository. The repository remains local and has no remote.

## M5 Ã¢â‚¬â€ Reliability and submission evidence: in progress

- Six-hour unattended runner is implemented as `scripts/run_acc_6h.ps1`. It runs full Omega/CARLA cycles, writes JSONL cycle logs and recovery checkpoint, checks acceptance/evidence and free memory, and stops on failed gates or low memory.
- **Not yet complete:** the six-hour runner has not been executed; do not claim its soak passed until `result.json` reports `completed`.
- Next: run the soak in a monitored window, review all cycle results, verify final checksums, and capture a concise demo walkthrough.

## Deferred / external blockers

- LDWS, perception models, broad ODD/scenario coverage, high-quality video, and safety certification claims are outside the current ACC slice.
- Actual model-backed Tirion/Omega specialist judgments require a locally configured provider. No API key should be sent through chat.
- SonarQube Cloud CI and remote Git pushes require a connected repository and remote URL; none is configured.
- Public release/license, three-minute demo, hackathon submission forms, and external feedback are still pending.
