# DriveScenario Lab — repository guidance

## Product
DriveScenario Lab is a simulation-based validation workspace intended to support multiple driving functions and models. ACC cut-in in CARLA is the only implemented system slice today. LDWS and VLA are future scope until concrete adapters, requirements, and validation plans exist.

## Storage and runtime constraints
- Repository root: `G:\NightShift_H\DriveScenario-Lab`.
- Keep project environments, npm caches, workflow state, logs, and generated run data on G:.
- Use the existing CARLA 0.9.11 and Python 3.7.9 environment under `F:\CARLA_0.9.11`; do not upgrade CARLA or its binding.
- Design for 16 GB RAM and 4 GB GPU; avoid model downloads and GPU-heavy perception workloads.

## Evidence and claims
- Work vertically: deliver one runnable, reviewable scenario before adding more systems.
- Every scenario value is either sourced or labeled project-authored POC. Distinguish simulator ground truth, derived metrics, sensor captures, and model outputs.
- Never describe CARLA actor truth as camera perception. Never claim production vehicle safety, ISO 26262, or SOTIF validation from this demo.
- Preserve logs and failure outputs; do not convert failed or incomplete runs into passing results.
- Keep secrets, CARLA dumps, and full generated run data out of Git. Commit only the small selected report images needed to render the demo report offline.

## Product quality
- Make the report understandable to nontechnical reviewers: scenario, what changed, what happened, sensor evidence, sources, and caveats.
- Use lightweight tools and deterministic checks when possible. Model-backed roles require an explicitly configured local provider.
- Keep Omega checkpoints and project tool state under `G:\NightShift_H`.
