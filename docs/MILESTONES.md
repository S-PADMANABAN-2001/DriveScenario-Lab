# Milestones — vertical slices

Exit criteria are observable and must be evidenced by actual run artifacts. Build the core ADAS pipeline first, then add the hackathon-mandated agent and quality tooling. Do not leave required hackathon criteria as optional work.

## V0 — Environment and footprint audit
Confirm G: free space and write/execute behavior; identify the supplied CARLA runtime and API; probe CARLA 0.9.11 server/client connectivity; record GPU/RAM and display resolution. Define ignored paths and disk budget. Do not modify CARLA files.
**Done when:** a small G:-resident project environment runs the replay pipeline, and CARLA 0.9.11 is reachable for a controlled collection run.

## V1 — Replay to visual report (first complete pipeline)
Define a versioned schema and concise fixture per use case; validate and normalize; compute ACC measures and LDWS evidence metrics with explicit POC parameters; produce a polished report plus JSON/Markdown exports with references and provenance.
**Done:** deterministic offline report generation works; both cases are compared baseline/candidate; missing/invalid inputs fail clearly; fixture provenance is visible. Current slice uses synthetic replay data.

## V2 — Real CARLA evidence for both cases
Build one repeatable curved-lane departure and one adjacent-lane ACC cut-in with fixed scenario parameters. Capture synchronized actor poses/speeds and CARLA lane-invasion ground truth. Keep one scenario at a time, low resolution, short synchronous runs, and save only necessary evidence. If a reduced-resolution RGB visibility proxy is feasible, label it experimental and keep it separate from map-based ground truth.
**Done when:** CARLA-generated evidence has version, map, seed/config, units, timestamps and source metadata; reruns can be compared; the UI distinguishes CARLA measurements from fixtures and proxies.

## V3 — Finding, proposed rectification, and before/after
Implement deterministic assessment from explicitly configured criteria. Link findings to raw evidence and source literature. Define one bounded candidate response for LDWS warning timing/visibility handling and one for ACC cut-in gap response. Rerun the exact scenario/seed/config and compare observed measures; document any remaining failures.
**Done when:** the report shows issue → evidence → candidate change → measured comparison, without presenting a POC parameter as a standard or a simulated result as road safety evidence.

## V4 — Hackathon-mandated agent and quality pipeline
Integrate Omega as the real workflow orchestrator; use Tirion as the primary coding agent for a bounded, genuine code task; integrate SonarQube Cloud into CI and the agent feedback loop. Keep code changes isolated, tested, quality-gated and human-approved. Write reproducible installation and run instructions.
**Done when:** agents run on Omega, Tirion performs actual implementation work, the code-quality gate passes on main without weakening it, and the whole demo remains reproducible within the available machine/storage budget.

## V5 — Reliability, unattended evidence, and submission
Use Omega's durable checkpoint pattern and idempotent side effects. Separately conduct and record a genuine six-consecutive-hour unattended run and a deliberate pull-the-plug/resume test. Finalize source-linked reports, public repository, open-source licence, three-minute demo, required feedback forms and submission checklist.
**Done when:** genuine logs verify both required run types, all mandatory deliverables are present, and the demo shows the actual pipeline.

## Later (after mandatory POC and hackathon scope)
Full CARLA scenario execution breadth, more ADAS features/sources, advanced SOTIF-oriented scenario discovery, sensor degradation analysis, dashboard extensions and requirements-management integrations.
