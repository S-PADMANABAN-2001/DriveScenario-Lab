# Codex instructions — ODD Sentinel

## Goal
Deliver a visually clear and technically honest hackathon POC for ADAS validation. The active vertical slice is one sourced ACC cut-in case using CARLA 0.9.11. LDWS is deferred until ACC is complete and repeatable.

## Non-negotiable constraints
- Repository root is `G:\NightShift_H\ODD-Sentinel`. Put new virtual environments, package caches, generated outputs and run evidence under `G:\NightShift_H`; do not fill the system drive.
- CARLA is installed at `F:\CARLA_0.9.11`, with its existing Python environment at `F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env`. Do not change or upgrade CARLA, Unreal assets, or that environment. Inspect its Python version and CARLA API compatibility before selecting the app runtime.
- Work vertically: make a complete, small, verifiable slice before broadening scope. Prefer deterministic, debuggable engineering code and light dependencies. Design for 16 GB RAM / 4 GB GPU; no assumed local LLM or GPU-heavy perception model.
- Current priority is real ACC simulation data and a plain-language report. Do not spend time expanding synthetic fixtures or polishing LDWS until the CARLA ACC comparison is reproducible.
- Every claim and parameter has a reference, provenance, or explicit POC label. Never invent a standard limit, OEM threshold, incident, measured performance, or successful execution. Separate published-source statements, CARLA ground truth, derived metrics, and illustrative fixtures in both UI and report.
- The CARLA lane-invasion sensor uses map/OpenDRIVE geometry; do not describe it as camera perception. Do not imply CARLA outputs validate production vehicle safety.
- Do not claim ISO 26262/SOTIF compliance or certification. Do not auto-approve an automotive requirement or safety decision.
- Keep binaries, generated screenshots/video, virtual environments, CARLA data dumps and secrets out of Git. Use `.gitignore` and concise reproducibility metadata.
- Preserve evidence and output deterministically. Avoid unnecessary retries, broad downloads, telemetry, and model calls.

## Product quality
- Visual story must be legible from a hackathon demo screen: clear scenario timeline, metric plots, comparison/baseline, status labels, source citations, and what changed/proposed. Use accessible contrast, plain engineering language, and a compact layout.
- Provide graceful replay mode if CARLA is unavailable. Clearly label replay data as fixtures. Ensure the full pipeline can be demonstrated without network access.
- Every visualization must say what data produced it, units, run ID, and reference/caveat as appropriate.

## Workflow
Inspect before changing. Work one milestone / vertical slice at a time. Validate each changed slice with targeted checks and record actual outcomes in `runs/`; do not fake logs. Before adopting a library, check compatibility with CARLA's Python version and storage/hardware constraints. Summarize modified files, commands actually run, results, limitations, and the next slice.
