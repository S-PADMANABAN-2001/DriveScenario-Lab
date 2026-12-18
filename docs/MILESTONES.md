# Milestones — vertical slices

Exit criteria are observable and must be evidenced by actual run artifacts. Build in order; avoid broad parallel feature work until the current slice is complete.

## V0 — Environment and footprint audit
Confirm G: free space and write/execute behavior; identify exact Python/runtime in the supplied CARLA environment; probe CARLA 0.9.11 server/client connectivity; record GPU/RAM and display resolution. Define ignored paths and disk budget. No CARLA files are changed.
**Done when:** a small G:-resident project environment can import/connect to CARLA 0.9.11 and all project outputs stay under G:.

## V1 — Replay to visual report (first complete pipeline)
Define a versioned schema and one concise fixture per use case; validate and normalize; compute ACC measures and LDWS evidence metrics with explicit POC parameters; produce a polished interactive report plus JSON/Markdown exports with references and provenance.
**Done when:** one command builds the complete report deterministically offline; invalid/missing inputs fail clearly; fixtures are visibly labelled.

## V2 — Real CARLA LDWS evidence
Build one repeatable curved-lane departure scenario with fixed seed/ODD. Capture ground-truth lane event plus synchronized vehicle pose/time. If feasible, capture reduced-resolution RGB and calculate a simple, explicitly experimental lane-marking visibility proxy. Compare nominal and degraded visibility, documenting the sensor-map mismatch.
**Done when:** same config/seed yields reproducible evidence and the UI distinguishes ground truth from proxy.

## V3 — Real CARLA ACC cut-in evidence
Script a lead vehicle and adjacent-lane cut-in. Capture host/target actor poses and speeds; derive relative distance, relative speed, time headway and response trace. Use same seed/config for before/after POC calibration.
**Done when:** cut-in and response can be replayed and compared; all assessment parameters are labelled POC.

## V4 — Evidence-backed finding and rectification loop
Generate findings linked to source and measured evidence; propose bounded LDWS and ACC changes; rerun exact scenarios; compare before/after metrics; report residual gaps and caveats.
**Done when:** visual report clearly tells issue → evidence → proposed change → outcome without overstating safety.

## V5 — Hackathon polish and delivery
Refine visuals, citations, report exports, demo storyboard, reproducibility instructions, lightweight packaging, and repository cleanliness. Run target checks and make the live presentation dependable on the available machine.
**Done when:** a fresh clone/run from G: can reproduce the POC without hidden files or heavyweight downloads.

## Later (only if hackathon time permits)
Add Omega/Tirion/SonarQube multi-agent automation, crash recovery and unattended hackathon evidence. Treat as a separate milestone; do not let the toolchain obscure or destabilize the core ADAS demonstration.
