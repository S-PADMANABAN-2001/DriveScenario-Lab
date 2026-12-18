# Milestones — vertical slices

Build one complete vertical slice at a time. The active feature is ACC. LDWS work and additional demo concepts stay deferred until ACC is reproducible and explained clearly.

## M0 — Project and runtime setup — complete

- Local repository at `G:\NightShift_H\ODD-Sentinel`; no remote configured, per user direction.
- Confirmed CARLA 0.9.11 server and supplied Python 3.7.9 binding.
- Installed Node 22.23.5 and Tirion CLI under G:; no cache, environment or project data has been placed on C:.
- Verified the 16 GB RAM constraint and used a single low-quality CARLA process at a time.

## M1 — Client-facing ACC scenario and CARLA baseline/candidate — first complete slice

- Scenario: a slower vehicle cuts from the adjacent lane in front of the ego car.
- CARLA 0.9.11 Town03, seed 7, synchronous fixed 0.1-second steps, ego uses CARLA physics and explicit longitudinal control, kinematic target uses CARLA map geometry.
- Compare a 1.2-second POC following gap with a 1.8-second POC following gap using the same scenario setup.
- Save raw CSV traces, scenario settings, CARLA/Python metadata, event log, derived metrics, HTML/JSON/Markdown reports and SHA-256 manifest under each run folder.
- Current completed evidence: `runs/acc-cutin-20261218T211035Z/`; client report: `reports/acc-current/report.html`.
- Observed in that run: candidate requested braking at 0.6 s vs 0.9 s for baseline; candidate minimum measured positive gap was 10.96 m vs 8.24 m. Six scenario acceptance checks passed. These are results from one paired POC simulation, not proof of real-world safety.

**Done:** genuine CARLA execution, logged ego/target traces, detected lane entry, observed braking response, compared a candidate setting, gated the run on six observable scenario checks, and generated a nontechnical visual report. Failed setup attempts remain separately logged under `runs/`; they are not used in the finding.

## M2 — ACC repeatability and controller credibility — in progress

- **Complete:** reran the same scenario and seed. Both runs requested candidate braking at 0.6 s vs baseline at 0.9 s; the candidate kept the larger minimum gap in both pairs. Minimum baseline gap differed slightly (7.99 m and 8.24 m), so reports preserve actual values rather than claim bit-exact repeatability.
- **Complete:** collector acceptance checks require 140 samples per run, ego movement, lane entry, brake requests, earlier candidate braking, and a larger candidate minimum positive gap. The verified repeat passed all six.
- Improve the deliberately simple POC controller and document its equations, actuation limits and limitations. Keep trace fields tied to the active controller implementation.
- Add a small number of controlled variants (initial gap and target speed) only after the main baseline/candidate pair is stable.
- Keep all reruns, diffs and analysis in G:.

## M3 — Source-linked requirement and review

- Translate the ACC use case into a plain-language, source-linked validation question using the reference register.
- Separate the published limitation from this project's authored scenario and POC settings.
- Add one exact scenario manifest and traceability mapping from question → expected observation → measured result → proposed response → rerun.

## M4 — Hackathon-mandated tools and quality pipeline

- Omega must orchestrate a real end-to-end task with durable checkpoints and idempotent evidence output.
- Tirion must perform a bounded code task in this repository with reviewed changes.
- SonarQube Cloud must run in CI and provide an actual quality gate; configure it once a repository connection is available.
- Record actual installs, configurations, runs, approvals and failures. Keep tool state/cache on G: and within hardware constraints.

**Current constraints:** Tirion CLI is installed but needs a locally configured provider credential before it can make code changes. The repo is intentionally local and has no GitHub remote; SonarQube Cloud requires a connected GitHub repository. Do not send API keys in chat or create a remote without user direction.

## M5 — Reliability and submission evidence

- After the ACC pipeline is stable, implement the required unattended six-hour run and deliberate power-loss/resume test using Omega's durable workflow pattern.
- Record real run logs, recovery point, checksum verification, and final status.
- Complete the public-repository/license/CI, three-minute demo, required feedback forms, and submission checklist when the user authorizes publication and a remote is available.

## Deferred

LDWS, visibility proxies, camera perception, broad scenario coverage, advanced dashboard features and additional ADAS functions remain deferred until M2–M5 obligations for the ACC slice are met.
